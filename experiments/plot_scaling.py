"""Plots for the scaling experiment -> results/scaling_plot.png

Usage:  python experiments/plot_scaling.py [--orig results/scaling_200] [--shuffle results/scaling_200_shuffle]
"""
from __future__ import annotations

import argparse
import csv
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
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE, GRAY = "#2a78d6", "#eb6834", "#8a8984"
TICKS = [3, 5, 11, 21, 51, 101, 201, 501]


def load(d):
    with open(Path(d) / "summary.csv", newline="", encoding="utf-8") as f:
        return [{k: (float(v) if k != "safety_ok" else v) for k, v in r.items()} for r in csv.DictReader(f)]


def style(ax, title, ylabel):
    ax.set_facecolor(SURFACE)
    ax.set_xscale("log")
    ax.xaxis.set_major_locator(FixedLocator(TICKS))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v)}"))
    ax.xaxis.set_minor_locator(FixedLocator([]))
    ax.set_xlabel("número de nodos N (escala logarítmica)")
    ax.set_ylabel(ylabel)
    ax.set_title(title, loc="left", fontweight="bold", color=INK, fontsize=10.5)
    ax.grid(color=GRID, lw=0.7, zorder=0)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRID)
    ax.tick_params(colors=INK2)


def times(ax, rows, title):
    n = [r["n"] for r in rows]
    ax.plot(n, [r["e1_theory"] for r in rows], color=GRAY, lw=1.6, ls=(0, (4, 3)),
            label="teoría: 150 + 150/(k+1) + 2", zorder=2)
    for key, col, lab in (("e1", BLUE, "1.ª elección (arranque)"), ("e2", ORANGE, "2.ª elección (tras la caída)")):
        ax.plot(n, [r[f"{key}_time_mean"] for r in rows], "o-", color=col, lw=2, ms=5,
                mec=SURFACE, mew=1, label=lab, zorder=3)
    ax.axhline(152, color=INK2, lw=0.8, ls=":")
    ax.text(3.1, 153.5, "suelo: timeout mínimo 150 + 2", fontsize=8, color=INK2)
    ax.legend(frameon=False, fontsize=8.5, loc="upper right")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orig", default=str(ROOT / "results" / "scaling_200"))
    ap.add_argument("--shuffle", default=str(ROOT / "results" / "scaling_200_shuffle"))
    ap.add_argument("--out", default=str(ROOT / "results" / "scaling_plot.png"))
    a = ap.parse_args()
    orig, shuf = load(a.orig), load(a.shuffle)
    runs = int(orig[0]["runs"])

    plt.rcParams.update({"font.size": 9.5, "text.color": INK, "axes.labelcolor": INK2})
    fig, axes = plt.subplots(2, 2, figsize=(11, 8), facecolor=SURFACE)

    ax = axes[0, 0]
    style(ax, "A · Tiempo de elección, simulador original", "tiempo medio (ticks)")
    times(ax, orig, "")
    ax.set_ylim(148, 212)

    ax = axes[0, 1]
    style(ax, "B · Tiempo de elección, orden de llegada aleatorio", "tiempo medio (ticks, escala log)")
    times(ax, shuf, "")
    ax.set_yscale("log")
    ax.yaxis.set_major_locator(FixedLocator([150, 175, 200, 250, 300, 400, 500]))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v)}"))
    ax.yaxis.set_minor_locator(FixedLocator([]))
    ax.set_ylim(145, 520)
    ax.axvspan(25, 60, color=BLUE, alpha=0.07, zorder=0)
    ax.text(39, 290, "zona óptima\nN ≈ 31–51", ha="center", fontsize=8.5, color=INK)

    ax = axes[1, 0]
    style(ax, "C · Mensajes por elección", "mensajes enviados (escala log)")
    n = [r["n"] for r in orig]
    ax.plot(n, [r["e1_msgs_theory"] for r in orig], color=GRAY, lw=1.6, ls=(0, (4, 3)), label="teoría: 4(N−1)")
    ax.plot(n, [r["e1_msgs_mean"] for r in orig], "o-", color=BLUE, lw=2, ms=5, mec=SURFACE,
            label="1.ª elección, simulador original")
    ax.plot(n, [r["e1_msgs_mean"] for r in shuf], "s--", color=BLUE, lw=1.4, ms=5, mec=SURFACE, alpha=0.8,
            label="1.ª elección, orden aleatorio")
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v):,}".replace(",", ".")))
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")

    ax = axes[1, 1]
    style(ax, "D · Ejecuciones con voto dividido (orden aleatorio)", "% de ejecuciones que necesitan >1 término")
    for key, col, lab in (("e1", BLUE, "1.ª elección"), ("e2", ORANGE, "2.ª elección")):
        ax.plot(n, [100 * r[f"{key}_runs_extra_terms"] / r["runs"] for r in shuf], "o-", color=col, lw=2, ms=5,
                mec=SURFACE, label=lab)
    ax.plot(n, [100 * r["e1_runs_multi_candidates"] / r["runs"] for r in shuf], color=GRAY, lw=1.4,
            ls=(0, (4, 3)), label="ejecuciones con >1 candidato a la vez")
    ax.set_ylim(0, 100)
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    ax.text(3.1, 55, "en el simulador original: 0 % para todos los N", fontsize=8.5, color=INK2)

    fig.text(0.01, 0.005, f"{runs} semillas por tamaño. Caída del líder 100 ticks después de converger "
             "(net.isolate). Latencia 1 tick, timeout U(150, 300), latido 50. Seguridad (≤1 líder por término): "
             "cumplida en todas las ejecuciones.", fontsize=8, color=INK2)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(a.out, dpi=160, facecolor=SURFACE)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
