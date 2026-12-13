"""Plots for experiments/extras.py -> results/extras/loss.png, partition.png

Usage:  python experiments/plot_extras.py [all|loss|partition]
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(errors="replace")
import extras  # noqa: E402
import runner  # noqa: E402
from runner import Role, SafetyMonitor, step  # noqa: E402

RES = extras.OUT
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE, AQUA, RED, PURPLE = "#2a78d6", "#eb6834", "#1baf7a", "#e34948", "#7b5bd6"
SEQ = ["#b3d0f2", "#86b3ea", "#5996df", "#2a78d6", "#1f5aa3", "#143c6e"]   # light -> dark, one hue


def rows(name, fn="runs.csv"):
    with open(RES / name / fn, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(x):
    return None if x in ("", "None", None) else float(x)


def style(ax, title, xlabel, ylabel):
    ax.set_facecolor(SURFACE)
    ax.set_title(title, loc="left", fontweight="bold", color=INK, fontsize=10.5)
    ax.set_xlabel(xlabel); ax.set_ylabel(ylabel)
    ax.grid(color=GRID, lw=0.7, zorder=0)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRID)
    ax.tick_params(colors=INK2)


def finish(fig, name, note):
    fig.text(0.01, 0.01, note, fontsize=8, color=INK2)
    fig.tight_layout(rect=(0, 0.045, 1, 1))
    out = RES / name
    fig.savefig(out, dpi=160, facecolor=SURFACE)
    plt.close(fig)
    print("wrote", out)


# ---------------------------------------------------------------- 2 --------
def plot_loss():
    s = rows("loss", "summary.csv")
    x = [int(r["loss_pct"]) for r in s]
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), facecolor=SURFACE)
    ax = axes[0]
    style(ax, "A · Tiempo de elección", "% de mensajes perdidos", "ticks")
    ax.plot(x, [num(r["e1_mean"]) for r in s], "o-", color=BLUE, lw=2, label="1.ª elección (media)")
    ax.plot(x, [num(r["e2_mean"]) for r in s], "o-", color=ORANGE, lw=2, label="reelección tras caída (media)")
    ax.plot(x, [num(r["e2_p90"]) for r in s], "s--", color=ORANGE, lw=1.3, alpha=0.8, label="reelección (percentil 90)")
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    ax = axes[1]
    style(ax, "B · Inestabilidad", "% de mensajes perdidos", "% de ejecuciones")
    n = [int(r["runs"]) for r in s]
    ax.plot(x, [100 * int(r["e1_runs_extra_terms"]) / k for r, k in zip(s, n)], "o-", color=BLUE, lw=2,
            label="1.ª elección necesita >1 término")
    ax.plot(x, [100 * int(r["stable_runs_leader_changed"]) / k for r, k in zip(s, n)], "o-", color=PURPLE, lw=2,
            label="cambio de líder sin caída\n(en 1000 ticks de funcionamiento normal)")
    ax.plot(x, [100 * int(r["e2_no_leader"]) / k for r, k in zip(s, n)], "o-", color=RED, lw=2,
            label="sin líder 3000 ticks tras la caída")
    ax.set_ylim(0, 100)
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    ax = axes[2]
    style(ax, "C · Mensajes en la 1.ª elección", "% de mensajes perdidos", "mensajes enviados (media)")
    ax.plot(x, [num(r["e1_msgs_mean"]) for r in s], "o-", color=BLUE, lw=2, label="medido")
    ax.axhline(16, color=INK2, lw=1, ls=(0, (4, 3)), label="4(N−1) = 16 sin pérdidas")
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    finish(fig, "loss.png", "5 nodos, 200 semillas por valor, pérdida con drop_rate del simulador. Seguridad "
           "(≤1 líder por término) cumplida en todas las ejecuciones.")


# ---------------------------------------------------------------- 3 --------
def trace_partition(case, seed=1):
    net, nodes = extras.build(5, seed)
    mon = SafetyMonitor()
    L, _, _ = extras.elect(net, nodes, nodes, mon)
    extras.run(5, runner.CRASH_DELAY, net, nodes, mon)
    others = [x.id for x in nodes if x.id != L.id]
    minority = [L.id, others[0]] if case == "a" else others[:2]
    majority = [i for i in net.node_ids if i not in minority]
    hist = {x.id: [] for x in nodes}
    t0 = net.now
    def rec():
        for x in nodes:
            hist[x.id].append((net.now - t0, x.current_term, x.role == Role.LEADER))
    rec()
    net.partition([minority, majority])
    for _ in range(extras.PART):
        step(net, nodes, mon); rec()
    net.heal()
    for _ in range(400):
        step(net, nodes, mon); rec()
    return hist, minority, majority, L.id


def plot_partition():
    fig, axes = plt.subplots(1, 2, figsize=(14, 4.8), facecolor=SURFACE)
    for ax, case, title in ((axes[0], "a", "A · El líder queda en la minoría (2 | 3)"),
                            (axes[1], "b", "B · El líder queda en la mayoría; 2 seguidores aislados")):
        hist, minority, majority, old = trace_partition(case)
        style(ax, title, "ticks desde la partición", "término actual de cada nodo")
        for i, nid in enumerate(sorted(hist)):
            col = ORANGE if nid in minority else BLUE
            pts = hist[nid]
            off = (i - 2) * 0.035
            ax.step([p[0] for p in pts], [p[1] + off for p in pts], where="post", color=col, lw=1.6, alpha=0.9)
            lead = [(p[0], p[1] + off) for p in pts if p[2]]
            if lead:
                ax.scatter([p[0] for p in lead[::25]], [p[1] for p in lead[::25]], s=14, color=col, zorder=4)
        ax.axvline(extras.PART, color=INK2, lw=1, ls=":")
        ymax = max(p[1] for h in hist.values() for p in h)
        ax.text(extras.PART + 10, ymax + 0.3, "heal()", fontsize=8.5, color=INK2)
        ax.set_ylim(0, ymax + 1)
        ax.set_yticks(range(0, ymax + 2))
        ax.plot([], [], color=ORANGE, lw=2, label=f"minoría: nodos {', '.join(map(str, minority))}")
        ax.plot([], [], color=BLUE, lw=2, label=f"mayoría: nodos {', '.join(map(str, majority))}")
        ax.scatter([], [], s=14, color=INK2, label="puntos = ese nodo es líder")
        ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    axes[0].text(600, 1.45, "el líder viejo (término 1) sigue creyéndose líder;\nla mayoría elige otro en el término 2",
                 fontsize=8, color=INK, ha="center")
    axes[1].text(430, 4.35, "la minoría no puede elegir: sube de término en cada\nintento (inflación); al curar, el líder se retira",
                 fontsize=8, color=INK, ha="center")
    finish(fig, "partition.png", "5 nodos, semilla 1. Partición de 1000 ticks con partition() y curación con heal(). "
           "Resumen de 200 semillas en results/extras/partition/summary.csv.")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "loss"):
        plot_loss()
    if which in ("all", "partition"):
        plot_partition()
