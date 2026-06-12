#!/usr/bin/env python3
"""
Fetch 3-4 high-res frames per video from YouTube's thumbnail CDN (i.ytimg.com)
without downloading any video files.

Frame sources per video_id:
  maxresdefault.jpg  (poster frame, 1280x720)
  maxres1/2/3.jpg    (frames at ~25/50/75% of the video, 1280x720)
Fallback when maxres set is missing:
  sddefault.jpg + sd1/2/3.jpg (640x480)

Skips videos whose review_flag says "recommend exclusion".
Output: data/frames/{video_id}_p{0..3}.jpg + data/frames_manifest.jsonl
"""

import json
import io
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from PIL import Image

DATA = Path(__file__).parent / "data"
FRAMES = DATA / "frames"
FRAMES.mkdir(parents=True, exist_ok=True)
MANIFEST = DATA / "frames_manifest.jsonl"

MIN_BYTES = 8000          # tiny placeholders are smaller
MIN_W = 600               # accept sd (640) and up


def try_fetch(url: str) -> bytes | None:
    try:
        r = requests.get(url, timeout=15)
        if r.status_code != 200 or len(r.content) < MIN_BYTES:
            return None
        return r.content
    except Exception:
        return None


def grab(rec: dict) -> list[dict]:
    vid = rec["video_id"]
    out = []
    for prefix, names in [("maxres", ["maxresdefault", "maxres1", "maxres2", "maxres3"]),
                          ("sd", ["sddefault", "sd1", "sd2", "sd3"])]:
        results = []
        for pos, name in enumerate(names):
            data = try_fetch(f"https://i.ytimg.com/vi/{vid}/{name}.jpg")
            if data is None:
                continue
            try:
                img = Image.open(io.BytesIO(data))
                w, h = img.size
            except Exception:
                continue
            if w < MIN_W:
                continue
            results.append((pos, name, data, w, h))
        if results:           # prefer maxres set; only fall back if it had nothing
            for pos, name, data, w, h in results:
                fp = FRAMES / f"{vid}_p{pos}.jpg"
                fp.write_bytes(data)
                out.append({
                    "frame": f"frames/{vid}_p{pos}.jpg",
                    "position": ["poster", "25pct", "50pct", "75pct"][pos],
                    "width": w, "height": h,
                    "video_id": vid, "video_url": rec["url"],
                    "video_title": rec["title"], "channel": rec["channel"],
                    "channel_url": rec["channel_url"], "license": rec["license"],
                    "keyword": rec["keyword"], "category": rec["category"],
                    **({"review_flag": rec["review_flag"]} if rec.get("review_flag") else {}),
                })
            break
    return out


def main():
    recs = [json.loads(l) for l in (DATA / "videos.jsonl").open(encoding="utf-8")]
    todo = [r for r in recs if "recommend exclusion" not in r.get("review_flag", "")]
    done_vids = set()
    if MANIFEST.exists():
        done_vids = {json.loads(l)["video_id"] for l in MANIFEST.open(encoding="utf-8")}
    todo = [r for r in todo if r["video_id"] not in done_vids]
    print(f"{len(recs)} records, {len(todo)} to fetch (excluded/resumed removed)", flush=True)

    with MANIFEST.open("a", encoding="utf-8") as mf, ThreadPoolExecutor(8) as ex:
        n_frames = 0
        for i, frames in enumerate(ex.map(grab, todo)):
            for fr in frames:
                mf.write(json.dumps(fr, ensure_ascii=False) + "\n")
            n_frames += len(frames)
            if (i + 1) % 25 == 0:
                mf.flush()
                print(f"  {i+1}/{len(todo)} videos, {n_frames} frames", flush=True)
    print(f"done: {n_frames} frames -> {MANIFEST}", flush=True)


if __name__ == "__main__":
    main()
