from __future__ import annotations
"""Story-led production planner. Auto timing is the default."""
import json
import math
import re
from typing import Any
from agent_runtime import AgentUnavailable, FreeLLM
from scene_designer import design_story
from capability_registry import capability_profile

def _validate_plan(plan: dict[str, Any], duration: float | None = None, fps: int = 24,
                   duration_mode: str = "auto", story: str | None = None) -> float:
    if not isinstance(plan, dict) or not isinstance(plan.get("scenes"), list) or not plan["scenes"]:
        raise ValueError("AI planner did not return a non-empty scenes array")
    if story:
        # Split on sentence boundaries, not newlines: manual workflow input is often one paragraph.
        beats = [part.strip() for part in re.split(r"(?<=[.!?])\s+", story.strip()) if part.strip()]
        words = re.findall(r"[a-z0-9']+", story.lower())
        scene_count = len(plan["scenes"])
        paragraphs = [part.strip() for part in story.splitlines() if part.strip()]
        # Long scripts commonly use one paragraph per sentence/beat. Requiring
        # one shot per paragraph explodes the storyboard and defeats chunking.
        # Preserve full coverage for short scripts; for long scripts require
        # at least 45% of paragraph beats, with a 15-shot floor below.
        if len(paragraphs) > 1:
            paragraph_floor = len(paragraphs) if len(paragraphs) <= 8 else math.ceil(len(paragraphs) * 0.45)
            required_paragraph_scenes = max(3, paragraph_floor)
            if scene_count < required_paragraph_scenes:
                raise ValueError(
                    f"Story coverage incomplete: {len(paragraphs)} script paragraphs require at least "
                    f"{required_paragraph_scenes} distinct scenes; planner returned {scene_count}."
                )
        if len(words) >= 40:
            required_scenes = max(8, math.ceil(min(len(beats), 24) * 0.45))
            if scene_count < required_scenes:
                raise ValueError(
                    f"Story coverage incomplete: {len(words)} words across {len(beats)} sentence beats "
                    f"require at least {required_scenes} distinct shots; planner returned {scene_count}. "
                    "Storyboard the actual events and interactions instead of summarizing the script."
                )
        scene_text = " ".join(str(scene.get(key, "")) for scene in plan["scenes"]
                              for key in ("description", "caption", "narration", "voiceover", "actors", "actor"))
        lowered = scene_text.lower()
        # Validate broad story coverage without embedding one demo story's
        # fixed characters, props or plot beats in the production pipeline.
        required_visual_terms = set(re.findall(r"\b[a-z][a-z0-9_-]{3,}\b", story.lower()))
        plan_terms = set(re.findall(r"\b[a-z][a-z0-9_-]{3,}\b", lowered))
        meaningful_terms = {term for term in required_visual_terms
                            if term not in {"that", "this", "with", "from", "they", "them",
                                            "there", "their", "then", "when", "were", "have",
                                            "your", "into", "over", "under", "while", "because"}}
        # Do not require every noun verbatim; reject only if the plan has
        # collapsed the script to a tiny generic outline.
        if len(words) >= 40 and len(plan_terms & meaningful_terms) < min(5, len(meaningful_terms)):
            raise ValueError("Story coverage incomplete: the storyboard is too generic for the supplied script.")
        # Ensure every script species is represented by a drawable actor manifest.
        species_aliases = {
            "elephant": ("elephant",), "deer": ("deer", "fawn"),
            "fox": ("fox",), "rabbit": ("rabbit", "bunny", "hare"),
            "monkey": ("monkey", "ape", "chimpanzee", "gorilla"),
            "turtle": ("turtle", "tortoise"), "bear": ("bear", "grizzly"),
            "dog": ("dog", "puppy", "hound", "wolf"), "cat": ("cat", "kitten"),
            "bird": ("bird", "eagle", "owl", "crow", "parrot", "sparrow"),
            "fish": ("fish", "shark", "whale", "dolphin"),
            "dinosaur": ("dinosaur", "t-rex", "trex", "velociraptor"),
        }
        rendered_species = set()
        for scene in plan["scenes"]:
            manifests = list(scene.get("actors") or [])
            if scene.get("actor"): manifests.append(scene["actor"])
            for manifest in manifests:
                if isinstance(manifest, dict) and manifest.get("species"):
                    rendered_species.add(str(manifest["species"]).lower().replace("-", "_"))
        for species, aliases in species_aliases.items():
            if any(re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", story.lower()) for alias in aliases):
                if species not in rendered_species:
                    raise ValueError(f"Story coverage incomplete: no actor manifest for species {species}")
        for match in re.finditer(r"\b([A-Z][a-z]+)\s+(?:the\s+)?(Elephant|Deer|Fox|Rabbit|Monkey|Turtle|Bear|Dog|Cat|Bird|Fish|Dinosaur)\b", story):
            name, species = match.group(1).lower(), match.group(2).lower()
            if name not in lowered and species not in lowered:
                raise ValueError(f"Story coverage incomplete: missing character {match.group(1)} the {match.group(2)}")
        # Named human cast members must exist in actor manifests, not just narration.
        named_humans = set(re.findall(r"\b([A-Z][a-z]+)\s+is\s+\d{1,2}\b", story))
        named_humans.update(re.findall(r"\b(?:Twelve|Thirteen|Fourteen|Ten|Eleven|Nine|Eight|Seven|Six|Five|Four|Three|Two|One)-year-old\s+([A-Z][a-z]+)\b", story))
        rendered_names = set()
        for scene in plan["scenes"]:
            manifests = list(scene.get("actors") or [])
            if scene.get("actor"): manifests.append(scene["actor"])
            for manifest in manifests:
                if isinstance(manifest, dict) and manifest.get("name"):
                    rendered_names.add(str(manifest["name"]).strip().lower())
        missing_names = sorted(name for name in named_humans if name.lower() not in rendered_names)
        if missing_names:
            raise ValueError("Story coverage incomplete: missing drawable named human characters: " + ", ".join(missing_names))
    if fps <= 0 or duration_mode not in ("auto", "strict"):
        raise ValueError("Invalid fps or duration mode")
    plan.setdefault("title", "Untitled Story")
    raw_size = plan.get("size", [1280, 720])
    if isinstance(raw_size, dict):
        raw_size = [raw_size.get("width", 1280), raw_size.get("height", 720)]
    if not isinstance(raw_size, (list, tuple)) or len(raw_size) != 2:
        raise ValueError("AI canvas size must be [width, height] or {width, height}")
    try:
        plan["size"] = [int(raw_size[0]), int(raw_size[1])]
    except (TypeError, ValueError) as exc:
        raise ValueError("AI canvas width and height must be numeric") from exc
    if min(plan["size"]) <= 0:
        raise ValueError("AI canvas width and height must be positive")
    plan["fps"] = int(plan.get("fps") or fps)
    try:
        plan["scenes"].sort(key=lambda item: float(item["start"]))
        first = float(plan["scenes"][0]["start"])
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        raise ValueError("AI scenes must contain numeric start/end timestamps") from exc
    if not math.isfinite(first) or abs(first) > 0.5:
        raise ValueError("AI timeline must begin at zero (within 0.5 seconds)")
    for scene in plan["scenes"]:
        scene["start"] = round(float(scene["start"]) - first, 3)
        scene["end"] = round(float(scene["end"]) - first, 3)
    plan["scenes"][0]["start"] = 0.0
    previous = 0.0
    for i, scene in enumerate(plan["scenes"]):
        start, end = float(scene["start"]), float(scene["end"])
        if not math.isfinite(start) or not math.isfinite(end) or end <= start:
            raise ValueError(f"Invalid timing in scene {i}")
        if start < previous - 0.02:
            raise ValueError(f"Overlapping scenes at scene {i}")
        if start > previous + 0.25:
            raise ValueError(f"Unplanned timeline gap before scene {i}: {start-previous:.3f}s")
        scene["start"] = round(previous, 3)
        previous = end
        scene.setdefault("caption", str(scene.get("description", ""))[:92].upper())
        scene.setdefault("environment", "forest")
        scene.setdefault("camera", {"zoom_start": 1.0, "zoom_end": 1.04, "pan": 0.0})
        scene.setdefault("shot_design", {"shot_id": f"shot-{i+1}", "shot_type": "story_action",
            "location": scene["environment"], "visual_focus": "primary_action",
            "primary_action": "story_specific_action", "lighting_mood": "story_motivated",
            "continuity_from_previous": "preserve_character_and_prop_continuity"})
    natural_duration = round(float(plan["scenes"][-1]["end"]), 3)
    if duration_mode == "strict":
        if duration is None or duration <= 0:
            raise ValueError("Strict duration mode requires a positive duration")
        if abs(natural_duration - duration) > max(0.25, duration * 0.01):
            raise ValueError(f"Strict duration requested {duration:.3f}s but story plan is {natural_duration:.3f}s")
        plan["scenes"][-1]["end"] = float(duration)
        natural_duration = float(duration)
    plan["duration"] = natural_duration
    plan.setdefault("design_metadata", {})
    plan["design_metadata"]["duration_policy"] = duration_mode
    plan["design_metadata"]["natural_duration_seconds"] = natural_duration
    return natural_duration


def _split_story_chunks(story: str, max_words: int = 115) -> list[str]:
    """Split long scripts into small ordered units so no single Groq response must hold the whole film."""
    sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", story.strip()) if part.strip()]
    chunks: list[str] = []
    current: list[str] = []
    count = 0
    for sentence in sentences:
        words = len(re.findall(r"[a-z0-9']+", sentence.lower()))
        if current and count + words > max_words:
            chunks.append(" ".join(current))
            current, count = [], 0
        current.append(sentence)
        count += words
    if current:
        chunks.append(" ".join(current))
    return chunks or [story.strip()]


def _plan_story_in_chunks(llm: FreeLLM, story: str, title: str, fps: int) -> dict[str, Any]:
    """Ask Groq for compact consecutive storyboard sections, then join them locally."""
    chunks = _split_story_chunks(story)
    named_people = sorted(set(
        re.findall(r"\b([A-Z][a-z]+)\s+is\s+\d{1,2}\b", story)
        + re.findall(r"\b(?:Twelve|Thirteen|Fourteen|Ten|Eleven|Nine|Eight|Seven|Six|Five|Four|Three|Two|One)-year-old\s+([A-Z][a-z]+)\b", story)
    ))
    system = (
        "You are a professional storyboard director. Return compact valid JSON only: "
        "{scenes:[...] ,assets:[]}. Plan ONLY the supplied script section, in its exact order. "
        "Create exactly 3 distinct shots for this section (2 only if it is very short); never summarize multiple actions into one montage. "
        "Each scene fields: start,end,environment,description,caption,narration,camera,shot_design,actors. "
        "Use local section timestamps starting at 0 with continuous timing. Narration must quote a short exact excerpt. "
        "Descriptions must show the literal action, person, setting, prop, recipient and visible emotion; understandable muted. "
        "Use named human actors from the cast list when they appear; each actor manifest needs name,species='human',"
        "visual_description,wardrobe,expression,scale,keyframes. Keep manifests tiny: 2 keyframes only, 1-2 visible actors per shot, no long prose. "
        "No animals replacing people, generic stock scenes or unrelated metaphors. Add only essential custom assets. "
        "Keep JSON very compact: no prose outside JSON, concise values, no redundant keys."
    )
    all_scenes: list[dict[str, Any]] = []
    all_assets: list[dict[str, Any]] = []
    cursor = 0.0
    for index, chunk in enumerate(chunks):
        user = json.dumps({
            "title": title, "section": f"{index + 1}/{len(chunks)}",
            "full_cast_names": named_people, "script_section": chunk,
            "fps": fps, "canvas": [1280, 720],
            "continuity": "Continue the same people, clothing and visual style across sections."
        }, ensure_ascii=False, separators=(",", ":"))
        part = llm.json_completion(system, user, 0.25, completion_tokens=2200)
        scenes = part.get("scenes")
        if not isinstance(scenes, list) or not scenes:
            raise ValueError(f"Storyboard section {index + 1}/{len(chunks)} returned no scenes")
        if any(not isinstance(scene, dict) for scene in scenes):
            raise ValueError(f"Storyboard section {index + 1} contains a non-object scene")
        scenes.sort(key=lambda item: float(item.get("start", 0)))
        local_cursor = 0.0
        for scene in scenes:
            try:
                original_start = float(scene["start"])
                original_end = float(scene["end"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"Storyboard section {index + 1} has a scene without numeric timing") from exc
            shot_duration = original_end - original_start
            if shot_duration <= 0:
                raise ValueError(f"Storyboard section {index + 1} has a non-positive shot duration")
            # Treat model timestamps as duration hints, not a strict timeline contract.
            # Rebuild a gap-free, overlap-free timeline locally while preserving shot lengths.
            scene["start"] = round(cursor + local_cursor, 3)
            local_cursor += shot_duration
            scene["end"] = round(cursor + local_cursor, 3)
            all_scenes.append(scene)
        cursor += local_cursor
        if isinstance(part.get("assets"), list):
            all_assets.extend(part["assets"])
    # De-duplicate shared assets while retaining first-seen order.
    unique_assets: dict[str, dict[str, Any]] = {}
    for asset in all_assets:
        if isinstance(asset, dict):
            key = str(asset.get("asset_id") or asset.get("name") or len(unique_assets))
            unique_assets.setdefault(key, asset)
    return {"title": title, "size": [1280, 720], "fps": fps,
            "duration": round(cursor, 3), "scenes": all_scenes,
            "assets": list(unique_assets.values()),
            "design_metadata": {"storyboard_requests": len(chunks)}}

def _needs_original_visual_metaphor(story: str) -> bool:
    terms = ("attention", "anxiety", "memory", "fear", "loneliness", "trust",
             "confidence", "pressure", "illusion", "perception", "habit",
             "motivation", "intelligence", "overthinking", "stress", "emotion",
             "decision", "freedom", "thought", "mind", "brain", "identity")
    lowered = story.lower()
    return any(re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", lowered) for term in terms)


def _run_visual_concept_director(plan: dict[str, Any], story: str, llm: FreeLLM) -> int:
    """Use a focused second AI pass for original symbolic artwork, not another storyboard."""
    scene_context = [{
        "scene_index": index,
        "description": str(scene.get("description", "")),
        "narration": str(scene.get("narration", scene.get("voiceover", ""))),
        "shot_type": (scene.get("shot_design") or {}).get("shot_type", ""),
        "existing_overlays": scene.get("visual_overlays", []),
    } for index, scene in enumerate(plan.get("scenes", []))]
    system = (
        "You are the visual-concept artist at an animation studio. This is a dedicated second-stage art-direction task, "
        "not a storyboard summary. Read the complete script and the already-planned shots. Return JSON only with one key: "
        "scene_overlays, an array of objects containing scene_index and visual_overlays. Each visual overlay contains "
        "asset, visual_type, text, start, end, position, enter, exit, and visual_design. "
        "For abstract ideas, metaphors, psychology, invisible forces or concepts that cannot be shown literally, invent "
        "an original, recognizable illustration as a structured vector blueprint. Do not use a generic brain/lightbulb "
        "or a catalog sticker when it does not precisely communicate the idea. If the script contains attention, habits, "
        "memory, anxiety, fear, identity, pressure, motivation or similar concepts, create at least one original custom "
        "blueprint that expresses a specific metaphor from this script. Each visual_design must contain name, description, "
        "and elements with 4-20 meaningful shapes. Allowed types: circle, ellipse, rect, round_rect, line, polygon, "
        "polyline, text. Use a 0..128 coordinate system. Use geometry keys x,y,r for circle; x,y,width,height for ellipse "
        "and rect; x,y,width,height,rx for round_rect; x1,y1,x2,y2 for line; points:[[x,y],...] for polygon/polyline; "
        "x,y,text,font_size for text. Each element may include fill and stroke as #RRGGBB or none, and stroke_width. "
        "Build a coherent metaphor from multiple shapes, not a lone icon. Use no SVG markup, code, URLs or external images. "
        "Position overlays away from important faces and captions. Use normalized timing and position. Include only visuals "
        "that add meaning; do not decorate every shot. Preserve scene order and do not invent plot events."
    )
    user = json.dumps({"script": story, "planned_scenes": scene_context}, ensure_ascii=False)
    concepts = llm.json_completion(system, user, 0.45, completion_tokens=1800)
    entries = concepts.get("scene_overlays", [])
    if not isinstance(entries, list):
        raise ValueError("Visual concept director must return a scene_overlays array")
    created = 0
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        try:
            index = int(entry.get("scene_index", -1))
        except (TypeError, ValueError):
            continue
        if index < 0 or index >= len(plan["scenes"]):
            continue
        overlays = entry.get("visual_overlays", [])
        if not isinstance(overlays, list):
            continue
        for overlay in overlays:
            if not isinstance(overlay, dict):
                continue
            blueprint = overlay.get("visual_design") or overlay.get("drawing_blueprint")
            if isinstance(blueprint, dict):
                elements = blueprint.get("elements", [])
                if not isinstance(elements, list) or not 4 <= len(elements) <= 20:
                    continue
                overlay.setdefault("asset", "custom_concept")
                overlay.setdefault("visual_type", "sticker")
                overlay.setdefault("text", "")
                overlay.setdefault("start", 0.18)
                overlay.setdefault("end", 0.86)
                overlay.setdefault("position", {"x": 0.72, "y": 0.34})
                overlay.setdefault("enter", "slide_up")
                overlay.setdefault("exit", "slide_left")
                overlay.setdefault("transition_in", 0.18)
                overlay.setdefault("transition_out", 0.18)
                plan["scenes"][index].setdefault("visual_overlays", []).append(overlay)
                created += 1
            else:
                plan["scenes"][index].setdefault("visual_overlays", []).append(overlay)
    if _needs_original_visual_metaphor(story) and created == 0:
        raise ValueError("Visual concept director returned no original vector metaphor for a concept-led script")
    return created


def design_production(story: str, duration: float | None = None, title: str = "Untitled Story",
                      fps: int = 24, llm: FreeLLM | None = None,
                      duration_mode: str = "auto") -> dict[str, Any]:
    llm = llm or FreeLLM()
    if duration_mode not in ("auto", "strict"):
        raise ValueError("duration_mode must be 'auto' or 'strict'")
    if duration_mode == "strict" and (duration is None or duration <= 0):
        raise ValueError("Strict duration mode requires a positive duration")
    if not llm.available:
        plan = design_story(story, None if duration_mode == "auto" else duration, title, fps)
        if duration_mode == "strict":
            plan["scenes"][-1]["end"] = float(duration)
            plan["duration"] = float(duration)
        plan["design_metadata"].update({"provider": "none", "creative_mode": "deterministic",
            "pipeline": "local-fallback-no-api", "duration_policy": duration_mode,
            "natural_duration_seconds": plan["duration"]})
        return plan
    capabilities = capability_profile()
    try:
        # Chunking is deliberate: a single 500-word storyboard repeatedly hit Groq's
        # completion ceiling. Each response now covers one ordered script section.
        plan = _plan_story_in_chunks(llm, story, title, fps)
        if duration_mode == "strict":
            natural = float(plan.get("duration") or 0)
            if natural <= 0:
                raise ValueError("Chunked storyboard returned no positive duration")
            scale = float(duration) / natural
            for scene in plan["scenes"]:
                scene["start"] = round(float(scene["start"]) * scale, 3)
                scene["end"] = round(float(scene["end"]) * scale, 3)
        storyboard_requests = int(plan.get("design_metadata", {}).get("storyboard_requests", 1))
        _validate_plan(plan, duration, fps, duration_mode, story)
        custom_concepts = _run_visual_concept_director(plan, story, llm)
        plan["design_metadata"].update({"designer": "groq-script-planner+visual-concept-director-v1",
            "pipeline": "groq-chunked-script-plan->groq-visual-concepts->local-artwork-compiler->renderer",
            "provider": "groq", "model": llm.model, "creative_mode": "ai",
            "scene_count": len(plan["scenes"]), "api_requests": storyboard_requests + 1,
            "custom_visual_concepts": custom_concepts,
            "capability_registry_version": capabilities["schema_version"],
            "capability_profile": capabilities, "capability_warnings": []})
        return plan
    except (AgentUnavailable, ValueError, TypeError, KeyError) as exc:
        # Recover specifically from an under-storyboarded AI outline by expanding the
        # original script locally, beat by beat. Do not silently use this path for
        # malformed renderer schemas or unrelated programming errors.
        if isinstance(exc, ValueError) and "Story coverage incomplete" in str(exc):
            recovery = design_story(story, None if duration_mode == "auto" else duration,
                                    title, fps)
            _validate_plan(recovery, duration, fps, duration_mode, story)
            recovery["design_metadata"].update({
                "designer": "groq-outline-local-storyboard-recovery",
                "provider": "groq+local",
                "model": llm.model,
                "creative_mode": "hybrid_storyboard_recovery",
                "pipeline": "single-groq-outline->local-beat-expansion->renderer",
                "recovery_reason": str(exc),
                "api_requests": 1,
                "scene_count": len(recovery["scenes"]),
            })
            return recovery
        raise AgentUnavailable(f"AI scene planning failed; deterministic fallback disabled: {exc}") from exc
