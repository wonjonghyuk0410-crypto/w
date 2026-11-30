# Experience: mariah-v011-splice

- **Task:** mariah-v011-splice
- **Domain:** video
- **Updated:** 2026-11-30 23:58
- **Cue:** 완성본을 통째로 다시 인코딩(덮기·필터)한 뒤 splice_fix 로 올림본만 부분 교체하려 할 때
- **Lesson:** 완성본 전체를 한 번 다시 인코딩하면 그래픽 밖 덩어리도 잡음 차이로 잡혀 splice 가 「통째로 권함」에서 멈춤 → 처음부터 upload_hevc_closed.sh 통째 인코딩으로 가거나, 바뀐 구간만 원본 스트림에서 잘라 덮어야 부분 교체가 됨
- **Evidence:** 머라이어 v011: 다시 인코딩 29곳 224초 · 부분 33분 > 통째 26분 · 통째 HEVC 26분(23:15→23:41)
