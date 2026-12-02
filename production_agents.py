from __future__ import annotations
"""Story-led production planner. Auto timing is the default."""
import json
import math
import re
from typing import Any
from agent_runtime import AgentUnavailable, FreeLLM
from scene_designer import design_story
from capability_registry import capability_profile


def _story_chunks(story: str, max_words: int = 35) -> list[str]:
    """Split a script into compact, ordered narrative units for bounded AI calls."""
    paragraphs = [p.strip() for p in story.splitlines() if p.strip()]
    if not paragraphs:
        raise ValueError("Story is empty")
    chunks: list[str] = []
    # Keep each authored paragraph as its own planning unit so Groq cannot
    # merge distinct story beats into one underspecified scene.
    for paragraph in paragraphs:
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", paragraph) if s.strip()]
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
    return chunks


def _chunked_story_plan(llm: FreeLLM, story: str, title: str, fps: int,
                        duration: float | None, duration_mode: str,
                        capabilities: dict[str, Any]) -> dict[str, Any]:
    """Ask Groq for bounded story sections, then assemble one continuous AI storyboard."""
    chunks = _story_chunks(story)
    native_species = capabilities.get("characters", {}).get("native_species", [])
    animated_backgrounds = capabilities.get("environments", {}).get("animated_backgrounds", [])
    assets: list[dict[str, Any]] = []
    scenes: list[dict[str, Any]] = []
    cursor = 0.0
    continuity = "No previous section; establish the protagonist and story world."
    system = (
        "You are a professional 2D animation storyboard and motion director. "
        "Return ONLY one valid JSON object: {scenes:[...]}. Plan ONLY the supplied script section, "
        "not the whole story. This section is one authored paragraph (or a continuation of an unusually long paragraph): create EXACTLY ONE concise scene for this section. Each section is deliberately short; do not create multiple shots in one response. Never collapse events from different sections or add generic filler. "
        "Keep recurring characters visually consistent with the continuity note. Do not invent events. "
        "Each scene: start,end,environment,description,caption,camera,shot_design,actors,props,visual_overlays. "
        "Each actor: name,species,visual_description,visual_design,scale,accent_rgb,wardrobe,expression,keyframes. "
        "Keyframes use normalized t 0..1 and x,y,pose,facing. Show interactions with multiple actors. "
        "Use concrete acting, gestures, movement, meaningful framing and story-specific props. "
        "Camera: zoom_start,zoom_end,pan. shot_design: shot_id,shot_type,location,visual_focus,primary_action,lighting_mood,continuity_from_previous. "
        "Scenes start at 0 and form a continuous local timeline; use natural durations, not equal divisions. "
        "Captions are short, readable, and specific. Add visual_overlays only when they clarify a concept. "
        "For an unsupported species include a compact anatomy-aware visual_design blueprint; never substitute a human. "
        "Do not claim dynamic backgrounds except these supported environments: " + ", ".join(animated_backgrounds) + ". "
        "Native species: " + ", ".join(native_species) + ". Canvas 1280x720; use renderer-supported vector/local assets only. "
        "Keep JSON extremely compact: one scene only, actors array, props array, visual_overlays array (empty unless essential), camera object and shot_design object. No assets unless an indispensable unique object is required. No prose outside JSON."
    )
    for index, chunk in enumerate(chunks, 1):
        user = (
            f"VIDEO: {title}\nSECTION: {index}/{len(chunks)}\nFPS: {fps}\n"
            f"DURATION POLICY: {duration_mode}; soft target {duration or 'natural pacing'} seconds for the FULL story.\n"
            f"CONTINUITY FROM PREVIOUS SECTION: {continuity}\n"
            f"SCRIPT SECTION (preserve every event and named character):\n{chunk}"
        )
        part = llm.json_completion(system, user, 0.3)
        part_scenes = part.get("scenes")
        # Some JSON-mode model responses serialize each scene object as a JSON
        # string inside the scenes array. Normalize that representation without
        # inventing timings or silently replacing AI-authored content.
        if isinstance(part_scenes, str):
            try:
                part_scenes = json.loads(part_scenes)
            except json.JSONDecodeError as exc:
                raise AgentUnavailable(f"Groq returned an invalid scenes JSON value in section {index}") from exc
        if not isinstance(part_scenes, list) or not part_scenes:
            raise AgentUnavailable(f"Groq returned no scenes for story section {index}/{len(chunks)}")
        normalized_scenes = []
        for scene_index, scene in enumerate(part_scenes, 1):
            if isinstance(scene, str):
                try:
                    scene = json.loads(scene)
                except json.JSONDecodeError as exc:
                    raise AgentUnavailable(
                        f"Groq scene {scene_index} in section {index} was text, not a scene object"
                    ) from exc
            if not isinstance(scene, dict):
                raise AgentUnavailable(
                    f"Groq scene {scene_index} in section {index} must be a JSON object"
                )
            normalized_scenes.append(scene)
        part_scenes = normalized_scenes
        local_cursor = 0.0
        repaired_timing = False
        for scene in part_scenes:
            # Models occasionally omit one or both timing fields despite the
            # schema instruction. Preserve supplied timing where possible;
            # otherwise derive a short shot duration from an explicit duration
            # field or a conservative action-based estimate.
            try:
                raw_start = scene.get("start", scene.get("start_time", scene.get("start_seconds")))
                raw_end = scene.get("end", scene.get("end_time", scene.get("end_seconds")))
                raw_duration = scene.get("duration_seconds", scene.get("duration"))
                if raw_start is None and raw_end is None:
                    scene_duration = float(raw_duration) if raw_duration is not None else 6.0
                elif raw_start is None:
                    scene_duration = float(raw_end) - local_cursor
                elif raw_end is None:
                    scene_duration = float(raw_duration) if raw_duration is not None else 6.0
                else:
                    scene_duration = float(raw_end) - float(raw_start)
            except (TypeError, ValueError) as exc:
                raise AgentUnavailable(f"Invalid scene timing in story section {index}") from exc
            if not math.isfinite(scene_duration) or scene_duration <= 0:
                raise AgentUnavailable(f"Non-positive scene duration in story section {index}")
            if raw_start is None or raw_end is None:
                repaired_timing = True
            scene["start"] = round(cursor + local_cursor, 3)
            scene["end"] = round(cursor + local_cursor + scene_duration, 3)
            local_cursor += scene_duration
            scene.setdefault("shot_design", {})
            if isinstance(scene["shot_design"], dict):
                scene["shot_design"].setdefault("shot_id", f"section-{index}-shot-{len(scenes)+1}")
            scenes.append(scene)
        cursor = round(cursor + local_cursor, 3)
        if repaired_timing:
            plan_timing_note = "Some missing AI timestamps were normalized using explicit duration or a 6-second shot estimate."
        else:
            plan_timing_note = None
        for asset in part.get("assets", []) if isinstance(part.get("assets", []), list) else []:
            if isinstance(asset, dict) and asset.get("asset_id") not in {a.get("asset_id") for a in assets}:
                assets.append(asset)
        continuity = " ".join(
            str(scene.get("description", "")) for scene in part_scenes[-2:]
        )[-900:] or continuity
    plan: dict[str, Any] = {
        "title": title, "size": [1280, 720], "fps": fps, "duration": cursor,
        "scenes": scenes, "assets": assets,
    }
    plan["design_metadata"] = {
        "designer": "groq-chunked-story-director-v1",
        "pipeline": "multi-call-groq-story-sections->continuous-ai-storyboard->local-specialists->renderer",
        "provider": "groq", "model": llm.model, "creative_mode": "ai",
        "scene_count": len(scenes), "api_requests": len(chunks),
        "planning_chunks": len(chunks), "timing_normalization": plan_timing_note,
        "capability_registry_version": capabilities["schema_version"],
        "capability_profile": capabilities, "capability_warnings": [],
    }
    return plan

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
        if len(paragraphs) > 1 and scene_count < len(paragraphs):
            raise ValueError(
                f"Story coverage incomplete: {len(paragraphs)} script paragraphs require at least "
                f"{len(paragraphs)} scenes; planner returned {scene_count}."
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
    capability_context = json.dumps(capabilities, sort_keys=True)
    system = (
        "You are the master preproduction brain of a professional 2D animation studio. "
        "In ONE response produce a complete renderer-ready JSON scene plan for this exact story. "
        "Think like script analyst, scene designer, character director and motion director, but make no extra API calls. "
        "Preserve every named character and correct species. Give each scene concrete visible actions and all present actors "
        "with species, distinct appearance, visual_description, visual_design, scale, accent_rgb, wardrobe, expression and normalized keyframes "
        "(t 0..1, x,y,pose,facing). Use multiple actors when interacting. Include story-specific props, environment, "
        "camera, lighting, weather and continuity. No generic repeated scenes; do not invent plot events. Treat every non-empty script paragraph as a distinct narrative unit: give each paragraph at least one dedicated scene, and split paragraphs containing multiple consequential actions into multiple shots. Never summarize several paragraphs into one montage or skip dialogue-driven interactions. Preserve event order and show the actual action, not merely a caption. "
        "Canvas 1280x720, 24fps. For scripts over 60 words create at least 8 distinct shots, and generally "
        "at least one shot for every two sentence beats. Give each shot a specific visible action, not just an "
        "establishing description. Preserve named characters, species, props and major events (apples, falls, rescues, "
        "storms, obstacles and group actions). Do not omit the ending or moral. Return JSON only with title,size,fps,duration,scenes. Each scene requires start,end,"
        "environment,description,caption,camera,shot_design; actors is an array of actor manifests. "
        "CRITICAL TIMING: decide natural duration independently for every beat from action complexity, dialogue length, "
        "reaction time, emotional pauses and choreography. Do NOT divide the story evenly. Do NOT compress to an arbitrary "
        "runtime. Include real pauses where drama needs them. Scenes must form one continuous timeline from 0 with no "
        "gaps or overlaps. Set duration to the final scene end. "
        + (f"The requested {duration}s is only a soft reference; ignore it if natural pacing needs more or less time. " if duration else "")
        + "Use story-appropriate locations such as forest, house, road and storm. " +
        "Return an assets array only for genuinely story-specific artwork the local library cannot provide; each asset needs asset_id, name, kind and a concise visual_description. Reuse its asset_id on scene manifests. For original backgrounds, include background_prompt and background_design. For concept-led narration, add at most 1-2 scene-level visual_overlays when they clarify the idea. Use catalog ids brain, heart, bird, wings, airplane, eye, ear, lightbulb, clock, maze, puzzle, shield, target, question, check, cross, memory, anxiety, person, speech, book, scale, lightning. Each overlay needs asset, visual_type, short text, normalized start/end and position, and enter/exit transitions. If a needed concept is not in the catalog, provide a compact visual_design blueprint with 4-12 simple vector elements (circle, ellipse, rect, round_rect, line, polygon, polyline, text) using 0..128 coordinates; do not use SVG markup, scripts, URLs, external images or executable code. Avoid decorative overlays when character action already explains the idea. Do not request assets for ordinary supported characters or props. The drawing engine is local; do not request hosted image generation or stock images. " +
        "CAPABILITY REGISTRY (authoritative; never claim unsupported features): " + capability_context + " " +
        "For each scene preserve the actual species. If the species is not in native_species, include its full visual_design " +
        "blueprint and let the native anatomy-aware drawing and rig compiler create it; never replace it with a human. " +
        "Prefer supported animated environments only when they fit the story; " +
        "for other settings, provide a precise environment description and acknowledge base-plate-only rendering. " +
        "Do not label an environment as animated unless the registry lists it under animated_backgrounds."
    )
    user = f"TITLE: {title}\nDURATION_POLICY: {duration_mode}\nSOFT_TARGET_SECONDS: {duration or 'none'}\nFPS: {fps}\nSCRIPT:\n{story}"
    try:
        plan = _chunked_story_plan(llm, story, title, fps, duration, duration_mode, capabilities)
        _validate_plan(plan, duration, fps, duration_mode, story)
        plan["design_metadata"].update({"designer": "groq-master-planner-v2",
            "pipeline": "chunked-groq-story-sections->local-specialists->renderer", "provider": "groq",
            "model": llm.model, "creative_mode": "ai", "scene_count": len(plan["scenes"]),
            "api_requests": plan.get("design_metadata", {}).get("api_requests", 1), "capability_registry_version": capabilities["schema_version"],
            "capability_profile": capabilities, "capability_warnings": []})
        return plan
    except (AgentUnavailable, ValueError, TypeError, KeyError) as exc:
        raise AgentUnavailable(
            f"AI storyboard failed validation; refusing to substitute deterministic scenes: {exc}"
        ) from exc
