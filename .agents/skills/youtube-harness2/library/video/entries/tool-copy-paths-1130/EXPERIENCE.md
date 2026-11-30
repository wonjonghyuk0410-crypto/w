# Experience: tool-copy-paths-1130

- **Task:** tool-copy-paths-1130
- **Domain:** video
- **Updated:** 2026-11-30 23:53
- **Cue:** Copying another episode's tools/ folder (decline/longform pipelines) to start a new episode
- **Lesson:** Before running anything, grep the copied tools for the old episode slug and hardcoded absolute paths (lo.py, rlib.py, plan.py, final.py, deliver_txt.py, resplit_caps.py) and episode-specific constants (qgap_fix QS question text, bs_ja wav_duration, flight_gen SPEC, plan_check fly-in labels); confirm 0 matches, then run.
- **Evidence:** Saga 11/30: resplit_caps.py had P = yamaguchi timeline.json and rewrote it (content unchanged only because '나눔 0'); after sed + grep 0 the Saga chain built a 1234.4s timeline with 443 captions.
