"""Mix Charon narration + Mixkit documentary BGM + CC0 SFX to -14 LUFS."""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path("/Users/wonjonghyuk/Downloads/volcanokit/singapore-1965-doc")
TIMINGS = json.loads((ROOT / "script/scene_timings.json").read_text(encoding="utf-8"))
OUT_AUDIO = ROOT / "audio/master_mix_14lufs.wav"

BGM = Path("/Users/wonjonghyuk/.claude/skills/megaproject-doc-en/bgm/mixkit_silent_descent.mp3")
SFX_DIR = Path("/Users/wonjonghyuk/.claude/skills/megaproject-doc-en/sfx")
KIT_DIR = Path("/Users/wonjonghyuk/.claude/skills/sound-effects/sfx/kit")


def main():
    total_dur = TIMINGS["total_dur"]
    beats = TIMINGS["beats"]

    # Build voice track on exact offsets
    voice_raw = ROOT / "audio/voice_full.wav"
    cmd = ["ffmpeg", "-y"]
    filter_parts = []
    idx = 0
    v_labels = []
    for b in beats:
        cmd += ["-i", b["wav"]]
        ms = int(round(b["audio_start"] * 1000))
        lbl = f"v{idx}"
        filter_parts.append(
            f"[{idx}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,adelay={ms}|{ms}[{lbl}]"
        )
        v_labels.append(f"[{lbl}]")
        idx += 1

    filter_parts.append(
        f"{''.join(v_labels)}amix=inputs={len(v_labels)}:duration=longest:normalize=0,"
        f"apad=whole_dur={total_dur:.3f}[vout]"
    )
    cmd += ["-filter_complex", ";".join(filter_parts), "-map", "[vout]", str(voice_raw)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    print("Built full voice track:", voice_raw)

    # Mix voice + BGM + timed CC0 SFX
    sfx_events = [
        (beats[0]["scene_start"] + 3.8, SFX_DIR / "impact.wav", 0.55),       # EXPELLED stamp
        (beats[1]["scene_start"] - 0.8, SFX_DIR / "riser.wav", 0.40),        # Zoom riser into globe
        (beats[2]["scene_start"] + 0.0, SFX_DIR / "whoosh_up.wav", 0.35),    # Map reveal
        (beats[3]["scene_start"] + 0.0, KIT_DIR / "whoosh.ogg", 0.38),       # 1965 dossier
        (beats[3]["scene_start"] + 2.0, KIT_DIR / "tick.ogg", 0.30),         # $516 card
        (beats[4]["scene_start"] + 0.0, SFX_DIR / "whoosh_up.wav", 0.35),    # 3 pillars
        (beats[4]["scene_start"] + 13.8, KIT_DIR / "pop.ogg", 0.40),         # $1,000B+ bar
        (beats[5]["scene_start"] + 0.0, KIT_DIR / "whoosh.ogg", 0.38),       # GDP race
        (beats[5]["scene_start"] + 10.5, SFX_DIR / "impact.wav", 0.50),      # Overtakes UK
        (beats[6]["scene_start"] + 0.0, SFX_DIR / "whoosh_down.wav", 0.32),  # Reclamation
        (beats[7]["scene_start"] + 0.0, SFX_DIR / "impact.wav", 0.45),       # Closer
    ]

    mix_raw = ROOT / "audio/mix_raw.wav"
    cmd2 = ["ffmpeg", "-y", "-i", str(voice_raw), "-stream_loop", "-1", "-i", str(BGM)]
    f2 = [
        "[0:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
        "highpass=f=75,acompressor=threshold=-18dB:ratio=2.5:attack=10:release=120[voice]",
        f"[1:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
        f"atrim=0:{total_dur:.3f},volume=0.14,"
        f"afade=t=in:st=0:d=1.5,afade=t=out:st={max(0, total_dur-3.0):.2f}:d=2.8[bgm]",
    ]
    mix_inputs = ["[voice]", "[bgm]"]
    i_idx = 2
    for t_s, sfx_path, vol in sfx_events:
        if not sfx_path.is_file():
            continue
        cmd2 += ["-i", str(sfx_path)]
        ms = max(0, int(round(t_s * 1000)))
        lbl = f"s{i_idx}"
        f2.append(
            f"[{i_idx}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"volume={vol},adelay={ms}|{ms}[{lbl}]"
        )
        mix_inputs.append(f"[{lbl}]")
        i_idx += 1

    f2.append(
        f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:normalize=0,"
        f"atrim=0:{total_dur:.3f}[aout]"
    )
    cmd2 += ["-filter_complex", ";".join(f2), "-map", "[aout]", str(mix_raw)]
    subprocess.run(cmd2, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    # 2-pass loudnorm to exact -14 LUFS / -1.5 dBTP
    p1 = subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(mix_raw),
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True, text=True, check=True,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    if not m:
        raise RuntimeError("loudnorm pass1 JSON missing")
    st = json.loads(m.group(0))
    ln_filter = (
        f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={st['input_i']}:"
        f"measured_TP={st['input_tp']}:measured_LRA={st['input_lra']}:"
        f"measured_thresh={st['input_thresh']}:offset={st['target_offset']}:linear=true"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(mix_raw), "-af", ln_filter, "-ar", "48000", "-ac", "2", str(OUT_AUDIO)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    print(f"Mastered -14 LUFS audio: {OUT_AUDIO} (in_i={st['input_i']})")


if __name__ == "__main__":
    main()
