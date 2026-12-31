#!/usr/bin/env python3
"""Digitize the 2-D, Re = 10 000 series of Heathcote thesis Fig 6.7 (mean C_T vs St).

WHY: ``plunging_airfoil_hg2007/thrust.csv`` was read from Fig 2.9, whose abscissa is the
REDUCED FREQUENCY at one constant St = 0.19 (ADR-054). Fig 6.7 plots thrust against St for the
rigid NACA-0012 with end plates at both ends, at h = 0.175 and Re = 10 000: the case itself.

The PDF is open-access but not redistributable, so it is never committed. The thesis is identified
by the 200 dpi raster digest of its page 143, recorded in Stage 20's ``digitization.csv``. The
``pdf_content_sha256`` recorded there no longer matches a fresh download (2026-12-29: one byte
longer), although the rasters of all four recorded pages (143, 144, 147, 152) are identical.

METHOD
1. render the figure's page at 400 dpi in grey; fit both axes to their major ticks (0..1, 0..4);
2. threshold at three grey levels (120/140/160, as in Stage 20); an open diamond encloses a
   light region;
3. a fully visible marker: centre of that region's bounding box (method ``outline``);
4. a marker partly covered by another series, with its bottom corner visible: the corner plus
   the half height of the fully visible markers at the same threshold (method ``corner``);
5. reading term = half-range of the three readings, plus one native scan pixel for ``corner``;
   axis term = one native scan pixel.

The Re = 10 000 marker near St = 0.21 (Fig 2.10 shows that test point) is hidden under filled
markers and is not read.

Usage:
    uv run --no-project --with pymupdf==1.26.3 --with numpy --with scipy \
        python scripts/stage24_digitize_hg_fig67.py --pdf thesis.pdf
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import statistics
import sys
from itertools import pairwise
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stage20_digitize_hg_figures import GLYPH_PAGE, PYMUPDF_PIN, THRESHOLDS

_REFERENCES = Path(__file__).resolve().parents[1] / "data" / "references"
_STAGE20 = _REFERENCES / "fsi" / "heathcote_gursul_2007" / "digitization.csv"
_OUT = _REFERENCES / "unsteady" / "plunging_airfoil_hg2007" / "fig67_digitization.csv"
PAGE = 175  # 1-based PDF page; printed page 154
DPI = 400
NATIVE_DPI = 205.0  # the embedded scan: 1694 px over 594.95 pt
CLIP = (60.0, 90.0, 555.0, 440.0)  # pt; the plot and its axes
# Seeds: approximate (St, C_T) of a point inside the light region of each marker. A seed only
# selects the region; the reading comes from the region's shape.
OUTLINE_SEEDS = (
    (0.328, 0.55),
    (0.371, 0.72),
    (0.420, 0.95),
    (0.470, 1.16),
    (0.526, 1.48),
    (0.585, 1.83),
    (0.645, 2.17),
)
CORNER_SEEDS = ((0.1745, 0.080), (0.2468, 0.266), (0.2851, 0.318))
GATE_ST = (0.2, 0.3, 0.4)


def _groups(idx: Any) -> list[float]:
    out: list[list[int]] = [[int(idx[0])]]
    for i in (int(i) for i in idx[1:]):
        if i - out[-1][-1] > 2:
            out.append([i])
        else:
            out[-1].append(i)
    return [statistics.mean(g) for g in out]


def _axes(a: Any) -> tuple[Any, Any]:
    """Linear pixel -> (St, C_T) fits from the major ticks. Fail loud on an unexpected frame."""
    import numpy as np

    k = DPI / 230.0
    dark = a < 110
    y_base = max(range(int(840 * k), int(885 * k)), key=lambda y: int(dark[y].sum()))
    x_base = max(range(int(280 * k), int(340 * k)), key=lambda x: int(dark[:, x].sum()))
    xt = _groups(np.where(dark[y_base - int(12 * k) : y_base - int(9 * k)].all(0))[0])
    yt = _groups(np.where(dark[:, x_base + int(11 * k) : x_base + int(15 * k)].all(1))[0])[:9]
    if len(xt) != 11 or len(yt) != 9:
        raise SystemExit(f"axis ticks: found {len(xt)} on St and {len(yt)} on C_T, not 11 and 9")
    st_true, ct_true = np.arange(11) / 10.0, 4.0 - 0.5 * np.arange(9)
    px, py = np.polyfit(xt, st_true, 1), np.polyfit(yt, ct_true, 1)
    st_off, ct_off = abs(np.polyval(px, xt) - st_true), abs(np.polyval(py, yt) - ct_true)
    if st_off.max() > 2e-3 or ct_off.max() > 1e-2:
        raise SystemExit("axis ticks are not evenly spaced: wrong page or wrong crop")
    return px, py


def _region(lab: Any, boxes: Any, px: Any, py: Any, seed: tuple[float, float]) -> tuple[Any, Any]:
    """Bounding box and mask of the light region at ``seed``. Refuse anything but a marker."""
    import numpy as np

    x, y = round((seed[0] - px[1]) / px[0]), round((seed[1] - py[1]) / py[0])
    near = lab[y - 2 : y + 3, x - 2 : x + 3].ravel()
    ids = near[near > 0]
    if ids.size == 0:
        raise SystemExit(f"no light region at seed {seed}")
    i = int(np.bincount(ids).argmax())
    box = boxes[i - 1]
    if max(s.stop - s.start for s in box) > 40:
        raise SystemExit(f"seed {seed} fell outside every marker")
    return box, lab[box] == i


def read_markers(a: Any) -> list[dict[str, str]]:
    import numpy as np
    from scipy import ndimage

    px, py = _axes(a)
    readings: dict[tuple[str, float], list[tuple[float, float]]] = {}
    for th in THRESHOLDS:
        lab, _ = ndimage.label(a > th)
        boxes = ndimage.find_objects(lab)
        half = []
        for seed in OUTLINE_SEEDS:
            (ys, xs), _ = _region(lab, boxes, px, py, seed)
            half.append((ys.stop - 1 - ys.start) / 2.0)
            cx, cy = (xs.start + xs.stop - 1) / 2.0, (ys.start + ys.stop - 1) / 2.0
            readings.setdefault(("outline", seed[0]), []).append(
                (float(np.polyval(px, cx)), float(np.polyval(py, cy)))
            )
        for seed in CORNER_SEEDS:
            (ys, xs), m = _region(lab, boxes, px, py, seed)
            tip = np.where(m[-2:].any(0))[0]  # the two lowest rows: the bottom corner
            cx, cy = xs.start + (tip.min() + tip.max()) / 2.0, ys.stop - 1 - statistics.median(half)
            readings.setdefault(("corner", seed[0]), []).append(
                (float(np.polyval(px, cx)), float(np.polyval(py, cy)))
            )
    native = DPI / NATIVE_DPI
    u_st, u_ct = float(px[0]) * native, -float(py[0]) * native
    rows = []
    for (method, _), pts in readings.items():
        st, ct = [p[0] for p in pts], [p[1] for p in pts]
        extra = u_ct if method == "corner" else 0.0
        rows.append(
            {
                "strouhal": f"{statistics.median(st):.4f}",
                "thrust_coefficient": f"{statistics.median(ct):.4f}",
                "u_reading_abs": f"{(max(ct) - min(ct)) / 2 + extra:.4f}",
                "u_axis_abs": f"{u_ct:.4f}",
                "u_strouhal_abs": f"{(max(st) - min(st)) / 2 + u_st:.4f}",
                "method": method,
            }
        )
    return sorted(rows, key=lambda r: float(r["strouhal"]))


def interpolate(rows: list[dict[str, str]], st: float) -> tuple[float, float]:
    """C_T at ``st``: linear in C_T (the Stage-20 rule), and linear in C_T/St^2 for comparison."""
    pts = [(float(r["strouhal"]), float(r["thrust_coefficient"])) for r in rows]
    for (s0, c0), (s1, c1) in pairwise(pts):
        if s0 <= st <= s1:
            f = (st - s0) / (s1 - s0)
            q0, q1 = c0 / s0**2, c1 / s1**2
            return c0 + f * (c1 - c0), (q0 + f * (q1 - q0)) * st**2
    raise SystemExit(f"St={st} is outside the digitized range: refusing to extrapolate")


def _raster_sha256(page: Any) -> str:
    """The Stage-20 page digest: sha256 of the 200 dpi PNG under the pinned PyMuPDF."""
    return hashlib.sha256(page.get_pixmap(dpi=200).tobytes("png")).hexdigest()


def _stage20_raster(page: int) -> str:
    with _STAGE20.open(encoding="utf-8") as fh:
        rows = csv.DictReader(line for line in fh if not line.startswith("#"))
        return next(r["page_raster_sha256"] for r in rows if int(r["pdf_page"]) == page)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pdf", required=True, type=Path)
    ap.add_argument("--check", action="store_true", help="compare with the committed file")
    args = ap.parse_args()

    import numpy as np
    import pymupdf

    if pymupdf.__version__ != PYMUPDF_PIN:
        raise SystemExit(f"need pymupdf {PYMUPDF_PIN}, found {pymupdf.__version__}")
    doc = pymupdf.open(args.pdf)
    if _raster_sha256(doc[GLYPH_PAGE - 1]) != _stage20_raster(GLYPH_PAGE):
        raise SystemExit(f"page {GLYPH_PAGE} differs from Stage 20's: not the thesis of record")
    page = doc[PAGE - 1]
    raster = _raster_sha256(page)
    pix = page.get_pixmap(dpi=DPI, clip=pymupdf.Rect(*CLIP), colorspace=pymupdf.csGRAY)
    a = np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.stride)[:, : pix.w].astype(float)
    rows = read_markers(a)

    buf = io.StringIO()
    buf.write(
        "# Heathcote PhD thesis (Bath), Fig 6.7, p. 154: rigid NACA-0012, 2-D (end plates at both\n"
        "# ends), h = a/c = 0.175, Re = 10 000. FIGURE-DIGITIZED. Regenerate with\n"
        "# scripts/stage24_digitize_hg_fig67.py. Evidence for ADR-054; no code reads this file.\n"
        f"# page_raster_sha256 = {raster} (PDF page {PAGE}, 200 dpi, pymupdf {PYMUPDF_PIN})\n"
        "# The instrument term (5 % of thrust, thesis 2.2.2) is not included.\n"
    )
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    print(buf.getvalue())
    for st in GATE_ST:
        lin, sq = interpolate(rows, st)
        print(f"St {st}: C_T = {lin:.3f} (linear), {sq:.3f} (linear in C_T/St^2)")
    if args.check:
        same = _OUT.read_text(encoding="utf-8") == buf.getvalue()
        print("matches the committed file" if same else "DIFFERS from the committed file")
        return 0 if same else 1
    _OUT.write_text(buf.getvalue(), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
