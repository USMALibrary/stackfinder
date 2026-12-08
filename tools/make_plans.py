#!/usr/bin/env python3
"""Regenerate the floor plan textures from the source CAD PDF.

    pip install pillow            # also needs poppler-utils for pdftoppm
    python3 tools/make_plans.py tools/source/plans.pdf

The PDF is the as-built architectural set: seven sheets, floors 01-06 then the
basement.  Only the six above-grade floors are used.  It is gitignored; see
NOTES-internal.md for where to get it.

All sheets share an identical drawing origin, which is why one fixed crop
keeps every floor in register.  Do not retune the crop for a single floor.
"""
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageOps

# fraction of the rendered sheet holding the drawing, title block excluded.
# measured as the union of the ink bounding boxes across sheets 1-6.
CROP = (155 / 1800, 181 / 1200, 1542 / 1800, 1019 / 1200)
WIDTH = 2048      # texture width; PLAN_ASPECT in index.html must match the result
DPI = 150
INK_GAIN = 1.45   # lifts thin CAD hairlines so they survive downsampling


def main(pdf, out_dir="."):
    for page in range(1, 7):
        with tempfile.TemporaryDirectory() as tmp:
            stem = os.path.join(tmp, "pg")
            subprocess.run(
                ["pdftoppm", "-f", str(page), "-l", str(page), "-r", str(DPI),
                 "-png", "-gray", pdf, stem],
                check=True,
            )
            rendered = next(
                os.path.join(tmp, f) for f in sorted(os.listdir(tmp)) if f.endswith(".png")
            )
            im = Image.open(rendered).convert("L")

        w, h = im.size
        box = (int(CROP[0] * w), int(CROP[1] * h), int(CROP[2] * w), int(CROP[3] * h))
        plan = im.crop(box)
        plan = plan.resize((WIDTH, round(WIDTH * plan.size[1] / plan.size[0])), Image.LANCZOS)

        # ink becomes opacity, so the line art sits on a transparent background
        # and the 3D view can tint the slab underneath it
        alpha = ImageOps.invert(plan).point(lambda v: min(255, int(v * INK_GAIN)))
        white = Image.new("L", plan.size, 255)
        rgba = Image.merge("RGBA", (white, white, white, alpha))

        path = os.path.join(out_dir, f"floor{page:02d}.png")
        rgba.save(path, optimize=True)
        print(f"{path}  {rgba.size[0]}x{rgba.size[1]}  {os.path.getsize(path) // 1024} KB")

    print("\nif the aspect ratio changed, update PLAN_ASPECT in index.html")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ".")
