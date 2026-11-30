#!/usr/bin/env python3
"""제브(Jev) 대량 판정 도구 — 부록_제브_세팅.md 3-3 사양 그대로.

실행(.venv 파이썬으로):
  .venv/bin/python 제브/거르기.py --spec 제브/소재거르기.json --in 항목.jsonl --out 결과.jsonl [--set channel_topic=…]

- 항목.jsonl: 한 줄에 JSON 하나 · `id` 칸 필수. 결과.jsonl: {"id": …, "answers": {질문 이름: 답}}
- 항목 하나 = 요청 하나 · 그 항목의 질문은 전부 한 요청에 · state 는 이름 붙은 칸(JSON 객체)
- 동시 8 · 거부(429·529)가 한 번이라도 나면 새 요청을 멈추고 그 사실을 출력(자동 재전송 없음)
- 이어하기: --out 에 이미 있는 id 는 건너뜀
- 열쇠는 환경 변수 TYPESAFE_API_KEY 에서만 읽고 값은 어디에도 찍지 않는다
"""
import argparse
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from typesafe_sdk import (Box, Choice, Noul, RetryPolicy, Score, TypeSafeAPIError,
                          TypeSafeClient, TypeSafeRateLimitError)

MODEL = "jev-1.14.0"                                           # 고정 판(jev-latest 는 새 판이 나오면 답이 바뀔 수 있음)
RETRY = RetryPolicy(http_statuses={408, 500, 502, 503, 504})   # 429·529 는 다시 안 보낸다
PAR_MAX = 8
KEY_HELP = ("열쇠 없음 — 맥 터미널에 직접 붙여 넣으세요(열쇠 자리는 비워 둠):\n"
            "  echo 'export TYPESAFE_API_KEY=\"여기에_열쇠\"' >> ~/.zshrc\n"
            "그다음 터미널과 클로드 코드를 모두 새로 켭니다. 열쇠 발급: https://console.typesafe.ai/keys")


def build_questions(spec):
    out = {}
    for name, q in spec["questions"].items():
        t = q["type"]
        if t == "noul":
            out[name] = Noul(instructions=q.get("instructions"), criteria=q.get("criteria"))
        elif t == "choice":
            out[name] = Choice(instructions=q.get("instructions"), criteria=q["criteria"])
        elif t == "score":
            out[name] = Score(instructions=q.get("instructions"), criteria=q["criteria"])
        elif t == "box":
            out[name] = Box(instructions=q.get("instructions"))
        else:
            raise SystemExit(f"모르는 질문 꼴: {name}={t}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--set", action="append", default=[], help="모든 항목에 채울 state 칸 (이름=값)")
    ap.add_argument("--par", type=int, default=PAR_MAX)
    ap.add_argument("--model", default=MODEL)
    a = ap.parse_args()

    if not (os.environ.get("TYPESAFE_API_KEY") or "").strip():
        print(KEY_HELP)
        sys.exit(2)

    spec = json.load(open(a.spec, encoding="utf-8"))
    fields = spec.get("state_fields") or []
    questions = build_questions(spec)
    fixed = dict(s.split("=", 1) for s in a.set)

    done = set()
    if os.path.exists(a.out):
        for line in open(a.out, encoding="utf-8"):
            line = line.strip()
            if line:
                try:
                    done.add(json.loads(line)["id"])
                except (ValueError, KeyError):
                    pass

    items = []
    for n, line in enumerate(open(a.inp, encoding="utf-8"), 1):
        line = line.strip()
        if not line:
            continue
        it = json.loads(line)
        if "id" not in it:
            raise SystemExit(f"{a.inp}:{n} 에 id 칸이 없음")
        if it["id"] in done:
            continue
        items.append(it)

    stop = threading.Event()
    refusal = []
    failed = []
    lock = threading.Lock()
    local = threading.local()
    clients = []
    t0 = time.time()
    n_ok = 0

    def client():
        c = getattr(local, "c", None)
        if c is None:
            c = local.c = TypeSafeClient(retry=RETRY)
            with lock:
                clients.append(c)
        return c

    def one(it):
        if stop.is_set():
            return it["id"], None, "멈춤 뒤 건너뜀"
        state = {f: it.get(f, fixed.get(f)) for f in fields if (f in it or f in fixed)}
        try:
            r = client().system_one(state=state, questions=questions, model=a.model)
        except TypeSafeRateLimitError as e:
            stop.set()
            refusal.append(f"429 (id {it['id']})")
            return it["id"], None, "거부 429"
        except TypeSafeAPIError as e:
            status = getattr(e, "status", None) or getattr(e, "status_code", None)
            if status == 529:
                stop.set()
                refusal.append(f"529 (id {it['id']})")
                return it["id"], None, "거부 529"
            return it["id"], None, f"오류 {status or type(e).__name__}"
        except Exception as e:                      # 시간 초과·연결 — 그 항목만 실패(다른 항목은 계속)
            return it["id"], None, f"오류 {type(e).__name__}"
        return it["id"], r.model_dump(mode="json").get("answers"), None

    with open(a.out, "a", encoding="utf-8") as fo, ThreadPoolExecutor(max(1, min(a.par, PAR_MAX))) as ex:
        futs = [ex.submit(one, it) for it in items]
        for f in as_completed(futs):
            iid, ans, err = f.result()
            if err:
                failed.append((iid, err))
                continue
            fo.write(json.dumps({"id": iid, "answers": ans}, ensure_ascii=False) + "\n")
            fo.flush()
            n_ok += 1
    for c in clients:
        try:
            c.close()
        except Exception:
            pass

    secs = time.time() - t0
    rej = ("거부 있음: " + ", ".join(refusal) + " → 나머지 요청 멈춤") if refusal else "거부 없음"
    print(f"건수 {n_ok}/{len(items)} (이미 있던 {len(done)}건 건너뜀) · 실패 {len(failed)} · {secs:.1f}초 · {rej}")
    for iid, err in failed[:10]:
        print(f"  실패 {iid}: {err}")
    sys.exit(1 if refusal else 0)


if __name__ == "__main__":
    main()
