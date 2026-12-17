#!/usr/bin/env python3
"""Plot vowel-centre trajectories from a run_voss.py run folder.

  python3 tools/plot_centers.py runs/spanish_s1            -> runs/spanish_s1/trajectories.png
  python3 tools/plot_centers.py runs/spanish_normal_s1 runs/spanish_armchair_s1   (side by side)

Left panel: F2 x F1 vowel chart (axes reversed, as phoneticians draw it), one
line per vowel class from the ancestors (open circle) to the end (filled dot).
Right panel: mean displacement from the base convention (ERB) per generation.
Needs matplotlib (pip install matplotlib).
"""
import csv, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

dirs = sys.argv[1:]
if not dirs:
    sys.exit(__doc__)
fig, axes = plt.subplots(len(dirs), 2, figsize=(11, 4.6 * len(dirs)), squeeze=False)
for row, d in zip(axes, dirs):
    rows = list(csv.DictReader(open(os.path.join(d, "centers.csv"))))
    by = {}
    for r in rows:
        by.setdefault(r["cls"], []).append(r)
    ax, bx = row
    for cls, rs in sorted(by.items()):
        f1 = [float(r["f1_hz"]) for r in rs]
        f2 = [float(r["f2_hz"]) for r in rs]
        line, = ax.plot(f2, f1, lw=1.2)
        ax.plot(f2[0], f1[0], "o", mfc="none", color=line.get_color())
        ax.plot(f2[-1], f1[-1], "o", color=line.get_color())
        ax.annotate(cls, (f2[-1], f1[-1]), textcoords="offset points", xytext=(4, 4), fontsize=8)
        g = [float(r["generation"]) for r in rs]
        dd = [float(r["mean_disp_erb"]) if r["mean_disp_erb"] else 0 for r in rs]
        bx.plot(g, dd, lw=1, color=line.get_color(), label=cls)
    ax.invert_xaxis(); ax.invert_yaxis()
    ax.set_xlabel("F2 (Hz)"); ax.set_ylabel("F1 (Hz)")
    ax.set_title(os.path.basename(os.path.normpath(d)))
    bx.set_xlabel("generation (lifespans)"); bx.set_ylabel("mean displacement from base (ERB)")
    if len(by) <= 14:
        bx.legend(fontsize=7, ncol=2, frameon=False)
fig.tight_layout()
out = os.path.join(dirs[0], "trajectories.png") if len(dirs) == 1 else "trajectories.png"
fig.savefig(out, dpi=130)
print("saved", out)
