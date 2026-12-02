from __future__ import annotations

"""Post-render structural and visual QA for generated MP4s."""
import argparse
import json
import math
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageStat


def _run(command: list[str]) -> str:
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    return result.stdout


def inspect_video(video: Path, scene_plan: Path | None = None, require_audio: bool = True) -> dict[str, Any]:
    if not video.is_file() or video.stat().st_size < 1024:
        raise ValueError(f"Video is missing or suspiciously small: {video}")
    probe = json.loads(_run([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)
    ]))
    streams = probe.get("streams", [])
    video_streams = [s for s in streams if s.get("codec_type") == "video"]
    audio_streams = [s for s in streams if s.get("codec_type") == "audio"]
    if not video_streams:
        raise ValueError("MP4 contains no video stream")
    if require_audio and not audio_streams:
        raise ValueError("MP4 contains no audio stream")
    stream = video_streams[0]
    width, height = int(stream.get("width", 0)), int(stream.get("height", 0))
    if width < 640 or height < 360:
        raise ValueError(f"Video resolution too small: {width}x{height}")
    duration = float(probe.get("format", {}).get("duration", 0))
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Video duration is missing or invalid")
    audio_duration = max((float(s.get("duration", duration)) for s in audio_streams), default=0.0)
    report: dict[str, Any] = {
        "video": str(video), "bytes": video.stat().st_size, "duration_seconds": round(duration, 3),
        "video_codec": stream.get("codec_name"), "width": width, "height": height,
        "frame_rate": stream.get("r_frame_rate"), "audio_present": bool(audio_streams),
        "audio_duration_seconds": round(audio_duration, 3) if audio_streams else None,
        "checks": [], "warnings": [],
    }
    report["checks"].append("video_stream_present")
    if audio_streams:
        report["checks"].append("audio_stream_present")
        if abs(audio_duration - duration) > max(2.0, duration * 0.05):
            report["warnings"].append("audio_video_duration_delta_exceeds_tolerance")
    if scene_plan:
        plan_data = json.loads(scene_plan.read_text(encoding="utf-8"))
        scenes = plan_data.get("scenes", [])
        if not isinstance(scenes, list) or not scenes:
            raise ValueError("Scene plan has no scenes")
        planned_duration = float(plan_data.get("duration", scenes[-1].get("end", 0)))
        if abs(planned_duration - duration) > max(2.0, duration * 0.05):
            report["warnings"].append("render_duration_differs_from_scene_plan")
        descriptions = [str(s.get("description", "")).strip().lower() for s in scenes]
        meaningful = [d for d in descriptions if d]
        unique = len(set(meaningful))
        report["scene_count"] = len(scenes)
        report["unique_scene_descriptions"] = unique
        report["scene_description_variety"] = round(unique / max(1, len(meaningful)), 3)
        if len(meaningful) >= 3 and unique / len(meaningful) < 0.6:
            report["warnings"].append("scene_descriptions_reused_or_missing")
        report["checks"].append("scene_plan_present")
    with tempfile.TemporaryDirectory(prefix="creative-qa-") as temp:
        pattern = str(Path(temp) / "frame-%03d.png")
        _run(["ffmpeg", "-v", "error", "-i", str(video), "-vf",
              "fps=1/2,scale=160:90", "-frames:v", "30", pattern])
        samples = sorted(Path(temp).glob("frame-*.png"))
        if not samples:
            raise ValueError("Could not decode any sampled video frames")
        signatures = []
        black_frames = 0
        for sample in samples:
            with Image.open(sample) as image:
                gray = image.convert("L")
                stats = ImageStat.Stat(gray)
                if stats.mean[0] < 4.0 and stats.stddev[0] < 3.0:
                    black_frames += 1
                tiny = gray.resize((16, 9))
                pixels = list(tiny.getdata())
                average = sum(pixels) / len(pixels)
                signatures.append("".join("1" if p >= average else "0" for p in pixels))
        unique_frames = len(set(signatures))
        report["sampled_frames"] = len(samples)
        report["unique_sampled_frames"] = unique_frames
        report["black_sampled_frames"] = black_frames
        if black_frames / len(samples) > 0.25:
            report["warnings"].append("many_sampled_frames_are_black")
        if len(samples) >= 4 and unique_frames / len(samples) < 0.25:
            report["warnings"].append("sampled_video_may_be_frozen_or_static")
        report["checks"].append("sampled_frames_decoded")
    report["status"] = "passed_with_warnings" if report["warnings"] else "passed"
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect a rendered MP4 and its scene plan")
    parser.add_argument("--video", required=True, type=Path)
    parser.add_argument("--scene-plan", type=Path)
    parser.add_argument("--report", type=Path, default=Path("output/quality-report.json"))
    parser.add_argument("--allow-silent", action="store_true")
    args = parser.parse_args()
    try:
        report = inspect_video(args.video, args.scene_plan, require_audio=not args.allow_silent)
    except (ValueError, OSError, subprocess.CalledProcessError, json.JSONDecodeError) as exc:
        report = {"status": "failed", "error": str(exc), "video": str(args.video)}
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        return 1
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
