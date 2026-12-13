"""Fixed 1-tick latency vs variable 1-2 tick latency -> results/jitter_plot.png

Needs: results/robustness_200, results/jitter_1_2_200 (runner.py) and
       results/scaling_200, results/scaling_200_jitter, results/scaling_200_shuffle (scaling.py)
"""
from __future__ import annotations

import csv
import statistics
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FixedLocator, FuncFormatter  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(errors="replace")

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
TICKS = [3, 5, 11, 21, 51, 101, 201, 501]


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def style(ax, title, xlabel, ylabel):
    ax.set_facecolor(SURFACE)
    ax.set_title(title, loc="left", fontweight="bold", color=INK, fontsize=10.5)
    ax.set_xlabel(xlabel); ax.set_ylabel(ylabel)
    ax.grid(color=GRID, lw=0.7, zorder=0)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRID)
    ax.tick_params(colors=INK2)


def logx(ax):
    ax.set_xscale("log")
    ax.xaxis.set_major_locator(FixedLocator(TICKS))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v)}"))
    ax.xaxis.set_minor_locator(FixedLocator([]))


def main():
    plt.rcParams.update({"font.size": 9.5, "text.color": INK, "axes.labelcolor": INK2})
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), facecolor=SURFACE)

    # A: re-election time distribution (scenario 2, 3 nodes)
    ax = axes[0]
    style(ax, "A · Reelección con 3 nodos (escenario 2)", "tiempo desde la caída hasta el nuevo líder (ticks)",
          "nº de ejecuciones (de 200)")
    fixed = [int(r["election_time"]) for r in rows(RES / "robustness_200/runs.csv") if r["scenario"] == "s2"]
    jit = [int(r["election_time"]) for r in rows(RES / "jitter_1_2_200/runs.csv") if r["scenario"] == "s2"]
    bins = list(range(100, 525, 25))
    ax.hist([fixed, jit], bins=bins, color=[BLUE, ORANGE], zorder=2, edgecolor=SURFACE, rwidth=0.9,
            label=[f"latencia fija 1 tick (media {statistics.mean(fixed):.0f})",
                   f"latencia 1 o 2 ticks (media {statistics.mean(jit):.0f})"])
    ax.set_ylim(0, 75)
    ax.axvline(150, color=INK2, lw=0.9, ls=":")
    n_fast = sum(t < 150 for t in jit)
    n_slow = sum(t > 300 for t in jit)
    ax.annotate(f"{n_fast} caídas con el último\nlatido aún en camino", (125, 10), xytext=(102, 62),
                fontsize=8, color=INK, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax.annotate(f"{n_slow} votos divididos:\nun timeout más", (440, 2), xytext=(390, 22),
                fontsize=8, color=INK, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax.text(153, 71, "timeout mínimo", fontsize=8, color=INK2)
    ax.legend(frameon=False, fontsize=8.5, loc="center right")

    # B: election time vs N
    ax = axes[1]
    style(ax, "B · Tiempo de la 1.ª elección según N", "número de nodos N (escala log)", "tiempo medio (ticks)")
    logx(ax)
    for d, col, mk, lab in (("scaling_200", BLUE, "o-", "latencia fija 1 tick"),
                            ("scaling_200_jitter", ORANGE, "s-", "latencia 1 o 2 ticks"),
                            ("scaling_200_shuffle", AQUA, "^--", "fija + orden de llegada aleatorio")):
        s = rows(RES / d / "summary.csv")
        ax.plot([float(r["n"]) for r in s], [float(r["e1_time_mean"]) for r in s], mk, color=col, lw=1.8, ms=5,
                mec=SURFACE, label=lab)
    ax.axhline(152, color=INK2, lw=0.8, ls=":")
    ax.set_ylim(148, 200)
    ax.text(3.1, 149.3, "suelo con latencia 1: 150 + 2", fontsize=8, color=INK2)
    ax.text(240, 196, "← orden aleatorio sigue\n   subiendo: 465 en N = 501", ha="left", va="top", fontsize=8, color=INK2)
    ax.legend(frameon=False, fontsize=8.5, loc="upper center")

    # C: concurrent candidates and split votes
    ax = axes[2]
    style(ax, "C · Candidatos simultáneos (1.ª elección)", "número de nodos N (escala log)",
          "% de ejecuciones con >1 candidato a la vez")
    logx(ax)
    for d, col, mk, lab in (("scaling_200", BLUE, "o-", "latencia fija 1 tick"),
                            ("scaling_200_jitter", ORANGE, "s-", "latencia 1 o 2 ticks")):
        s = rows(RES / d / "summary.csv")
        ax.plot([float(r["n"]) for r in s], [100 * float(r["e1_runs_multi_candidates"]) / float(r["runs"]) for r in s],
                mk, color=col, lw=1.8, ms=5, mec=SURFACE, label=lab)
    ax.set_ylim(0, 100)
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    ax.text(3.1, 60, "Más candidatos simultáneos con latencia\nvariable: la petición de voto tarda más\n"
            "en llegar y otro nodo tiene tiempo\nde presentarse.", fontsize=8, color=INK2)

    fig.text(0.01, 0.01, "200 semillas por configuración. Timeout U(150, 300), latido 50, caída 100 ticks tras "
             "converger. Seguridad (≤1 líder por término) cumplida en todas las ejecuciones.", fontsize=8, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    out = RES / "jitter_plot.png"
    fig.savefig(out, dpi=160, facecolor=SURFACE)
    print("wrote", out)


if __name__ == "__main__":
    main()
