# Volcanokit Workspace — Harness² Working Rules

Keep always-on instructions lean. Procedural runbooks live in skills; verified fixes live in the per-domain experience library.

## Active Workflow Trigger
- When creating, improving, or auditing YouTube scripts (말대본), thumbnails, videos, or overseas longform research, load the `youtube-harness2` skill.

## Two-Level Harness² Discipline
1. **Retrieve before acting:** Read `<domain>` lessons from `.agents/skills/youtube-harness2/library/` via `experience_lib.py read --domain <domain>` before drafting or building.
2. **Propose → Probe → Compose:** For high-impact creative deliverables (hooks, thumbnails, video hero scenes), contrast at least two distinct options and measure them deterministically (`script_qa.py`, `thumbface.py`, `facesharp.py`, `ffprobe`, mobile `320×180` / keyframe inspection) instead of guessing. Keeping the cleaner baseline wins over decorative clutter.
3. **Reflect on evidence:** After fixing a real failure mode or validating a clear improvement, log one concrete `(cue, lesson, evidence)` entry with `experience_lib.py log` so future sessions improve automatically.
4. **Hard creative guardrails:**
   - Thumbnails: real unmodified human faces only, 2-tone max headline, dark lower band (`<= 0.22`), readable at `320×180`.
   - Scripts (말대본): spoken cadence (`18–26` chars avg, `<= 27`), zero fake endings (`답니다`/`아세요?`/`더라고요`), zero essay connectors (`첫째`/`둘째`/`따라서`/`또한`/`반면에`).

## Existing Search / Jev Tooling
- **Mandatory Volcanokit rule for Jev search:** Whenever running Jev search or overseas longform discovery, ALWAYS route through the local `volcanokit` daemon (`127.0.0.1:8777` via `제브/서치.py` or `제브/해외롱폼.py` with `.venv/bin/python`) — NEVER run standalone Jev search without `volcanokit`. Follow all `CLAUDE.md` limits (`<= 10` queries per batch, stop immediately on CAPTCHA/security blocks).
