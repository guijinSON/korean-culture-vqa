# Frame QC Report — visual inspection (2026-06-12)

## UPDATE 2: definitive per-frame review (final)

After the multi-pass cleanup below, a **definitive review viewed every remaining frame individually** (79 contact sheets covering all 942 frames, every tile judged). Removed **113 more frames**: thumbnail/title text cards, graphic collages, CAD/software screenshots, presentation slides, cartoons/illustrations, broadcast-graphic frames (KBSN news overlays — also a CC-mislabel risk), Subscribe cards, and frames with identifiable faces (incl. mukbang closeups, vlogger faces, posed group photos, and children).

**Final corpus: 829 clean frames from 322 videos** (1280×720; all CC-BY with full attribution in `frames_manifest.jsonl`). Cumulative rejected: 943 frames in `frames_rejected/`.

Final per-category frame counts: food_cooking 139, regional_food 92, markets 76, heritage_sites 75, performing_arts 51, festivals_regional 49, islands_coast 46, agriculture_seasons 44, architecture_housing 42, holidays_seasonal 41, crafts 39, rites_of_passage 34, clothing 25, games_sports 23, religion_folk_belief 22, daily_modern_life 18, language_signage 13.

Kept on purpose: ceremony/performance wide shots where faces are small, masked/costumed performers, hands-only work scenes, people from behind, distant crowds, calligraphy strokes (content), and informational caption bands over real footage. Note for QA authoring: many kept frames carry captions naming the dish/place — design questions the caption doesn't answer.

## UPDATE 1: full-corpus manual review

Every one of the 1,755 frames was visually reviewed (71 contact sheets ordered by face-detector score), followed by a second pass re-examining all 264 kept frames the face detector had flagged (larger tiles), and a third pass viewing the 16 highest-scoring survivors at full size. Removed **812 frames** total (faces, text/thumbnail cards, logos, cartoons) → `frames_rejected/`. Kept: cultural scenes where people appear small/masked/from behind (performances, festivals, markets, work scenes); removed: talking heads, selfies, mukbang faces, subscribe cards, title cards. The per-category usability estimates below describe the pre-cleanup corpus and are retained for reference.

**Corpus**: 1,755 frames (1280×720, 4 at 640×480) from 474 CC-BY videos, 3–4 frames/video (poster + 25/50/75% positions). 17 near-solid/black frames auto-rejected → `frames_rejected/`. No video files stored; frames came from YouTube's CDN frame thumbnails.

**Method**: stratified visual inspection of 272 frames (16 random per category, contact sheets), judged on question-makeability: shows identifiable Korean cultural content, not answer-leaking text, not a talking head.

## Per-category usability (sampled estimate)

| Category | Usable | Notes |
|---|---|---|
| performing_arts | ~70% | Excellent: 탈춤·부채춤·줄타기·해금 frames are textbook VQA material |
| agriculture_seasons | ~63% | 고추 말리기, 곶감, 콤바인, 찻잎 — strong object/activity frames |
| architecture_housing | ~63% | 아궁이, 문살, 기와 작업, 돌담 — good; some CAD/diagram frames |
| clothing | ~63% | 저고리 제작 과정, 색동 원단 — strong; some interview frames |
| heritage_sites | ~56% | 석탑, 사찰 내부, 한옥 — good; poster frames often text-heavy |
| food_cooking | ~56% | 약과, 떡, 막걸리 closeups excellent; recipe-text cards weak |
| markets | ~56% | 시장 좌판, 해산물, 길거리음식 — good; mukbang faces weak |
| festivals_regional | ~56% | 농악, 소싸움, 유등 — good; news/poster frames weak |
| rites_of_passage | ~56% | 돌상, 전통혼례, 꽃상여, 제사음식 — usable |
| religion_folk_belief | ~47% | 굿 장면, 연등, 고사상 strong; lecture/talk frames weak |
| islands_coast | ~44% | 경관 좋음; vlog 얼굴 프레임 많음 |
| holidays_seasonal | ~40% | 지방쓰기, 차례 재현 good; 설명형 영상 많음 |
| regional_food | ~38% | dish closeups excellent but mukbang face frames dominate |
| games_sports | ~56% | 연, 국궁, 씨름, 태권도 good; variety captions weak |
| language_signage | ~31% | 서예/캘리 frames excellent; 사투리 videos are talk-format (frames poor) |
| daily_modern_life | ~30% | 한강라면, 군고구마 iconic; vlog selfie frames dominate |
| crafts | ~56% | 도자기 물레, 도롱이, 염색 — strong |

**Overall: ~50% of frames are directly question-makeable → estimated ~850–950 usable frames.**

## Patterns for QA authoring

1. **Position matters**: `poster` (p0) frames are often thumbnail-style (big text, faces, collages). 25/50/75% frames are cleaner. Prefer p1–p3.
2. **Answer leakage**: many frames contain Korean captions naming the dish/place — either crop, or design questions the caption doesn't answer (e.g., "이 음식을 먹는 명절은?" not "이 음식의 이름은?").
3. **Weak genres**: mukbang, radio/talk, vlogs → talking heads. Filter by channel or accept low yield in regional_food / daily_modern_life / language_signage.
4. **Faces**: many frames contain identifiable people (vloggers consented by uploading their own CC video, but bystanders/children appear). Run face blur or per-frame review before release; frames with `review_flag` in the manifest need a second look.
5. To reach equal usable counts per category, collect more videos for daily_modern_life, language_signage, regional_food, or extract additional frames (sd1–3 fallbacks, storyboard tiles) from the strong videos in those categories.

## Files

- `data/frames/` — **829 final JPGs**, named `{video_id}_p{0-3}.jpg`
- `data/frames_manifest.jsonl` — one record per kept frame: path, position, size, full video attribution (URL, channel, CC license), keyword, category, review_flag
- `data/frames_rejected/` — 943 rejected frames (auto + manual passes), preserved for audit
- `data/videos.jsonl` — source video manifest (513 records, incl. 37 excluded-from-extraction)
