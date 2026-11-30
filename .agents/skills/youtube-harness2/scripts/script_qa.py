#!/usr/bin/env python3
"""Deterministic spoken-script (말대본) rhythm & drift QA for Korean YouTube scripts.

Checks empirical metrics established from Syuka World 2oQ4qNnfng8 (v7.0 benchmark):
- Speaking pace estimate at 363 CPM (no spaces)
- Average sentence length (target 18-26 chars; >27 flags news-tone drift)
- Short sentence ratio (<= 15 chars)
- Banned fake endings (답니다, 아세요?, 더라고요 = 0; 대요 <= 2)
- Formal essay connectors (첫째, 둘째, 따라서, 또한, 반면에 = 0)
- Spoken markers frequency (뭐, 지금, 근데, 그래서, 그러니까, 아니, 자)
- Suspicious particle-period chops ((은|는|이|가|을|를).)
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

BANNED_FAKE_ENDINGS = ("답니다", "아세요?", "더라고요")
WARN_ENDINGS = ("대요",)
FORMAL_CONNECTORS = ("첫째", "둘째", "따라서", "또한", "반면에")
SPOKEN_MARKERS = ("뭐", "지금", "근데", "그래서", "그러니까", "아니", "자")


def strip_markdown_noise(text: str) -> str:
    """Drop markdown headings, divider lines, URLs, and citation blocks from script body."""
    lines: list[str] = []
    for raw in text.splitlines():
        s = raw.strip()
        if not s:
            continue
        if s.startswith("#") or s.startswith("---") or s.startswith("```"):
            continue
        if re.match(r"^[-*]\s+https?://", s):
            continue
        lines.append(s)
    return "\n".join(lines)


def split_sentences(text: str) -> list[str]:
    """Split Korean spoken script into sentences on ., ?, ! or line boundaries."""
    chunks = re.split(r"(?<=[.?!])\s+|\n+", text)
    return [c.strip() for c in chunks if c.strip() and re.search(r"[가-힣A-Za-z0-9]", c)]


def analyze(text: str) -> tuple[dict, list[str], list[str]]:
    clean = strip_markdown_noise(text)
    total_chars = len(clean)
    no_space_chars = len(re.sub(r"\s+", "", clean))
    est_minutes = no_space_chars / 363.0 if no_space_chars else 0.0

    sentences = split_sentences(clean)
    sent_lengths = [len(re.sub(r"\s+", "", s)) for s in sentences]
    avg_len = (sum(sent_lengths) / len(sent_lengths)) if sent_lengths else 0.0
    short_ratio = (sum(1 for n in sent_lengths if n <= 15) / len(sent_lengths) * 100.0) if sent_lengths else 0.0

    fake_counts = {w: len(re.findall(re.escape(w), clean)) for w in BANNED_FAKE_ENDINGS}
    daeyo_count = len(re.findall(r"대요", clean))
    formal_counts = {w: len(re.findall(rf"(?:^|\s){re.escape(w)}[\s,.:]", clean)) for w in FORMAL_CONNECTORS}
    marker_counts = {w: len(re.findall(rf"(?:^|\s){re.escape(w)}(?:[\s,.?!]|$)", clean)) for w in SPOKEN_MARKERS}
    particle_chops = re.findall(r"\S+[은는이가을를]\.", clean)

    hard_fails: list[str] = []
    warns: list[str] = []

    if avg_len > 27.0:
        hard_fails.append(f"Average sentence too long ({avg_len:.1f} chars > 27.0 -> news-tone drift)")
    elif avg_len < 12.0 and sentences:
        warns.append(f"Average sentence very short ({avg_len:.1f} chars < 12.0 -> check over-chopping)")

    for w, c in fake_counts.items():
        if c > 0:
            hard_fails.append(f"Banned fake ending '{w}' appeared {c}x (must be 0)")

    if daeyo_count > 2:
        warns.append(f"'대요' appeared {daeyo_count}x (target <= 2)")

    for w, c in formal_counts.items():
        if c > 0:
            hard_fails.append(f"Formal essay connector '{w}' appeared {c}x (must be 0)")

    if particle_chops:
        hard_fails.append(f"Suspicious particle-period chop(s): {', '.join(particle_chops[:5])}")

    if sentences and sum(marker_counts.values()) == 0:
        warns.append("Zero spoken markers (뭐/지금/근데/그래서/그러니까/아니/자) detected")

    stats = {
        "sentences": len(sentences),
        "total_chars": total_chars,
        "no_space_chars": no_space_chars,
        "est_minutes_at_363cpm": est_minutes,
        "avg_sentence_chars_nospace": avg_len,
        "short_sentence_pct": short_ratio,
        "spoken_markers": marker_counts,
        "daeyo_count": daeyo_count,
    }
    return stats, hard_fails, warns


def main() -> int:
    ap = argparse.ArgumentParser(description="Deterministic 말대본 QA checker (Harness² Probe tool).")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("file", nargs="?", help="Path to script .txt/.md file")
    src.add_argument("--stdin", action="store_true", help="Read script text from stdin")
    ap.add_argument("--strict", action="store_true", help="Exit with code 1 on hard rule failures")
    args = ap.parse_args()

    if args.stdin:
        text = sys.stdin.read()
    else:
        p = Path(args.file)
        if not p.is_file():
            print(f"File not found: {p}", file=sys.stderr)
            return 2
        text = p.read_text(encoding="utf-8")

    stats, hard_fails, warns = analyze(text)
    status = "NEEDS_REWRITE" if hard_fails else ("WARN" if warns else "PASS")

    print(f"=== Script QA: {status} ===")
    print(
        f"Sentences: {stats['sentences']} | Chars(no-space): {stats['no_space_chars']} "
        f"(~{stats['est_minutes_at_363cpm']:.1f} min @ 363 CPM)"
    )
    print(
        f"Avg length: {stats['avg_sentence_chars_nospace']:.1f} chars (target 18-26, <=27) | "
        f"<=15 chars: {stats['short_sentence_pct']:.1f}%"
    )
    print("Spoken markers:", ", ".join(f"{k}={v}" for k, v in stats["spoken_markers"].items()))

    if hard_fails:
        print("Hard failures:")
        for f in hard_fails:
            print(f"  [FAIL] {f}")
    if warns:
        print("Warnings:")
        for w in warns:
            print(f"  [WARN] {w}")

    if args.strict and hard_fails:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
