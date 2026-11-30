#!/usr/bin/env python3
"""해외 롱폼 찾기 — 볼케이노킷 유튜브 검색(열쇠 없음) + 제브 판정 + 코드 셈 (강의 「Jevsearch + volcano kit 으로 해외 롱폼 검색」 · 11/30)

실행(열쇠를 .zshrc 에서 읽게):
  zsh -ic 'cd ~/Downloads/volcanokit && .venv/bin/python 제브/해외롱폼.py --topic "찾는 것" --query "검색어" [--query …] [--limit 40] [--min-min 8] [--out 결과.md]'

나눔(CLAUDE.md 제브 규칙)
- 찾기 = 볼케이노킷 youtube_innertube search(검색어 하나에 한 번 · 되풀이 X)
- 셈 = 코드: 길이(초)·조회수·올린 지 며칠(「1년 전」「5개월 전」「2 years ago」 → 일) · 하루 조회수 · 8분 아래·쇼츠 빼기 · 같은 영상 하나로
- 판정 = 제브(영상 하나 = 요청 하나 · 질문은 한 요청에): 주제 맞음 · 남의 방송·다큐 통째 재업 · 꼴(해설 롱폼/방송 원본/인터뷰/공연/모음)
- 줄 세우기 = 코드: 주제 맞음 × (1 − 재업) 이 0.5 이상인 것 중 하루 조회수 순 · 문턱 0.5 는 임시(우리 정답지로 다시 잰다)
- 주제(인물 이름)를 뽑아 적는 일은 제브가 못 함(만들기) → 결과표를 클로드가 읽고 고른다
"""
import argparse
import json
import os
import re
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

VK = "http://127.0.0.1:8777/tabless"
MODEL = "jev-1.14.0"
PAR = 8
FORMATS = {
    "나레이션 해설 롱폼": "한 사람이 대본을 읽어 주는 해설·인물 이야기 영상(자료 화면·사진·그림 위 나레이션)",
    "방송·제작사 다큐 원본": "방송사·제작사가 만든 다큐나 프로그램을 그대로 올린 것",
    "인터뷰·토크": "대담·인터뷰·팟캐스트 위주",
    "공연·음악": "노래 무대·뮤직비디오·음원",
    "모음·반응": "짜깁기 모음·리액션",
    "해당 없음": "위 어느 것도 아니다",
}


def vk(op, args, timeout_s=60):
    body = json.dumps({"op": op, "args": args, "timeout_s": timeout_s}).encode()
    d = json.load(urllib.request.urlopen(urllib.request.Request(VK, body, {"Content-Type": "application/json"}),
                                         timeout=timeout_s + 15))
    if not d.get("ok"):
        raise RuntimeError(d.get("err"))
    return d.get("v") or {}


def secs(s):
    if not s:
        return None
    p = [int(x) for x in re.findall(r"\d+", str(s))]
    if not p:
        return None
    t = 0
    for x in p:
        t = t * 60 + x
    return t


def views(s):
    if not s:
        return None
    t = str(s).replace(",", "")
    m = re.search(r"([\d.]+)\s*(억|만|천|[KMB])?", t, re.I)
    if not m:
        return None
    mul = {"억": 1e8, "만": 1e4, "천": 1e3, "k": 1e3, "m": 1e6, "b": 1e9}.get((m.group(2) or "").lower(), 1)
    return int(float(m.group(1)) * mul)


def age_days(s):
    """「1년 전」「5개월 전」「3주 전」「2일 전」「5시간 전」「2 years ago」 → 일(어림 · 셈은 코드)."""
    if not s:
        return None
    t = str(s).lower()
    m = re.search(r"(\d+)\s*(년|개월|달|주|일|시간|분|year|month|week|day|hour|minute)", t)
    if not m:
        return None
    n = int(m.group(1))
    unit = m.group(2)
    per = {"년": 365, "year": 365, "개월": 30.4, "달": 30.4, "month": 30.4, "주": 7, "week": 7,
           "일": 1, "day": 1, "시간": 1 / 24, "hour": 1 / 24, "분": 1 / 1440, "minute": 1 / 1440}[unit]
    return max(n * per, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", required=True)
    ap.add_argument("--query", action="append", required=True)
    ap.add_argument("--limit", type=int, default=40)
    ap.add_argument("--min-min", type=float, default=8)
    ap.add_argument("--keep", type=float, default=0.5, help="임시 문턱(주제×(1−재업))")
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--out")
    ap.add_argument("--jsonl")
    a = ap.parse_args()

    t0 = time.time()
    rows, seen = [], set()
    for q in a.query:
        try:
            got = vk("youtube_innertube", {"sub_op": "search", "query": q, "limit": a.limit}).get("videos") or []
        except Exception as e:
            print(f"검색 실패 «{q}»: {e}")
            continue
        n_long = 0
        for r in got:
            vid = r.get("video_id")
            if not vid or vid in seen or r.get("kind") == "short":
                continue
            L = secs(r.get("length"))
            if L is None or L < a.min_min * 60:
                continue
            seen.add(vid)
            v, d = views(r.get("views")), age_days(r.get("published"))
            rows.append({"q": q, "id": vid, "title": r.get("title", ""), "channel": r.get("channel", ""),
                         "len_s": L, "views": v, "age_d": d, "vpd": round(v / d) if v and d else None,
                         "published": r.get("published", "")})
            n_long += 1
        print(f"볼케이노킷 «{q}» → {len(got)}건 중 {a.min_min:g}분↑ 새 롱폼 {n_long}건")
    t_search = time.time() - t0

    refusal = []
    if rows and (os.environ.get("TYPESAFE_API_KEY") or "").strip():
        from typesafe_sdk import (Choice, Noul, RetryPolicy, TypeSafeAPIError, TypeSafeClient,
                                  TypeSafeRateLimitError)
        retry = RetryPolicy(http_statuses={408, 500, 502, 503, 504})
        qs = {
            "fits": Noul(instructions="`video` 는 `topic` 에 맞는 영상이다."),
            "reupload": Noul(instructions="`video` 는 방송사·제작사가 만든 다큐나 프로그램을 다른 채널이 통째로 다시 올린 것으로 보인다 "
                                          "(제목의 방송 프로그램 이름·옛 방영 연도·Full Episode 같은 표기, 채널 이름이 그 방송과 다름)."),
            "format": Choice(instructions="`video` 의 꼴", criteria=FORMATS),
        }
        stop, local = threading.Event(), threading.local()

        def cl():
            c = getattr(local, "c", None)
            if c is None:
                c = local.c = TypeSafeClient(retry=retry)
            return c

        def judge(r):
            if stop.is_set():
                return
            text = (f"title: {r['title']}\nchannel: {r['channel']}\nlength: {r['len_s'] // 60} min\n"
                    f"views: {r['views']}\nuploaded: {r['published']}")
            try:
                ans = cl().system_one(model=MODEL, state={"topic": a.topic, "video": text}, questions=qs) \
                          .model_dump(mode="json")["answers"]
                r["fits"] = round(ans["fits"]["noul"], 3)
                r["reup"] = round(ans["reupload"]["noul"], 3)
                r["format"] = ans["format"]["choice"]
                r["score"] = round(r["fits"] * (1 - r["reup"]), 3)
            except TypeSafeRateLimitError:
                stop.set(); refusal.append("429")
            except TypeSafeAPIError as e:
                if getattr(e, "status", None) == 529:
                    stop.set(); refusal.append("529")
            except Exception:
                pass

        tj = time.time()
        with ThreadPoolExecutor(PAR) as ex:
            list(ex.map(judge, rows))
        print(f"제브 판정 {sum(1 for r in rows if 'score' in r)}/{len(rows)}건 · {time.time() - tj:.1f}초 · "
              + ("거부 " + ",".join(refusal) + " → 멈춤" if refusal else "거부 없음"))
    else:
        print("제브 열쇠 없음(또는 결과 0) → 판정 없이 하루 조회수 순")

    keep = [r for r in rows if r.get("score", 1) >= a.keep]
    drop = [r for r in rows if r.get("score", 1) < a.keep]
    keep.sort(key=lambda r: -(r.get("vpd") or 0))
    if a.jsonl:
        with open(a.jsonl, "w", encoding="utf-8") as f:
            for r in keep + drop:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    lines = [f"# 해외 롱폼 찾기 · {time.strftime('%m/%d %H:%M')}",
             f"주제: {a.topic}", f"검색어: {' / '.join(a.query)}",
             f"롱폼 {len(rows)}편 → 남김 {len(keep)} · 뺌 {len(drop)}(주제 안 맞음·통째 재업) · 검색 {t_search:.1f}초", "",
             "| # | 하루 조회 | 조회 | 길이 | 올린 때 | 채널 | 제목 | 주제 | 재업 | 꼴 |", "|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(keep[:a.top], 1):
        lines.append(f"| {i} | {r['vpd'] or ''} | {r['views'] or ''} | {r['len_s'] // 60}분 | {r['published']} | {r['channel']} | "
                     f"[{r['title'][:70]}](https://youtu.be/{r['id']}) | {r.get('fits', '')} | {r.get('reup', '')} | {r.get('format', '')} |")
    if drop:
        lines += ["", "뺀 것(점수 낮은 순 위 8):"]
        for r in sorted(drop, key=lambda r: r.get("score", 0))[:8]:
            lines.append(f"- {r.get('score')} · {r['title'][:70]} · {r['channel']} · 재업 {r.get('reup')} · {r.get('format')}")
    md = "\n".join(lines)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(md + "\n")
    print(md)
    sys.exit(1 if refusal else 0)


if __name__ == "__main__":
    main()
