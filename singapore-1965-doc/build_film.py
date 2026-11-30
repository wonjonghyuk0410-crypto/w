"""Generate compact GeoJSON JS bundle + deterministic 8-scene Hyperframes index.html."""
import json
import re
from pathlib import Path

ROOT = Path("/Users/wonjonghyuk/Downloads/volcanokit/singapore-1965-doc")
HF = ROOT / "hf"


def simplify_coords(coords, step: int):
    if not coords:
        return coords
    if isinstance(coords[0], (int, float)):
        return [round(coords[0], 2), round(coords[1], 2)]
    if isinstance(coords[0][0], (int, float)):
        # Polygon ring: decimate cleanly keeping closure
        if len(coords) <= 6 or step <= 1:
            return [[round(p[0], 2), round(p[1], 2)] for p in coords]
        pts = [[round(p[0], 2), round(p[1], 2)] for i, p in enumerate(coords[:-1]) if i % step == 0]
        if len(pts) < 3:
            pts = [[round(p[0], 2), round(p[1], 2)] for p in coords[:-1]]
        pts.append(pts[0])
        return pts
    return [simplify_coords(c, step) for c in coords]


def build_geo_js():
    world_raw = json.loads((ROOT / "assets/geo/world_50m.json").read_text())
    sea_raw = json.loads((ROOT / "assets/geo/sea_10m.json").read_text())
    sgp_raw = json.loads((ROOT / "assets/geo/sgp_10m.json").read_text())

    world_polys = []
    for f in world_raw["features"]:
        g = f["geometry"]
        c = simplify_coords(g["coordinates"], step=3)
        if g["type"] == "Polygon":
            world_polys.append(c[0])
        elif g["type"] == "MultiPolygon":
            for p in c:
                if len(p[0]) >= 4:
                    world_polys.append(p[0])

    # Extract SEA regional countries keeping high resolution around 92..118E, -8..16N
    def clip_polys(fc, lon0, lon1, lat0, lat1, step=2):
        out = {}
        for f in fc["features"]:
            code = f["properties"]["ADM0_A3"]
            g = f["geometry"]
            polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
            kept = []
            for p in polys:
                ring = p[0]
                if any(lon0 <= pt[0] <= lon1 and lat0 <= pt[1] <= lat1 for pt in ring):
                    kept.append(simplify_coords(ring, step=step))
            if kept:
                out[code] = kept
        return out

    sea_polys = clip_polys(sea_raw, 92.0, 118.0, -8.0, 16.0, step=2)
    sgp_polys = clip_polys(sgp_raw, 103.4, 104.2, 1.1, 1.6, step=1).get("SGP", [])

    js = (
        "window.GEO_WORLD = " + json.dumps(world_polys, separators=(",", ":")) + ";\n"
        "window.GEO_SEA = " + json.dumps(sea_polys, separators=(",", ":")) + ";\n"
        "window.GEO_SGP = " + json.dumps(sgp_polys, separators=(",", ":")) + ";\n"
    )
    out = HF / "assets/geo_data.js"
    out.write_text(js, encoding="utf-8")
    print(f"Wrote {out} ({out.stat().st_size // 1024} KB)")


def split_caption_chunks(text: str, start: float, dur: float) -> list[dict]:
    """Split each beat narration into timed short subtitle cues (1-2 clauses each)."""
    sentences = [s.strip() for s in re.split(r"(?<=[.?!])\s+", text.strip()) if s.strip()]
    total_chars = max(sum(len(s) for s in sentences), 1)
    t = start
    cues = []
    for s in sentences:
        sdur = dur * (len(s) / total_chars)
        cues.append({"t0": round(t, 3), "t1": round(t + sdur, 3), "text": s})
        t += sdur
    return cues


def build_html():
    timings = json.loads((ROOT / "script/scene_timings.json").read_text(encoding="utf-8"))
    total_dur = timings["total_dur"]
    beats = timings["beats"]

    cues = []
    for b in beats:
        cues.extend(split_caption_chunks(b["text"], b["audio_start"], b["audio_dur"]))

    # Scene start/end table passed cleanly to JS
    scenes_meta = [
        {"id": f"scene{i+1}", "start": b["scene_start"], "dur": b["scene_dur"]}
        for i, b in enumerate(beats)
    ]

    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=1920, height=1080" />
  <script src="assets/gsap.min.js"></script>
  <script src="assets/geo_data.js"></script>
  <style>
    @font-face {{
      font-family: 'ArchivoBlackCustom';
      src: url('assets/fonts/ArchivoBlack-Regular.ttf') format('truetype');
      font-weight: 900;
    }}
    @font-face {{
      font-family: 'RobotoSlabCustom';
      src: url('assets/fonts/RobotoSlab[wght].ttf') format('truetype');
      font-weight: 400 900;
    }}

    :root {{
      --bg: #07090d;
      --panel: #10151f;
      --ink: #f8fafc;
      --muted: #94a3b8;
      --red: #e52521;
      --amber: #f5b731;
      --cyan: #2dd4bf;
    }}

    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 1920px;
      height: 1080px;
      overflow: hidden;
      background: var(--bg);
      color: var(--ink);
      font-family: 'RobotoSlabCustom', system-ui, sans-serif;
    }}

    #root {{
      position: relative;
      width: 1920px;
      height: 1080px;
      overflow: hidden;
      background: radial-gradient(circle at 50% 45%, #111827 0%, #06080c 85%);
    }}

    .scene {{
      position: absolute;
      inset: 0;
      width: 1920px;
      height: 1080px;
      opacity: 0;
      overflow: hidden;
    }}

    /* Subtle editorial scan/grid texture */
    .grid-bg {{
      position: absolute;
      inset: 0;
      background-image:
        linear-gradient(rgba(255,255,255,0.03) 1px, transparent 1px),
        linear-gradient(90deg, rgba(255,255,255,0.03) 1px, transparent 1px);
      background-size: 64px 64px;
      pointer-events: none;
    }}

    /* Global top subtle documentary progress & chapter tag */
    .hud-top {{
      position: absolute;
      top: 34px;
      left: 60px;
      right: 60px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      z-index: 50;
      pointer-events: none;
    }}
    .hud-badge {{
      display: inline-flex;
      align-items: center;
      gap: 10px;
      background: rgba(10, 14, 22, 0.82);
      border: 1px solid rgba(255,255,255,0.14);
      padding: 8px 18px;
      border-radius: 999px;
      font-size: 18px;
      letter-spacing: 2px;
      color: #cbd5e1;
      text-transform: uppercase;
    }}
    .hud-dot {{
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: var(--red);
      box-shadow: 0 0 12px var(--red);
    }}
    .hud-progress-track {{
      width: 340px;
      height: 6px;
      border-radius: 3px;
      background: rgba(255,255,255,0.12);
      overflow: hidden;
    }}
    .hud-progress-fill {{
      height: 100%;
      width: 0%;
      background: linear-gradient(90deg, var(--red), var(--amber));
    }}

    /* Bottom synced subtitle card */
    .caption-bar {{
      position: absolute;
      left: 160px;
      right: 160px;
      bottom: 42px;
      display: flex;
      justify-content: center;
      z-index: 60;
      pointer-events: none;
    }}
    .caption-pill {{
      background: rgba(6, 8, 12, 0.86);
      border: 1px solid rgba(255, 255, 255, 0.14);
      padding: 14px 32px;
      border-radius: 14px;
      font-family: 'RobotoSlabCustom', sans-serif;
      font-weight: 700;
      font-size: 31px;
      line-height: 1.32;
      text-align: center;
      color: #f8fafc;
      text-shadow: 0 2px 10px rgba(0,0,0,0.95);
      box-shadow: 0 12px 32px rgba(0,0,0,0.65);
      max-width: 1480px;
      opacity: 0;
    }}

    /* SCENE 1: 1965 Hook */
    .s1-photo-frame {{
      position: absolute;
      right: 78px;
      top: 108px;
      width: 680px;
      height: 775px;
      border-radius: 18px;
      overflow: hidden;
      border: 2px solid rgba(255,255,255,0.16);
      box-shadow: 0 30px 70px rgba(0,0,0,0.85);
    }}
    .s1-photo {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      object-position: center 15%;
      filter: grayscale(100%) contrast(1.25) brightness(0.95);
      transform-origin: center 30%;
    }}
    .s1-photo-vignette {{
      position: absolute;
      inset: 0;
      background: linear-gradient(to top, rgba(7,9,13,0.92) 0%, transparent 45%);
    }}
    .s1-photo-caption {{
      position: absolute;
      bottom: 26px;
      left: 28px;
      font-size: 20px;
      letter-spacing: 2px;
      color: #cbd5e1;
      text-transform: uppercase;
    }}
    .s1-left {{
      position: absolute;
      left: 88px;
      top: 155px;
      width: 980px;
    }}
    .s1-tag {{
      display: inline-block;
      background: var(--red);
      color: #fff;
      font-family: 'ArchivoBlackCustom', sans-serif;
      font-size: 24px;
      letter-spacing: 2.5px;
      padding: 10px 22px;
      border-radius: 6px;
      margin-bottom: 28px;
    }}
    .s1-h1 {{
      font-family: 'ArchivoBlackCustom', sans-serif;
      font-size: 98px;
      line-height: 1.02;
      letter-spacing: -2px;
      color: #ffffff;
      margin-bottom: 28px;
    }}
    .s1-h1 .accent {{
      color: var(--amber);
      display: block;
    }}
    .s1-stamp {{
      display: inline-block;
      border: 6px solid #ef4444;
      color: #ef4444;
      font-family: 'ArchivoBlackCustom', sans-serif;
      font-size: 46px;
      letter-spacing: 3px;
      padding: 10px 28px;
      border-radius: 10px;
      background: rgba(239,68,68,0.08);
      transform: rotate(-4deg);
      margin-bottom: 38px;
      opacity: 0;
    }}
    .s1-chips {{
      display: flex;
      gap: 20px;
      flex-wrap: wrap;
    }}
    .s1-chip {{
      background: rgba(255,255,255,0.06);
      border: 1px solid rgba(255,255,255,0.18);
      padding: 16px 26px;
      border-radius: 12px;
      font-family: 'ArchivoBlackCustom', sans-serif;
      font-size: 26px;
      color: #e2e8f0;
      opacity: 0;
    }}
    .s1-chip span {{ color: #f87171; }}

    /* SCENE 2 & 3 Canvas / Map overlays */
    .full-canvas {{
      position: absolute;
      inset: 0;
      width: 1920px;
      height: 1080px;
    }}
    .s2-callout {{
      position: absolute;
      left: 88px;
      top: 138px;
      max-width: 720px;
      z-index: 10;
    }}
    .s2-title {{
      font-family: 'ArchivoBlackCustom', sans-serif;
      font-size: 68px;
      line-height: 1.05;
      color: #fff;
      text-shadow: 0 8px 30px rgba(0,0,0,0.9);
    }}
    .s2-sub {{
      margin-top: 14px;
      font-size: 28px;
      color: var(--amber);
      letter-spacing: 1.5px;
    }}

    /* SCENE 3 Map stats card */
    .s3-stat-box {{
      position: absolute;
      right: 84px;
      top: 132px;
      width: 560px;
      background: rgba(10, 15, 24, 0.88);
      border: 2px solid rgba(45, 212, 191, 0.45);
      border-radius: 20px;
      padding: 32px 36px;
      box-shadow: 0 24px 60px rgba(0,0,0,0.8);
      z-index: 10;
    }}
    .s3-stat-kicker {{
      font-size: 20px;
      letter-spacing: 2.5px;
      color: var(--cyan);
      margin-bottom: 10px;
    }}
    .s3-stat-big {{
      font-family: 'ArchivoBlackCustom', sans-serif;
      font-size: 96px;
      line-height: 1;
      color: #ffffff;
    }}
    .s3-stat-desc {{
      font-family: 'RobotoSlabCustom', sans-serif;
      font-size: 24px;
      color: #cbd5e1;
      margin-top: 12px;
      line-height: 1.35;
    }}
    .s3-width-badge {{
      position: absolute;
      left: 88px;
      top: 142px;
      background: rgba(229, 37, 33, 0.16);
      border: 2px solid var(--red);
      padding: 18px 28px;
      border-radius: 14px;
      z-index: 10;
    }}
    .s3-width-num {{
      font-family: 'ArchivoBlackCustom', sans-serif;
      font-size: 56px;
      color: #fff;
    }}
    .s3-width-lbl {{
      font-size: 20px;
      letter-spacing: 2px;
      color: #fca5a5;
    }}

    /* SCENE 4: 1965 Crisis Board */
    .board-wrap {{
      position: absolute;
      inset: 118px 90px 140px 90px;
      display: flex;
      flex-direction: column;
      justify-content: center;
    }}
    .board-header {{
      display: flex;
      justify-content: space-between;
      align-items: flex-end;
      margin-bottom: 36px;
      border-bottom: 2px solid rgba(255,255,255,0.12);
      padding-bottom: 22px;
    }}
    .board-title {{
      font-family: 'ArchivoBlackCustom', sans-serif;
      font-size: 68px;
      letter-spacing: -1px;
    }}
    .board-year {{
      font-family: 'ArchivoBlackCustom', sans-serif;
      font-size: 68px;
      color: var(--red);
    }}
    .crisis-grid {{
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 28px;
    }}
    .crisis-card {{
      background: linear-gradient(145deg, rgba(20, 26, 38, 0.96), rgba(10, 14, 22, 0.98));
      border: 1px solid rgba(255,255,255,0.12);
      border-left: 8px solid var(--red);
      border-radius: 18px;
      padding: 36px 40px;
      opacity: 0;
      transform: translateY(24px);
    }}
    .card-kicker {{
      font-size: 20px;
      letter-spacing: 2px;
      color: #94a3b8;
      margin-bottom: 12px;
    }}
    .card-num {{
      font-family: 'ArchivoBlackCustom', sans-serif;
      font-size: 76px;
      line-height: 1.05;
      color: #ffffff;
    }}
    .card-num.red {{ color: #f87171; }}
    .card-note {{
      font-family: 'RobotoSlabCustom', sans-serif;
      font-size: 24px;
      color: #cbd5e1;
      margin-top: 10px;
    }}

    /* SCENE 5: 3-Pillar Wealth Machine */
    .s5-bg-photo {{
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      object-fit: cover;
      filter: brightness(0.22) saturate(0.7);
      transform: scale(1.06);
    }}
    .pillars-grid {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 30px;
      margin-bottom: 34px;
    }}
    .pillar-card {{
      background: rgba(12, 17, 26, 0.92);
      border: 1px solid rgba(245, 183, 49, 0.35);
      border-top: 7px solid var(--amber);
      border-radius: 18px;
      padding: 34px 30px;
      opacity: 0;
      transform: translateY(30px);
    }}
    .pillar-idx {{
      font-family: 'ArchivoBlackCustom', sans-serif;
      font-size: 24px;
      color: var(--amber);
      margin-bottom: 12px;
    }}
    .pillar-name {{
      font-family: 'ArchivoBlackCustom', sans-serif;
      font-size: 40px;
      line-height: 1.1;
      color: #fff;
      margin-bottom: 14px;
    }}
    .pillar-desc {{
      font-family: 'RobotoSlabCustom', sans-serif;
      font-size: 23px;
      line-height: 1.4;
      color: #cbd5e1;
    }}
    .s5-total-bar {{
      background: linear-gradient(90deg, rgba(245, 183, 49, 0.16), rgba(229, 37, 33, 0.16));
      border: 2px solid var(--amber);
      border-radius: 18px;
      padding: 26px 42px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      opacity: 0;
    }}
    .s5-total-lbl {{
      font-size: 28px;
      letter-spacing: 2px;
      color: #fde68a;
    }}
    .s5-total-val {{
      font-family: 'ArchivoBlackCustom', sans-serif;
      font-size: 64px;
      color: #ffffff;
    }}

    /* SCENE 6: GDP Racing Chart */
    .chart-wrap {{
      background: rgba(12, 16, 24, 0.9);
      border: 1px solid rgba(255,255,255,0.12);
      border-radius: 22px;
      padding: 40px 48px;
    }}
    .bar-row {{
      margin-bottom: 34px;
    }}
    .bar-row:last-child {{ margin-bottom: 0; }}
    .bar-meta {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      margin-bottom: 10px;
    }}
    .bar-country {{
      font-family: 'ArchivoBlackCustom', sans-serif;
      font-size: 32px;
      color: #f1f5f9;
    }}
    .bar-country.sg {{ color: var(--amber); font-size: 38px; }}
    .bar-val {{
      font-family: 'ArchivoBlackCustom', sans-serif;
      font-size: 36px;
      color: #e2e8f0;
    }}
    .bar-val.sg {{ color: #ffffff; font-size: 46px; }}
    .bar-track {{
      width: 100%;
      height: 50px;
      background: rgba(255,255,255,0.07);
      border-radius: 12px;
      overflow: hidden;
    }}
    .bar-fill {{
      height: 100%;
      width: 2%;
      border-radius: 12px;
    }}
    .fill-sg {{
      background: linear-gradient(90deg, #e52521 0%, #ff5e00 60%, #f5b731 100%);
      box-shadow: 0 0 24px rgba(245,183,49,0.45);
    }}
    .fill-uk {{ background: linear-gradient(90deg, #2563eb, #60a5fa); }}
    .fill-my {{ background: linear-gradient(90deg, #0d9488, #2dd4bf); }}
    .fill-wd {{ background: linear-gradient(90deg, #475569, #94a3b8); }}
    .overtake-pill {{
      display: inline-block;
      background: var(--red);
      color: #fff;
      font-size: 22px;
      padding: 8px 20px;
      border-radius: 999px;
      margin-left: 18px;
      opacity: 0;
    }}

    /* SCENE 7: Reclamation & Skyline */
    .s7-skyline {{
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      object-fit: cover;
      opacity: 0;
      filter: brightness(0.65) contrast(1.08);
    }}
    .s7-panel {{
      position: absolute;
      left: 88px;
      top: 155px;
      width: 780px;
      background: rgba(8, 12, 18, 0.88);
      border: 2px solid rgba(45, 212, 191, 0.5);
      border-radius: 22px;
      padding: 40px 44px;
      z-index: 10;
    }}
    .s7-stat-row {{
      display: flex;
      gap: 32px;
      margin-top: 26px;
    }}
    .s7-num {{
      font-family: 'ArchivoBlackCustom', sans-serif;
      font-size: 72px;
      color: var(--cyan);
    }}
    .s7-lbl {{ font-size: 20px; color: #cbd5e1; letter-spacing: 1.5px; }}

    /* SCENE 8: Closer Split */
    .s8-left-img {{
      position: absolute;
      left: -38px;
      bottom: 90px;
      height: 740px;
      width: auto;
      opacity: 0.94;
      filter: drop-shadow(0 20px 50px rgba(0,0,0,0.9));
    }}
    .s8-right-sky {{
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      object-fit: cover;
      opacity: 0.28;
      filter: blur(2px) brightness(0.6);
    }}
    .s8-right-img {{
      position: absolute;
      right: 28px;
      bottom: 90px;
      height: 740px;
      width: auto;
      filter: drop-shadow(0 20px 50px rgba(0,0,0,0.9));
    }}
    .s8-center {{
      position: absolute;
      left: 525px;
      right: 525px;
      top: 235px;
      text-align: center;
      background: rgba(6, 8, 12, 0.88);
      border: 2px solid rgba(245, 183, 49, 0.6);
      border-radius: 24px;
      padding: 42px 36px;
      box-shadow: 0 30px 90px rgba(0,0,0,0.9);
      z-index: 15;
    }}
    .s8-big {{
      font-family: 'ArchivoBlackCustom', sans-serif;
      font-size: 62px;
      line-height: 1.08;
      color: #fff;
      margin-top: 14px;
    }}
    .s8-big span {{
      background: linear-gradient(180deg, #ff3b30 0%, #f5b731 100%);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }}
  </style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total_dur}" data-width="1920" data-height="1080">
  <div class="grid-bg"></div>

  <!-- HUD -->
  <div class="hud-top">
    <div class="hud-badge"><span class="hud-dot"></span><span id="hud-chapter">CASE STUDY // SINGAPORE 1965</span></div>
    <div class="hud-progress-track"><div class="hud-progress-fill" id="hud-progress"></div></div>
  </div>

  <!-- SCENE 1 -->
  <section class="scene" id="scene1">
    <div class="s1-left">
      <div class="s1-tag">AUGUST 9, 1965 · SINGAPORE</div>
      <h1 class="s1-h1">KICKED OUT<span class="accent">WITH NOTHING</span></h1>
      <div class="s1-stamp" id="s1-stamp">EXPELLED FROM MALAYSIA</div>
      <div class="s1-chips">
        <div class="s1-chip" id="s1-c1"><span>ZERO</span> OIL</div>
        <div class="s1-chip" id="s1-c2"><span>ZERO</span> GOLD</div>
        <div class="s1-chip" id="s1-c3"><span>ZERO</span> FRESH WATER</div>
      </div>
    </div>
    <div class="s1-photo-frame">
      <img class="s1-photo" id="s1-photo" src="assets/photos/lky_1966_solo.jpg" alt="Lee Kuan Yew 1960s" />
      <div class="s1-photo-vignette"></div>
      <div class="s1-photo-caption">PRIME MINISTER LEE KUAN YEW · ARCHIVAL PORTRAIT</div>
    </div>
  </section>

  <!-- SCENE 2: 3D Globe Zoom -->
  <section class="scene" id="scene2">
    <canvas class="full-canvas" id="globeCanvas" width="1920" height="1080"></canvas>
    <div class="s2-callout">
      <div class="s2-title">ONE DETAIL ON THE MAP</div>
      <div class="s2-sub" id="s2-sub">MALAY PENINSULA → STRAIT OF MALACCA (1.29°N, 103.85°E)</div>
    </div>
  </section>

  <!-- SCENE 3: Chokepoint Maritime Map -->
  <section class="scene" id="scene3">
    <canvas class="full-canvas" id="seaCanvas" width="1920" height="1080"></canvas>
    <div class="s3-width-badge">
      <div class="s3-width-lbl">PHILLIPS CHANNEL BOTTLENECK</div>
      <div class="s3-width-num">2.8 KM WIDE</div>
    </div>
    <div class="s3-stat-box">
      <div class="s3-stat-kicker">GLOBAL MARITIME CHOKEPOINT</div>
      <div class="s3-stat-big" id="s3-pct">0%</div>
      <div class="s3-stat-desc">Of all global seaborne trade squeezes right past Singapore's southern coast.</div>
    </div>
  </section>

  <!-- SCENE 4: 1965 Crisis Board -->
  <section class="scene" id="scene4">
    <div class="board-wrap">
      <div class="board-header">
        <div class="board-title">1965 SURVIVAL DOSSIER</div>
        <div class="board-year">BASELINE: 1965</div>
      </div>
      <div class="crisis-grid">
        <div class="crisis-card" id="c4-1">
          <div class="card-kicker">GDP PER CAPITA</div>
          <div class="card-num red">$516</div>
          <div class="card-note">Below major developing peers; tiny domestic market</div>
        </div>
        <div class="crisis-card" id="c4-2">
          <div class="card-kicker">TOTAL LAND AREA</div>
          <div class="card-num">581 km²</div>
          <div class="card-note">Swamps, crowded slums, zero arable hinterland</div>
        </div>
        <div class="crisis-card" id="c4-3">
          <div class="card-kicker">UNEMPLOYMENT</div>
          <div class="card-num red">&gt;10%</div>
          <div class="card-note">Surging joblessness as British military withdrawal looms</div>
        </div>
        <div class="crisis-card" id="c4-4">
          <div class="card-kicker">NATURAL RESOURCES</div>
          <div class="card-num">ZERO</div>
          <div class="card-note">Oil, coal, timber — even drinking water imported</div>
        </div>
      </div>
    </div>
  </section>

  <!-- SCENE 5: 3-Pillar Wealth Machine -->
  <section class="scene" id="scene5">
    <img class="s5-bg-photo" src="assets/photos/sg_port.jpg" alt="Port of Singapore" />
    <div class="board-wrap">
      <div class="board-header">
        <div class="board-title">THE 3-PILLAR WEALTH ENGINE</div>
        <div class="board-year" style="color:var(--amber)">DISCIPLINE</div>
      </div>
      <div class="pillars-grid">
        <div class="pillar-card" id="p5-1">
          <div class="pillar-idx">PILLAR 01</div>
          <div class="pillar-name">ZERO CORRUPTION</div>
          <div class="pillar-desc">Strict rule of law and anti-graft enforcement made contracts ironclad for global capital.</div>
        </div>
        <div class="pillar-card" id="p5-2">
          <div class="pillar-idx">PILLAR 02</div>
          <div class="pillar-name">17% TAX HUB</div>
          <div class="pillar-desc">Low corporate taxes and world-class port logistics pulled multinationals across Asia.</div>
        </div>
        <div class="pillar-card" id="p5-3">
          <div class="pillar-idx">PILLAR 03</div>
          <div class="pillar-name">GIC + TEMASEK</div>
          <div class="pillar-desc">Sovereign wealth engines compounding national surpluses across global equities & infrastructure.</div>
        </div>
      </div>
      <div class="s5-total-bar" id="s5-bar">
        <div class="s5-total-lbl">COMBINED SOVEREIGN ASSETS (GIC + TEMASEK)</div>
        <div class="s5-total-val">$1,000B+</div>
      </div>
    </div>
  </section>

  <!-- SCENE 6: GDP Race -->
  <section class="scene" id="scene6">
    <div class="board-wrap">
      <div class="board-header">
        <div class="board-title">GDP PER CAPITA SURGE <span class="overtake-pill" id="s6-badge">175× GROWTH · OVERTAKES UK</span></div>
        <div class="board-year" id="s6-year" style="color:var(--amber)">1965</div>
      </div>
      <div class="chart-wrap">
        <div class="bar-row">
          <div class="bar-meta"><span class="bar-country sg">SINGAPORE</span><span class="bar-val sg" id="v-sg">$516</span></div>
          <div class="bar-track"><div class="bar-fill fill-sg" id="b-sg"></div></div>
        </div>
        <div class="bar-row">
          <div class="bar-meta"><span class="bar-country">UNITED KINGDOM</span><span class="bar-val" id="v-uk">$1,850</span></div>
          <div class="bar-track"><div class="bar-fill fill-uk" id="b-uk"></div></div>
        </div>
        <div class="bar-row">
          <div class="bar-meta"><span class="bar-country">MALAYSIA</span><span class="bar-val" id="v-my">$310</span></div>
          <div class="bar-track"><div class="bar-fill fill-my" id="b-my"></div></div>
        </div>
        <div class="bar-row">
          <div class="bar-meta"><span class="bar-country">WORLD AVERAGE</span><span class="bar-val" id="v-wd">$600</span></div>
          <div class="bar-track"><div class="bar-fill fill-wd" id="b-wd"></div></div>
        </div>
      </div>
    </div>
  </section>

  <!-- SCENE 7: Land Reclamation + Skyline -->
  <section class="scene" id="scene7">
    <canvas class="full-canvas" id="reclaimCanvas" width="1920" height="1080"></canvas>
    <img class="s7-skyline" id="s7-skyline" src="assets/photos/sg_skyline.jpg" alt="Marina Bay skyline" />
    <div class="s7-panel">
      <div class="s3-stat-kicker">LAND EXPANSION FROM THE OCEAN</div>
      <div class="s2-title" style="font-size:56px">MANUFACTURING MORE COUNTRY</div>
      <div class="s7-stat-row">
        <div>
          <div class="s7-num" id="s7-km">581</div>
          <div class="s7-lbl">SQUARE KILOMETERS</div>
        </div>
        <div>
          <div class="s7-num" style="color:var(--amber)" id="s7-gain">+0%</div>
          <div class="s7-lbl">RECLAIMED FROM SEA</div>
        </div>
      </div>
    </div>
  </section>

  <!-- SCENE 8: Closer -->
  <section class="scene" id="scene8">
    <img class="s8-right-sky" src="assets/photos/sg_skyline.jpg" alt="Singapore night" />
    <img class="s8-left-img" src="assets/photos/lky_young_bw.png" alt="Young Lee Kuan Yew" />
    <img class="s8-right-img" src="assets/photos/lky_elder_now.png" alt="Senior Lee Kuan Yew" />
    <div class="s8-center">
      <div class="s3-stat-kicker" style="color:var(--amber);font-size:22px">NO OIL · NO GOLD · NO FRESH WATER</div>
      <div class="s8-big">2.8 KM OF OCEAN<br/><span>→ $90,674 SUPERPOWER</span></div>
    </div>
  </section>

  <!-- Synced Caption Bar -->
  <div class="caption-bar">
    <div class="caption-pill" id="caption-pill"></div>
  </div>
</div>

<script>
const SCENES = {json.dumps(scenes_meta)};
const CUES = {json.dumps(cues)};
const TOTAL_DUR = {total_dur};

// ---- Helpers for geo projection ----
function drawPolygonList(ctx, rings, projectFn) {{
  ctx.beginPath();
  for (const ring of rings) {{
    let started = false;
    for (let i = 0; i < ring.length; i++) {{
      const p = projectFn(ring[i][0], ring[i][1]);
      if (!p) {{ started = false; continue; }}
      if (!started) {{ ctx.moveTo(p[0], p[1]); started = true; }}
      else ctx.lineTo(p[0], p[1]);
    }}
    ctx.closePath();
  }}
}}

// ---- Scene 2: 3D Atmospheric Orthographic Globe Canvas ----
function renderGlobe(progress) {{
  const canvas = document.getElementById('globeCanvas');
  const ctx = canvas.getContext('2d');
  const W = 1920, H = 1080;
  ctx.clearRect(0, 0, W, H);

  // Subtle starfield (deterministic positions)
  ctx.fillStyle = '#05070b';
  ctx.fillRect(0, 0, W, H);
  for (let i = 0; i < 120; i++) {{
    const sx = ((i * 7919) % W);
    const sy = ((i * 6271) % H);
    const a = 0.2 + ((i * 37) % 60) / 100;
    ctx.fillStyle = `rgba(220,235,255,${{a}})`;
    ctx.fillRect(sx, sy, (i % 3 === 0 ? 2.5 : 1.5), (i % 3 === 0 ? 2.5 : 1.5));
  }}

  // Ease progress smoothly
  const t = progress < 0.5 ? 2*progress*progress : 1 - Math.pow(-2*progress+2, 2)/2;
  const centerLon = (68 + (103.85 - 68) * t) * Math.PI / 180;
  const centerLat = (24 + (1.29 - 24) * t) * Math.PI / 180;
  // Radius expands from 410 (globe fit) -> 2400 (Southeast Asia & Strait close-up)
  const R = 410 * Math.pow(6.2, Math.pow(t, 1.35));
  const cx = W * 0.56, cy = H * 0.52;

  // Atmospheric outer glow
  const glow = ctx.createRadialGradient(cx, cy, R * 0.92, cx, cy, R * 1.18);
  glow.addColorStop(0, 'rgba(56, 189, 248, 0.34)');
  glow.addColorStop(0.6, 'rgba(30, 64, 175, 0.14)');
  glow.addColorStop(1, 'rgba(0, 0, 0, 0)');
  ctx.fillStyle = glow;
  ctx.beginPath();
  ctx.arc(cx, cy, R * 1.18, 0, Math.PI * 2);
  ctx.fill();

  // Ocean sphere
  const ocean = ctx.createRadialGradient(cx - R * 0.25, cy - R * 0.25, R * 0.1, cx, cy, R);
  ocean.addColorStop(0, '#0f2847');
  ocean.addColorStop(0.7, '#09182e');
  ocean.addColorStop(1, '#040a14');
  ctx.fillStyle = ocean;
  ctx.beginPath();
  ctx.arc(cx, cy, R, 0, Math.PI * 2);
  ctx.fill();

  ctx.save();
  ctx.beginPath();
  ctx.arc(cx, cy, R, 0, Math.PI * 2);
  ctx.clip();

  // Lat/Lon graticule
  ctx.strokeStyle = 'rgba(148, 163, 184, 0.10)';
  ctx.lineWidth = 1.2;
  const ortho = (lonDeg, latDeg) => {{
    const lam = lonDeg * Math.PI / 180;
    const phi = latDeg * Math.PI / 180;
    const cosc = Math.sin(centerLat)*Math.sin(phi) + Math.cos(centerLat)*Math.cos(phi)*Math.cos(lam - centerLon);
    if (cosc < -0.02) return null;
    const x = cx + R * Math.cos(phi) * Math.sin(lam - centerLon);
    const y = cy - R * (Math.cos(centerLat)*Math.sin(phi) - Math.sin(centerLat)*Math.cos(phi)*Math.cos(lam - centerLon));
    return [x, y];
  }};

  for (let lat = -60; lat <= 60; lat += 20) {{
    ctx.beginPath();
    let st = false;
    for (let lon = -180; lon <= 180; lon += 4) {{
      const p = ortho(lon, lat);
      if (!p) {{ st = false; continue; }}
      if (!st) {{ ctx.moveTo(p[0], p[1]); st = true; }} else ctx.lineTo(p[0], p[1]);
    }}
    ctx.stroke();
  }}
  for (let lon = -180; lon < 180; lon += 20) {{
    ctx.beginPath();
    let st = false;
    for (let lat = -80; lat <= 80; lat += 4) {{
      const p = ortho(lon, lat);
      if (!p) {{ st = false; continue; }}
      if (!st) {{ ctx.moveTo(p[0], p[1]); st = true; }} else ctx.lineTo(p[0], p[1]);
    }}
    ctx.stroke();
  }}

  // World landmasses
  ctx.fillStyle = '#1f2937';
  ctx.strokeStyle = '#475569';
  ctx.lineWidth = 1.3;
  for (const ring of window.GEO_WORLD) {{
    let anyVis = false;
    ctx.beginPath();
    let st = false;
    for (let i = 0; i < ring.length; i++) {{
      const p = ortho(ring[i][0], ring[i][1]);
      if (!p) {{ st = false; continue; }}
      anyVis = true;
      if (!st) {{ ctx.moveTo(p[0], p[1]); st = true; }} else ctx.lineTo(p[0], p[1]);
    }}
    if (anyVis) {{ ctx.fill(); ctx.stroke(); }}
  }}

  // Detailed SEA polygons when zoomed in
  if (t > 0.35 && window.GEO_SEA) {{
    ctx.globalAlpha = Math.min(1, (t - 0.35) / 0.3);
    for (const [code, rings] of Object.entries(window.GEO_SEA)) {{
      ctx.fillStyle = code === 'SGP' ? '#e52521' : (code === 'MYS' ? '#334155' : '#233044');
      ctx.strokeStyle = code === 'SGP' ? '#f5b731' : '#64748b';
      ctx.lineWidth = code === 'SGP' ? 3 : 1.5;
      drawPolygonList(ctx, rings, ortho);
      ctx.fill();
      ctx.stroke();
    }}
    ctx.globalAlpha = 1;
  }}

  // Target Singapore beacon
  const sp = ortho(103.85, 1.29);
  if (sp) {{
    const pulse = 18 + 18 * Math.sin(progress * Math.PI * 10);
    ctx.strokeStyle = 'rgba(245, 183, 49, 0.85)';
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.arc(sp[0], sp[1], pulse, 0, Math.PI * 2);
    ctx.stroke();

    ctx.fillStyle = '#e52521';
    ctx.beginPath();
    ctx.arc(sp[0], sp[1], 10, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#ffffff';
    ctx.lineWidth = 3;
    ctx.stroke();

    if (t > 0.45) {{
      ctx.fillStyle = '#f8fafc';
      ctx.font = '900 32px ArchivoBlackCustom, sans-serif';
      ctx.fillText('SINGAPORE', sp[0] + 28, sp[1] - 12);
      ctx.fillStyle = '#f5b731';
      ctx.font = '700 22px PretendardCustom, sans-serif';
      ctx.fillText('STRAIT OF MALACCA', sp[0] + 28, sp[1] + 20);
    }}
  }}
  ctx.restore();
}}

// ---- Scene 3: Tactical Strait of Malacca Maritime Chokepoint Map ----
function renderSeaMap(progress) {{
  const canvas = document.getElementById('seaCanvas');
  const ctx = canvas.getContext('2d');
  const W = 1920, H = 1080;

  ctx.fillStyle = '#06111e';
  ctx.fillRect(0, 0, W, H);

  // Subtle bathymetry ocean gradient centered on Malacca Strait
  const og = ctx.createRadialGradient(W * 0.48, H * 0.56, 60, W * 0.48, H * 0.56, 780);
  og.addColorStop(0, '#0e324a');
  og.addColorStop(0.55, '#081b2c');
  og.addColorStop(1, '#040911');
  ctx.fillStyle = og;
  ctx.fillRect(0, 0, W, H);

  // Mercator box: lon 95..112, lat -3..9
  const lon0 = 94.5, lon1 = 111.5, lat0 = -3.2, lat1 = 8.6;
  const proj = (lon, lat) => [
    ((lon - lon0) / (lon1 - lon0)) * W,
    H - ((lat - lat0) / (lat1 - lat0)) * H,
  ];

  // Grid lines
  ctx.strokeStyle = 'rgba(45, 212, 191, 0.08)';
  ctx.lineWidth = 1;
  for (let gx = 96; gx <= 110; gx += 2) {{
    const p = proj(gx, 0);
    ctx.beginPath(); ctx.moveTo(p[0], 0); ctx.lineTo(p[0], H); ctx.stroke();
  }}
  for (let gy = -2; gy <= 8; gy += 2) {{
    const p = proj(100, gy);
    ctx.beginPath(); ctx.moveTo(0, p[1]); ctx.lineTo(W, p[1]); ctx.stroke();
  }}

  // Draw landmasses
  if (window.GEO_SEA) {{
    for (const [code, rings] of Object.entries(window.GEO_SEA)) {{
      ctx.fillStyle = code === 'SGP' ? '#b91c1c' : (code === 'MYS' ? '#1e293b' : '#151e2c');
      ctx.strokeStyle = code === 'SGP' ? '#f5b731' : '#334155';
      ctx.lineWidth = code === 'SGP' ? 4 : 2;
      drawPolygonList(ctx, rings, proj);
      ctx.fill();
      ctx.stroke();
    }}
  }}

  // Shipping corridor waypoints from Indian Ocean -> Strait of Malacca -> Phillips Channel -> South China Sea
  const route = [
    [95.0, 6.2],
    [97.8, 4.8],
    [100.2, 3.1],
    [102.3, 1.85],
    [103.85, 1.18], // Phillips Channel right south of Singapore
    [104.8, 1.5],
    [107.2, 4.2],
    [110.8, 7.6],
  ].map(([lo, la]) => proj(lo, la));

  // Glow path
  ctx.save();
  ctx.strokeStyle = 'rgba(45, 212, 191, 0.25)';
  ctx.lineWidth = 18;
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  ctx.beginPath();
  route.forEach((pt, idx) => idx === 0 ? ctx.moveTo(pt[0], pt[1]) : ctx.lineTo(pt[0], pt[1]));
  ctx.stroke();

  ctx.strokeStyle = '#2dd4bf';
  ctx.lineWidth = 4;
  ctx.setLineDash([16, 12]);
  ctx.lineDashOffset = -progress * 420;
  ctx.stroke();
  ctx.restore();

  // Animated cargo ships gliding along route
  const segLens = [];
  let totalLen = 0;
  for (let i = 0; i < route.length - 1; i++) {{
    const d = Math.hypot(route[i+1][0] - route[i][0], route[i+1][1] - route[i][1]);
    segLens.push(d);
    totalLen += d;
  }}
  const pointAt = (u) => {{
    let target = ((u % 1) + 1) % 1 * totalLen;
    for (let i = 0; i < segLens.length; i++) {{
      if (target <= segLens[i]) {{
        const f = target / segLens[i];
        return [
          route[i][0] + (route[i+1][0] - route[i][0]) * f,
          route[i][1] + (route[i+1][1] - route[i][1]) * f,
        ];
      }}
      target -= segLens[i];
    }}
    return route[route.length - 1];
  }};

  for (let k = 0; k < 14; k++) {{
    const pt = pointAt(k / 14 + progress * 0.9);
    ctx.fillStyle = '#f5b731';
    ctx.shadowColor = '#f5b731';
    ctx.shadowBlur = 14;
    ctx.beginPath();
    ctx.arc(pt[0], pt[1], 7, 0, Math.PI * 2);
    ctx.fill();
  }}
  ctx.shadowBlur = 0;

  // Phillips Channel pulsing target ring
  const cp = proj(103.85, 1.18);
  const pulseR = 26 + 22 * Math.abs(Math.sin(progress * Math.PI * 6));
  ctx.strokeStyle = 'rgba(229, 37, 33, 0.92)';
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.arc(cp[0], cp[1], pulseR, 0, Math.PI * 2);
  ctx.stroke();

  ctx.fillStyle = '#ffffff';
  ctx.font = '900 30px ArchivoBlackCustom, sans-serif';
  ctx.fillText('MALAYSIA', ...proj(101.6, 4.2));
  ctx.fillText('SUMATRA', ...proj(98.5, 1.2));
  ctx.fillStyle = '#f5b731';
  ctx.fillText('SINGAPORE', cp[0] - 20, cp[1] - 48);

  const pct = Math.round(Math.min(1, progress * 1.45) * 30);
  document.getElementById('s3-pct').textContent = pct + '%';
}}

// ---- Scene 7: Reclaimed Island Blueprint ----
function renderReclaim(progress) {{
  const canvas = document.getElementById('reclaimCanvas');
  const ctx = canvas.getContext('2d');
  const W = 1920, H = 1080;
  ctx.fillStyle = '#060c14';
  ctx.fillRect(0, 0, W, H);

  const lon0 = 103.55, lon1 = 104.12, lat0 = 1.16, lat1 = 1.50;
  const proj = (lon, lat) => [
    W * 0.42 + ((lon - lon0) / (lon1 - lon0)) * (W * 0.54),
    H - (H * 0.14 + ((lat - lat0) / (lat1 - lat0)) * (H * 0.72)),
  ];

  // Blueprint grid
  ctx.strokeStyle = 'rgba(45, 212, 191, 0.10)';
  ctx.lineWidth = 1;
  for (let x = 0; x < W; x += 60) {{ ctx.beginPath(); ctx.moveTo(x,0); ctx.lineTo(x,H); ctx.stroke(); }}
  for (let y = 0; y < H; y += 60) {{ ctx.beginPath(); ctx.moveTo(0,y); ctx.lineTo(W,y); ctx.stroke(); }}

  if (window.GEO_SGP && window.GEO_SGP.length) {{
    // Expanded modern reclamation perimeter glow
    const grow = Math.min(1, progress * 1.4);
    ctx.save();
    ctx.fillStyle = `rgba(45, 212, 191, ${{0.28 * grow}})`;
    ctx.strokeStyle = '#2dd4bf';
    ctx.lineWidth = 4 + grow * 14;
    ctx.lineJoin = 'round';
    drawPolygonList(ctx, window.GEO_SGP, proj);
    ctx.stroke();
    ctx.fill();
    ctx.restore();

    // Inner core 1965 landmass
    ctx.fillStyle = '#1e293b';
    ctx.strokeStyle = '#f8fafc';
    ctx.lineWidth = 3;
    drawPolygonList(ctx, window.GEO_SGP, proj);
    ctx.fill();
    ctx.stroke();
  }}

  const km = Math.round(581 + (735 - 581) * Math.min(1, progress * 1.45));
  const gain = (26.5 * Math.min(1, progress * 1.45)).toFixed(1);
  document.getElementById('s7-km').textContent = km + ' km²';
  document.getElementById('s7-gain').textContent = '+' + gain + '%';
}}

// ---- Master GSAP Timeline (100% pure function of time) ----
const tl = gsap.timeline({{ paused: true }});
window.__timelines = window.__timelines || {{}};
window.__timelines["main"] = tl;

// Global progress bar & synced subtitle update across whole duration
const proxyGlobal = {{ t: 0 }};
tl.to(proxyGlobal, {{
  t: TOTAL_DUR,
  duration: TOTAL_DUR,
  ease: "none",
  onUpdate: () => {{
    const now = proxyGlobal.t;
    document.getElementById('hud-progress').style.width = ((now / TOTAL_DUR) * 100).toFixed(2) + '%';
    const cue = CUES.find(c => now >= c.t0 && now <= c.t1);
    const pill = document.getElementById('caption-pill');
    if (cue) {{
      pill.textContent = cue.text;
      pill.style.opacity = '1';
    }} else {{
      pill.style.opacity = '0';
    }}
  }}
}}, 0);

// Scene cross-fades & internal choreography
const s = SCENES;

// Scene 1
tl.set("#scene1", {{ opacity: 1 }}, s[0].start);
tl.to("#s1-photo", {{ scale: 1.09, duration: s[0].dur, ease: "none" }}, s[0].start);
tl.to("#s1-stamp", {{ opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.8)" }}, s[0].start + 3.8);
tl.to("#s1-c1", {{ opacity: 1, y: 0, duration: 0.4 }}, s[0].start + 9.2);
tl.to("#s1-c2", {{ opacity: 1, y: 0, duration: 0.4 }}, s[0].start + 10.6);
tl.to("#s1-c3", {{ opacity: 1, y: 0, duration: 0.4 }}, s[0].start + 12.1);
tl.to("#scene1", {{ opacity: 0, duration: 0.45 }}, s[1].start - 0.1);

// Scene 2: 3D Globe
const p2 = {{ p: 0 }};
tl.to("#scene2", {{ opacity: 1, duration: 0.45 }}, s[1].start);
tl.to(p2, {{
  p: 1,
  duration: s[1].dur,
  ease: "none",
  onUpdate: () => renderGlobe(p2.p)
}}, s[1].start);
tl.to("#scene2", {{ opacity: 0, duration: 0.45 }}, s[2].start - 0.1);

// Scene 3: Malacca Map
const p3 = {{ p: 0 }};
tl.to("#scene3", {{ opacity: 1, duration: 0.45 }}, s[2].start);
tl.to(p3, {{
  p: 1,
  duration: s[2].dur,
  ease: "none",
  onUpdate: () => renderSeaMap(p3.p)
}}, s[2].start);
tl.to("#scene3", {{ opacity: 0, duration: 0.45 }}, s[3].start - 0.1);

// Scene 4: Crisis Cards
tl.to("#scene4", {{ opacity: 1, duration: 0.45 }}, s[3].start);
tl.to("#c4-1", {{ opacity: 1, y: 0, duration: 0.5, ease: "power3.out" }}, s[3].start + 2.0);
tl.to("#c4-2", {{ opacity: 1, y: 0, duration: 0.5, ease: "power3.out" }}, s[3].start + 5.5);
tl.to("#c4-3", {{ opacity: 1, y: 0, duration: 0.5, ease: "power3.out" }}, s[3].start + 9.0);
tl.to("#c4-4", {{ opacity: 1, y: 0, duration: 0.5, ease: "power3.out" }}, s[3].start + 12.0);
tl.to("#scene4", {{ opacity: 0, duration: 0.45 }}, s[4].start - 0.1);

// Scene 5: 3 Pillars
tl.to("#scene5", {{ opacity: 1, duration: 0.45 }}, s[4].start);
tl.to("#p5-1", {{ opacity: 1, y: 0, duration: 0.55, ease: "power3.out" }}, s[4].start + 3.2);
tl.to("#p5-2", {{ opacity: 1, y: 0, duration: 0.55, ease: "power3.out" }}, s[4].start + 6.5);
tl.to("#p5-3", {{ opacity: 1, y: 0, duration: 0.55, ease: "power3.out" }}, s[4].start + 10.5);
tl.to("#s5-bar", {{ opacity: 1, duration: 0.55, ease: "power2.out" }}, s[4].start + 13.8);
tl.to("#scene5", {{ opacity: 0, duration: 0.45 }}, s[5].start - 0.1);

// Scene 6: GDP Race
const p6 = {{ p: 0 }};
tl.to("#scene6", {{ opacity: 1, duration: 0.45 }}, s[5].start);
tl.to(p6, {{
  p: 1,
  duration: s[5].dur - 2.0,
  ease: "power2.inOut",
  onUpdate: () => {{
    const t = p6.p;
    const yr = Math.round(1965 + (2024 - 1965) * t);
    const sg = Math.round(516 + (90674 - 516) * Math.pow(t, 1.45));
    const uk = Math.round(1850 + (52637 - 1850) * Math.pow(t, 0.95));
    const my = Math.round(310 + (13142 - 310) * t);
    const wd = Math.round(600 + (13800 - 600) * t);
    const maxV = 95000;
    document.getElementById('s6-year').textContent = yr;
    document.getElementById('v-sg').textContent = '$' + sg.toLocaleString();
    document.getElementById('v-uk').textContent = '$' + uk.toLocaleString();
    document.getElementById('v-my').textContent = '$' + my.toLocaleString();
    document.getElementById('v-wd').textContent = '$' + wd.toLocaleString();
    document.getElementById('b-sg').style.width = Math.max(2, (sg / maxV) * 100) + '%';
    document.getElementById('b-uk').style.width = Math.max(2, (uk / maxV) * 100) + '%';
    document.getElementById('b-my').style.width = Math.max(2, (my / maxV) * 100) + '%';
    document.getElementById('b-wd').style.width = Math.max(2, (wd / maxV) * 100) + '%';
    document.getElementById('s6-badge').style.opacity = sg > uk ? '1' : '0';
  }}
}}, s[5].start + 0.8);
tl.to("#scene6", {{ opacity: 0, duration: 0.45 }}, s[6].start - 0.1);

// Scene 7: Land Reclamation -> Skyline
const p7 = {{ p: 0 }};
tl.to("#scene7", {{ opacity: 1, duration: 0.45 }}, s[6].start);
tl.to(p7, {{
  p: 1,
  duration: s[6].dur * 0.75,
  ease: "none",
  onUpdate: () => renderReclaim(p7.p)
}}, s[6].start);
tl.to("#s7-skyline", {{ opacity: 0.9, duration: 1.8, ease: "power2.inOut" }}, s[6].start + s[6].dur * 0.55);
tl.to("#scene7", {{ opacity: 0, duration: 0.45 }}, s[7].start - 0.1);

// Scene 8: Closer
tl.to("#scene8", {{ opacity: 1, duration: 0.6 }}, s[7].start);

// Update top HUD chapter title deterministically per scene
const chapters = [
  "CHAPTER 01 // AUGUST 9, 1965",
  "CHAPTER 02 // GEOGRAPHY REVEAL",
  "CHAPTER 03 // 2.8 KM CHOKEPOINT",
  "CHAPTER 04 // 1965 SURVIVAL ODDS",
  "CHAPTER 05 // 3-PILLAR ENGINE",
  "CHAPTER 06 // $516 TO $90,674",
  "CHAPTER 07 // +26.5% NEW LAND",
  "CHAPTER 08 // THE SUPERPOWER"
];
SCENES.forEach((sc, idx) => {{
  tl.call(() => {{ document.getElementById('hud-chapter').textContent = chapters[idx]; }}, [], sc.start + 0.05);
}});

tl.seek(0);
renderGlobe(0);
renderSeaMap(0);
renderReclaim(0);
</script>
</body>
</html>
"""
    out = HF / "index.html"
    out.write_text(html, encoding="utf-8")
    print(f"Wrote {out} ({total_dur}s)")


if __name__ == "__main__":
    build_geo_js()
    build_html()
