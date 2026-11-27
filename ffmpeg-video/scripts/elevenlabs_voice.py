"""List available ElevenLabs voices or create an MP3 take for a narration cue."""

import argparse
import json
import os
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import build_opener, HTTPRedirectHandler, Request


def api_key():
    name = "ELEVENLABS_API_KEY"
    key = os.environ.get(name, "").strip()
    if key:
        return key
    for directory in (Path.cwd(), *Path.cwd().parents):
        config = directory / ".env"
        if config.is_file():
            for line in config.read_text(encoding="utf-8-sig").splitlines():
                field, sep, value = line.partition("=")
                if sep and field.strip().removeprefix("export ").strip() == name:
                    value = value.strip()
                    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                        value = value[1:-1].strip()
                    if value:
                        return value
            break
        if (directory / ".git").exists():
            break
    raise ValueError(f"Set {name} in the project .env or environment.")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request(route, payload=None):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = Request("https://api.elevenlabs.io" + route, data=data)
    req.add_unredirected_header("xi-api-key", api_key())
    if data is not None:
        req.add_header("Content-Type", "application/json")
    return build_opener(NoRedirect).open(req, timeout=90)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("voices", help="Read available voice IDs without generating speech")
    make = commands.add_parser("speak", help="Synthesize one take using ElevenLabs credits")
    make.add_argument("script", type=Path, help="UTF-8 text file for one take")
    make.add_argument("output", type=Path)
    make.add_argument("--voice", required=True, help="ElevenLabs voice ID")
    args = parser.parse_args()
    if args.command == "voices":
        with request("/v2/voices?page_size=10") as response:
            voices = json.load(response)["voices"]
        print(f"Connected. Voices on this page: {len(voices)}")
        for voice in voices:
            print(voice["voice_id"], voice["name"], sep="\t")
        return

    text = args.script.read_text(encoding="utf-8-sig").strip()
    if not text:
        raise ValueError("Provide a non-empty narration script.")
    if args.output.suffix.lower() != ".mp3":
        raise ValueError("Choose a new MP3 output path.")
    route = "/v1/text-to-speech/" + quote(args.voice, safe="") + "?output_format=mp3_44100_128"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("xb") as output:
        try:
            with request(route, {"text": text, "model_id": "eleven_v3"}) as response:
                audio = response.read()
                if not audio or not response.headers.get_content_type().startswith("audio/"):
                    raise ValueError("ElevenLabs returned no audio take.")
                output.write(audio)
                output.flush()
        except BaseException:
            output.close()
            args.output.unlink(missing_ok=True)
            raise
    print(args.output)


if __name__ == "__main__":
    try:
        main()
    except HTTPError as error:
        raw = error.read(8192)
        if b"missing_permissions" in raw and b"voices_read" in raw:
            sys.exit("ElevenLabs accepted the key. Listing voices requires Voices Read (voices_read).")
        sys.exit(f"ElevenLabs HTTP {error.code}. Check the API key, endpoint permissions and quota.")
    except (OSError, ValueError, KeyError) as error:
        sys.exit(str(error))
