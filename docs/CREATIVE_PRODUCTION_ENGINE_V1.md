# AI Creative Production Engine — v1

## Product contract

Input is a plain-language script plus optional title, target runtime, aspect ratio,
language and visual-style preference. The system must derive the storyboard and
production assets from that script. A demo storyboard is a regression fixture only;
it is never a production fallback for unrelated input.

## Pipeline boundaries

1. **Script analyst** — extracts narrative beats, entities, actions, emotion,
   locations, props, chronology and continuity constraints.
2. **Visual director** — authors a per-script shot list: visual premise, composition,
   lens/shot size, camera movement, lighting, environment and scene transitions.
3. **Asset director/compiler** — creates or reuses content-addressed character,
   prop and environment artwork. Reuse is allowed only when semantic identity and
   visual specification match.
4. **Character and motion directors** — author acting, expressions, blocking,
   keyframes, anticipation, follow-through and secondary motion.
5. **Audio director** — aligns narration, music and evidence-based sound cues to
   scene timing. Provider failures must not silently shift video timing.
6. **Renderer** — consumes a validated immutable scene plan; it does not invent
   story content or make another planning request.
7. **Quality gate** — probes streams, decodes sampled frames, checks resolution,
   duration, audio presence, scene-plan variety and suspicious black/frozen output.

## Reliability rules

- Every plan records script SHA-256, planner/provider/model, prompt version,
  duration policy and asset-manifest references.
- Validate structured model output before artwork or rendering.
- A failed creative agent may retry within a bounded budget; do not silently replace
  a failed AI storyboard with a known demo story.
- Render jobs are reproducible from a saved scene-plan JSON and pinned assets.
- Each stage writes an artifact and a machine-readable report.
- Quality failures block publication; warnings remain visible in the report.
- Cache by content hash and semantic identity, not by scene number or generic
  environment keyword alone.
- Rendering and QA are separate stages so a green render command cannot masquerade
  as a verified video.

## Current v1 implementation slice

The repository already contains script planning, native SVG artwork, rigs, camera,
audio and FFmpeg rendering. This branch adds a post-render quality gate. It is a
structural/visual-signal gate, not an artistic judge: humans must still review the
contact sheet and full video before claiming professional visual quality.

## Local use

    python video_quality_gate.py --video output/animated-story.mp4 --scene-plan output/animated-story-scene-plan.json --report output/quality-report.json

The command requires FFmpeg/ffprobe and Pillow. It fails on missing video/audio
streams, invalid duration, low resolution or undecodable frames. It reports
warnings for scene repetition, black samples, possible frozen output and audio/video
duration mismatch.
