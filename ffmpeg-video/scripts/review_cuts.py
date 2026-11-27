"""Extract adjacent decoded frames at cuts for visual continuity review."""

import argparse
from bisect import bisect_left
from html import escape
import json
from pathlib import Path
import re
import subprocess
import sys
from render_workspace import render_workspace


def detected_times(video, threshold):
    if not 0 < threshold < 1:
        raise ValueError("Use a detection threshold between 0 and 1.")
    filters = f"setpts=PTS-STARTPTS,scale=240:-2,select='gt(scene,{threshold})',showinfo"
    run = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(video), "-map", "0:V:0",
                          "-vf", filters, "-an", "-f", "null", "-"], capture_output=True, check=True)
    return [float(value) for value in re.findall(rb"\bpts_time:([\d.eE+-]+)", run.stderr)]


def review(video, output, cuts, threshold):
    if output.exists():
        raise ValueError("Choose a new review directory.")
    raw = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "V:0", "-show_frames",
                                   "-show_entries", "frame=best_effort_timestamp_time", "-of", "json", str(video)])
    times = [float(frame["best_effort_timestamp_time"]) for frame in json.loads(raw)["frames"]]
    if not times:
        raise ValueError("No decoded video frames.")
    times = [t-times[0] for t in times]
    cut_times = cuts if cuts else detected_times(video, threshold)
    indices = set()
    for t in cut_times:
        if not 0 < t <= times[-1]+1e-5:
            raise ValueError(f"Cut {t} is outside the frame timeline.")
        i = bisect_left(times, t-1e-5)
        if i > 0:
            indices.add(i)
    indices = sorted(indices)
    frames = sorted({f for i in indices for f in (i-1, i)})
    output.parent.mkdir(parents=True, exist_ok=True)
    with render_workspace(output.parent) as work:
        folder = work / "review"
        folder.mkdir()
        rows = []
        if frames:
            select = "select='" + "+".join(f"eq(n,{i})" for i in frames) + "'"
            common = ["ffmpeg", "-nostdin", "-v", "error", "-i", str(video), "-map", "0:V:0", "-an"]
            subprocess.run([*common, "-vf", select+",scale=320:-2", "-fps_mode", "vfr", "-q:v", "3",
                            str(folder/"frame-%05d.jpg")], check=True)
            signatures = subprocess.check_output([*common, "-vf", select+",scale=16:16,format=gray",
                "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "gray", "-"])
            if len(signatures) != 256*len(frames):
                raise ValueError("Could not match the decoded frames to the timeline.")
            order = {i: n for n, i in enumerate(frames)}
            for i in indices:
                left, right = order[i-1], order[i]
                a = signatures[left*256:(left+1)*256]
                b = signatures[right*256:(right+1)*256]
                diff = sum(abs(x-y) for x,y in zip(a,b))/(256*255)
                tag = " · ภาพเปลี่ยนมาก ตรวจคู่นี้ก่อน" if diff >= .15 else ""
                rows.append(f"<section><h2>{times[i]:.3f} s{tag}</h2><p>ก่อน {times[i-1]:.3f} s · หลัง {times[i]:.3f} s</p>"
                            f"<img alt='ก่อนตัด' src='frame-{left+1:05d}.jpg'> "
                            f"<img alt='หลังตัด' src='frame-{right+1:05d}.jpg'></section>")
        body = "".join(rows) or "<p>ไม่พบรอยตัด ลองระบุเวลาด้วย --cuts</p>"
        (folder/"index.html").write_text("<!doctype html><html lang='th'><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'><title>ตรวจรอยตัด</title>"
            "<style>body{font:16px Tahoma,sans-serif;margin:1.5rem} img{max-width:47%;height:auto}</style>"
            f"<h1>ตรวจรอยตัด · {escape(video.name)}</h1><p>เปรียบเทียบใบหน้า มือ ของในฉาก และทิศการเคลื่อน "
            "ป้ายกำหนดลำดับตรวจจากความต่างของความสว่างในภาพย่อ</p>"+body+"</html>", encoding="utf-8")
        folder.rename(output)
    print(f"{len(indices)} cut pairs: {output/'index.html'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cuts", nargs="+", type=float, help="Known cut times in seconds from first frame")
    parser.add_argument("--threshold", type=float, default=.25, help="Automatic hard-cut sensitivity (0 to 1)")
    args = parser.parse_args()
    try:
        review(args.video, args.output, args.cuts, args.threshold)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as err:
        sys.exit(str(err))
