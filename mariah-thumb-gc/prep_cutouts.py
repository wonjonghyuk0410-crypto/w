"""Prepare cleaned high-res cutouts for Ground C Mariah Carey thumbnail.

- assets/mariah_now_bust.png: Clean 2023 LOC full-color Mariah bust cutout with plaque edge removed
  and face pixels left completely untouched.
- assets/mariah_90s_bw.png: High-contrast silver-gelatin B&W 1999 Mariah cutout with tightened alpha
  halo removal and smooth lower-torso dark vignette.
"""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

ASSETS = Path("/Users/wonjonghyuk/Downloads/volcanokit/mariah-thumb-gc/assets")


def prep_now_bust():
    src = ASSETS / "mariah_now_bust_raw.png"
    im = Image.open(src).convert("RGBA")
    arr = np.array(im)
    h, w = arr.shape[:2]

    # Remove the slanted black plaque frame sliver in the bottom-right corner
    # Coordinates verified visually on mariah_now_bust_raw.png (1130x1330):
    # Rightmost jacket/hair meets plaque edge along a diagonal from (x=1120, y=970) down to (x=1045, y=1330)
    yy, xx = np.mgrid[0:h, 0:w]
    plaque_x_limit = 1120.0 - (yy - 970.0) * (75.0 / 360.0)
    mask_plaque = (yy >= 960) & (xx >= plaque_x_limit)
    arr[mask_plaque, 3] = 0

    # Clean outer silhouette fringe only (never touches face interior):
    # strip faint green/white bokeh halo from Christmas tree background on far-right hair
    a = arr[:, :, 3].astype(np.float32)
    a = np.where(a < 28, 0.0, a)
    # Detect translucent/edge rim pixels via distance from opaque mask
    opaque = (a >= 245).astype(np.uint8)
    dist_inside = cv2.distanceTransform(opaque, cv2.DIST_L2, 3)
    rim_mask = (dist_inside < 10.0) & (a > 0)
    rgb = arr[:, :, :3].astype(np.float32)
    # Suppress greenish/cool bright rim cast on outer hair locks (where G exceeds R)
    green_cast = rim_mask & (rgb[:, :, 1] > rgb[:, :, 0] + 4) & (rgb[:, :, 1] > 110)
    rgb[green_cast, 1] = rgb[green_cast, 0] * 0.94
    rgb[green_cast, 2] = np.minimum(rgb[green_cast, 2], rgb[green_cast, 0] * 0.72)
    # Soften extreme semi-transparent outer edge halo slightly
    a = np.where(a < 220, a * 0.85, a)
    arr[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    arr[:, :, 3] = np.clip(a, 0, 255).astype(np.uint8)

    out = Image.fromarray(arr, "RGBA")
    # Crop slightly tighter to non-empty content + small padding
    bbox = out.getbbox()
    if bbox:
        out = out.crop((max(0, bbox[0] - 10), max(0, bbox[1] - 10), min(w, bbox[2] + 10), bbox[3]))
    out.save(ASSETS / "mariah_now_bust.png")
    print("Saved mariah_now_bust.png:", out.size)


def prep_90s_bw():
    src = ASSETS / "old1999_cut_raw.png"
    im = Image.open(src).convert("RGBA")
    r, g, b, a = im.split()

    # Tighten alpha strongly to strip dark curtain halo around upper-right hair silhouette
    a_np = np.array(a, dtype=np.float32) / 255.0
    a_clean = np.clip((a_np - 0.52) / 0.38, 0.0, 1.0)
    # Erode 2px on upper portion to slice off dark backdrop shadow rim on hair, then softly blur
    eroded = cv2.erode((a_clean * 255).astype(np.uint8), np.ones((5, 5), np.uint8), iterations=1)
    a_img = Image.fromarray(eroded, "L").filter(ImageFilter.GaussianBlur(1.4))
    a_final = np.array(a_img, dtype=np.float32) / 255.0
    a_final[:215, :] = 0.0

    # Convert RGB to dramatic high-contrast silver-gelatin B&W (Ground C left-side style)
    gray = Image.open(src).convert("L")
    gray = ImageEnhance.Contrast(gray).enhance(1.38)
    gray = ImageEnhance.Brightness(gray).enhance(0.95)
    g_np = np.array(gray, dtype=np.float32) / 255.0
    # Slight S-curve for rich crushed shadows + crisp highlights
    g_scurve = np.clip((g_np - 0.5) * 1.12 + 0.5, 0.0, 1.0)
    # Cool neutral monochrome tint (subtle graphite slate feel)
    h, w = g_scurve.shape
    bw_rgb = np.zeros((h, w, 4), dtype=np.uint8)
    bw_rgb[:, :, 0] = np.clip(g_scurve * 246, 0, 255).astype(np.uint8)
    bw_rgb[:, :, 1] = np.clip(g_scurve * 248, 0, 255).astype(np.uint8)
    bw_rgb[:, :, 2] = np.clip(g_scurve * 255, 0, 255).astype(np.uint8)

    # Soft bottom fade on torso (below y=78%) so she melts cleanly behind bottom text band
    y_norm = np.linspace(0.0, 1.0, h)[:, None]
    fade = np.where(y_norm > 0.78, np.clip(1.0 - (y_norm - 0.78) / 0.22, 0.0, 1.0), 1.0)
    bw_rgb[:, :, 3] = np.clip(a_final * fade * 255.0, 0, 255).astype(np.uint8)

    out = Image.fromarray(bw_rgb, "RGBA")
    bbox = out.getbbox()
    if bbox:
        out = out.crop((max(0, bbox[0] - 8), max(0, bbox[1] - 8), min(w, bbox[2] + 8), min(h, bbox[3] + 8)))
    out.save(ASSETS / "mariah_90s_bw.png")
    print("Saved mariah_90s_bw.png:", out.size)


if __name__ == "__main__":
    prep_now_bust()
    prep_90s_bw()
