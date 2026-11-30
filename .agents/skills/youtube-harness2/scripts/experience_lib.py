#!/usr/bin/env python3
"""Per-domain Experience Library for YouTube Harness² (cue -> lesson -> evidence).

Mirrors Google Research's Harness² `harness2/core/library.py` pattern:
  library/<domain>/INDEX.md
  library/<domain>/entries/<slug>/EXPERIENCE.md
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import shutil
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
LIB_ROOT = SKILL_DIR / "library"


def slugify(text: str) -> str:
    """Convert task_id or domain name into a safe filesystem directory slug."""
    s = re.sub(r"[^\w\-.]+", "_", text.strip())
    s = s.strip("._")
    return s or "unknown"


def domain_dir(domain: str) -> Path:
    return LIB_ROOT / slugify(domain.lower())


def parse_experience_meta(path: Path) -> dict[str, str]:
    """Extract Cue, Lesson, Evidence, Updated, and Winner lines from EXPERIENCE.md."""
    text = path.read_text(encoding="utf-8")
    out: dict[str, str] = {}
    for line in text.splitlines():
        for key in ("Task", "Domain", "Updated", "Cue", "Lesson", "Evidence", "Winner"):
            prefix = f"- **{key}:** "
            if line.startswith(prefix):
                out[key.lower()] = line[len(prefix):].strip()
    return out


def rebuild_index(domain: str) -> Path:
    """Rebuild INDEX.md for a domain from all entries/<slug>/EXPERIENCE.md files."""
    d_dir = domain_dir(domain)
    entries_root = d_dir / "entries"
    d_dir.mkdir(parents=True, exist_ok=True)
    rows: list[str] = []

    if entries_root.is_dir():
        for entry_folder in sorted(p for p in entries_root.iterdir() if p.is_dir()):
            exp_file = entry_folder / "EXPERIENCE.md"
            if not exp_file.is_file():
                continue
            meta = parse_experience_meta(exp_file)
            cue = meta.get("cue", "").replace("\n", " ")
            lesson = meta.get("lesson", "").replace("\n", " ")
            evidence = meta.get("evidence", "").replace("\n", " ")
            updated = meta.get("updated", "")
            rows.append(
                f"## {entry_folder.name} ({updated})\n"
                f"- **Cue:** {cue}\n"
                f"- **Lesson:** {lesson}\n"
                f"- **Evidence:** {evidence}\n"
            )

    header = f"# Experience Library — `{domain}`\n\nEntries: {len(rows)}\n\n"
    body = "\n".join(rows) if rows else "_No entries recorded yet._\n"
    idx_path = d_dir / "INDEX.md"
    idx_path.write_text(header + body, encoding="utf-8")
    return idx_path


def cmd_list(_args: argparse.Namespace) -> int:
    if not LIB_ROOT.is_dir():
        print("No experience libraries found yet.")
        return 0
    domains = sorted(p for p in LIB_ROOT.iterdir() if p.is_dir())
    if not domains:
        print("No experience libraries found yet.")
        return 0
    for d in domains:
        entries_dir = d / "entries"
        count = sum(1 for p in entries_dir.iterdir() if (p / "EXPERIENCE.md").is_file()) if entries_dir.is_dir() else 0
        print(f"- {d.name}: {count} entries ({d / 'INDEX.md'})")
    return 0


def cmd_read(args: argparse.Namespace) -> int:
    d_dir = domain_dir(args.domain)
    idx = d_dir / "INDEX.md"
    if not idx.is_file():
        print(f"[experience_lib] No experience recorded yet for domain '{args.domain}'.")
        return 0
    print(idx.read_text(encoding="utf-8").strip())
    return 0


def cmd_log(args: argparse.Namespace) -> int:
    for field_name, val in (("cue", args.cue), ("lesson", args.lesson), ("evidence", args.evidence)):
        if not val or not val.strip():
            print(f"ERROR: --{field_name} must be a non-empty string.", file=sys.stderr)
            return 2

    slug = slugify(args.task)
    entry_dir = domain_dir(args.domain) / "entries" / slug
    entry_dir.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")

    lines = [
        f"# Experience: {args.task}",
        "",
        f"- **Task:** {args.task.strip()}",
        f"- **Domain:** {args.domain.strip()}",
        f"- **Updated:** {now}",
        f"- **Cue:** {args.cue.strip()}",
        f"- **Lesson:** {args.lesson.strip()}",
        f"- **Evidence:** {args.evidence.strip()}",
    ]
    if args.winner and args.winner.strip():
        lines.append(f"- **Winner:** {args.winner.strip()}")
    lines.append("")

    exp_path = entry_dir / "EXPERIENCE.md"
    exp_path.write_text("\n".join(lines), encoding="utf-8")
    idx_path = rebuild_index(args.domain)
    print(f"Logged experience: {exp_path}")
    print(f"Updated index: {idx_path}")
    return 0


def cmd_forget(args: argparse.Namespace) -> int:
    slug = slugify(args.task)
    entry_dir = domain_dir(args.domain) / "entries" / slug
    if entry_dir.is_dir():
        shutil.rmtree(entry_dir)
        idx_path = rebuild_index(args.domain)
        print(f"Removed '{slug}' from '{args.domain}'. Rebuilt: {idx_path}")
    else:
        print(f"Entry '{slug}' not found in domain '{args.domain}'.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="YouTube Harness² per-domain experience library.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="List all domains and entry counts.")

    p_read = sub.add_parser("read", help="Read INDEX.md for a domain before starting work.")
    p_read.add_argument("--domain", required=True, help="script | thumbnail | video | research")

    p_log = sub.add_parser("log", help="Record verified cue/lesson/evidence experience.")
    p_log.add_argument("--domain", required=True, help="script | thumbnail | video | research")
    p_log.add_argument("--task", required=True, help="Short unique task identifier")
    p_log.add_argument("--cue", required=True, help="When this lesson applies (recognizable trigger)")
    p_log.add_argument("--lesson", required=True, help="Concrete rule/fix validated by probes")
    p_log.add_argument("--evidence", required=True, help="Measured numbers or observed comparison")
    p_log.add_argument("--winner", default="", help="Optional summary of winning candidate/approach")

    p_forget = sub.add_parser("forget", help="Delete an obsolete entry and rebuild INDEX.md.")
    p_forget.add_argument("--domain", required=True)
    p_forget.add_argument("--task", required=True)

    args = ap.parse_args()
    if args.cmd == "list":
        return cmd_list(args)
    if args.cmd == "read":
        return cmd_read(args)
    if args.cmd == "log":
        return cmd_log(args)
    if args.cmd == "forget":
        return cmd_forget(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
