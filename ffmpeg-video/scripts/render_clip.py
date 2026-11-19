"""Render video, images, captions and a soundtrack to MP4 using FFmpeg and ffprobe."""

import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


FPS = 30
FORMATS = {"portrait": (1080, 1920), "landscape": (1920, 1080), "square": (1080, 1080)}


def media(base, value):
    path = (base / value).resolve()
    if not path.is_file():
        raise ValueError(f"Media file not found: {path}")
    return str(path)


def encode(work, args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-n", *args],
                   cwd=work, check=True)


def caption(path, text, width, height, over_image, frames):
    alignment = 2 if over_image else 5
    size = min(width, height) // 16
    text = text.replace("\\", "\\\u200b").replace("{", r"\{").replace("}", r"\}")
    text = r"\N".join(text.splitlines())
    minutes, centis = divmod(math.ceil(frames * 100 / FPS), 6000)
    hours, minutes = divmod(minutes, 60)
    end = f"{hours}:{minutes:02}:{centis // 100:02}.{centis % 100:02}"
    path.write_text(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Main,Tahoma,{size},&H00FFFFFF,&H00FFFFFF,&H00151618,&H80000000,0,0,0,0,100,100,0,0,1,2,1,{alignment},72,72,90,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
Dialogue: 0,0:00:00.00,{end},Main,,0,0,0,,{{\\fad(140,100)}}{text}
""", encoding="utf-8-sig")


def render_scene(scene, base, work, index, width, height):
    seconds = float(scene["seconds"])
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("Scene duration must be positive and finite.")
    frames = max(1, round(seconds * FPS))
    color = scene.get("color", "#172B38")
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", color):
        raise ValueError("Use #RRGGBB for scene colors.")
    color = "0x" + color[1:]
    text = scene.get("text", "")
    image = scene.get("image")
    video = scene.get("video")
    if image and video:
        raise ValueError("Choose one image or video per scene.")
    filters = []
    if image or video:
        if video:
            source = media(base, video)
            start = float(scene.get("start", 0))
            if not math.isfinite(start) or start < 0:
                raise ValueError("Video start must be a nonnegative time in seconds.")
            if start:
                duration = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                    "format=duration", "-of", "default=nw=1:nk=1", source])
                if start >= float(duration):
                    raise ValueError(f"Video start is beyond the end of {source}")
            inputs = ["-stream_loop", "-1", "-ss", str(start), "-i", source]
            filters.append(f"fps={FPS}")
        else:
            inputs = ["-loop", "1", "-framerate", str(FPS), "-i", media(base, image)]
        filters += [f"scale={width}:{height}:force_original_aspect_ratio=decrease",
                    f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:{color}"]
    else:
        inputs = ["-f", "lavfi", "-i", f"color=c={color}:s={width}x{height}:r={FPS}"]
    filters.append("setsar=1")
    if text:
        subtitle = work / f"caption-{index}.ass"
        caption(subtitle, text, width, height, bool(image or video), frames)
        filters.append(f"ass={subtitle.name}")
    encode(work, [*inputs, "-map", "0:V:0", "-vf", ",".join(filters), "-frames:v", str(frames), "-an",
                  "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                  f"scene-{index}.mp4"])
    return frames


def collect_credits(base, scenes, music):
    entries = []
    sources = [(s.get("image") or s.get("video"), f"Scene {i}") for i, s in enumerate(scenes, 1)]
    sources.append((music, "Soundtrack"))
    for source, role in sources:
        if not source:
            continue
        path = (base / source).resolve()
        record = path.with_name("credit.json")
        if record.is_file():
            row = json.loads(record.read_text(encoding="utf-8-sig"))
            if row.get("file") == path.name:
                changes = ("Excerpt or loop synchronized to video" if role == "Soundtrack"
                           else "Resized and included in a video scene")
                entries.append("\n".join(str(v) for v in (
                    f"{role} — {row['title']}", row.get("creator"), row.get("attribution"),
                    row.get("provider"), row["page"], row["license"], row["terms"], changes) if v))
    return "\n\n".join(entries)


def publish(source, destination):
    if os.name == "nt":
        source.rename(destination)
    else:
        os.link(source, destination)


def render(brief, output):
    for program in ("ffmpeg", "ffprobe"):
        if not shutil.which(program):
            raise ValueError(f"Install {program} and add its bin directory to PATH.")
    if output.suffix.lower() != ".mp4" or output.exists():
        raise ValueError("Choose a new .mp4 output file.")
    spec = json.loads(brief.read_text(encoding="utf-8-sig"))
    scenes = spec["scenes"]
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("Provide at least one scene.")
    width, height = FORMATS[spec.get("format", "portrait")]
    music = media(brief.parent, spec["music"]) if spec.get("music") else None
    credits = collect_credits(brief.parent, scenes, spec.get("music"))
    credit_path = output.with_suffix(".credits.txt")
    if credits and credit_path.exists():
        raise ValueError(f"Output credits already exist: {credit_path}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        work = Path(tmp).resolve()
        frames = sum(render_scene(s, brief.parent, work, i, width, height) for i, s in enumerate(scenes))
        (work / "list.txt").write_text("".join(f"file 'scene-{i}.mp4'\n" for i in range(len(scenes))), encoding="ascii")
        args = ["-f", "concat", "-safe", "1", "-i", "list.txt"]
        if music:
            args += ["-stream_loop", "-1", "-i", music, "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac",
                     "-b:a", "192k", "-t", f"{frames / FPS:.6f}"]
        encode(work, [*args, "-c:v", "copy", "-movflags", "+faststart", "result.mp4"])
        result = work / "result.mp4"
        info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                                                   "-of", "json", str(result)]))
        video = next(s for s in info["streams"] if s["codec_type"] == "video")
        duration = float(info["format"]["duration"])
        audio = [s["codec_name"] for s in info["streams"] if s["codec_type"] == "audio"]
        if ((video["width"], video["height"], video["codec_name"]) != (width, height, "h264")
                or abs(duration - frames / FPS) > 0.1 or audio != (["aac"] if music else [])):
            raise ValueError("Output does not match the requested storyboard.")
        if credits:
            local_credit = work / "credits.txt"
            local_credit.write_text(credits + "\n", encoding="utf-8-sig")
            publish(local_credit, credit_path)
        try:
            publish(result, output)
        except OSError:
            if credits:
                credit_path.unlink()
            raise
    print(f"{output.resolve()} | {width}x{height} | {duration:.2f} s | H.264 | {', '.join(audio) or 'silent'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        render(args.brief.resolve(), args.output.resolve())
    except (OSError, KeyError, ValueError, TypeError, subprocess.CalledProcessError) as err:
        sys.exit(str(err))
