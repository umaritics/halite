"""Clean, illumination-normalize, crop, and navy-tint student signatures to match supervisor_signature.png."""
from __future__ import annotations

import os
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
TARGET_INK_RGB = np.array([34.0, 38.0, 108.0], dtype=np.float32)  # Fine-nib ballpoint navy matching supervisor


def _remove_tiny_components(mask: np.ndarray, min_pixels: int = 18) -> np.ndarray:
    """Drop tiny isolated paper dust specks while keeping small ink dots (like dots on i/Arabic marks)."""
    h, w = mask.shape
    visited = np.zeros_like(mask, dtype=bool)
    keep = np.zeros_like(mask, dtype=bool)
    for y in range(h):
        for x in range(w):
            if mask[y, x] and not visited[y, x]:
                comp: list[tuple[int, int]] = []
                q = deque([(y, x)])
                visited[y, x] = True
                while q:
                    cy, cx = q.popleft()
                    comp.append((cy, cx))
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not visited[ny, nx]:
                                visited[ny, nx] = True
                                q.append((ny, nx))
                if len(comp) >= min_pixels:
                    for py, px in comp:
                        keep[py, px] = True
    return keep


def clean_signature(src: Path, out: Path, *, min_dark: float = 0.14, full_dark: float = 0.42, min_cc: int = 18) -> Path:
    img = Image.open(src).convert("RGB")
    # Downscale giant photos moderately to normalize stroke weights (~1000-1200px max dim)
    max_dim = 1100
    if max(img.size) > max_dim:
        scale = max_dim / max(img.size)
        img = img.resize((int(img.width * scale), int(img.height * scale)), Image.Resampling.LANCZOS)

    arr = np.asarray(img, dtype=np.float32)
    # Estimate smooth paper illumination field (radius=45 blurs away all pen strokes)
    bg = img.filter(ImageFilter.GaussianBlur(radius=45))
    bg_arr = np.clip(np.asarray(bg, dtype=np.float32), 20.0, 255.0)

    # Local illumination-normalized reflectance ratio (paper = ~1.0 everywhere)
    ratio = arr / bg_arr
    # Ink darkness takes both luminance drop and blue/indigo pen chroma boost into account
    lum_ratio = 0.299 * ratio[:, :, 0] + 0.587 * ratio[:, :, 1] + 0.114 * ratio[:, :, 2]
    blue_excess = np.clip(ratio[:, :, 2] - ratio[:, :, 0], 0.0, 1.0)
    darkness = np.clip((1.0 - lum_ratio) + 0.35 * blue_excess, 0.0, 1.0)

    # Connected component cleanup on binary mask removes camera dust specks & bleed-through dots
    bin_mask = darkness > (min_dark + 0.03)
    kept_mask = _remove_tiny_components(bin_mask, min_pixels=min_cc)
    # Dilate kept mask gently (1px radius) so anti-aliased stroke edges remain crisp like a fine pen
    dilated = Image.fromarray((kept_mask.astype(np.uint8) * 255)).filter(ImageFilter.MaxFilter(3))
    mask_zone = np.asarray(dilated) > 0

    alpha = np.clip((darkness - min_dark) / max(1e-5, (full_dark - min_dark)), 0.0, 1.0)
    alpha = np.where(mask_zone, alpha, 0.0)
    alpha = np.power(alpha, 0.88)
    alpha_u8 = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)

    ys, xs = np.where(alpha_u8 > 24)
    if len(xs) == 0 or len(ys) == 0:
        raise ValueError(f"No signature foreground extracted from {src}")

    pad = 16
    x0 = max(0, int(xs.min()) - pad)
    x1 = min(alpha_u8.shape[1], int(xs.max()) + pad + 1)
    y0 = max(0, int(ys.min()) - pad)
    y1 = min(alpha_u8.shape[0], int(ys.max()) + pad + 1)

    rgba = np.zeros((y1 - y0, x1 - x0, 4), dtype=np.uint8)
    # Slight tonal modulation along stroke darkness preserves organic ballpoint variation while unified in navy
    sub_dark = np.clip(darkness[y0:y1, x0:x1] / max(1e-5, full_dark), 0.35, 1.0)
    for c in range(3):
        # Core is darker navy, lighter stroke edges step slightly up toward classic ballpoint mid-navy
        channel = TARGET_INK_RGB[c] + (1.0 - sub_dark) * (35.0 if c < 2 else 60.0)
        rgba[:, :, c] = np.clip(channel, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = alpha_u8[y0:y1, x0:x1]

    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgba, mode="RGBA").save(out)
    return out


def main() -> None:
    mapping = {
        "sig_shahmeer.png": (os.environ.get("HALITE_SIG_SHAHMEER"), dict(min_dark=0.18, full_dark=0.40, min_cc=18)),
        "sig_umar.png": (os.environ.get("HALITE_SIG_UMAR"), dict(min_dark=0.22, full_dark=0.52, min_cc=8)),
        "sig_usman.png": (os.environ.get("HALITE_SIG_USMAN"), dict(min_dark=0.20, full_dark=0.42, min_cc=18)),
    }
    for fname, (env_path, kwargs) in mapping.items():
        out = ASSETS_DIR / fname
        if env_path and Path(env_path).exists():
            clean_signature(Path(env_path), out, **kwargs)
            im = Image.open(out)
            print(f"Processed {fname}: size={im.size}")
        elif out.exists():
            print(f"Using committed asset {fname}")
        else:
            raise FileNotFoundError(f"Missing {fname} and source env var")


if __name__ == "__main__":
    main()
