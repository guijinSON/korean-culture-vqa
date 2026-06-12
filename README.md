# Korean Culture Image-Text QA Benchmark

An image–text QA (VQA) benchmark on Korean culture, built from Creative Commons (CC-BY) YouTube video frames.

## Dataset

- `data/frames/` — **829 manually-reviewed frames** (1280×720 JPG) from **322 CC-BY videos**, 17 cultural categories (food, heritage sites, festivals, crafts, performing arts, …). Every frame was individually inspected: thumbnails/title cards, broken frames, and frames with identifiable faces were removed (see `data/QC_REPORT.md`).
- `data/frames_manifest.jsonl` — one record per frame: position, size, full attribution (video URL, title, channel, license), keyword, category.
- `data/videos.jsonl` — source-video metadata (513 CC-verified candidates).
- `ATTRIBUTION.md` — human-readable list of all 322 source videos (CC-BY attribution).
- `annotator.html` — QA authoring tool: one frame at a time in 3 groups (#1–300 / #301–601 / #602–829), pass/reject buttons, free-text question–answer pairs, JSONL export. Progress autosaves to localStorage.
- `frame_browser.html` — gallery browser with search/filter and per-frame candidate questions.

## Annotation Guide (for annotators) — 어노테이터 안내

QA 작성은 `annotator.html`로 합니다. 아래 순서대로 진행해 주세요.

### 1. 시작하기

1. 이 저장소를 통째로 받습니다: `git clone https://github.com/guijinSON/korean-culture-vqa.git` (또는 GitHub의 Code → Download ZIP). 이미지가 상대경로로 연결되므로 **`annotator.html`은 저장소 폴더 안에 그대로 둔 채** 열어야 합니다.
2. `annotator.html`을 더블클릭해 브라우저(Chrome 권장)로 엽니다.
3. 배정받은 그룹을 선택합니다 — **그룹 1: #1–300 · 그룹 2: #301–601 · 그룹 3: #602–829**. 그룹은 담당자가 지정해 줍니다.

### 2. 화면당 작업 (이미지 1장씩, 순서 고정)

각 화면에는 이미지, 원본 영상 링크, 메타데이터(카테고리·키워드), 후보 질문 칩이 표시됩니다.

1. **판정**: 이미지가 문제로 쓸 만하면 **✓ 통과(K)**, 아니면 **✕ 제외(X)**. 제외 기준: 같은 영상의 거의 동일한 장면이 이미 통과됨(중복), 무엇인지 알아볼 수 없는 화면, 한국 문화 요소가 없는 장면, 자막이 답을 그대로 노출해서 우회 질문도 불가능한 경우. 제외를 누르면 자동으로 다음 장으로 넘어갑니다.
2. **질문–답변 작성** (통과한 이미지만): 질문칸·답변칸에 직접 입력합니다. 후보 질문 칩을 누르면 질문칸에 채워지니 수정해서 써도 됩니다. **＋ 질문 추가**로 한 이미지에 여러 쌍을 달 수 있습니다 (1–3쌍 권장).
3. **저장하고 다음 →** (또는 ⌘/Ctrl+Enter)을 눌러 저장합니다.

### 3. 질문 품질 기준 (전부 충족해야 함)

1. **이미지 의존** — 이미지를 보지 않으면 답할 수 없어야 합니다. 질문만 보고 답이 나오면 다시 쓰세요.
2. **문화 특정** — 한국 문화 지식을 묻는 질문이어야 합니다. "그릇이 무슨 색인가?" 같은 일반 시각 질문은 탈락.
3. **자기완결** — 한 장의 이미지만으로 답이 나와야 합니다. 영상 맥락·소리가 필요하면 안 됩니다.
4. **답 유일** — 정답이 하나로 방어 가능해야 합니다.
5. **자막 주의** — 프레임 안 자막(예: 음식 이름)이 답을 노출하면, 자막이 답하지 않는 질문으로 바꾸세요 (예: "이 음식의 이름은?" 대신 "이 음식을 먹는 명절은?").

### 4. 저장·제출 (중요)

- 진행 상황은 **사용 중인 브라우저에 자동 저장**됩니다(localStorage). 같은 컴퓨터·같은 브라우저로 열면 이어서 작업됩니다. **브라우저 데이터(방문 기록/사이트 데이터)를 지우면 작업이 사라지니 주의.**
- 세션을 마칠 때마다 상단 **"그룹 내보내기"**를 눌러 `qa_groupN.jsonl`을 백업하세요 (다운로드 폴더에 저장됨).
- 그룹을 끝내면(진행바 100%) 마지막으로 내보낸 `qa_groupN.jsonl` 파일을 담당자에게 제출합니다.
- 단축키: `K` 통과 · `X` 제외 · `⌘/Ctrl+Enter` 저장+다음 · `←`/`→` 이동 · "미작업으로 ➻" 버튼으로 빈 항목 바로가기.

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
