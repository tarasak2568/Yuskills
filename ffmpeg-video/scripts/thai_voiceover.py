"""Dub an MP4 with timed Thai narration and duck its existing soundtrack."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.request import urlopen
import wave
from render_workspace import render_workspace


MODEL_URL = "https://huggingface.co/VIZINTZOR/VachanaTTS/resolve/6fa5f03a26f8ec0c0e0582e9e6812efa84d38688/"
VOICE_HASHES = {
    "th_f_1": "e87f6d6f825680118cc412f6f9da944bdece5ebe772769a14b2d8359a07c5bf1",
    "th_f_2": "9131b63ef9699e40f59b579be50cd32c688b86a73269394529248274883edb1c",
    "th_m_1": "c63bedc664d8a2c525181360f4dfa624d2940b3636de6caff141353f72d984bd",
    "th_m_2": "dbb7e73e093b5ba7b1bc0612c1a31a63e76874a1af3d0231bbf4ab68720cb837",
}
CONFIG_HASH = "555499f40719ea64da6ddcc78b56002c6cb5be1c9ec592b906fa7afa7c7a00b5"
RATE = 24000


def asset(cache, name, checksum):
    path = cache / Path(name).name
    if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == checksum:
        return path
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=cache, delete=False) as temp:
        stage = Path(temp.name)
    try:
        with urlopen(MODEL_URL + name, timeout=90) as source, stage.open("wb") as out:
            shutil.copyfileobj(source, out)
        if hashlib.sha256(stage.read_bytes()).hexdigest() != checksum:
            raise ValueError(f"Invalid download: {name}")
        stage.replace(path)
    finally:
        stage.unlink(missing_ok=True)
    return path


def load_voice(cache, name):
    os.environ.setdefault("PYTHAINLP_DATA", str(cache / "pythainlp"))
    try:
        from vachanatts.voice import Voice
    except ImportError as err:
        raise ValueError("Install vachanatts==0.0.7 and requests in the voice Python environment.") from err
    return Voice.load(str(asset(cache, f"voices/{name}.onnx", VOICE_HASHES[name])),
                      str(asset(cache, "speaker_config.json", CONFIG_HASH)))


def probe(path):
    return json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_format",
                                               "-show_streams", "-of", "json", str(path)]))


def synthesize_line(voice, text, destination, pace, pause_ms, readings):
    import numpy as np
    from vachanatts.config import SpeechConfig

    pace, pause_ms = float(pace), float(pause_ms)
    if not 0.65 <= pace <= 1.5 or not 0 <= pause_ms <= 1500:
        raise ValueError("Use pace 0.65–1.5 and pause_ms 0–1500.")
    phrases = [phrase.strip() for phrase in text.split("|")]
    if not all(phrases):
        raise ValueError("Put a spoken phrase on each side of a breath mark (|).")
    if readings:
        pattern = re.compile("|".join(re.escape(word) for word in sorted(readings, key=len, reverse=True)))
        phrases = [pattern.sub(lambda match: readings[match.group()], phrase) for phrase in phrases]
    config = SpeechConfig(length_scale=voice.config.length_scale / pace)
    with wave.open(str(destination), "wb") as line:
        line.setparams((1, 2, voice.config.sample_rate, 0, "NONE", ""))
        for index, phrase in enumerate(phrases):
            if index:
                line.writeframes(b"\0\0" * round(voice.config.sample_rate * pause_ms / 1000))
            pcm = b"".join(chunk.audio_int16_bytes for chunk in voice.synthesize(phrase, config))
            samples = np.frombuffer(pcm, dtype=np.int16)
            audible = np.flatnonzero(np.abs(samples.astype(np.int32)) > 65)
            if not audible.size:
                raise ValueError(f"No speech generated for {phrase!r}. Supply a Thai reading.")
            # The model may add silence of its own. Keep quiet consonant edges
            # while letting the cue and the breath mark set the actual timing.
            rate = voice.config.sample_rate
            first = max(0, audible[0] - round(rate * .045))
            last = audible[-1] + 1 + round(rate * .075)
            line.writeframes(samples[first:last].tobytes())


def make_track(script, duration, work, cache, name):
    brief = json.loads(script.read_text(encoding="utf-8-sig"))
    cues = brief["cues"]
    if not isinstance(cues, list) or not cues:
        raise ValueError("Provide a nonempty cues list.")
    readings = brief.get("pronunciations", {})
    if not isinstance(readings, dict) or not all(
            key.strip() and isinstance(value, str) and value.strip() for key, value in readings.items()):
        raise ValueError("pronunciations must map nonempty spellings to nonempty spoken forms.")
    cast = {}
    if brief.get("series"):
        series = json.loads((script.parent / brief["series"]).read_text(encoding="utf-8-sig"))
        cast.update(series["characters"])
    cast.update(brief.get("speakers", {}))
    voices = {}
    previous_end = 0
    with wave.open(str(work / "narration.wav"), "wb") as track:
        track.setparams((1, 2, RATE, 0, "NONE", ""))
        for index, cue in enumerate(cues, 1):
            start, end = float(cue["start"]), float(cue["end"])
            if not previous_end <= start < end <= duration + 0.001:
                raise ValueError(f"Cue {index}: check timing, overlap and video duration.")
            previous_end = end
            speaker = cue.get("speaker")
            if speaker is not None and speaker not in cast:
                raise ValueError(f"Cue {index}: unknown speaker {speaker!r}.")
            profile = cast.get(speaker, {})
            text = cue.get("text", "")
            if not isinstance(text, str) or bool(cue.get("file")) == bool(text.strip()):
                raise ValueError(f"Cue {index}: provide either text or a voice recording.")
            if cue.get("file"):
                source = script.parent / cue["file"]
            else:
                voice_name = profile.get("voice", name)
                if voice_name not in VOICE_HASHES:
                    raise ValueError(f"Cue {index}: unknown voice {voice_name!r}.")
                if voice_name not in voices:
                    voices[voice_name] = load_voice(cache, voice_name)
                source = work / "line.wav"
                pace = cue.get("pace", profile.get("pace", brief.get("pace", 1)))
                pause = cue.get("pause_ms", profile.get("pause_ms", brief.get("pause_ms", 180)))
                synthesize_line(voices[voice_name], text, source, pace, pause, readings)
            pcm = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i", str(source),
                "-map", "0:a:0", "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"])
            samples = len(pcm) // 2
            if not samples or not any(pcm):
                raise ValueError(f"Cue {index}: empty speech.")
            if samples > round(end * RATE) - round(start * RATE):
                raise ValueError(f"Cue {index} lasts {samples / RATE:.2f}s for a {end-start:.2f}s slot. Shorten the line.")
            track.writeframes(b"\0\0" * (round(start * RATE) - track.tell()))
            track.writeframes(pcm)
            print(f"Cue {index} {speaker or ''}: {start:.2f} - {start + samples / RATE:.2f}s")
        track.writeframes(b"\0\0" * max(0, round(duration * RATE) - track.tell()))


def dub(video, script, output, cache, name):
    if output.suffix.lower() != ".mp4" or output.exists():
        raise ValueError("Choose a new MP4 output path.")
    info = probe(video)
    stream = next((s for s in info["streams"] if s["codec_type"] == "video"
                   and not s.get("disposition", {}).get("attached_pic")), None)
    if not stream:
        raise ValueError("Input needs a video stream.")
    duration = float(stream.get("duration") or info["format"]["duration"])
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Invalid input duration.")
    has_audio = any(s["codec_type"] == "audio" for s in info["streams"])
    output.parent.mkdir(parents=True, exist_ok=True)
    with render_workspace(output.parent) as work:
        make_track(script, duration, work, cache, name)
        filters = "[1:a]highpass=f=65,loudnorm=I=-16:TP=-2:LRA=7,aresample=48000"
        if has_audio:
            filters += (",asplit=2[voice][key];[0:a:0]apad,volume=0.65[bed];"
                        "[bed][key]sidechaincompress=threshold=0.017:ratio=6:attack=12:release=340[bg];"
                        "[bg][voice]amix=inputs=2:normalize=0")
        filters += ",alimiter=limit=0.88:level=0:latency=1[a]"
        result = work / "result.mp4"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-i", str(video),
            "-i", str(work / "narration.wav"), "-filter_complex", filters, "-map", f"0:{stream['index']}",
            "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-t", str(duration), "-movflags", "+faststart", str(result)], check=True)
        rendered = probe(result)
        if (abs(float(rendered["format"]["duration"]) - duration) > .1 or
                not any(s["codec_name"] == "aac" for s in rendered["streams"])):
            raise ValueError("Output duration or soundtrack failed verification.")
        if os.name == "nt":
            result.rename(output)
        else:
            os.link(result, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("script", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--voice", choices=VOICE_HASHES, default="th_f_1")
    parser.add_argument("--cache", type=Path, default=Path(os.getenv("LOCALAPPDATA") or Path.home() / ".cache") / "Yuskills/voices")
    args = parser.parse_args()
    try:
        dub(args.video, args.script, args.output, args.cache, args.voice)
    except (OSError, ValueError, TypeError, KeyError, wave.Error, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
