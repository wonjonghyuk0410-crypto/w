#!/usr/bin/env python3
"""볼케이노킷 검색 + 제브 판정 — 볼케이노킷(크롬 확장 · 로그인된 크롬 · 열쇠 없음)이 찾고, 제브가 결과마다 «쓸모 있나»를 판정한다.

실행(.venv 파이썬으로):
  .venv/bin/python 제브/서치.py --engine google  --topic "찾는 것" --query "검색어" [--query …] [--limit 10]
  .venv/bin/python 제브/서치.py --engine youtube --topic "…" --query "…"
  .venv/bin/python 제브/서치.py --engine images  --topic "…" --query "…" [--limit 30]
  .venv/bin/python 제브/서치.py --engine research --topic "…" --query "…"      (구글 검색 + 위 5쪽 본문 발췌)
  --no-jev  : 판정 없이 검색 결과만(열쇠 없을 때도 됨)
  --out x.jsonl : 결과 전부(답·점수 포함) 저장 · 화면엔 점수 순 위 --top 개

규칙(CLAUDE.md 제브 규칙 그대로)
- 찾기 = 볼케이노킷 /tabless (google_search · google_images · youtube_innertube search · research) · 검색어 하나에 한 번만 부름(확장 안에서 간격을 둠 · 되풀이 X)
- 판정 = 제브 jev-1.14.0 · 결과 하나 = 요청 하나 · 그 결과의 질문은 한 요청에 · 동시 8 · 429·529 한 번이면 새 요청 멈춤
- 점수·조회수 셈·정렬은 코드 · 버리는 문턱은 아직 없음(우리 자료로 재기 전엔 줄 세우기만 · --min 은 잰 뒤에)
- 그림 질문 문장은 볼케이노 실행기 jev_photo.py 에서 정답지로 잰 것 그대로(바꾸면 다시 잰다)
"""
import argparse
import io
import json
import os
import re
import sys
import tempfile
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

VK = "http://127.0.0.1:8777/tabless"
MODEL = "jev-1.14.0"
PAR = 8
IMG_MAX_B = 16 * 1024 * 1024

TEXT_Q = {
    "relevant": ("noul", "`result` 는 `topic` 을 찾는 데 바로 쓸 수 있는 검색 결과다."),
    "is_ad": ("noul", "`result` 는 광고·쇼핑·홍보 페이지다."),
    "kind": ("choice", "`result` 의 출처 종류", {
        "공식·1차 자료": "기관·본인·회사가 직접 낸 자료", "보도·언론": "신문·방송·통신사 기사",
        "커뮤니티·후기": "게시판·댓글·개인 후기", "백과·정리": "위키·정리 글", "영상": "동영상 페이지",
        "쇼핑·광고": "판매·홍보", "해당 없음": "위 어느 것도 아니다"}),
}
# 볼케이노 실행기 jev_photo.py 의 QUESTIONS 와 글자 그대로(그쪽 정답지 555장·589장으로 잰 문장)
IMG_Q = {
    "relevant": "Could `photo` naturally be used as a background or reference image in a video about the topic in `topic`? "
                "Showing only part of the topic (an object, place or person related to it) counts as yes.",
    "logo": "Is `photo` a logo, icon, or advertising banner rather than a photograph?",
    "screenshot": "Is `photo` a screenshot of an app, website, or software interface?",
    "bigtext": "Does text cover more than about a quarter of the area of `photo`? Small or background text such as signs, banners, "
               "slides behind a speaker, labels or captions counts as no.",
    "watermark": "Does `photo` have a large or central watermark, or a stock-photo preview watermark (Shutterstock, Getty, iStock, "
                 "Adobe Stock, PREVIEW, SAMPLE, repeated translucent logos)? A small watermark in a corner does not count.",
}
IMG_REJECT = ("logo", "screenshot", "bigtext", "watermark")


def vk(op, args, timeout_s=60):
    body = json.dumps({"op": op, "args": args, "timeout_s": timeout_s}).encode()
    req = urllib.request.Request(VK, body, {"Content-Type": "application/json"})
    d = json.load(urllib.request.urlopen(req, timeout=timeout_s + 15))
    if not d.get("ok"):
        raise RuntimeError(f"볼케이노킷 {op} 실패: {d.get('err')}")
    return d.get("v") or {}


def views_num(s):
    """「조회수 168만회」「1.1천회」「12,345 views」 → 정수(셈은 코드)."""
    if not s:
        return None
    t = str(s).replace(",", "")
    m = re.search(r"([\d.]+)\s*(억|만|천|[KMB])?", t, re.I)
    if not m:
        return None
    n = float(m.group(1))
    mul = {"억": 1e8, "만": 1e4, "천": 1e3, "k": 1e3, "m": 1e6, "b": 1e9}.get((m.group(2) or "").lower(), 1)
    return int(n * mul)


def collect(engine, query, limit, hl):
    if engine == "google":
        v = vk("google_search", {"query": query, "limit": limit, "hl": hl})
        return [{"q": query, "title": r.get("title", ""), "url": r.get("url", ""), "snippet": r.get("snippet", "")}
                for r in v.get("results") or []]
    if engine == "research":
        v = vk("research", {"query": query, "limit": limit, "hl": hl, "top_n": 5}, timeout_s=120)
        rows = v.get("summaries") or v.get("results") or []
        return [{"q": query, "title": r.get("title", ""), "url": r.get("url", ""),
                 "snippet": (r.get("excerpt") or r.get("summary") or r.get("snippet") or "")[:4000]} for r in rows]
    if engine == "youtube":
        v = vk("youtube_innertube", {"sub_op": "search", "query": query, "limit": limit})
        return [{"q": query, "title": r.get("title", ""), "url": f"https://www.youtube.com/watch?v={r.get('video_id')}",
                 "video_id": r.get("video_id"), "views": views_num(r.get("views")), "kind_yt": r.get("kind")}
                for r in v.get("videos") or []]
    if engine == "images":
        v = vk("google_images", {"query": query, "limit": limit, "hl": hl, "gl": "kr" if hl == "ko" else "us"})
        return [{"q": query, "url": r.get("url"), "domain": r.get("domain"), "w": r.get("width"), "h": r.get("height")}
                for r in v.get("images") or [] if r.get("url")]
    raise SystemExit(f"모르는 엔진 {engine}")


def fetch_image(url, out_path):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    data = urllib.request.urlopen(req, timeout=15).read(IMG_MAX_B + 1)
    if len(data) > IMG_MAX_B:
        raise ValueError("16MiB 넘음")
    from PIL import Image as PILImage
    PILImage.open(io.BytesIO(data)).verify()          # 그림이 맞는지
    Path(out_path).write_bytes(data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", required=True, choices=["google", "youtube", "images", "research"])
    ap.add_argument("--query", action="append", required=True)
    ap.add_argument("--topic", required=True, help="무엇을 찾는지(판정 기준)")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--hl", default="ko")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--out")
    ap.add_argument("--no-jev", action="store_true")
    a = ap.parse_args()

    t0 = time.time()
    rows = []
    for q in a.query:                                  # 검색어 하나에 한 번(확장이 간격을 둠)
        try:
            got = collect(a.engine, q, a.limit, a.hl)
        except Exception as e:
            print(f"검색 실패 «{q}»: {e}")
            continue
        print(f"볼케이노킷 {a.engine} «{q}» → {len(got)}건")
        rows += got
    seen, uniq = set(), []
    for r in rows:                                     # 같은 주소는 한 번만(코드)
        if r["url"] not in seen:
            seen.add(r["url"])
            uniq.append(r)
    rows = uniq
    t_search = time.time() - t0

    refusal = []
    if not a.no_jev and rows:
        if not (os.environ.get("TYPESAFE_API_KEY") or "").strip():
            print("제브 열쇠 없음 → 검색 결과만 보여 줍니다(--no-jev 와 같음). 열쇠: echo 'export TYPESAFE_API_KEY=\"여기에_열쇠\"' >> ~/.zshrc → 터미널·클로드 코드 새로 켜기")
        else:
            from typesafe_sdk import (Choice, Image, Noul, RetryPolicy, TypeSafeAPIError, TypeSafeClient,
                                      TypeSafeRateLimitError)
            import 그림
            retry = RetryPolicy(http_statuses={408, 500, 502, 503, 504})   # 429·529 다시 안 보냄
            stop = threading.Event()
            local = threading.local()
            tq = {}
            for k, spec in TEXT_Q.items():
                tq[k] = Noul(instructions=spec[1]) if spec[0] == "noul" else Choice(instructions=spec[1], criteria=spec[2])
            if a.engine == "youtube":
                tq.pop("kind")
            iq = {k: Noul(instructions=v) for k, v in IMG_Q.items()}
            tmp = tempfile.mkdtemp(prefix="jevsearch_")

            def cl():
                c = getattr(local, "c", None)
                if c is None:
                    c = local.c = TypeSafeClient(retry=retry)
                return c

            def judge(i_r):
                i, r = i_r
                if stop.is_set():
                    r["jev"] = "멈춤 뒤 건너뜀"
                    return
                try:
                    if a.engine == "images":
                        src = os.path.join(tmp, f"{i}.img")
                        fetch_image(r["url"], src)
                        sent = os.path.join(tmp, f"{i}.jpg")
                        그림.prep(src, sent)
                        res = cl().system_one(model=MODEL, state={"topic": a.topic, "photo": Image(Path(sent))},
                                              questions=iq, extra_headers=그림.HDR)
                        ans = res.model_dump(mode="json")["answers"]
                        p = {k: ans[k]["noul"] for k in IMG_Q}
                        r["jev"] = p
                        r["score"] = round(p["relevant"] * (1 - max(p[k] for k in IMG_REJECT)), 3)
                    else:
                        text = "\n".join(x for x in (r.get("title"), r.get("snippet"), r.get("url")) if x)
                        res = cl().system_one(model=MODEL, state={"topic": a.topic, "result": text}, questions=tq)
                        ans = res.model_dump(mode="json")["answers"]
                        r["jev"] = {"relevant": ans["relevant"]["noul"], "is_ad": ans["is_ad"]["noul"],
                                    **({"kind": ans["kind"]["choice"]} if "kind" in ans else {})}
                        r["score"] = round(r["jev"]["relevant"] * (1 - r["jev"]["is_ad"]), 3)
                except TypeSafeRateLimitError:
                    stop.set(); refusal.append("429"); r["jev"] = "거부 429"
                except TypeSafeAPIError as e:
                    if getattr(e, "status", None) == 529:
                        stop.set(); refusal.append("529")
                    r["jev"] = f"오류 {getattr(e, 'status', type(e).__name__)}"
                except Exception as e:                 # 그림 받기 실패·시간 초과 — 그 결과만 판정 없음
                    r["jev"] = f"판정 못 함 {type(e).__name__}"

            tj = time.time()
            with ThreadPoolExecutor(PAR) as ex:
                list(ex.map(judge, enumerate(rows)))
            print(f"제브 판정 {sum(1 for r in rows if 'score' in r)}/{len(rows)}건 · {time.time() - tj:.1f}초 · "
                  + ("거부 " + ",".join(refusal) + " → 나머지 멈춤" if refusal else "거부 없음"))

    rows.sort(key=lambda r: (r.get("score") is None, -(r.get("score") or 0), -(r.get("views") or 0)))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"검색 {t_search:.1f}초 · 결과 {len(rows)}건" + (f" · 저장 {a.out}" if a.out else ""))
    for r in rows[:a.top]:
        sc = r.get("score")
        extra = ""
        if isinstance(r.get("jev"), dict):
            j = r["jev"]
            extra = " · ".join(f"{k} {v:.2f}" if isinstance(v, float) else f"{k} {v}" for k, v in j.items())
        elif r.get("jev"):
            extra = r["jev"]
        v = f" · 조회 {r['views']:,}" if r.get("views") else ""
        print(f"{'' if sc is None else f'{sc:.2f} '}| {(r.get('title') or r.get('domain') or '')[:60]}{v} | {r['url'][:90]}" + (f"\n      {extra}" if extra else ""))
    sys.exit(1 if refusal else 0)


if __name__ == "__main__":
    main()
