"""Synthesize 8 documentary beats sequentially via vk_tts_locked.sh (1 call at a time)."""
import json
import subprocess
from pathlib import Path

ROOT = Path("/Users/wonjonghyuk/Downloads/volcanokit/singapore-1965-doc")
BEATS_JSON = ROOT / "script/beats.json"
AUDIO_DIR = ROOT / "audio/beats"
VK_SH = "/Users/wonjonghyuk/volcano-shorts/_tools/tts_lock/vk_tts_locked.sh"


def ffprobe_dur(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def main():
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads(BEATS_JSON.read_text(encoding="utf-8"))
    timings = []
    cur_t = 0.65  # clean intro breath before beat01

    for b in data["beats"]:
        bid = b["id"]
        txt_path = AUDIO_DIR / f"{bid}.txt"
        wav_path = AUDIO_DIR / f"{bid}.wav"
        txt_path.write_text(b["text"], encoding="utf-8")

        if not wav_path.is_file() or wav_path.stat().st_size < 1000:
            cmd = [
                "zsh", VK_SH,
                "--text-file", str(txt_path),
                "--out", str(wav_path),
                "--voice", "Charon",
                "--model", "gemini-3.8-flash-tts",
                "--style-preset", "Narration",
            ]
            print(f"Synthesizing {bid}...", flush=True)
            subprocess.run(cmd, check=True)

        dur = ffprobe_dur(wav_path)
        gap = 0.55 if bid != "beat08" else 1.8
        scene_start = 0.0 if bid == "beat01" else round(cur_t - 0.35, 3)
        scene_dur = round((cur_t - scene_start) + dur + gap - (0.35 if bid != "beat08" else 0.0), 3)
        timings.append({
            "id": bid,
            "scene": b["scene"],
            "text": b["text"],
            "audio_start": round(cur_t, 3),
            "audio_dur": round(dur, 3),
            "scene_start": round(scene_start, 3),
            "scene_dur": round(scene_dur, 3),
            "wav": str(wav_path),
        })
        print(f"  {bid}: audio_dur={dur:.2f}s | scene_start={scene_start:.2f}s | scene_dur={scene_dur:.2f}s", flush=True)
        cur_t += dur + gap

    total_dur = round(cur_t, 3)
    out_meta = {"title": data["title"], "total_dur": total_dur, "beats": timings}
    (ROOT / "script/scene_timings.json").write_text(
        json.dumps(out_meta, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"DONE. Total duration: {total_dur:.2f}s")


if __name__ == "__main__":
    main()
