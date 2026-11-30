"""Quantitative & visual QA for Mariah Carey Ground C thumbnail."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path("/Users/wonjonghyuk/Downloads/volcanokit/mariah-thumb-gc")
OUT = ROOT / "out"
PRO_PATH = OUT / "mariah_gc_pro.jpg"
CLAUDE_PATH = Path("/Users/wonjonghyuk/volcano-shorts/mariah-christmas-en/thumb/out/mariah_thumb_GC_v004.jpg")


def brightness_stats(path: Path, label: str):
    im = Image.open(path).convert("RGB")
    arr = np.asarray(im, dtype=np.float32) / 255.0
    # Perceived luminance (Rec.709) and simple RGB mean
    luma = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
    h = arr.shape[0]
    b1 = int(h * 2 / 3)
    print(f"[{label}] overall_luma={luma.mean():.3f} | top2/3={luma[:b1].mean():.3f} | bottom1/3={luma[b1:].mean():.3f}")


def make_outputs():
    pro = Image.open(PRO_PATH).convert("RGB")
    claude = Image.open(CLAUDE_PATH).convert("RGB")

    # 320x180 mobile preview
    pro_320 = pro.resize((320, 180), Image.LANCZOS)
    p320_path = OUT / "mariah_gc_pro_320.jpg"
    pro_320.save(p320_path, quality=92)
    print("Saved:", p320_path)

    claude_320 = claude.resize((320, 180), Image.LANCZOS)

    # 2x2 comparison grid: 1340 x 680 dark card
    sheet = Image.new("RGB", (1340, 680), (16, 18, 22))
    draw = ImageDraw.Draw(sheet)

    draw.text((20, 14), "BEFORE (Claude GC_v004) - 640x360", fill=(200, 200, 200))
    draw.text((680, 14), "AFTER (Ground C Pro Remake) - 640x360", fill=(255, 190, 90))

    sheet.paste(claude.resize((640, 360), Image.LANCZOS), (20, 40))
    sheet.paste(pro.resize((640, 360), Image.LANCZOS), (680, 40))

    draw.text((20, 424), "MOBILE 320x180 (Claude GC_v004)", fill=(200, 200, 200))
    draw.text((680, 424), "MOBILE 320x180 (Ground C Pro Remake)", fill=(255, 190, 90))

    sheet.paste(claude_320, (180, 456))
    sheet.paste(pro_320, (840, 456))

    cmp_path = OUT / "compare_vs_claude.jpg"
    sheet.save(cmp_path, quality=95)
    print("Saved:", cmp_path)


if __name__ == "__main__":
    brightness_stats(CLAUDE_PATH, "Claude GC_v004")
    brightness_stats(PRO_PATH, "Ground C Pro")
    make_outputs()
