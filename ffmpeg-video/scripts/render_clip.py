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
from urllib.parse import urlsplit
from render_workspace import render_workspace


FPS = 30
FORMATS = {"portrait": (1080, 1920), "landscape": (1920, 1080), "square": (1080, 1080)}
LOOKS = {"natural": "", "warm": "colorbalance=rs=.045:bs=-.035",
         "cool": "colorbalance=rs=-.035:bs=.05", "mono": "hue=s=0"}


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
    scale = min(width, height) / 1080
    margin = round(72 * scale)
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
Style: Main,Tahoma,{size},&H00FFFFFF,&H00FFFFFF,&H00151618,&H80000000,0,0,0,0,100,100,0,0,1,{2*scale},{scale},{alignment},{margin},{margin},{round(90*scale)},1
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
    motion = scene.get("motion", "still")
    if motion != "still":
        if not image or motion not in ("push", "pull", "pan-left", "pan-right"):
            raise ValueError("Image motion must be push, pull, pan-left or pan-right.")
        progress = f"on/{max(1, frames - 1)}"
        zoom = {"push": f"1+0.10*{progress}", "pull": f"1.10-0.10*{progress}"}.get(motion, "1.10")
        center = "(iw-iw/zoom)"
        x = {"pan-left": f"{center}*(1-{progress})", "pan-right": f"{center}*{progress}"}.get(motion, center+"/2")
        filters += [f"scale={width * 2}:{height * 2}",
                    f"zoompan=z='{zoom}':x='{x}':y='(ih-ih/zoom)/2':d=1:s={width}x{height}:fps={FPS}"]
    look = scene.get("look", "natural")
    if look not in LOOKS:
        raise ValueError(f"Unknown look: {look}")
    if LOOKS[look]:
        filters.append(LOOKS[look])
    if text:
        subtitle = work / f"caption-{index}.ass"
        caption(subtitle, text, width, height, bool(image or video), frames)
        filters.append(f"ass={subtitle.name}")
    encode(work, [*inputs, "-map", "0:V:0", "-vf", ",".join(filters), "-frames:v", str(frames), "-an",
                  "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                  f"scene-{index}.mp4"])
    return frames


def collect_credits(base, scenes, music, sfx, research):
    entries = []
    sources = [(s.get("image") or s.get("video"), f"Scene {i}") for i, s in enumerate(scenes, 1)]
    sources.append((music, "Soundtrack"))
    sources.extend((cue["file"], f"Sound effect at {cue['at']}s") for cue in sfx)
    for source, role in sources:
        if not source:
            continue
        path = (base / source).resolve()
        record = path.with_name("credit.json")
        if record.is_file():
            row = json.loads(record.read_text(encoding="utf-8-sig"))
            if row.get("file") == path.name:
                changes = ("Excerpt or loop synchronized to video" if role == "Soundtrack" or role.startswith("Sound effect")
                           else "Resized and included in a video scene")
                entries.append("\n".join(str(v) for v in (
                    f"{role} — {row['title']}", row.get("creator"), row.get("attribution"),
                    row.get("provider"), row["page"], row["license"], row["terms"], changes) if v))
    for item in research:
        url = urlsplit(item["url"])
        if url.scheme not in ("http", "https") or not url.hostname or not item["claim"].strip():
            raise ValueError("Each research source needs a claim and a web page URL.")
        entries.append(f"แหล่งข้อมูล — {item['claim']}\n{item['url']}")
    return "\n\n".join(entries)


def join_scenes(work, scenes, counts):
    """Return video input arguments and the timeline length in frames."""
    if "transition" in scenes[0]:
        raise ValueError("Set a transition on the incoming scene after the first.")
    if not any("transition" in scene for scene in scenes):
        (work / "list.txt").write_text("".join(f"file 'scene-{i}.mp4'\n" for i in range(len(scenes))), encoding="ascii")
        return ["-f", "concat", "-safe", "1", "-i", "list.txt"], sum(counts)
    args, graph = [], []
    for i in range(len(scenes)):
        args.extend(["-i", f"scene-{i}.mp4"])
        graph.append(f"[{i}:v]settb=1/{FPS},setpts=PTS-STARTPTS[s{i}]")
    last, total, previous_overlap = "s0", counts[0], 0
    for i, scene in enumerate(scenes[1:], 1):
        effect = scene.get("transition")
        overlap = 0
        if effect is not None:
            name = effect["type"]
            if name not in ("fade", "wipeleft", "wiperight", "slideup", "circleopen"):
                raise ValueError(f"Unknown transition: {name}")
            seconds = float(effect["seconds"])
            if not math.isfinite(seconds):
                raise ValueError("Transition duration must be finite.")
            overlap = round(seconds * FPS)
            if not 0 < overlap < min(counts[i-1] - previous_overlap, counts[i]):
                raise ValueError(f"Transition into scene {i + 1} needs more scene time.")
            op = f"xfade=transition={name}:duration={overlap/FPS:.8f}:offset={(total-overlap)/FPS:.8f}"
        else:
            op = "concat=n=2:v=1:a=0"
        graph.append(f"[{last}][s{i}]{op},settb=1/{FPS}[v{i}]")
        last = f"v{i}"
        total += counts[i] - overlap
        previous_overlap = overlap
    encode(work, [*args, "-filter_complex_threads", "2", "-filter_complex", ";".join(graph),
                  "-map", f"[{last}]", "-frames:v", str(total), "-an", "-c:v", "libx264",
                  "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "joined.mp4"])
    return ["-i", "joined.mp4"], total


def audio_mix(base, music, sfx, seconds, music_stop=None):
    inputs, graph, labels = [], [], []
    if music_stop is not None:
        music_stop = float(music_stop)
        if not music or not 0 < music_stop <= seconds:
            raise ValueError("music_stop requires music and a time within the final timeline.")
    if music:
        inputs += ["-stream_loop", "-1", "-i", music]
        if music_stop is None:
            labels.append("[1:a:0]")
        else:
            graph.append(f"[1:a:0]atrim=duration={music_stop},apad=whole_dur={seconds}[music]")
            labels.append("[music]")
    for cue in sfx:
        at, gain = float(cue["at"]), float(cue.get("volume", 0.5))
        if not 0 <= at < seconds or not 0 <= gain <= 1:
            raise ValueError("Sound effects need a time on the final timeline and volume 0–1.")
        i = len(labels) + 1
        offset = float(cue.get("offset", 0))
        span = float(cue.get("seconds", seconds-at))
        if not math.isfinite(offset) or offset < 0 or not 0 < span <= seconds-at+1e-6:
            raise ValueError("Sound cue needs a valid source offset and timeline duration.")
        inputs += ["-i", media(base, cue["file"])]
        filters = [f"atrim=start={offset}:duration={span}", "asetpts=PTS-STARTPTS"]
        if "lowpass_hz" in cue:
            hz = float(cue["lowpass_hz"])
            if not 20 <= hz <= 20000:
                raise ValueError("lowpass_hz must be between 20 and 20000.")
            filters.extend(["aresample=48000", f"lowpass=f={hz}"])
        filters.extend([f"volume={gain}", f"adelay={round(at*1000)}:all=1"])
        graph.append(f"[{i}:a:0]" + ",".join(filters) + f"[fx{i}]")
        labels.append(f"[fx{i}]")
    if not labels:
        return []
    source = "1:a:0"
    if graph:
        # Keep the mix clock running after a short effect ends while copying video.
        graph.append(f"anullsrc=r=48000:cl=stereo:d={seconds}[silence]")
        graph.append("[silence]" + "".join(labels) + f"amix=inputs={len(labels)+1}:duration=first:"
                     "normalize=0,alimiter=level=0:latency=1[mix]")
        inputs += ["-filter_complex", ";".join(graph)]
        source = "[mix]"
    return [*inputs, "-map", "0:v:0", "-map", source, "-c:a", "aac", "-b:a", "192k", "-t", f"{seconds:.8f}"]


def publish(source, destination):
    if os.name == "nt":
        source.rename(destination)
    else:
        os.link(source, destination)


def render(brief, output, draft=False):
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
    if draft:
        width, height = width // 3, height // 3
    music = media(brief.parent, spec["music"]) if spec.get("music") else None
    sfx = spec.get("sfx", [])
    credits = collect_credits(brief.parent, scenes, spec.get("music"), sfx, spec.get("sources", []))
    credit_path = output.with_suffix(".credits.txt")
    if credits and credit_path.exists():
        raise ValueError(f"Output credits already exist: {credit_path}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with render_workspace(output.parent) as work:
        counts = [render_scene(s, brief.parent, work, i, width, height) for i, s in enumerate(scenes)]
        args, frames = join_scenes(work, scenes, counts)
        args += audio_mix(brief.parent, music, sfx, frames / FPS, spec.get("music_stop"))
        encode(work, [*args, "-c:v", "copy", "-movflags", "+faststart", "result.mp4"])
        result = work / "result.mp4"
        if spec.get("dialogue"):
            from thai_voiceover import dub
            dubbed = work / "dialogue.mp4"
            cache = Path(os.getenv("LOCALAPPDATA") or Path.home() / ".cache") / "Yuskills/voices"
            dub(result, brief.parent / spec["dialogue"], dubbed, cache, "th_f_1")
            result = dubbed
        info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                                                   "-of", "json", str(result)]))
        video = next(s for s in info["streams"] if s["codec_type"] == "video")
        duration = float(info["format"]["duration"])
        audio = [s["codec_name"] for s in info["streams"] if s["codec_type"] == "audio"]
        if ((video["width"], video["height"], video["codec_name"]) != (width, height, "h264")
                or abs(duration - frames / FPS) > 0.1 or int(video["nb_frames"]) != frames
                or audio != (["aac"] if music or sfx or spec.get("dialogue") else [])):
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
    parser.add_argument("--draft", action="store_true", help="Render at one third size with final timing and audio.")
    args = parser.parse_args()
    try:
        render(args.brief.resolve(), args.output.resolve(), args.draft)
    except (OSError, KeyError, ValueError, TypeError, subprocess.CalledProcessError) as err:
        sys.exit(str(err))
