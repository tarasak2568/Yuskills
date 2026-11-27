"""Prepare an optional Agnes Flash video shot, submit it once, or fetch an existing job."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

from render_workspace import render_workspace


MODEL = "agnes-video-2.5-flash"
HOST = "https://apihub.agnes-ai.com"
DOC = "https://wiki.agnes-ai.com/en/docs/agnes-video-25-flash"


def agnes_key():
    key = os.environ.get("AGNES_API_KEY", "").strip()
    if key:
        return key
    cwd = Path.cwd()
    for directory in (cwd, *cwd.parents):
        config = directory / ".env"
        if config.is_file():
            for line in config.read_text(encoding="utf-8-sig").splitlines():
                name, sep, value = line.partition("=")
                if sep and name.strip() == "AGNES_API_KEY":
                    value = value.strip()
                    if len(value) >= 2 and value[0] in ("'", '"') and value[-1] == value[0]:
                        value = value[1:-1]
                    return value.strip()
            break
        if (directory / ".git").exists():
            break
    return ""


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def https_url(value):
    url = urlsplit(value)
    if url.scheme != "https" or not url.hostname or url.username or url.password:
        raise ValueError("Use an externally accessible HTTPS media URL.")
    return value


def prepare(spec):
    allowed = {"prompt", "seconds", "aspect_ratio", "first_frame", "last_frame", "images"}
    if not isinstance(spec, dict) or set(spec) - allowed:
        raise ValueError("Unknown shot field. Use prompt, seconds, aspect_ratio, first_frame, last_frame or images.")
    prompt = spec.get("prompt", "")
    seconds = spec.get("seconds", 5)
    ratio = spec.get("aspect_ratio", "9:16")
    if not isinstance(prompt, str) or not prompt.strip() or type(seconds) is not int or not 4 <= seconds <= 12:
        raise ValueError("Provide a prompt and 4–12 whole seconds.")
    if ratio not in ("9:16", "16:9", "1:1"):
        raise ValueError("Choose 9:16, 16:9 or 1:1.")
    frames = {k: https_url(spec[k]) for k in ("first_frame", "last_frame") if k in spec}
    images = spec.get("images", [])
    if not isinstance(images, list) or len(images) > 5 or (images and frames):
        raise ValueError("Use first/last frames or up to five reference images.")
    mode = "keyframe" if frames else "reference" if images else "text"
    body = dict(model=MODEL, prompt=prompt.strip(), seconds=str(seconds), aspect_ratio=ratio, size="720P", mode=mode, **frames)
    if images:
        body["images"] = [https_url(image) for image in images]
    return body


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def api(route, key, body=None):
    data = json.dumps(body).encode() if body is not None else None
    request = Request(HOST + route, data=data, headers={"Authorization": "Bearer " + key,
                      "Content-Type": "application/json"})
    with build_opener(NoRedirect()).open(request, timeout=45) as response:
        return json.load(response)


def submit(body, folder, key):
    # Reserve this take before the POST: a lost response must not cause a second charge.
    folder.mkdir(parents=True, exist_ok=False)
    video_id = api("/v1/videos", key, body)["video_id"]
    print(f"video_id={video_id}", flush=True)
    write(folder / "job.json", {"video_id": video_id, "model": MODEL, "seconds": int(body["seconds"])})


def fetch(folder, key, timeout):
    job = read(folder / "job.json")
    target = folder / "shot.mp4"
    if target.is_file() and (folder / "credit.json").is_file():
        return target
    query = urlencode({"video_id": job["video_id"], "model_name": MODEL})
    deadline = time.monotonic() + timeout
    while True:
        result = api("/agnesapi?" + query, key)
        status = result["status"]
        if status == "completed":
            break
        if status not in ("queued", "in_progress"):
            raise ValueError(f"Job {job['video_id']} ended with status {status}.")
        if time.monotonic() >= deadline:
            raise ValueError("Job still pending. Run fetch again with the same directory.")
        time.sleep(2)
    with render_workspace(folder) as work:
        clip = work / "shot.mp4"
        # The download host receives no API credentials.
        with urlopen(https_url(result["url"]), timeout=90) as source, clip.open("wb") as dest:
            shutil.copyfileobj(source, dest)
        info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "V:0",
                          "-show_entries", "stream=width,height:format=duration,format_name", "-of", "json", str(clip)]))
        if (not info["streams"] or "mp4" not in info["format"]["format_name"].split(",")
                or not float(info["format"]["duration"]) > 0):
            raise ValueError("Downloaded file is not a playable MP4 video.")
        credit = {"file": target.name, "title": "AI-generated video shot", "provider": MODEL,
                  "page": DOC, "license": "Provider terms apply", "terms": "Agnes AI account terms",
                  "job_id": job["video_id"]}
        write(work / "credit.json", credit)
        (work / "credit.json").replace(folder / "credit.json")
        clip.replace(target)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("plan", "submit"):
        sub = commands.add_parser(name)
        sub.add_argument("brief", type=Path)
        if name == "submit":
            sub.add_argument("folder", type=Path)
    sub = commands.add_parser("fetch")
    sub.add_argument("folder", type=Path)
    sub.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args()
    if args.command != "fetch":
        body = prepare(read(args.brief))
        if args.command == "plan":
            print(f"{MODEL} | {body['mode']} | {body['seconds']}s | 720P | {body['aspect_ratio']}")
            return
    key = agnes_key()
    if not key:
        raise ValueError("Set AGNES_API_KEY in the project .env or environment to submit or fetch.")
    if args.command == "submit":
        submit(body, args.folder, key)
    else:
        print(fetch(args.folder, key, args.timeout))


if __name__ == "__main__":
    try:
        main()
    except HTTPError as exc:
        sys.exit(f"HTTP {exc.code}. Check job status before submitting a new take.")
    except (OSError, URLError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
