from __future__ import annotations

"""Scene-grounded sound planning and deterministic fallback sound synthesis.

Groq can replace plan_scene_audio later. The contract is a list of timestamped,
evidence-backed cues; the renderer never guesses a sound from narration alone.
"""
import math
import os
import random
import struct
import time
import wave
from pathlib import Path
from typing import Any

from scene_understanding_agent import analyse_script

SAMPLE_RATE = 22050
ALLOWED_EVENTS = {
    "door_open", "footsteps", "rain", "wind", "bird_wings", "bird_call",
    "heartbeat", "metal_clang", "forest_ambience", "flowing_water", "birds",
    "jump_whoosh", "wood_creak", "wood_impact", "water_splash",
    "turtle_shuffle", "bear_effort",
}


def plan_scene_audio(script: dict[str, Any]) -> list[dict[str, Any]]:
    """Infer only cues supported by visible scene/action data."""
    cues: list[dict[str, Any]] = []
    understanding = analyse_script(script)
    scenes = script["scenes"]
    previous_door = 0.0
    for index, scene in enumerate(scenes):
        start, end = float(scene["start"]), float(scene["end"])
        scene_report = understanding["scenes"][index]
        environment = scene.get("environment", "")
        door = float(scene.get("door_open", 0.0))
        if door > previous_door + 0.08:
            cues.append({"event": "door_open", "start": start, "duration": 1.25,
                         "evidence": f"door_open changed {previous_door:.2f}->{door:.2f}",
                         "source": "visual_state"})
        previous_door = door

        actor = scene.get("actor", {})
        actor_moves = any(a["moves"] and a["visible"] for a in scene_report["actors"])
        if actor_moves:
            cues.append({"event": "footsteps", "start": start,
                         "duration": max(0.5, end-start), "gain": 0.22,
                         "evidence": "visible actor has walk/run pose and positional movement",
                         "source": "animation_keyframes"})

        for sound in scene.get("soundscape", []):
            if sound in {"forest_ambience", "flowing_water", "birds", "rain", "wind"}:
                cues.append({"event": sound, "start": start, "duration": end-start,
                             "gain": 0.18 if sound in {"forest_ambience", "birds"} else 0.24,
                             "evidence": f"explicit scene soundscape: {sound}",
                             "source": "scene_soundscape"})

        poses = {pose for a in scene_report["actors"] if a["visible"] for pose in a["poses"]}
        species = {a["species"] for a in scene_report["actors"] if a["visible"]}
        if "jump" in poses:
            cues.append({"event": "jump_whoosh", "start": start + min(0.35, (end-start)*0.2),
                         "duration": min(0.7, end-start), "gain": 0.28,
                         "evidence": "visible actor keyframe contains jump pose",
                         "source": "animation_keyframes"})
        if "push" in poses and "fallen_tree" in species:
            cues.append({"event": "wood_creak", "start": start + min(0.25, (end-start)*0.15),
                         "duration": min(1.6, end-start), "gain": 0.32,
                         "evidence": "visible push pose is staged with fallen_tree prop",
                         "source": "actor_prop_interaction"})
        if "bear" in species and "push" in poses:
            cues.append({"event": "bear_effort", "start": start + min(0.4, (end-start)*0.2),
                         "duration": min(0.9, end-start), "gain": 0.20,
                         "evidence": "visible bear actor holds push pose",
                         "source": "character_action"})
        if "turtle" in species and any(p in poses for p in ("walk", "reach")):
            cues.append({"event": "turtle_shuffle", "start": start,
                         "duration": min(1.8, end-start), "gain": 0.14,
                         "evidence": "visible turtle actor has walk/reach keyframes",
                         "source": "character_action"})

        # Rain is emitted only when the script explicitly selects a rain environment.
        if environment == "rainroom" or scene.get("weather") == "rain":
            cues.append({"event": "rain", "start": start, "duration": end-start,
                         "evidence": f"environment={environment}; weather={scene.get('weather', 'unspecified')}", "source": "scene_environment"})
        # Wind is allowed only for an explicitly exposed outdoor environment.
        if environment in ("street", "forest", "rooftop", "roof_garden") and scene.get("weather") == "wind":
            cues.append({"event": "wind", "start": start, "duration": end-start,
                         "evidence": "outdoor environment with weather=wind",
                         "source": "scene_environment"})
        # Bird sounds require a visible bird actor, never merely an outdoor background.
        visible_bird = any(a["species"] == "bird" and a["visible"] for a in scene_report["actors"])
        if visible_bird:
            cues.append({"event": "bird_wings", "start": start, "duration": 0.8,
                         "evidence": "visible actor species=bird", "source": "character_manifest"})
        frightened = isinstance(actor, dict) and actor.get("expression") == "fear" and any(a["visible"] for a in scene_report["actors"])
        if frightened:
            cues.append({"event": "heartbeat", "start": start + 0.25, "duration": min(2.5, end-start-0.25),
                         "evidence": "visible actor expression=fear", "source": "character_expression"})
        visual_event_map = {"metal_clang": "metal_clang", "wood_impact": "wood_impact", "water_splash": "water_splash"}
        for event in scene.get("visual_events", []):
            event_type = visual_event_map.get(event.get("type"))
            if event_type:
                at = float(event.get("at", 0))
                cues.append({"event": event_type, "start": start + at,
                             "duration": min(0.9, end-start-at), "gain": 0.38,
                             "evidence": str(event.get("evidence", f"visible {event_type} event")),
                             "source": "visual_event_manifest"})
    return cues


def validate_audio_cues(cues: list[dict[str, Any]], duration: float) -> None:
    for cue in cues:
        if cue.get("event") not in ALLOWED_EVENTS:
            raise ValueError(f"Unsupported sound event: {cue.get('event')}")
        start, length = float(cue["start"]), float(cue["duration"])
        if start < 0 or length <= 0 or start + length > duration + 0.02:
            raise ValueError(f"Audio cue outside video timeline: {cue}")
        if not cue.get("evidence"):
            raise ValueError("Every sound cue must include visual/scene evidence")


def _event_sample(event: str, t: float, rng: random.Random) -> float:
    """Small original procedural foley palette; replaceable by licensed source assets."""
    if event == "door_open":
        # Low hinge groan with a rising/falling metallic overtone.
        envelope = min(1.0, t / 0.12) * max(0.0, 1.0 - t / 1.25)
        freq = 105 + 42 * math.sin(t * 2.1)
        return envelope * (0.19 * math.sin(2*math.pi*freq*t) +
                           0.055 * math.sin(2*math.pi*freq*2.03*t))
    if event == "footsteps":
        phase = t % 0.48
        if phase > 0.13:
            return 0.0
        envelope = math.exp(-phase * 28) * min(1.0, t*5)
        thud = math.sin(2*math.pi*(72-110*phase)*t)
        grit = (rng.random()*2-1) * math.exp(-phase*45)
        return envelope * (0.23*thud + 0.045*grit)
    if event == "rain":
        return (rng.random()*2-1) * 0.055
    if event == "wind":
        slow = 0.55 + 0.45*math.sin(2*math.pi*0.17*t)
        return (rng.random()*2-1) * 0.035 * slow
    if event == "bird_wings":
        pulse = abs(math.sin(2*math.pi*5.2*t)) ** 5
        return pulse * (rng.random()*2-1) * 0.11
    if event == "bird_call":
        return 0.12 * math.sin(2*math.pi*(1150+220*math.sin(t*5))*t) * math.exp(-t*2)
    if event == "heartbeat":
        phase = t % 0.82
        beat = math.exp(-((phase-0.08)/0.045)**2) + 0.72*math.exp(-((phase-0.22)/0.055)**2)
        return 0.24 * beat * math.sin(2*math.pi*48*t)
    if event == "metal_clang":
        envelope = math.exp(-t*4.8)
        return envelope * (0.24*math.sin(2*math.pi*310*t) + 0.13*math.sin(2*math.pi*527*t) + (rng.random()*2-1)*0.05)
    if event in ("forest_ambience", "birds"):
        return (rng.random()*2-1) * (0.012 if event == "forest_ambience" else 0.008)
    if event == "flowing_water":
        return (rng.random()*2-1) * 0.022
    if event == "wood_creak":
        env = max(0.0, 1.0-t/1.6)
        return env * (0.10*math.sin(2*math.pi*(72+18*math.sin(t*3))*t) + (rng.random()*2-1)*0.025)
    if event == "wood_impact":
        return math.exp(-t*8) * (0.22*math.sin(2*math.pi*68*t) + (rng.random()*2-1)*0.09)
    if event == "water_splash":
        return math.exp(-t*4) * (rng.random()*2-1) * 0.14
    if event == "jump_whoosh":
        envelope = math.sin(min(1.0, t/0.7)*math.pi) if t < 0.7 else 0.0
        return envelope * (rng.random()*2-1) * 0.08
    if event == "turtle_shuffle":
        phase = t % 0.62
        return (rng.random()*2-1) * 0.035 * math.exp(-phase*5)
    if event == "bear_effort":
        return 0.08 * math.sin(2*math.pi*72*t) * math.exp(-t*1.8)
    return 0.0


def render_audio(script: dict[str, Any], output: Path) -> list[dict[str, Any]]:
    """Render scene narration with Microsoft Edge Andrew Neural, then mix evidence-based SFX.

    Narration is kept in scene order. If one line runs long, the next line waits
    rather than overlapping it; the final shot is extended when necessary so
    the last spoken words are never cut off by FFmpeg's -shortest option.
    """
    import subprocess
    import tempfile

    voice = os.environ.get("STICK_ANIMATE_VOICE", "en-US-AndrewNeural")
    speech: list[tuple[int, list[int]]] = []
    cursor = 0
    with tempfile.TemporaryDirectory(prefix="stick-narration-") as tmp:
        for i, scene in enumerate(script["scenes"]):
            line = str(scene.get("narration", scene.get("voiceover", ""))).strip()
            if not line:
                continue
            mp3_path = Path(tmp) / ("line-" + str(i) + ".mp3")
            wav_path = Path(tmp) / ("line-" + str(i) + ".wav")
            # Edge TTS uses a remote streaming endpoint; transient websocket/network
            # failures should not kill an otherwise valid render on the first attempt.
            tts_error = None
            for attempt in range(3):
                try:
                    subprocess.run(
                        ["edge-tts", "--voice", voice, "--text", line, "--write-media", str(mp3_path)],
                        check=True, capture_output=True, text=True,
                    )
                    tts_error = None
                    break
                except subprocess.CalledProcessError as exc:
                    tts_error = (exc.stderr or exc.stdout or str(exc)).strip()
                    print(f"Andrew Neural TTS attempt {attempt + 1}/3 failed: {tts_error[:500]}")
                    if attempt < 2:
                        time.sleep(2 * (attempt + 1))
            if tts_error is not None:
                raise RuntimeError(f"Andrew Neural narration failed after 3 attempts: {tts_error[:1000]}")
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3_path),
                 "-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le", str(wav_path)],
                check=True, capture_output=True, text=True,
            )
            with wave.open(str(wav_path), "rb") as spoken:
                samples = list(struct.unpack("<" + "h" * spoken.getnframes(),
                                             spoken.readframes(spoken.getnframes())))
            preferred_start = int((float(scene["start"]) + 0.35) * SAMPLE_RATE)
            offset = max(preferred_start, cursor)
            speech.append((offset, samples))
            cursor = offset + len(samples) + int(0.12 * SAMPLE_RATE)

    duration = float(script["duration"])
    required_duration = max(
        [duration] + [(offset + len(samples)) / SAMPLE_RATE + 0.25 for offset, samples in speech]
    )
    if required_duration > duration:
        extension = required_duration - duration
        script["duration"] = round(required_duration, 3)
        # Hold the final composition under the end of the narration.
        script["scenes"][-1]["end"] = round(float(script["scenes"][-1]["end"]) + extension, 3)
        print(f"Extended final shot by {extension:.2f}s to preserve the complete Andrew narration.")

    duration = float(script["duration"])
    cues = plan_scene_audio(script)
    validate_audio_cues(cues, duration)
    rng = random.Random(20261115)
    total = int(duration * SAMPLE_RATE)
    output.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        block = bytearray()
        speech_index = 0
        for n in range(total):
            t = n / SAMPLE_RATE
            sample = 0.0
            while speech_index < len(speech):
                offset, spoken_samples = speech[speech_index]
                speech_pos = n - offset
                if speech_pos < 0:
                    break
                if speech_pos < len(spoken_samples):
                    sample += (spoken_samples[speech_pos] / 32768.0) * 0.78
                    break
                speech_index += 1
            for cue in cues:
                local = t - float(cue["start"])
                if 0 <= local <= float(cue["duration"]):
                    event = cue["event"]
                    value = _event_sample(event, local, rng)
                    if event in ("rain", "wind"):
                        fade = min(1.0, local*2, max(0.0, (float(cue["duration"])-local)*2))
                        value *= fade
                    sample += value
            sample = max(-0.92, min(0.92, sample))
            packed = struct.pack("<h", int(sample*32767))
            block.extend(packed)
            block.extend(packed)
            if len(block) >= 65536:
                wav.writeframesraw(block)
                block.clear()
        if block:
            wav.writeframesraw(block)
    print(f"Narration voice: {voice}; spoken segments: {len(speech)}")
    return cues
