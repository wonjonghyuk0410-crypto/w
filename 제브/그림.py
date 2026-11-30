#!/usr/bin/env python3
"""제브(Jev) 그림 읽기 — 부록_제브_세팅.md 3-4 그대로(공식 images.md · primitives/box.md 확인 11-30).

- 그림이 든 요청마다 머리말 TypeSafe-Danger-Zone-Images: true (빠뜨리면 400)
- 보내기 전 prep(): 바로 세우기(EXIF) → 긴 변 1568 이하 → 짧은 변 280 아래면 키움/흰 여백 → baseline JPEG
- 공식 한도: 가로·세로 각각 280~1568 · 픽셀 78,400~2,458,624 · 한 장 16MiB · 요청 32MiB · 하나라도 거부되면 요청 전체 실패
- Box 는 jev-1.14.0 만 · 답은 0~1 비율(top·bottom = 위에서 높이 비율, left·right = 왼쪽에서 폭 비율) + confidence
- 「Dreamer-ready」(시험용) 기능이라 판이 바뀌면 요청 모양·답이 달라질 수 있다 → 문턱은 내 그림으로 잰 뒤
- 영상·소리·얼굴 알아보기에는 쓰지 않는다 · 사람 얼굴·개인 정보 그림을 대량으로 보내기 전엔 사용자에게 묻는다

시험: .venv/bin/python 제브/그림.py --test   (흰 바탕 400×400 · 가운데 빨간 원 지름 200 → 색 choice + 위치 box)
"""
import argparse
import os
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image as PILImage, ImageDraw, ImageOps
from typesafe_sdk import Box, Choice, Image, Noul, RetryPolicy, TypeSafeClient

MODEL = "jev-1.14.0"
RETRY = RetryPolicy(http_statuses={408, 500, 502, 503, 504})   # 429·529 는 다시 안 보낸다
HDR = {"TypeSafe-Danger-Zone-Images": "true"}


def prep(src_path, out_path):
    """그림을 제브 조건(가로 · 세로 각각 280~1568 · 바로 선 보통 JPEG)에 맞춘다. 돌려줌: (가로, 세로)"""
    img = ImageOps.exif_transpose(PILImage.open(src_path)).convert("RGB")   # 바로 세우기
    img.thumbnail((1568, 1568))                       # 긴 변 1568 이하(비율 유지)
    w, h = img.size
    s = min(280 / min(w, h), 1568 / max(w, h))        # 짧은 변이 280 아래면 키움(긴 변 1568 안에서)
    if s > 1:
        img = img.resize((round(w * s), round(h * s)), PILImage.LANCZOS)
    w, h = img.size
    if w < 280 or h < 280:                            # 그래도 모자라면(아주 가늘고 긴 그림) 흰 여백
        canvas = PILImage.new("RGB", (max(w, 280), max(h, 280)), "white")
        canvas.paste(img, ((canvas.width - w) // 2, (canvas.height - h) // 2))
        img = canvas
    img.save(out_path, "JPEG", quality=90)            # 보통(baseline) JPEG (Pillow 기본 = progressive 아님)
    return img.size


def ask_image(path, questions, field="img", model=MODEL, client=None):
    """그림 한 장 = 요청 하나. questions 안의 `img` 같은 이름이 그림 자리. 돌려줌: (답 dict, 걸린 초)"""
    with tempfile.TemporaryDirectory() as td:
        sent = os.path.join(td, "send.jpg")
        prep(path, sent)
        own = client is None
        c = client or TypeSafeClient(retry=RETRY)
        try:
            t0 = time.time()
            r = c.system_one(model=model, state={field: Image(Path(sent))}, questions=questions, extra_headers=HDR)
            return r.model_dump(mode="json")["answers"], time.time() - t0
        finally:
            if own:
                c.close()


def selftest():
    if not (os.environ.get("TYPESAFE_API_KEY") or "").strip():
        print("열쇠 없음 — 맥 터미널: echo 'export TYPESAFE_API_KEY=\"여기에_열쇠\"' >> ~/.zshrc → 터미널·클로드 코드 새로 켜기")
        sys.exit(2)
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "red_circle.png")
        im = PILImage.new("RGB", (400, 400), "white")
        ImageDraw.Draw(im).ellipse((100, 100, 300, 300), fill=(220, 0, 0))
        im.save(p)
        ans, secs = ask_image(p, {
            "color": Choice(instructions="`img` 가운데 원의 색",
                            criteria={"빨강": "빨간색", "파랑": "파란색", "초록": "초록색", "해당 없음": "원이 없거나 셋 다 아님"}),
            "where": Box(instructions="`img` 에서 빨간 원"),
        })
    c, b = ans["color"], ans["where"]
    box = b.get("box") or {}
    print(f"색: {c.get('choice')} · 확률 {c.get('probabilities')}")
    print(f"위치: 위 {box.get('top')} · 아래 {box.get('bottom')} · 왼 {box.get('left')} · 오른 {box.get('right')} · 확신 {b.get('confidence')}")
    print(f"걸린 시간 {secs:.2f}초")
    ok = c.get("choice") == "빨강" and all(abs((box.get(k) or 9) - v) <= 0.05 for k, v in
                                          (("top", .25), ("bottom", .75), ("left", .25), ("right", .75)))
    print("판정:", "통과" if ok else "어긋남(문장은 고치지 않고 그대로 보고)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    if ap.parse_args().test:
        selftest()
    else:
        ap.print_help()
