# Korean Culture Image-Text QA Benchmark

An image–text QA (VQA) benchmark on Korean culture, built from Creative Commons (CC-BY) YouTube video frames.

## Dataset

- `data/frames/` — **829 manually-reviewed frames** (1280×720 JPG) from **322 CC-BY videos**, 17 cultural categories (food, heritage sites, festivals, crafts, performing arts, …). Every frame was individually inspected: thumbnails/title cards, broken frames, and frames with identifiable faces were removed (see `data/QC_REPORT.md`).
- `data/frames_manifest.jsonl` — one record per frame: position, size, full attribution (video URL, title, channel, license), keyword, category.
- `data/videos.jsonl` — source-video metadata (513 CC-verified candidates).
- `ATTRIBUTION.md` — human-readable list of all 322 source videos (CC-BY attribution).
- `annotator.html` — QA authoring tool: one frame at a time in 3 groups (#1–300 / #301–601 / #602–829), pass/reject buttons, free-text question–answer pairs, JSONL export. Progress autosaves to localStorage.
- `frame_browser.html` — gallery browser with search/filter and per-frame candidate questions.

## License

- **Images** (`data/frames/`): derived from YouTube videos published under **CC BY 3.0** — reuse allowed **with attribution**. Attribution for every frame ships in `frames_manifest.jsonl` and `ATTRIBUTION.md`; keep both with any redistribution.
- **Code & annotations** (pipeline, HTML tools, QA files): choose your own license (e.g. MIT for code, CC BY 4.0 for annotations).

---

# Frame Harvesting Pipeline

Harvests Creative Commons (CC-BY) frames from YouTube as image sources for a Korean-culture VQA benchmark. No YouTube API key needed — yt-dlp only.

## Setup

```bash
pip install yt-dlp opencv-python-headless pillow
# ffmpeg required: brew install ffmpeg  (macOS) / apt install ffmpeg (Linux)
```

## Usage

```bash
# 1. Search CC-filtered YouTube + verify license per video
python pipeline.py search --per-keyword 5 --search-depth 20

# 2. Download verified videos (video-only, 480p, license re-checked)
python pipeline.py download --max-videos 50

# 3. Extract scene-change frames, drop blurry/duplicate frames, write manifest
python pipeline.py extract

# Progress vs quotas
python pipeline.py stats
```

Output layout:

```
data/
  videos.jsonl     # CC-verified candidates with full attribution metadata
  videos/          # downloaded .mp4 (video-only)
  frames/          # {video_id}_{timestamp}.jpg
  manifest.jsonl   # one record per frame: attribution + timestamp + keyword/category
```

## License safety (read this)

- Acceptance standard per video: license verified Creative Commons (at search time **and** re-checked at download time), source resolution **>480p** (`max_height` recorded in metadata), duration 90s–45min (no shorts/livestreams). Downloads are capped at 720p video-only.
- Search uses YouTube's Creative Commons filter, **and** every video's metadata `license` field is verified to contain "Creative Commons". YouTube CC videos are **CC-BY 3.0**: reuse and redistribution allowed **with attribution**.
- Attribution is captured per frame in `manifest.jsonl` (video URL, title, channel, license). Ship this file with the benchmark.
- CC-BY only covers content the uploader owns. Manually spot-check for mislabeled videos containing third-party material (broadcast TV, K-pop MVs, movie clips) and **drop any frame showing copyrighted media playing on a screen**.
- Privacy: blur or drop frames with prominent identifiable faces of bystanders (PIPA). Consider adding a face-detection pass before release.

## Tuning

| Flag | Default | Effect |
|---|---|---|
| `--per-keyword` | 5 | accepted videos per keyword (CC pool is small; raise `--search-depth` first) |
| `--scene` | 0.30 | lower = more frames per video |
| `--min-blur` | 60 | Laplacian variance threshold; raise to be stricter |
| `--dedup-dist` | 8 | aHash hamming distance treated as duplicate |
| `--max-frames-per-video` | 20 | caps per-video dominance in the dataset |

Expect a low yield: only ~1–5% of search results are CC, and filters drop more. The keyword pool (`keywords_ko.json`, ~780 keywords across 17 categories × suffix variants — incl. regional foods, festivals, markets, heritage sites, islands, dialects) is sized for this. Quotas per category prevent food/vlog skew — check `stats` and add keywords to under-filled categories rather than raising `--per-keyword`.

## QA authoring guidelines

Suggested QA record schema (`qa.jsonl`):

```json
{
  "qa_id": "food_cooking_000123",
  "frame": "frames/AbCdEf_000312.jpg",
  "question": "사진 속 사람들이 절이고 있는 채소로 만드는 전통 음식은 무엇인가?",
  "answer": "김치(김장)",
  "distractors": ["장아찌", "겉절이", "동치미"],
  "category": "food_cooking",
  "requires_image": true,
  "cultural_knowledge": true
}
```

Quality bar for every QA pair:

1. **Image-dependent** — unanswerable without looking at the frame. Test: give the question alone to a model; if it answers correctly, rewrite.
2. **Culture-specific** — tests Korean cultural knowledge, not generic vision ("그릇이 무슨 색인가?" fails this).
3. **Self-contained** — answerable from the single frame; no video context, no audio, no burned-in subtitles leaking the answer (drop such frames).
4. **Unambiguous** — one defensible answer; for multiple choice, distractors plausible to a non-expert.

Contamination check before release: hold out a slice, and verify models can't answer from question text alone (text-only ablation).
