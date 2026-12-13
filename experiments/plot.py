"""Comparison plot from results/runs.csv -> results/comparison.png

Usage:  python experiments/plot.py [--results results]
"""
from __future__ import annotations

import argparse
import csv
import random
import statistics
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import MaxNLocator  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

# Windows: avoid UnicodeEncodeError when the console/pipe is not UTF-8
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(errors="replace")
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
SERIES = "#2a78d6"
LABELS = {"baseline": "Baseline\n3 réplicas", "s1": "Escenario 1\n5 réplicas",
          "s2": "Escenario 2\n3 réplicas,\ncaída del líder"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=str(ROOT / "results"))
    res = Path(ap.parse_args().results)
    with open(res / "runs.csv", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    scs = ["baseline", "s1", "s2"]

    plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "text.color": INK})
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), facecolor=SURFACE)
    panels = [("election_time", "Tiempo hasta elegir líder (ticks simulados)",
               "Tiempo de (re)elección"),
              ("msgs_sent", "Mensajes de control enviados por elección",
               "Coste en mensajes")]
    rng = random.Random(0)
    for ax, (key, ylabel, title) in zip(axes, panels):
        ax.set_facecolor(SURFACE)
        for i, sc in enumerate(scs):
            v = [float(r[key]) for r in rows if r["scenario"] == sc]
            m = statistics.mean(v)
            sd = statistics.stdev(v) if len(v) > 1 else 0
            ax.bar(i, m, width=0.55, color=SERIES, alpha=0.25, zorder=2)
            ax.errorbar(i, m, yerr=sd, color=INK2, capsize=4, lw=1, zorder=3)
            ax.scatter([i + rng.uniform(-0.12, 0.12) for _ in v], v, s=22, color=SERIES,
                       edgecolor=SURFACE, linewidth=1, zorder=4)
            ax.annotate(f"{m:.1f}".replace(".", ","), (i, m), xytext=(14, 2), textcoords="offset points",
                        fontsize=9, color=INK, fontweight="bold")
        ax.set_xticks(range(3), [LABELS[s] for s in scs])
        ax.set_ylabel(ylabel)
        ax.set_title(title, loc="left", fontweight="bold", color=INK)
        ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_ylim(0, None)
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    n = len([r for r in rows if r["scenario"] == "baseline"])
    fig.text(0.01, 0.01, f"Barras = media, línea = ±1 desviación típica, puntos = cada ejecución "
             f"({n} semillas por escenario). Escenario 2: tiempo medido desde la caída.",
             fontsize=8, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(res / "comparison.png", dpi=160, facecolor=SURFACE)
    print("wrote", res / "comparison.png")


if __name__ == "__main__":
    main()
