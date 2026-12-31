#!/usr/bin/env python3
"""Means of the force curves plotted by Wang, Birch & Dickinson (2004), read from the PDF's vector paths.

WHY: the averages printed in the paper's text are twice the means of its own plotted curves, which follow the
normalisation the paper defines and the platform uses (ADR-055). This script measures the plotted curves
of both papers. ``wbd2004_2d_ellipse/mean_coefficients.csv``, the reference of the cases, copies the Figs 2-4 rows.

METHOD: the curves are vector paths, so nothing is traced from pixels. The y axis is fitted to the
drawn tick marks (Wang) or to the drawn frame (Bos). A mean is the time mean over everything
plotted: four cycles for Wang Figs 2-4 and 7, one cycle for Bos Fig 4.

The PDFs are open access but not redistributable, so they are never committed:
  Wang et al.: https://dragonfly.tam.cornell.edu/publications/2004_JEB_Wang_Birch_Dickinson.pdf
  Bos et al. (2008), J Fluid Mech 594:341-368: https://repository.tudelft.nl (doi 10.1017/S0022112007009172)

Usage:
    uv run --no-project --with pymupdf==1.26.3 --with numpy \
        python scripts/stage24_digitize_wbd_figs.py --wang wang.pdf --bos bos.pdf [--check]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
from pathlib import Path
from typing import Any

PYMUPDF_PIN = "1.26.3"
_DIR = Path(__file__).resolve().parents[1] / "data/references/flapping/wbd2004_2d_ellipse"
_OUT = _DIR / "plotted_means.csv"
_CL = (2.0, 1.5, 1.0, 0.5, 0.0, -0.5, -1.0)
_CD = (*_CL, -1.5)
# (figure, timing, quantity, 0-based page, {series: path index}); the first index also locates the axis.
PANELS: tuple[tuple[str, str, str, int, dict[str, int]], ...] = (
    ("2", "advanced", "cl", 4, {"experiment": 20, "computation": 21}),
    ("2", "advanced", "cd", 4, {"experiment": 30, "computation": 31}),
    ("3", "symmetrical", "cl", 4, {"experiment": 213, "computation": 214}),
    ("3", "symmetrical", "cd", 4, {"experiment": 223, "computation": 224}),
    ("4", "delayed", "cl", 5, {"experiment": 20, "computation": 21}),
    ("4", "delayed", "cd", 5, {"experiment": 30, "computation": 31}),
    ("7", "advanced", "cl", 8, {"quasi_steady": 20}),
    ("7", "symmetrical", "cl", 8, {"quasi_steady": 44}),
    ("7", "delayed", "cl", 8, {"quasi_steady": 61}),
)
# The averages printed in the text (pp. 454-455), and by Bos et al. for their own run (p. 347).
PRINTED = {
    ("advanced", "cl"): {"experiment": 0.93, "computation": 1.10, "quasi_steady": 0.75},
    ("symmetrical", "cl"): {"experiment": 0.86, "computation": 0.82, "quasi_steady": 0.95},
    ("delayed", "cl"): {"experiment": 0.38, "computation": 0.19, "quasi_steady": 0.75},
    ("advanced", "cd"): {"experiment": 1.28, "computation": 1.36},
    ("symmetrical", "cd"): {"experiment": 1.34, "computation": 1.44},
    ("delayed", "cd"): {"experiment": 1.10, "computation": 1.21},
}
BOS = (("cl", 5, 80.2, 230.2, 0.84), ("cd", 97, 275.2, 425.2, 1.47))  # path, frame x0, x1, printed
BOS_TOP, BOS_BOTTOM = 65.8, 184.2  # the frame spans +1.5 to -1.1 (the paper prints 1.0 as "0.1")


def _chains(path: Any) -> list[Any]:
    """The connected polylines of a path, as (N, 2) arrays."""
    import numpy as np

    if {it[0] for it in path["items"]} != {"l"}:
        raise SystemExit("not a polyline: wrong path")
    out: list[list[tuple[float, float]]] = []
    for _, a, b in path["items"]:
        if not (out and abs(out[-1][-1][0] - a.x) < 0.01 and abs(out[-1][-1][1] - a.y) < 0.01):
            out.append([(a.x, a.y)])
        out[-1].append((b.x, b.y))
    return [np.array(c) for c in out]


def _mean(x: Any, y: Any) -> tuple[float, float]:
    """Time mean and maximum over the whole plotted span."""
    import numpy as np

    order = np.argsort(x, kind="stable")
    grid = np.linspace(x.min(), x.max(), 40001)
    return float(np.interp(grid, x[order], y[order]).mean()), float(y.max())


def _y_axis(drawings: Any, box: Any, labels: tuple[float, ...]) -> Any:
    """Linear fit of the drawn tick marks to their labels. Fail loud on an unexpected frame."""
    import numpy as np

    ticks = set()
    for path in drawings:
        for it in path["items"]:
            if it[0] == "l" and abs(it[1].y - it[2].y) < 0.05 and 1 < abs(it[1].x - it[2].x) < 7:
                left = min(it[1].x, it[2].x)
                if abs(left - box.x0) < 4.5 and box.y0 - 30 < it[1].y < box.y1 + 30:
                    ticks.add(round(it[1].y, 2))
    found = sorted(ticks)[-len(labels) :]
    if len(found) != len(labels):
        raise SystemExit(f"axis at x={box.x0:.1f}: {len(found)} ticks, not {len(labels)}")
    fit = np.polyfit(found, labels, 1)
    if np.abs(np.polyval(fit, found) - labels).max() > 0.01:
        raise SystemExit(f"axis at x={box.x0:.1f}: ticks are not evenly spaced")
    return fit


def read_wang(doc: Any) -> list[dict[str, str]]:
    import numpy as np

    rows = []
    for figure, timing, quantity, page, series in PANELS:
        drawings = doc[page].get_drawings()
        box = drawings[next(iter(series.values()))]["rect"]
        fit = _y_axis(drawings, box, _CL if quantity == "cl" else _CD)
        for name, index in series.items():
            pts = np.concatenate(_chains(drawings[index]))
            mean, peak = _mean(pts[:, 0], np.polyval(fit, pts[:, 1]))
            printed = PRINTED[timing, quantity][name]
            rows.append(_row(f"wang2004_fig{figure}", timing, quantity, name, mean, peak, printed))
    return rows


def read_bos(doc: Any) -> list[dict[str, str]]:
    """Bos's own curve (many short pieces) and Wang's, redrawn there as one line over the full width."""
    import numpy as np

    rows = []
    drawings = doc[6].get_drawings()
    for quantity, index, x0, x1, printed in BOS:
        lines = [c for c in _chains(drawings[index]) if len(c) > 10]  # not the frame and its ticks
        full = [c for c in lines if np.ptp(c[:, 0]) > 0.99 * (x1 - x0)]
        own = np.concatenate([c for c in lines if np.ptp(c[:, 0]) < 0.1 * (x1 - x0)])
        if len(full) != 1 or np.ptp(own[:, 0]) < 0.99 * (x1 - x0):
            raise SystemExit(f"Bos Fig 4 {quantity}: not the expected lines")
        for name, pts, value in (
            ("computation", own, printed),
            ("wang2004_redrawn", full[0], PRINTED["symmetrical", quantity]["computation"]),
        ):
            y = 1.5 - (pts[:, 1] - BOS_TOP) * 2.6 / (BOS_BOTTOM - BOS_TOP)
            mean, peak = _mean(pts[:, 0], y)
            rows.append(_row("bos2008_fig4", "symmetrical", quantity, name, mean, peak, value))
    return rows


def _row(*v: Any) -> dict[str, str]:
    figure, timing, quantity, series, mean, peak, printed = v
    return {
        "figure": figure,
        "rotation_timing": timing,
        "quantity": quantity,
        "series": series,
        "plotted_mean": f"{mean:.3f}",
        "plotted_max": f"{peak:.2f}",
        "printed_mean": f"{printed:.2f}",
        "printed_over_plotted": f"{printed / mean:.2f}",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--wang", required=True, type=Path)
    ap.add_argument("--bos", required=True, type=Path)
    ap.add_argument("--check", action="store_true", help="compare with the committed file")
    args = ap.parse_args()

    import pymupdf

    if pymupdf.__version__ != PYMUPDF_PIN:
        raise SystemExit(f"need pymupdf {PYMUPDF_PIN}, found {pymupdf.__version__}")
    wang, bos = pymupdf.open(args.wang), pymupdf.open(args.bos)
    rows = read_wang(wang) + read_bos(bos)
    digests = [
        hashlib.sha256(page.get_pixmap(dpi=200).tobytes("png")).hexdigest()
        for page in (wang[4], bos[6])
    ]
    buf = io.StringIO()
    buf.write(
        "# Time means of the plotted force curves: Wang, Birch & Dickinson (2004) Figs 2-4 and 7, and\n"
        "# Bos et al. (2008) Fig 4 (their own simulation of the symmetrical case). Read from vector paths.\n"
        "# Regenerate with scripts/stage24_digitize_wbd_figs.py. Source of mean_coefficients.csv (ADR-055).\n"
        f"# page_raster_sha256 (200 dpi, pymupdf {PYMUPDF_PIN}): wang p.453 {digests[0]}\n"
        f"#   bos p.347 {digests[1]}\n"
    )
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    print(buf.getvalue())
    if args.check:
        same = _OUT.read_text(encoding="utf-8") == buf.getvalue()
        print("matches the committed file" if same else "DIFFERS from the committed file")
        return 0 if same else 1
    _OUT.write_text(buf.getvalue(), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
