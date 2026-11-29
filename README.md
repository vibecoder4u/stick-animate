# Stick Animate

A script-driven 2D animation engine with a self-contained native artwork and animation pipeline.

## Run the tests

A push to `main` runs the engine tests only. This deliberately does not call Groq or create a video, because a code push does not contain a story to animate. The Actions summary explains this.

## Render a story on GitHub

1. Open the repository's **Actions** tab.
2. Select **Render Stick Animate demo**.
3. Click **Run workflow** and keep the `main` branch selected.
4. Paste the complete story into **story**. Set the video title and duration.
5. Click **Run workflow** to start production.

The manual run performs these stages:

1. Run the engine tests.
2. Save the submitted story as `input-story.txt`.
3. Make one Groq planning request (when `GROQ_API_KEY` is configured) and save the renderer-ready scene plan.
4. Validate that scene plan.
5. Render the MP4 from that saved plan. Rendering reuses the plan and does not ask Groq to plan the story a second time.
6. Verify the MP4 and audio, then upload the output files as a workflow artifact.

To download the result, open the completed manual workflow run and download its artifact named `stick-animate-scene-designer-N`.

## Runtime requirements

The GitHub runner installs FFmpeg and the Python dependencies. Add `GROQ_API_KEY` as a repository Actions secret to enable Groq planning. The configured model is `openai/gpt-oss-120b`.

The engine is still under active development; a successful render verifies the pipeline and output files, not professional animation quality.

## Native AI-directed artwork

Stick Animate no longer depends on Hugging Face, ComfyUI, or a hosted image-generation endpoint to create story assets. The production planner can describe unknown characters, props, vehicles and backgrounds with a structured `visual_design` brief. The local native artwork compiler turns those briefs into editable SVG, transparent PNG component layers, preview artwork and reusable JSON metadata. Unknown species are assigned an anatomy-aware procedural rig instead of being silently replaced with a human.

The native pipeline is:

1. **AI visual designer:** identifies missing assets and returns their appearance, palette, silhouette, anatomy and component details in the scene plan.
2. **Drawing engine:** compiles those details into local SVG and layered PNG artwork, then caches it in `output/native-assets/`.
3. **Animation engine:** uses native species rigs for motion; unknown species use anatomy archetypes (bird, fish, serpentine, quadruped, biped or multi-limb) while preserving the planned identity.

This is a self-contained vector/procedural illustration system, not a claim of photorealistic or painterly diffusion-model image synthesis. No external image service or stock image is required.

Pull requests render `tests/fixtures/native_artwork_demo.json`, which introduces a penguin and a hover bike, and upload a video proof artifact named `stick-animate-native-artwork-proof`.


## Scene-plan timing

AI scene timestamps are normalized to the requested duration when the model's start/end drift is small (up to 10% or one second). Large timeline mismatches and overlapping scenes remain validation errors.


## Smart visual library and narration overlays

The experimental smart visual library adds an editable SVG starter pack for human-psychology and educational explainers. The source symbols live in `assets/visual_library/psychology_stickers.svg`. On render, each symbol is extracted and stored as a separate SHA-256-addressed SVG under `output/visual-library/`, with a semantic `visual-library-manifest.json`. Repeated renders reuse the same content-addressed files rather than creating duplicates.

Scenes may include a `visual_overlays` list. Each overlay specifies an asset id, type (`thought_bubble`, `sticker`, or `banner`), normalized start/end progress, normalized position, and entrance/exit transitions. When no explicit overlay is supplied, a conservative narration keyword matcher can suggest one for common concepts such as the brain, anxiety, flight limitations, evidence, time, and learning. The AI planner is also instructed to emit these structured cues when they clarify a concept.

The existing renderer remains responsible for characters, scenes, audio and video encoding. Visual overlays are composited after camera movement so that they remain legible in screen space. The PR workflow renders `tests/fixtures/visual_overlay_demo.json` and uploads an MP4 plus the actual hash-addressed SVG files for inspection. This is a local vector-symbol starter library, not an external image-generation model; more detailed custom illustrations can be added to the source SVG pack later.


## Experimental HTML Motion Studio

The `experiment/html-motion-studio` branch includes a browser-based motion renderer alongside the existing native renderer. It builds each scene as HTML, styles lighting and motion with CSS, draws editable artwork with SVG, captures browser frames with Playwright Chromium, and encodes the result with FFmpeg.

Run the standalone psychology proof locally:

```bash
python -m pip install -r requirements.txt playwright==1.52.0
python -m playwright install chromium
python html_motion_renderer.py --script tests/fixtures/html_motion_attention_trap.json --output output/html-motion-attention-trap.mp4
```

The renderer currently accepts the existing renderer-ready scene-plan JSON shape (scene start/end, headline/caption/description, and optional visual type). The sample demonstrates spotlight/audience, split comparison, and graph compositions. This is an experimental parallel renderer; it does not silently replace the established renderer or claim production-quality parity yet. Its dedicated GitHub Actions workflow renders and uploads an MP4 proof on branch pushes.
