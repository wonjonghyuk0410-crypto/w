"""Build Ground C style Mariah Carey thumbnail (1280x720) via Chromium Headless."""
import base64
import subprocess
from pathlib import Path
from PIL import Image

ROOT = Path("/Users/wonjonghyuk/Downloads/volcanokit/mariah-thumb-gc")
ASSETS = ROOT / "assets"
RENDER = ROOT / "render"
OUT = ROOT / "out"
CHROME = "/Users/wonjonghyuk/Library/Caches/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-mac-arm64/chrome-headless-shell"
FONT_ARCHIVO = Path("/Users/wonjonghyuk/volcano-shorts/_tools/thumb/fonts/ArchivoBlack-Regular.ttf")
FONT_PRETENDARD = Path("/Users/wonjonghyuk/volcano-shorts/_tools/thumb/fonts/Pretendard-Black.ttf")


def b64_uri(path: Path, mime: str) -> str:
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{data}"


def build_html() -> str:
    bg_uri = b64_uri(ASSETS / "bg_groundc.png", "image/png")
    bw_uri = b64_uri(ASSETS / "mariah_90s_bw.png", "image/png")
    now_uri = b64_uri(ASSETS / "mariah_now_bust.png", "image/png")
    archivo_uri = b64_uri(FONT_ARCHIVO, "font/ttf")
    pretendard_uri = b64_uri(FONT_PRETENDARD, "font/ttf")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  @font-face {{
    font-family: 'ArchivoBlackCustom';
    src: url('{archivo_uri}') format('truetype');
    font-weight: 900;
    font-style: normal;
  }}
  @font-face {{
    font-family: 'PretendardCustom';
    src: url('{pretendard_uri}') format('truetype');
    font-weight: 900;
    font-style: normal;
  }}

  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}

  html, body {{
    width: 1280px;
    height: 720px;
    overflow: hidden;
    background: #060608;
  }}

  .canvas {{
    position: relative;
    width: 1280px;
    height: 720px;
    overflow: hidden;
    background: #060608;
  }}

  /* Base generated Ground C documentary backdrop */
  .bg {{
    position: absolute;
    inset: 0;
    width: 1280px;
    height: 720px;
    object-fit: cover;
    z-index: 1;
  }}

  /* Warm red/amber backlight aura strictly BEHIND right hero */
  .hero-backlight {{
    position: absolute;
    right: -40px;
    top: -30px;
    width: 680px;
    height: 580px;
    background: radial-gradient(ellipse at 60% 42%,
      rgba(255, 115, 25, 0.34) 0%,
      rgba(215, 28, 22, 0.24) 38%,
      rgba(0, 0, 0, 0) 72%);
    z-index: 2;
    pointer-events: none;
  }}

  /* Subtle full-width radial dark vignette so left edge has zero vertical box seam */
  .left-vignette {{
    position: absolute;
    inset: 0;
    background: radial-gradient(ellipse 52% 65% at 22% 42%,
      rgba(255, 255, 255, 0.04) 0%,
      rgba(10, 12, 15, 0.12) 48%,
      rgba(0, 0, 0, 0.45) 88%,
      rgba(0, 0, 0, 0.62) 100%);
    z-index: 2;
    pointer-events: none;
  }}

  /* Left 1990s B&W Mariah portrait */
  .mariah-bw {{
    position: absolute;
    left: 44px;
    top: 90px;
    width: 432px;
    height: auto;
    z-index: 3;
    filter: drop-shadow(0 12px 28px rgba(0, 0, 0, 0.85));
    /* Fade torso smoothly below y ~ 470px in page coords */
    -webkit-mask-image: linear-gradient(to bottom, #000 0%, #000 66%, rgba(0,0,0,0.4) 84%, transparent 98%);
    mask-image: linear-gradient(to bottom, #000 0%, #000 66%, rgba(0,0,0,0.4) 84%, transparent 98%);
  }}

  /* Right 2023 Full-color Hero Mariah portrait - ZERO color alteration on face */
  .mariah-now {{
    position: absolute;
    left: 702px;
    top: 8px;
    width: 592px;
    height: auto;
    z-index: 4;
    /* Subtle dark grounding + warm crimson/amber rim aura outside silhouette only */
    filter: drop-shadow(-8px 6px 24px rgba(0, 0, 0, 0.85))
            drop-shadow(0 0 18px rgba(255, 90, 20, 0.26));
  }}

  /* Deep bottom black gradient band matching Ground C bottom-third brightness (~0.16) */
  .bottom-scrim {{
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    height: 360px;
    background: linear-gradient(to bottom,
      rgba(4, 4, 6, 0.0) 0%,
      rgba(4, 4, 6, 0.45) 30%,
      rgba(4, 4, 6, 0.86) 56%,
      rgba(4, 4, 6, 0.96) 80%,
      rgba(4, 4, 6, 0.99) 100%);
    z-index: 5;
    pointer-events: none;
  }}

  /* Top edge subtle dark vignette */
  .top-vignette {{
    position: absolute;
    inset: 0;
    box-shadow: inset 0 28px 60px rgba(0, 0, 0, 0.55);
    z-index: 5;
    pointer-events: none;
  }}

  /* Ground C signature top-left tilted documentary news-clipping paper strip */
  .paper-strip-wrap {{
    position: absolute;
    left: 34px;
    top: 22px;
    transform: rotate(-2.0deg);
    z-index: 7;
    filter: drop-shadow(0 8px 16px rgba(0, 0, 0, 0.82));
  }}

  .paper-strip {{
    position: relative;
    display: inline-block;
    background: linear-gradient(175deg, #FBF8F0 0%, #EFE9DA 100%);
    color: #111111;
    font-family: 'PretendardCustom', 'ArchivoBlackCustom', sans-serif;
    font-weight: 900;
    font-size: 33px;
    letter-spacing: -0.5px;
    line-height: 1.05;
    padding: 13px 26px 12px 24px;
    border-top: 2px solid rgba(255, 255, 255, 0.9);
    border-bottom: 3px solid #D3C9B4;
    /* Subtle jagged edge feel via clip-path */
    clip-path: polygon(
      0.6% 0%, 99.4% 1.5%, 100% 34%, 99.1% 67%, 99.8% 98%,
      1.2% 100%, 0% 72%, 0.9% 35%
    );
  }}

  /* Center tension-zone SVG: stepped red surge arrow + BARRED stamp */
  .tension-svg {{
    position: absolute;
    left: 0;
    top: 0;
    width: 1280px;
    height: 720px;
    z-index: 6;
    pointer-events: none;
  }}

  /* Distressed red rubber stamp - cleanly separated above the surge arrow */
  .stamp-wrap {{
    position: absolute;
    left: 446px;
    top: 196px;
    transform: rotate(-10deg);
    z-index: 7;
    padding: 9px 18px 8px 18px;
    border: 6px solid #F21B1B;
    border-radius: 6px;
    background: rgba(14, 4, 6, 0.84);
    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.92),
                0 0 24px rgba(242, 27, 27, 0.36),
                inset 0 0 14px rgba(242, 27, 27, 0.22);
  }}

  .stamp-inner {{
    border: 2px solid rgba(255, 85, 75, 0.74);
    padding: 4px 12px 4px 12px;
    text-align: center;
  }}

  .stamp-main {{
    font-family: 'ArchivoBlackCustom', sans-serif;
    font-weight: 900;
    font-size: 42px;
    line-height: 1;
    letter-spacing: 2px;
    color: #FF2B2B;
    text-shadow: 0 2px 10px rgba(255, 30, 30, 0.45);
  }}

  .stamp-sub {{
    font-family: 'PretendardCustom', sans-serif;
    font-weight: 900;
    font-size: 18px;
    letter-spacing: 3px;
    color: #FFB4AC;
    margin-top: 3px;
  }}

  /* Bottom massive Ground C 2-line SVG headline */
  .headline-svg {{
    position: absolute;
    left: 0;
    top: 0;
    width: 1280px;
    height: 720px;
    z-index: 8;
    pointer-events: none;
  }}
</style>
</head>
<body>
<div class="canvas">
  <img class="bg" src="{bg_uri}" alt="bg" />
  <div class="left-vignette"></div>
  <div class="hero-backlight"></div>

  <img class="mariah-bw" src="{bw_uri}" alt="1990s Mariah" />
  <img class="mariah-now" src="{now_uri}" alt="Now Mariah" />

  <div class="bottom-scrim"></div>
  <div class="top-vignette"></div>

  <!-- Top left tilted documentary clipping -->
  <div class="paper-strip-wrap">
    <div class="paper-strip">Not allowed on the Hot 100</div>
  </div>

  <!-- Center-seam chart surge arrow from 1994 dark side to present triumph -->
  <svg class="tension-svg" viewBox="0 0 1280 720" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <linearGradient id="arrowGrad" x1="0%" y1="100%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#D91616" />
        <stop offset="55%" stop-color="#FF3B0F" />
        <stop offset="100%" stop-color="#FFAA1D" />
      </linearGradient>
      <filter id="arrowGlow" x="-30%" y="-30%" width="160%" height="160%">
        <feDropShadow dx="0" dy="6" stdDeviation="8" flood-color="#000000" flood-opacity="0.95" />
        <feDropShadow dx="0" dy="0" stdDeviation="6" flood-color="#FF3B0F" flood-opacity="0.6" />
      </filter>
    </defs>

    <!-- Crisp rising stepped chart arrow cleanly separated below the BARRED stamp -->
    <g filter="url(#arrowGlow)">
      <polyline
        points="446,472 504,446 534,462 598,402 622,418 686,356"
        fill="none"
        stroke="#08080A"
        stroke-width="22"
        stroke-linecap="round"
        stroke-linejoin="round" />
      <polyline
        points="446,472 504,446 534,462 598,402 622,418 686,356"
        fill="none"
        stroke="url(#arrowGrad)"
        stroke-width="12"
        stroke-linecap="round"
        stroke-linejoin="round" />
      <!-- Arrowhead -->
      <polygon
        points="712,332 657,348 693,387"
        fill="url(#arrowGrad)"
        stroke="#08080A"
        stroke-width="5"
        stroke-linejoin="round" />
    </g>
  </svg>

  <!-- Red rubber BARRED stamp -->
  <div class="stamp-wrap">
    <div class="stamp-inner">
      <div class="stamp-main">BARRED</div>
      <div class="stamp-sub">1994 RULE</div>
    </div>
  </div>

  <!-- Bottom 2-line heavy Ground C display typography -->
  <svg class="headline-svg" viewBox="0 0 1280 720" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <linearGradient id="fireGrad" x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stop-color="#FF1E1E" />
        <stop offset="52%" stop-color="#FF4D00" />
        <stop offset="100%" stop-color="#FFA600" />
      </linearGradient>
      <linearGradient id="whiteGrad" x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stop-color="#FFFFFF" />
        <stop offset="78%" stop-color="#F6F6F6" />
        <stop offset="100%" stop-color="#DCDCDC" />
      </linearGradient>
      <filter id="heavyShadow" x="-10%" y="-20%" width="120%" height="150%">
        <feDropShadow dx="0" dy="8" stdDeviation="6" flood-color="#000000" flood-opacity="0.98" />
        <feDropShadow dx="0" dy="2" stdDeviation="2" flood-color="#000000" flood-opacity="1.0" />
      </filter>
    </defs>

    <!-- Line 1: Crisp Pure White -->
    <text x="640" y="572"
      text-anchor="middle"
      font-family="ArchivoBlackCustom, sans-serif"
      font-weight="900"
      font-size="90"
      letter-spacing="-1"
      fill="url(#whiteGrad)"
      stroke="#000000"
      stroke-width="20"
      stroke-linejoin="round"
      paint-order="stroke fill"
      filter="url(#heavyShadow)">BLOCKED IN 1994</text>

    <!-- Line 2: Vivid Ground C Red -> Orange Vertical Gradient -->
    <text x="640" y="688"
      text-anchor="middle"
      font-family="ArchivoBlackCustom, sans-serif"
      font-weight="900"
      font-size="108"
      letter-spacing="-1.5"
      fill="url(#fireGrad)"
      stroke="#000000"
      stroke-width="23"
      stroke-linejoin="round"
      paint-order="stroke fill"
      filter="url(#heavyShadow)">22 WEEKS AT #1</text>
  </svg>
</div>
</body>
</html>
"""


def main():
    RENDER.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    html_path = RENDER / "thumb.html"
    html_path.write_text(build_html(), encoding="utf-8")

    png_out = RENDER / "mariah_gc_pro.png"
    jpg_out = OUT / "mariah_gc_pro.jpg"

    cmd = [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--force-device-scale-factor=1",
        "--window-size=1280,720",
        "--virtual-time-budget=1200",
        f"--screenshot={png_out}",
        html_path.as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    if res.stderr:
        print("chrome stderr:", res.stderr.strip()[:400])

    im = Image.open(png_out).convert("RGB")
    if im.size != (1280, 720):
        im = im.resize((1280, 720), Image.LANCZOS)
    im.save(jpg_out, quality=95, subsampling=0)
    print("Rendered:", jpg_out, im.size)


if __name__ == "__main__":
    main()
