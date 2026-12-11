"""Compares a cockpit render with its reference image pixel for pixel, on both sides of the centre line.

    python3 RawAssets/Player/compare_reference.py REF RENDER dx0 dx1 row0 row1 [sheet.png]

REF is a Docs/references image (1024 x 572), RENDER the build script's `--view ref` preview of the same bike (rendered
at the reference's size and camera; where it is transparent, the reference shows through). dx0..dx1 are px from the
centre line, row0..row1 rows. For each side it prints the edges (log-luminance steps) down every 4th column and along
every 4th row, each reference edge with how far the render's nearest edge lies from it, edges only the render has, and
the mean tone error; the sheet shows reference and render zoomed x5, left then right."""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ref_p, ren_p = sys.argv[1], sys.argv[2]
dx0, dx1, r0, r1 = map(int, sys.argv[3:7])
out = sys.argv[7] if len(sys.argv) > 7 else None


def load(im):
    rgb = np.asarray(im.convert("RGB"), dtype=float)
    return rgb, np.log(ndi.median_filter(rgb @ np.array([0.3, 0.59, 0.11]), size=3) + 6.0)


ref_im = Image.open(ref_p).convert("RGBA")
ren_im = ref_im.copy()
ren_im.alpha_composite(Image.open(ren_p).convert("RGBA"))   # where the render is transparent, the reference shows
(A, La), (B, Lb) = load(ref_im), load(ren_im)


def peaks(v, mn=0.08):
    g = np.gradient(v)
    return [i + 0.5 * (g[i - 1] - g[i + 1]) / (g[i - 1] - 2 * g[i] + g[i + 1] + 1e-12)
            for i in range(1, len(g) - 1) if abs(g[i]) > mn and abs(g[i]) >= abs(g[i - 1]) and abs(g[i]) >= abs(g[i + 1])]


def match(ra, rb):
    res = []
    for a in ra:
        near = min(rb, key=lambda b: abs(b - a)) if rb else None
        res.append(f"{a:.1f}{'' if near is None else f'({near - a:+.1f})'}")
    extra = [b for b in rb if not ra or min(abs(b - a) for a in ra) > 2.5]
    return " ".join(res) + (f"  | render only: {' '.join(f'{b:.1f}' for b in extra)}" if extra else "")


for side, name in ((-1, "LEFT"), (1, "RIGHT")):
    print(f"== {name}: edge rows down columns, ref (render - ref)")
    for dx in range(dx0, dx1 + 1, 4):
        x = 512 + side * dx
        print(f" dx {dx:3d}: {match([r0 + p for p in peaks(La[r0:r1, x])], [r0 + p for p in peaks(Lb[r0:r1, x])])}")
    print(f"== {name}: edge columns along rows (|dx|), ref (render - ref)")
    for row in range(r0, r1 + 1, 4):
        xs = list(range(512 + side * dx0, 512 + side * dx1 + side, side))
        pa = [dx0 + p for p in peaks(La[row, xs])]
        pb = [dx0 + p for p in peaks(Lb[row, xs])]
        print(f" row {row}: {match(pa, pb)}")
    x_lo, x_hi = sorted((512 + side * dx0, 512 + side * dx1))
    err = np.abs(A[r0:r1, x_lo:x_hi] - B[r0:r1, x_lo:x_hi]).mean(-1)
    print(f"== {name}: tone error mean {err.mean():.1f}, p90 {np.percentile(err, 90):.1f} sRGB levels")
if out:
    k = 5
    tiles = []
    for side in (-1, 1):
        x_lo, x_hi = sorted((512 + side * dx0, 512 + side * dx1))
        for im in (A, B):
            t = Image.fromarray(im[r0:r1, x_lo:x_hi].astype(np.uint8)).resize(((x_hi - x_lo) * k, (r1 - r0) * k), Image.NEAREST)
            tiles.append(t)
    w, h = tiles[0].size
    sheet = Image.new("RGB", (w * 4 + 18, h), (255, 0, 255))
    for i, t in enumerate(tiles):
        sheet.paste(t, (i * (w + 6), 0))
    sheet.save(out)
