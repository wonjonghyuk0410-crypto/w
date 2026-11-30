# Experience Library — `video`

Entries: 6

## jesus-map-pro-20261130 (2026-11-30 23:31)
- **Cue:** Scaffolding Hyperframes + Earth/Map pro explainer videos cleanly without interactive CLI stalls
- **Lesson:** Scaffold Hyperframes non-interactively using 'npx hyperframes@latest init --example blank --non-interactive --skip-skills'; pair earth-flyin + map-animation + explainer-board-system + sound-effects instead of static slides; note ElevenLabs key currently past_due (401) so verify TTS engine before batching.
- **Evidence:** 101s pro skill-stack documentary pilot rendered cleanly via Hyperframes headless Chromium/FFmpeg without hang; static slide pilot was rejected by user.

## mariah-v011-badge-hide (2026-11-30 23:58)
- **Cue:** PersonaFAX 롱폼에서 보드·글 카드·지도 위 왼쪽 위 배지를 숨기거나 그래픽 위 일부만 고칠 때
- **Lesson:** 엔진(render_ns)은 그래픽 원본을 약 1.04배 키워 놓으므로 원본 gfx 프레임을 덮으면 어긋남 → 그 컷만 같은 엔진으로 배지 없이(longform_badge.draw 를 빈 그림으로) 따로 캐시 폴더에 다시 그리고, 완성본 위에 배지 상자(짝수 크기 · 가장자리 24px 흐림 · 앞뒤 0.3초 알파 페이드 · 붙은 그래픽끼리는 페이드 없이)만 덮는다 · yuva420p 는 짝수 크기만
- **Evidence:** 머라이어 v011: 깨끗한 컷 ↔ v010 배지 밖 차 0.87 · 원본 gfx 덮기는 차 15~22 · 그래픽 21구간 0.5초 표본 296장 배지 0 · 699px 상자는 alphamerge 크기 어긋남으로 실패

## mariah-v011-splice (2026-11-30 23:58)
- **Cue:** 완성본을 통째로 다시 인코딩(덮기·필터)한 뒤 splice_fix 로 올림본만 부분 교체하려 할 때
- **Lesson:** 완성본 전체를 한 번 다시 인코딩하면 그래픽 밖 덩어리도 잡음 차이로 잡혀 splice 가 「통째로 권함」에서 멈춤 → 처음부터 upload_hevc_closed.sh 통째 인코딩으로 가거나, 바뀐 구간만 원본 스트림에서 잘라 덮어야 부분 교체가 됨
- **Evidence:** 머라이어 v011: 다시 인코딩 29곳 224초 · 부분 33분 > 통째 26분 · 통째 HEVC 26분(23:15→23:41)

## saga-boards-15s-1130 (2026-11-30 23:53)
- **Cue:** Decline-channel 3D number boards (CLIP) placed on narration lines
- **Lesson:** Put on a board only the numbers spoken within 15 s of the board's cut start (first column within 1.5 s); move earlier/later numbers to small chips on non-BY-SA photos/flights. Never place text on CC BY-SA photos; put chips on GSI aerials, own flights, CC BY/CC0 photos.
- **Evidence:** Saga v001 plan: s04 board would have run 41 s; after trimming items all 11 boards 5.0-14.0 s, plan_check 'BY-SA 위 글자 0', make.py problems 0, 183 cuts avg 7.0 s.

## singapore-1965-doc-20261130 (2026-12-01 00:02)
- **Cue:** Producing 2-3 min English geography + person reversal documentaries in Hyperframes 0.10.2 with vk_tts
- **Lesson:** When flyin3 world imagery stalls waiting on remote tiles, replace Scene 2 with deterministic Natural Earth Canvas orthographic 3D globe + SEA Mercator map baked into geo_data.js; skip Pretendard-Black.ttf (>2MB inline cap) on English films; synthesize per-beat WAV via vk_tts_locked.sh Charon Narration + Mixkit silent_descent BGM + CC0 SFX mixed with 2-pass loudnorm to -14 LUFS.
- **Evidence:** singapore_1965_doc_en.mp4: 1920x1080@30fps, 169.96s, 45.9MB, -14.06 LUFS / -1.34 TP; 0 lint errors; 8/8 clean keyframes; thumbface PASS (DeltaE 0.7).

## tool-copy-paths-1130 (2026-11-30 23:53)
- **Cue:** Copying another episode's tools/ folder (decline/longform pipelines) to start a new episode
- **Lesson:** Before running anything, grep the copied tools for the old episode slug and hardcoded absolute paths (lo.py, rlib.py, plan.py, final.py, deliver_txt.py, resplit_caps.py) and episode-specific constants (qgap_fix QS question text, bs_ja wav_duration, flight_gen SPEC, plan_check fly-in labels); confirm 0 matches, then run.
- **Evidence:** Saga 11/30: resplit_caps.py had P = yamaguchi timeline.json and rewrote it (content unchanged only because '나눔 0'); after sed + grep 0 the Saga chain built a 1234.4s timeline with 443 captions.
