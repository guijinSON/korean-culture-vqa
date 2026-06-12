#!/usr/bin/env python3
"""
YouTube CC-BY frame harvesting pipeline for a Korean-culture image-text QA benchmark.

No YouTube API key required (yt-dlp only). License safety comes from two layers:
  1. Search uses YouTube's Creative Commons search filter (sp=EgIwAQ==).
  2. Every candidate's metadata is fetched and its `license` field must
     explicitly say "Creative Commons" before it is accepted.

Subcommands:
  search    keywords_ko.json -> data/videos.jsonl   (CC-verified candidates)
  download  data/videos.jsonl -> data/videos/*.mp4  (video-only, <=480p)
  extract   data/videos/*.mp4 -> data/frames/ + data/manifest.jsonl
  stats     print per-category counts vs quotas

Usage:
  python pipeline.py search   --keywords keywords_ko.json --out data --per-keyword 5
  python pipeline.py download --data data --max-videos 50
  python pipeline.py extract  --data data --scene 0.30 --min-blur 60
  python pipeline.py stats    --data data
"""

import argparse
import json
import re
import subprocess
import sys
import urllib.parse
from pathlib import Path

# ---------------------------------------------------------------- helpers

CC_SP = "EgIwAQ%3D%3D"  # YouTube search filter: Creative Commons
SHORTS_MAX_S = 90       # skip shorts / clips
MAX_DUR_S = 45 * 60     # skip very long videos (livestreams, compilations)


def jsonl_read(path: Path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def jsonl_append(path: Path, obj: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def ydl(opts: dict):
    import yt_dlp
    base = {"quiet": True, "no_warnings": True, "ignoreerrors": True}
    base.update(opts)
    return yt_dlp.YoutubeDL(base)


# ---------------------------------------------------------------- search

def cc_search_url(query: str) -> str:
    q = urllib.parse.quote(query)
    return f"https://www.youtube.com/results?search_query={q}&sp={CC_SP}"


def verify_cc(video_id: str, min_height: int = 481) -> dict | None:
    """Fetch full metadata; accept only CC-licensed videos with >480p source."""
    with ydl({"skip_download": True}) as y:
        info = y.extract_info(f"https://www.youtube.com/watch?v={video_id}", download=False)
    if not info:
        return None
    lic = (info.get("license") or "")
    if "creative commons" not in lic.lower():
        return None
    dur = info.get("duration") or 0
    if dur < SHORTS_MAX_S or dur > MAX_DUR_S:
        return None
    heights = [f.get("height") or 0 for f in (info.get("formats") or [])]
    max_h = max(heights) if heights else 0
    if max_h < min_height:
        return None
    return {
        "max_height": max_h,
        "video_id": info["id"],
        "url": f"https://www.youtube.com/watch?v={info['id']}",
        "title": info.get("title"),
        "channel": info.get("channel") or info.get("uploader"),
        "channel_url": info.get("channel_url") or info.get("uploader_url"),
        "license": lic,
        "duration_s": dur,
        "upload_date": info.get("upload_date"),
        "view_count": info.get("view_count"),
    }


def cmd_search(args):
    data = Path(args.data)
    out = data / "videos.jsonl"
    kw = json.loads(Path(args.keywords).read_text(encoding="utf-8"))
    seen = {r["video_id"] for r in jsonl_read(out)}
    counts = {}
    for r in jsonl_read(out):
        counts[r["category"]] = counts.get(r["category"], 0) + 1

    for cat, spec in kw["categories"].items():
        quota = spec.get("quota", 999999)
        for keyword in spec["keywords"]:
            if counts.get(cat, 0) >= quota:
                print(f"[{cat}] quota reached ({quota}), skipping rest")
                break
            print(f"[{cat}] searching: {keyword}")
            with ydl({"extract_flat": True, "playlistend": args.search_depth}) as y:
                res = y.extract_info(cc_search_url(keyword), download=False)
            entries = (res or {}).get("entries") or []
            accepted = 0
            for e in entries:
                if e is None:
                    continue
                if accepted >= args.per_keyword or counts.get(cat, 0) >= quota:
                    break
                vid = e.get("id")
                if not vid or vid in seen:
                    continue
                seen.add(vid)
                rec = None
                try:
                    rec = verify_cc(vid)
                except Exception as ex:
                    print(f"  ! {vid}: {ex}")
                if rec is None:
                    continue
                rec["keyword"] = keyword
                rec["category"] = cat
                jsonl_append(out, rec)
                counts[cat] = counts.get(cat, 0) + 1
                accepted += 1
                print(f"  + {vid} [{rec['license']}] {rec['title'][:60]}")
    print(f"\ndone -> {out}")
    for c, n in sorted(counts.items()):
        print(f"  {c}: {n}")


# ---------------------------------------------------------------- download

def cmd_download(args):
    data = Path(args.data)
    vdir = data / "videos"
    vdir.mkdir(parents=True, exist_ok=True)
    recs = jsonl_read(data / "videos.jsonl")
    todo = [r for r in recs if not list(vdir.glob(r["video_id"] + ".*"))]
    if args.max_videos:
        todo = todo[: args.max_videos]
    print(f"{len(todo)} videos to download")
    opts = {
        # video-only stream, frames are all we need
        "format": f"bv*[height<={args.height}]/b[height<={args.height}]",
        "outtmpl": str(vdir / "%(id)s.%(ext)s"),
        "quiet": False,
        "concurrent_fragment_downloads": 4,
    }
    with ydl(opts) as y:
        for r in todo:
            # safety: re-check license at download time
            try:
                if verify_cc(r["video_id"]) is None:
                    print(f"  skip {r['video_id']}: no longer CC")
                    continue
                y.download([r["url"]])
            except Exception as ex:
                print(f"  ! {r['video_id']}: {ex}")


# ---------------------------------------------------------------- extract

def extract_scene_frames(video: Path, outdir: Path, scene_thr: float, max_fps: float):
    """ffmpeg scene-change extraction; returns list of (frame_path, pts_time)."""
    outdir.mkdir(parents=True, exist_ok=True)
    pattern = str(outdir / "f_%05d.jpg")
    vf = f"select='gt(scene,{scene_thr})',fps={max_fps},showinfo"
    # fps after select caps burst scenes; showinfo logs pts_time per kept frame
    cmd = ["ffmpeg", "-hide_banner", "-y", "-i", str(video),
           "-vf", vf, "-vsync", "vfr", "-q:v", "2", pattern]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    times = [float(m) for m in re.findall(r"pts_time:([0-9.]+)", proc.stderr)]
    frames = sorted(outdir.glob("f_*.jpg"))
    return list(zip(frames, times[: len(frames)]))


def blur_score(path: Path) -> float:
    import cv2
    img = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if img is None:
        return 0.0
    return cv2.Laplacian(img, cv2.CV_64F).var()


def ahash(path: Path) -> int:
    from PIL import Image
    img = Image.open(path).convert("L").resize((8, 8))
    px = list(img.getdata())
    avg = sum(px) / 64
    return sum(1 << i for i, p in enumerate(px) if p > avg)


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def cmd_extract(args):
    data = Path(args.data)
    fdir = data / "frames"
    manifest = data / "manifest.jsonl"
    recs = {r["video_id"]: r for r in jsonl_read(data / "videos.jsonl")}
    done = {m["video_id"] for m in jsonl_read(manifest)}

    for video in sorted((data / "videos").glob("*")):
        vid = video.stem
        if vid in done or vid not in recs:
            continue
        rec = recs[vid]
        print(f"extracting {vid} ({rec['keyword']})")
        tmp = fdir / vid
        pairs = extract_scene_frames(video, tmp, args.scene, args.max_fps)
        kept_hashes: list[int] = []
        kept = 0
        for frame, ts in pairs:
            if kept >= args.max_frames_per_video:
                frame.unlink()
                continue
            b = blur_score(frame)
            if b < args.min_blur:
                frame.unlink()
                continue
            h = ahash(frame)
            if any(hamming(h, k) <= args.dedup_dist for k in kept_hashes):
                frame.unlink()
                continue
            kept_hashes.append(h)
            final = fdir / f"{vid}_{int(ts):06d}.jpg"
            frame.rename(final)
            kept += 1
            jsonl_append(manifest, {
                "frame": str(final.relative_to(data)),
                "video_id": vid,
                "video_url": rec["url"],
                "video_title": rec["title"],
                "channel": rec["channel"],
                "channel_url": rec["channel_url"],
                "license": rec["license"],
                "timestamp_s": round(ts, 2),
                "keyword": rec["keyword"],
                "category": rec["category"],
                "blur_score": round(b, 1),
            })
        # clean temp dir
        for leftover in tmp.glob("*"):
            leftover.unlink()
        tmp.rmdir()
        print(f"  kept {kept} frames")
    print(f"done -> {manifest}")


# ---------------------------------------------------------------- stats

def cmd_stats(args):
    data = Path(args.data)
    vids = jsonl_read(data / "videos.jsonl")
    frames = jsonl_read(data / "manifest.jsonl")
    by_cat_v, by_cat_f = {}, {}
    for r in vids:
        by_cat_v[r["category"]] = by_cat_v.get(r["category"], 0) + 1
    for m in frames:
        by_cat_f[m["category"]] = by_cat_f.get(m["category"], 0) + 1
    print(f"{'category':<24}{'videos':>8}{'frames':>8}")
    for c in sorted(set(by_cat_v) | set(by_cat_f)):
        print(f"{c:<24}{by_cat_v.get(c, 0):>8}{by_cat_f.get(c, 0):>8}")
    print(f"{'TOTAL':<24}{len(vids):>8}{len(frames):>8}")


# ---------------------------------------------------------------- main

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("search", help="CC-filtered search + license verification")
    s.add_argument("--keywords", default="keywords_ko.json")
    s.add_argument("--data", default="data")
    s.add_argument("--per-keyword", type=int, default=5, help="max accepted videos per keyword")
    s.add_argument("--search-depth", type=int, default=20, help="search results to scan per keyword")
    s.set_defaults(fn=cmd_search)

    d = sub.add_parser("download", help="download verified videos (video-only)")
    d.add_argument("--data", default="data")
    d.add_argument("--height", type=int, default=720)
    d.add_argument("--max-videos", type=int, default=0)
    d.set_defaults(fn=cmd_download)

    e = sub.add_parser("extract", help="scene frames + blur filter + dedup + manifest")
    e.add_argument("--data", default="data")
    e.add_argument("--scene", type=float, default=0.30, help="ffmpeg scene-change threshold")
    e.add_argument("--max-fps", type=float, default=0.2, help="cap: frames/sec after scene select")
    e.add_argument("--min-blur", type=float, default=60.0, help="min Laplacian variance")
    e.add_argument("--dedup-dist", type=int, default=8, help="max aHash hamming distance = duplicate")
    e.add_argument("--max-frames-per-video", type=int, default=20)
    e.set_defaults(fn=cmd_extract)

    t = sub.add_parser("stats", help="per-category progress vs quotas")
    t.add_argument("--data", default="data")
    t.set_defaults(fn=cmd_stats)

    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
