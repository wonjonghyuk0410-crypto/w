# Experience Library — `thumbnail`

Entries: 3

## jp-person-rethumb-1130 (2026-11-30 23:52)
- **Cue:** Japanese-person then/now thumbnail with an official white-background studio photo (or any 'too pale' complaint)
- **Lesson:** Measure skin Lab on the face (L* 38-82, C* >=14). A single global curve (gamma 1.8-2.0, white point 0.88) fixes pale photos only when the skin has hue (b*>0); if skin is near-neutral (C*~5) no curve reaches C*14 — switch to a colored-background press photo instead of boosting saturation. Size faces to the Takada v006 eye distance 178.5px ±3%, max upscale 1.15x (user exception allowed only on explicit request).
- **Evidence:** Seiko official photo skin L*87.6 C*5.0 → curve only C*7.4 (rejected 'pale'); Misato TFT photo L*90 C*16.6 → gamma1.8×0.88 L*75.9 C*24.3 thumbface PASS; Daily press photo at 1.149x kept brows/lashes sharp (edge var 414 vs Takada 385).

## mariah-gc-pro-20261130 (2026-11-30 23:31)
- **Cue:** Creating Ground C documentary/contrast YouTube thumbnails with two-era portraits
- **Lesson:** Use wide blocky ArchivoBlack for 2-line punch copy (<=16 chars/line) instead of squished Anton, keep 2-tone palette (white + red-orange gradient), enforce full-width vignette gradients (avoid fixed-px box edge seams), ensure high-res B&W source (old_1999 1500px vs upscaled 554px), and darken bottom 1/3 <= 0.20 while preserving unmodified hero face pixels.
- **Evidence:** mariah_gc_pro.jpg: thumbface PASS (DeltaE 4.6, face_h 37%, clipped 0%), facesharp lapvar 8572.8 (vs Claude 5829.5), bottom1/3 luma 0.184 (vs Claude 0.334).

## mariah-thumb-gc-v004 (2026-11-30 23:58)
- **Cue:** 원본 사진에 여러 사람이 있는 상태에서 thumbface(--orig) 로 얼굴 색을 비교할 때
- **Lesson:** 검사기가 원본 쪽에서 다른 얼굴(산타 수염)을 잡아 ΔE FAIL 이 남 → --orig 에 주인공만 잘라 넣은 원본을 준다 · 누끼(cutout/lift)도 여러 사람·물건을 같이 들어올리니 주인공 쪽만 마스크로 자르고 잘린 단면은 화면 끝이나 어두운 글자 자리에 둔다
- **Evidence:** 머라이어 썸네일 v003: 원본 그대로 ΔE 23.6 FAIL(v002 도 21.7) → 주인공만 자른 원본 ΔE 5.1/4.5 PASS · v003 머리카락 잘림 → v004 머리 높이만 x 2384 까지 살려 오른쪽 여백 42px
