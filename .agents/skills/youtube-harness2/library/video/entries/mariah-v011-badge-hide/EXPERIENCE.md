# Experience: mariah-v011-badge-hide

- **Task:** mariah-v011-badge-hide
- **Domain:** video
- **Updated:** 2026-11-30 23:58
- **Cue:** PersonaFAX 롱폼에서 보드·글 카드·지도 위 왼쪽 위 배지를 숨기거나 그래픽 위 일부만 고칠 때
- **Lesson:** 엔진(render_ns)은 그래픽 원본을 약 1.04배 키워 놓으므로 원본 gfx 프레임을 덮으면 어긋남 → 그 컷만 같은 엔진으로 배지 없이(longform_badge.draw 를 빈 그림으로) 따로 캐시 폴더에 다시 그리고, 완성본 위에 배지 상자(짝수 크기 · 가장자리 24px 흐림 · 앞뒤 0.3초 알파 페이드 · 붙은 그래픽끼리는 페이드 없이)만 덮는다 · yuva420p 는 짝수 크기만
- **Evidence:** 머라이어 v011: 깨끗한 컷 ↔ v010 배지 밖 차 0.87 · 원본 gfx 덮기는 차 15~22 · 그래픽 21구간 0.5초 표본 296장 배지 0 · 699px 상자는 alphamerge 크기 어긋남으로 실패
- **Winner:** 엔진 다시 그림 + 부분 덮기
