"""Build Ground C style Singapore 1965 / Lee Kuan Yew thumbnail (1280x720 + 320x180)."""
import base64
import subprocess
from pathlib import Path
from PIL import Image

ROOT = Path("/Users/wonjonghyuk/Downloads/volcanokit/singapore-1965-doc")
CHROME = "/Users/wonjonghyuk/Library/Caches/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-mac-arm64/chrome-headless-shell"
FONT_ARCHIVO = Path("/Users/wonjonghyuk/volcano-shorts/_tools/thumb/fonts/ArchivoBlack-Regular.ttf")
FONT_PRETENDARD = Path("/Users/wonjonghyuk/volcano-shorts/_tools/thumb/fonts/Pretendard-Black.ttf")


def b64_uri(path: Path, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def build_html() -> str:
    bg_uri = b64_uri(ROOT / "assets/thumb_bg.png", "image/png")
    bw_uri = b64_uri(ROOT / "thumb/lky_young_bw.png", "image/png")
    now_uri = b64_uri(ROOT / "thumb/lky_elder_now.png", "image/png")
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
  }}
  @font-face {{
    font-family: 'PretendardCustom';
    src: url('{pretendard_uri}') format('truetype');
    font-weight: 900;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 1280px; height: 720px; overflow: hidden; background: #060608; }}
  .canvas {{ position: relative; width: 1280px; height: 720px; overflow: hidden; }}
  .bg {{ position: absolute; inset: 0; width: 1280px; height: 720px; object-fit: cover; z-index: 1; }}
  .left-vignette {{
    position: absolute; inset: 0; z-index: 2; pointer-events: none;
    background: radial-gradient(ellipse 52% 65% at 22% 44%,
      rgba(255,255,255,0.03) 0%, rgba(8,10,14,0.16) 52%, rgba(0,0,0,0.58) 100%);
  }}
  .hero-backlight {{
    position: absolute; right: -30px; top: -10px; width: 640px; height: 560px; z-index: 2; pointer-events: none;
    background: radial-gradient(ellipse at 56% 42%,
      rgba(255, 130, 30, 0.34) 0%, rgba(220, 30, 22, 0.24) 42%, rgba(0,0,0,0) 74%);
  }}
  .lky-young {{
    position: absolute; left: -128px; top: 56px; width: 706px; height: auto; z-index: 3;
    filter: drop-shadow(0 12px 28px rgba(0,0,0,0.88));
    -webkit-mask-image: linear-gradient(to bottom, #000 0%, #000 62%, rgba(0,0,0,0.35) 80%, transparent 95%);
    mask-image: linear-gradient(to bottom, #000 0%, #000 62%, rgba(0,0,0,0.35) 80%, transparent 95%);
  }}
  .lky-elder {{
    position: absolute; left: 794px; top: 18px; width: 492px; height: auto; z-index: 4;
    filter: drop-shadow(-8px 6px 24px rgba(0,0,0,0.88)) drop-shadow(0 0 18px rgba(255,95,25,0.24));
    -webkit-mask-image: linear-gradient(to bottom, #000 0%, #000 72%, rgba(0,0,0,0.45) 88%, transparent 100%);
    mask-image: linear-gradient(to bottom, #000 0%, #000 72%, rgba(0,0,0,0.45) 88%, transparent 100%);
  }}
  .bottom-scrim {{
    position: absolute; left: 0; right: 0; bottom: 0; height: 370px; z-index: 5; pointer-events: none;
    background: linear-gradient(to bottom,
      rgba(4,4,6,0.0) 0%, rgba(4,4,6,0.48) 32%, rgba(4,4,6,0.88) 58%, rgba(4,4,6,0.97) 82%, rgba(4,4,6,0.99) 100%);
  }}
  .paper-strip-wrap {{
    position: absolute; left: 32px; top: 20px; transform: rotate(-2.0deg); z-index: 7;
    filter: drop-shadow(0 8px 16px rgba(0,0,0,0.84));
  }}
  .paper-strip {{
    background: linear-gradient(175deg, #FBF8F0 0%, #EFE9DA 100%);
    color: #111111;
    font-family: 'PretendardCustom', 'ArchivoBlackCustom', sans-serif;
    font-weight: 900; font-size: 30px; letter-spacing: -0.4px; line-height: 1.05;
    padding: 12px 24px 11px 22px;
    border-bottom: 3px solid #D3C9B4;
    clip-path: polygon(0.6% 0%, 99.4% 1.5%, 100% 34%, 99.1% 67%, 99.8% 98%, 1.2% 100%, 0% 72%, 0.9% 35%);
  }}
  .tension-svg {{ position: absolute; inset: 0; width: 1280px; height: 720px; z-index: 6; pointer-events: none; }}
  .stamp-wrap {{
    position: absolute; left: 468px; top: 186px; transform: rotate(-10deg); z-index: 7;
    padding: 9px 16px 8px 16px; border: 6px solid #F21B1B; border-radius: 6px;
    background: rgba(14,4,6,0.86);
    box-shadow: 0 10px 26px rgba(0,0,0,0.92), 0 0 24px rgba(242,27,27,0.36), inset 0 0 14px rgba(242,27,27,0.22);
  }}
  .stamp-inner {{ border: 2px solid rgba(255,85,75,0.74); padding: 4px 12px; text-align: center; }}
  .stamp-main {{
    font-family: 'ArchivoBlackCustom', sans-serif; font-weight: 900; font-size: 38px;
    line-height: 1; letter-spacing: 2px; color: #FF2B2B;
  }}
  .stamp-sub {{
    font-family: 'PretendardCustom', sans-serif; font-weight: 900; font-size: 16px;
    letter-spacing: 2.2px; color: #FFB4AC; margin-top: 3px;
  }}
  .headline-svg {{ position: absolute; inset: 0; width: 1280px; height: 720px; z-index: 8; pointer-events: none; }}
</style>
</head>
<body>
<div class="canvas">
  <img class="bg" src="{bg_uri}" alt="bg" />
  <div class="left-vignette"></div>
  <div class="hero-backlight"></div>

  <img class="lky-young" src="{bw_uri}" alt="Lee Kuan Yew 1966" />
  <img class="lky-elder" src="{now_uri}" alt="Lee Kuan Yew" />
  <div class="bottom-scrim"></div>

  <div class="paper-strip-wrap">
    <div class="paper-strip">Kicked out of Malaysia — Aug 9, 1965</div>
  </div>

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
    <g filter="url(#arrowGlow)">
      <polyline points="478,468 538,442 566,458 630,398 654,414 718,350"
        fill="none" stroke="#08080A" stroke-width="22" stroke-linecap="round" stroke-linejoin="round" />
      <polyline points="478,468 538,442 566,458 630,398 654,414 718,350"
        fill="none" stroke="url(#arrowGrad)" stroke-width="12" stroke-linecap="round" stroke-linejoin="round" />
      <polygon points="742,326 688,342 724,380"
        fill="url(#arrowGrad)" stroke="#08080A" stroke-width="5" stroke-linejoin="round" />
    </g>
  </svg>

  <div class="stamp-wrap">
    <div class="stamp-inner">
      <div class="stamp-main">EXPELLED</div>
      <div class="stamp-sub">ZERO OIL · ZERO WATER</div>
    </div>
  </div>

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

    <text x="640" y="572"
      text-anchor="middle" font-family="ArchivoBlackCustom, sans-serif" font-weight="900"
      font-size="88" letter-spacing="-1"
      fill="url(#whiteGrad)" stroke="#000000" stroke-width="20" stroke-linejoin="round"
      paint-order="stroke fill" filter="url(#heavyShadow)">KICKED OUT IN 1965</text>

    <text x="640" y="688"
      text-anchor="middle" font-family="ArchivoBlackCustom, sans-serif" font-weight="900"
      font-size="112" letter-spacing="-1.5"
      fill="url(#fireGrad)" stroke="#000000" stroke-width="23" stroke-linejoin="round"
      paint-order="stroke fill" filter="url(#heavyShadow)">$516 TO $90,000</text>
  </svg>
</div>
</body>
</html>
"""


def main():
    (ROOT / "thumb").mkdir(parents=True, exist_ok=True)
    (ROOT / "out").mkdir(parents=True, exist_ok=True)
    html_path = ROOT / "thumb/thumb.html"
    html_path.write_text(build_html(), encoding="utf-8")

    png_out = ROOT / "thumb/singapore_1965_thumb.png"
    jpg_out = ROOT / "out/singapore_1965_thumb.jpg"
    jpg_320 = ROOT / "out/singapore_1965_thumb_320.jpg"

    subprocess.run([
        CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
        "--force-device-scale-factor=1", "--window-size=1280,720",
        "--virtual-time-budget=1200", f"--screenshot={png_out}", html_path.as_uri()
    ], check=True)

    im = Image.open(png_out).convert("RGB")
    if im.size != (1280, 720):
        im = im.resize((1280, 720), Image.LANCZOS)
    im.save(jpg_out, quality=95, subsampling=0)
    im.resize((320, 180), Image.LANCZOS).save(jpg_320, quality=92)
    print("Saved:", jpg_out, im.size)


if __name__ == "__main__":
    main()
