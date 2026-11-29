from __future__ import annotations

"""Script-specific visual direction layered over renderer-ready scene plans.

The director maps each shot to the closest ordered script beat, then supplies
story purpose, actor emotion and camera defaults. It does not invent plot
events or claim that metadata alone makes a rendered video original.
"""
import re
from collections import Counter
from typing import Any

_WORDS = re.compile(r"[a-z0-9']+")
_STOP_WORDS = {
    "about", "after", "again", "against", "also", "because", "before", "being",
    "between", "could", "does", "from", "have", "into", "just", "like", "more",
    "over", "said", "says", "some", "that", "them", "then", "there", "these",
    "they", "this", "through", "their", "under", "very", "were", "what", "when",
    "where", "which", "while", "with", "would", "your",
}
_EMOTIONS = {
    "fear": ("afraid", "fear", "terrified", "scared", "panic", "danger", "threat"),
    "sad": ("sad", "grief", "lost", "lonely", "cry", "regret", "heartbroken"),
    "happy": ("happy", "joy", "laughed", "celebrate", "relief", "smiled", "hope"),
    "angry": ("angry", "furious", "argued", "shouted", "rage", "betrayed"),
    "surprised": ("suddenly", "surprised", "shocked", "unexpected", "discovered", "realized"),
    "worried": ("worried", "uncertain", "doubt", "hesitated", "nervous"),
    "thinking": ("thought", "wondered", "considered", "remembered", "understood"),
}
_ACTIONS = {
    "run": ("ran", "running", "sprinted", "chased", "escaped", "fled"),
    "walk": ("walked", "approached", "entered", "left", "crossed", "travelled", "traveled"),
    "reach": ("reached", "helped", "rescued", "grabbed", "tended", "watered"),
    "push": ("pushed", "moved", "dragged", "pulled", "together"),
    "stumble": ("tripped", "stumbled"),
    "look_back": ("noticed", "saw", "watched", "looked back", "spotted", "landed", "froze", "stopped", "jammed"),
    "listen": ("heard", "listened", "whispered", "whisper", "sound"),
    "jump": ("jumped", "leapt", "leaped"),
    "swim": ("swam", "swimming", "underwater", "dived"),
    "wave": ("waved", "waving", "goodbye", "hello"),
    "point": ("pointed", "pointing", "indicated"),
    "talk": ("talked", "speaking", "explained", "replied", "said"),
    "think": ("thought", "wondered", "considered", "remembered"),
    "celebrate": ("celebrated", "cheered", "rejoiced", "clapped", "began to breathe", "rippled", "woke up"),
    "comfort": ("comforted", "hugged", "reassured", "consoled"),
    "hand_over": ("handed", "passed", "gave"),
    "pick_up": ("picked up", "lifted", "collected", "grabbed"),
    "open": ("opened", "unlocked", "pulled open"),
    "climb": ("climbed", "climbing", "scrambled"),
    "fall": ("fell", "falling", "collapsed", "dropped down"),
    "sit": ("sat", "sitting", "settled into the chair"),
    "kneel": ("knelt", "kneeling", "got down on one knee"),
    "turn": ("turned", "spun around", "faced"),
}
_SHOTS = {
    "opening": ("establishing_wide", 1.0, 1.045),
    "action": ("medium_action", 1.01, 1.075),
    "emotion": ("close_up", 1.035, 1.10),
    "discovery": ("reveal", 1.02, 1.09),
    "interaction": ("over_shoulder", 1.01, 1.065),
    "consequence": ("low_angle", 1.0, 1.055),
    "reflection": ("close_up", 1.025, 1.075),
}
_RENDERER_EXPRESSIONS = {
    "fear": "fear", "sad": "sad", "happy": "happy", "angry": "angry",
    "surprised": "surprised", "worried": "worried", "thinking": "curious",
}


def split_script_beats(script: str) -> list[str]:
    """Split paragraphs into ordered sentence beats without losing paragraphs."""
    beats: list[str] = []
    for paragraph in (part.strip() for part in str(script or "").splitlines() if part.strip()):
        sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", paragraph) if part.strip()]
        beats.extend(sentences or [paragraph])
    return beats


def _contains(text: str, terms: tuple[str, ...]) -> bool:
    lowered = text.lower()
    return any(term in lowered for term in terms)


def _tokens(text: str) -> set[str]:
    return {word for word in _WORDS.findall(text.lower()) if len(word) > 2 and word not in _STOP_WORDS}


def _match_beat(description: str, beats: list[str], minimum_index: int) -> tuple[int, str]:
    """Choose the strongest ordered lexical match; avoid first-common-word matches."""
    scene_tokens = _tokens(description)
    if not scene_tokens:
        index = min(minimum_index, len(beats) - 1)
        return index, beats[index]
    candidates = range(min(minimum_index, len(beats) - 1), len(beats))
    scored = []
    for index in candidates:
        beat_tokens = _tokens(beats[index])
        overlap = len(scene_tokens & beat_tokens)
        if overlap:
            precision = overlap / max(1, len(scene_tokens))
            recall = overlap / max(1, len(beat_tokens))
            score = (2 * precision * recall / (precision + recall)) + min(overlap, 4) * 0.015
            scored.append((score, overlap, index))
    if scored:
        _, _, index = max(scored, key=lambda item: (item[0], item[1], -item[2]))
        return index, beats[index]
    index = min(minimum_index, len(beats) - 1)
    return index, beats[index]


def classify_beat(text: str, index: int, total: int) -> dict[str, str]:
    """Return a compact, deterministic narrative reading for one script beat."""
    lowered = text.lower()
    emotion = next((name for name, words in _EMOTIONS.items() if _contains(lowered, words)), "neutral")
    action = next((name for name, words in _ACTIONS.items() if _contains(lowered, words)), "idle")
    if index == 0:
        role = "opening"
    elif any(term in lowered for term in ("because", "therefore", "as a result", "so that")):
        role = "consequence"
    elif any(term in lowered for term in ("discover", "realiz", "reveal", "understood", "found out")):
        role = "discovery"
    elif any(term in lowered for term in ("together", "helped", "handed", "asked", "replied", "said", "told")):
        role = "interaction"
    elif emotion != "neutral" and action in ("idle", "listen", "look_back"):
        role = "emotion"
    elif action != "idle":
        role = "action"
    elif index == total - 1:
        role = "reflection"
    else:
        role = "action"
    focus = next((term for term in (
        "door", "gate", "train", "window", "book", "phone", "letter", "tree",
        "road", "water", "bridge", "light", "shadow", "face", "hands",
        "brain", "memory", "habit", "choice", "friend", "family",
    ) if re.search(r"\b" + re.escape(term) + r"s?\b", lowered)), "character_action")
    return {"role": role, "emotion": emotion, "action": action, "focus": focus}


def _single_gender_protagonist(script: str, scenes: list[dict[str, Any]]) -> str | None:
    """Preserve one clearly gendered lead when the AI planner drifts between cast IDs."""
    text = str(script or "").lower()
    female = len(re.findall(r"\b(?:she|her|hers)\b", text))
    male = len(re.findall(r"\b(?:he|him|his)\b", text))
    # Only normalize single-actor scenes; multi-character scenes keep the AI cast.
    if female >= 2 and male == 0 and all(
        len(([scene["actor"]] if isinstance(scene.get("actor"), dict) else []) +
            [a for a in (scene.get("actors") or []) if isinstance(a, dict)]) <= 1
        for scene in scenes
    ):
        return "woman_1"
    if male >= 2 and female == 0 and all(
        len(([scene["actor"]] if isinstance(scene.get("actor"), dict) else []) +
            [a for a in (scene.get("actors") or []) if isinstance(a, dict)]) <= 1
        for scene in scenes
    ):
        return "man_1"
    return None


def _scene_environment(scene: dict[str, Any], script: str, previous: str | None) -> str:
    """Map the AI's shot description to the closest available reusable environment."""
    current = str(scene.get("environment", "corridor")).lower()
    description = " ".join(str(scene.get(key, "")) for key in
                           ("description", "caption")).lower()
    rooftop_terms = ("rooftop", "roof garden", "roof", "garden", "planter", "plants", "terrace")
    clockwork_terms = ("gears", "gear", "mechanism", "heavy wheel", "clockwork", "metallic chime", "clock gave")
    city_terms = ("nova city", "city", "skyline", "neon", "traffic", "taxi", "fountain", "avenue")
    if any(term in description for term in rooftop_terms):
        return "rooftop"
    if any(term in description for term in clockwork_terms):
        return "clocktower"
    if any(term in description for term in city_terms):
        return "city"
    if current == "street" and any(term in str(script).lower() for term in ("nova city", "skyline", "neon city")):
        return "city"
    if current in ("street", "corridor") and previous in ("city", "clocktower"):
        return previous
    return current


def _normalise_story_assets(plan: dict[str, Any], script: str) -> None:
    """Apply local continuity/environment specialists to the AI-authored shot list."""
    scenes = plan.get("scenes") or []
    protagonist_id = _single_gender_protagonist(script, scenes)
    previous_environment: str | None = None
    time_frozen = False
    for scene in scenes:
        description = " ".join(str(scene.get(key, "")) for key in
                               ("description", "caption", "narration", "voiceover")).lower()
        environment = _scene_environment(scene, script, previous_environment)
        scene["environment"] = environment
        previous_environment = environment
        shot_design = scene.setdefault("shot_design", {})
        if isinstance(shot_design, dict):
            shot_design["location"] = environment

        if any(term in description for term in ("stopped", "froze", "frozen", "freezes", "fell silent", "nothing happened")):
            time_frozen = True
        if any(term in description for term in ("hands moved", "hands begin to move", "metallic chime", "clock emits", "clock gave", "lights rippled", "fountain crashed", "began to breathe", "started moving")):
            time_frozen = False
        if environment in ("city", "rooftop"):
            scene["time_frozen"] = time_frozen

        if protagonist_id:
            actors = []
            if isinstance(scene.get("actor"), dict):
                actors.append(scene["actor"])
            actors.extend(a for a in scene.get("actors", []) if isinstance(a, dict))
            if len(actors) == 1:
                actor = actors[0]
                actor["character_id"] = protagonist_id
                actor["species"] = "human"
                actor["age_variant"] = "adult"
                # Let the approved reusable cast profile supply consistent wardrobe,
                # hair and proportions rather than preserving contradictory AI overrides.
                for key in ("wardrobe", "hair", "scale", "accent_rgb", "accessories"):
                    actor.pop(key, None)
            for actor in actors:
                for keyframe in actor.get("keyframes") or []:
                    if not isinstance(keyframe, dict):
                        continue
                    for axis, extent in (("x", 1280.0), ("y", 720.0)):
                        if axis not in keyframe:
                            continue
                        try:
                            value = float(keyframe[axis])
                        except (TypeError, ValueError):
                            continue
                        if abs(value) <= 1.5:
                            keyframe[axis] = round(value * extent, 2)

        if any(term in description for term in ("metallic chime", "clock gave", "clock struck", "metal clang")):
            duration = max(0.1, float(scene.get("end", 0)) - float(scene.get("start", 0)))
            events = list(scene.get("visual_events") or [])
            if not any(isinstance(event, dict) and event.get("type") == "metal_clang" for event in events):
                events.append({
                    "type": "metal_clang",
                    "at": min(0.45, duration * 0.4),
                    "evidence": "The clock mechanism visibly strikes and its metal parts vibrate",
                })
            scene["visual_events"] = events

    metadata = plan.setdefault("design_metadata", {})
    if isinstance(metadata, dict):
        metadata["continuity_specialist"] = {
            "protagonist_character_id": protagonist_id,
            "environment_pass": "scene_semantics_to_reusable_sets",
            "time_freeze_state": "carried_until_clock_restarts",
        }


def apply_visual_direction(plan: dict[str, Any], script: str) -> dict[str, Any]:
    """Annotate shots with ordered script intent and camera defaults."""
    scenes = plan.get("scenes") or []
    beats = split_script_beats(script)
    if not scenes or not beats:
        return plan

    # Sort the AI's shots by the script beat they visually depict. This fixes
    # late resolution shots that the model occasionally places before the climax.
    ranked_scenes = []
    for original_index, scene in enumerate(scenes):
        description = " ".join(str(scene.get(key, "")) for key in ("description", "caption"))
        scene_tokens = _tokens(description)
        scores = [len(scene_tokens & _tokens(beat)) for beat in beats]
        best_index = max(range(len(beats)), key=lambda item: (scores[item], -item))
        if scores[best_index] == 0:
            best_index = min(len(beats) - 1, round(original_index * len(beats) / max(1, len(scenes))))
        ranked_scenes.append((best_index, original_index, scene))
    ranked_scenes.sort(key=lambda item: (item[0], item[1]))
    scenes = [item[2] for item in ranked_scenes]
    plan["scenes"] = scenes
    _normalise_story_assets(plan, script)

    scene_summaries: list[str] = []
    directed_roles: list[str] = []
    beat_cursor = 0
    for index, scene in enumerate(scenes):
        description = " ".join(str(scene.get(key, "")) for key in ("description", "caption"))
        matched_index, beat = _match_beat(description, beats, beat_cursor)
        narration_group = beats[beat_cursor:matched_index + 1]
        if narration_group:
            scene["narration"] = " ".join(narration_group)
            scene["caption"] = scene["narration"].upper()[:92]
            beat_cursor = matched_index + 1
        intent = classify_beat(beat, matched_index, len(beats))
        role = intent["role"]
        shot_type, zoom_start, zoom_end = _SHOTS[role]

        camera = scene.setdefault("camera", {})
        if not isinstance(camera, dict):
            camera = {}
            scene["camera"] = camera
        if not camera.get("shot_type") or camera.get("shot_type") in ("story_action", "default"):
            camera["shot_type"] = shot_type
        camera.setdefault("zoom_start", zoom_start)
        camera.setdefault("zoom_end", zoom_end)
        camera.setdefault("pan", (-0.055 if index % 2 else 0.045) if role in ("action", "interaction") else 0.0)
        camera.setdefault("track_subject", role in ("action", "emotion", "interaction"))

        shot_design = scene.setdefault("shot_design", {})
        if isinstance(shot_design, dict):
            shot_design.setdefault("narrative_role", role)
            shot_design.setdefault("visual_focus", intent["focus"])
            shot_design.setdefault("primary_action", intent["action"])
            shot_design.setdefault("emotional_tone", intent["emotion"])
            shot_design.setdefault("script_beat", beat[:240])

        actors = list(scene.get("actors") or [])
        if isinstance(scene.get("actor"), dict):
            actors.insert(0, scene["actor"])
        renderer_expression = _RENDERER_EXPRESSIONS.get(intent["emotion"])
        applied_actions = 0
        for actor in actors:
            if not isinstance(actor, dict):
                continue
            if renderer_expression and str(actor.get("expression", "neutral")).lower() in ("", "neutral", "none"):
                actor["expression"] = renderer_expression
            keys = actor.get("keyframes") or []
            poses = [str(key.get("pose", "idle")).lower() for key in keys if isinstance(key, dict)]
            if keys and poses and all(pose in ("", "idle", "none") for pose in poses):
                species = str(actor.get("species", "human")).lower()
                action = intent["action"]
                supported = {"walk", "run", "reach", "push", "stumble", "look_back", "listen", "jump", "wave", "point", "talk", "think", "celebrate", "comfort", "hand_over", "pick_up", "open", "climb", "fall", "sit", "kneel", "turn"}
                if species not in {"human", "boy", "girl", "man", "woman", "old_man"}:
                    supported.update({"swim", "fly"})
                if action in supported:
                    for key in keys:
                        if isinstance(key, dict):
                            key["pose"] = action
                    applied_actions += 1

        # Add one story-relevant animated visual aid when the planner did not
        # author an overlay. Keep it away from the main character staging.
        if not scene.get("stickers"):
            lower_beat = beat.lower()
            sticker_id = None
            sticker_label = None
            sticker_rules = (
                (("brain", "memory", "remember", "mind", "neuron", "nervous system"), "brain", "BRAIN"),
                (("learn", "study", "book", "school", "practice", "practise"), "book", "LEARN"),
                (("time", "wait", "later", "before", "after", "hour", "minute"), "clock", "TIME"),
                (("idea", "realize", "realise", "understood", "discover", "thought"), "idea", "IDEA"),
                (("question", "wonder", "why", "how", "uncertain"), "question", "WHY?"),
                (("success", "achieved", "improved", "stronger", "progress", "won"), "check", "PROGRESS"),
                (("love", "care", "friend", "kind", "comfort", "family"), "heart", "CARE"),
                (("rise", "growth", "increase", "stronger", "upward"), "arrow_up", "GROWTH"),
                (("signal", "connection", "connect", "network", "neuron"), "neuron", "SIGNAL"),
            )
            for terms, candidate, label in sticker_rules:
                if any(term in lower_beat for term in terms):
                    sticker_id, sticker_label = candidate, label
                    break
            if sticker_id:
                scene["stickers"] = [{
                    "id": sticker_id, "x": 0.86, "y": 0.28, "size": 142,
                    "text": sticker_label, "start": 0.08, "end": 0.92,
                    "animation": "pop" if index % 2 == 0 else "float",
                }]

        scene["visual_direction"] = {
            "purpose": role,
            "emotional_tone": intent["emotion"],
            "visible_action": intent["action"],
            "dominant_focus": intent["focus"],
            "script_evidence": beat[:240],
            "script_beat_index": matched_index,
            "actors_given_inferred_action": applied_actions,
            "composition_note": {
                "opening": "establish the place and spatial relationships",
                "action": "make the physical action readable in silhouette",
                "emotion": "prioritize face, gesture and reaction",
                "discovery": "direct attention toward the newly understood detail",
                "interaction": "show both participants and the object or gesture connecting them",
                "consequence": "show the visible result of the preceding choice or action",
                "reflection": "give the final idea or emotional change room to register",
            }[role],
        }
        scene_summaries.append(role + ":" + intent["focus"])
        directed_roles.append(role)

    if beat_cursor < len(beats) and scenes:
        tail = " ".join(beats[beat_cursor:])
        scenes[-1]["narration"] = (str(scenes[-1].get("narration", "")) + " " + tail).strip()
        scenes[-1]["caption"] = scenes[-1]["narration"].upper()[:92]
    if scenes:
        total_duration = sum(max(0.1, float(scene["end"]) - float(scene["start"])) for scene in scenes)
        weights = [max(1, len(_WORDS.findall(str(scene.get("narration", ""))))) for scene in scenes]
        total_weight = max(1, sum(weights))
        cursor_time = 0.0
        for scene_index, (scene, weight) in enumerate(zip(scenes, weights)):
            scene["start"] = round(cursor_time, 3)
            cursor_time += total_duration * weight / total_weight
            scene["end"] = round(total_duration if scene_index == len(scenes) - 1 else cursor_time, 3)
        plan["duration"] = round(total_duration, 3)

    counts = Counter(directed_roles)
    metadata = plan.setdefault("design_metadata", {})
    if not isinstance(metadata, dict):
        metadata = {}
        plan["design_metadata"] = metadata
    metadata["visual_direction"] = {
        "version": 2,
        "source": "script_derived",
        "beat_count": len(beats),
        "scene_count": len(scenes),
        "role_distribution": dict(counts),
        "scene_intents": scene_summaries,
        "distinct_role_count": len(counts),
        "note": "Direction is derived from this script; it does not certify visual uniqueness or replace render review.",
    }
    return plan
