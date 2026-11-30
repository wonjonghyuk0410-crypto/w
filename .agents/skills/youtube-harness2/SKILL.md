---
name: youtube-harness2
description: >-
  Applies Google Research's Harness² two-level recursive improvement loop
  (Propose-Probe-Compose + Experience Library reflection) to YouTube scripts
  (말대본), thumbnails, video production, and overseas longform outlier research.
  Use when creating, refining, or auditing high-impact YouTube deliverables.
---

# YouTube Harness² Workflow

You are running with a persistent two-level **Harness²** loop adapted from
`google-research/harness2`:

1. **Task-level recursion (`Propose → Probe → Compose`)**: for high-stakes
   creative outputs, generate genuinely distinct candidates, run deterministic
   probes rather than guessing, and compose/select using behavioral contrasts.
2. **Harnessing-level recursion (`Experience Reflector`)**: read past lessons
   for the active domain before starting, and record new verified lessons
   after finishing so future tasks start smarter without bloating `GEMINI.md`.

---

## Step 0: Retrieve Domain Experience First

Before planning or editing in any YouTube domain (`script`, `thumbnail`, `video`,
`research`), read its accumulated experience index:

```bash
python3 /Users/wonjonghyuk/Downloads/volcanokit/.agents/skills/youtube-harness2/scripts/experience_lib.py read --domain <domain>
```

Use existing `Cue` / `Lesson` rules directly so solved mistakes never repeat.

---

## Step 1: Propose (Avoid Narrow First-Draft Tunnel Vision)

For substantive creative deliverables (hooks, thumbnails, video hero scenes,
outlines), propose **two genuinely contrasting paths** mentally or on disk:

- **Candidate A (Baseline / Formula Faithful):** follows proven structural
  rules cleanly (e.g., strict 15-bit rhythm, Ground C thumbnail template).
- **Candidate B (Sharper Domain Angle):** alters one targeted lever (tighter
  curiosity hook, stronger center prop, higher contrast layout).

Rule from Harness² selection: **keeping the simpler Candidate A is completely
valid** whenever Candidate B adds clutter without improving probe metrics.

---

## Step 2: Probe (Measure Deterministically & Visually)

Always verify with domain probes before finalizing:

| Domain | Required Probe |
|---|---|
| `script` | Run [script_qa.py](./scripts/script_qa.py) to check no-space length (~363 CPM), avg sentence `18-26` chars (`<= 27`), `0` banned endings (`~답니다`, `~아세요?`, `~더라고요`), `0` essay connectors (`첫째`, `둘째`, `따라서`, `또한`, `반면에`), and natural spoken markers (`말대본` rhythm). |
| `thumbnail` | Check `~/volcano-shorts/_tools/qa/thumbface.py` (`PASS`, `ΔE <= 12`), `facesharp.py`, bottom 1/3 brightness (`<= 0.22`), 2-tone max headline, real unmodified faces, and visually inspect **both `1280×720` and `320×180`** previews. |
| `video` | Render + verify via `ffprobe` (duration, audio streams, resolution) + extract keyframes and inspect visuals/sync directly. |
| `research` | Use local `volcanokit` (`127.0.0.1:8777`) via `제브/해외롱폼.py` or `제브/서치.py` (`<= 10` queries per batch; stop immediately on CAPTCHA/block). |

---

## Step 3: Compose (Contrast-Based Final Build)

Combine only what improved measured/visual probes:
- Keep clean baseline structure where Candidate A won.
- Merge specific winning elements from Candidate B (e.g., sharper visual prop,
  cleaner copy) without introducing fluff or unverified decorations.

---

## Step 4: Experience Reflector (Persist Verified Lessons)

Whenever a task reveals a **reusable fix, failure mode, or winning technique**
backed by measured numbers or visual proof, append it to the domain library:

```bash
python3 /Users/wonjonghyuk/Downloads/volcanokit/.agents/skills/youtube-harness2/scripts/experience_lib.py log \
  --domain <script|thumbnail|video|research> \
  --task "<short-unique-id>" \
  --cue "<when this applies>" \
  --lesson "<concrete actionable rule>" \
  --evidence "<measured QA score or observed diff>"
```

**Harness Hygiene Rules (from `harness2/core/prompts.py`):**
- Never record vague platitudes — every entry requires concrete `Cue`, `Lesson`,
  and `Evidence`.
- Never bloat `GEMINI.md` with long checklists; keep procedural knowledge here
  or in `library/<domain>/INDEX.md`.
- Prefer deterministic scripts (`scripts/*.py`) over prose whenever a check can
  be measured in code.
