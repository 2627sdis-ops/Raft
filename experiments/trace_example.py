"""Prints a step-by-step trace of one run: every message sent and every role
change. Useful to explain one correct example (assignment item 2) and for the
blackboard part of the presentation.

Usage:  python experiments/trace_example.py [--scenario baseline|s1|s2] [--seed 1]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner  # noqa: E402
from raft import Role  # noqa: E402

# Windows: avoid UnicodeEncodeError when the console/pipe is not UTF-8
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(errors="replace")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", default="baseline", choices=["baseline", "s1", "s2"])
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()

    n = 5 if a.scenario == "s1" else 3
    net, nodes = runner.make_cluster(n, a.seed)
    net.trace = []
    print(f"Scenario {a.scenario}: {n} nodes, seed {a.seed}, latency {runner.LATENCY} tick, "
          f"election timeout U{runner.ELECTION_TIMEOUT}, heartbeat {runner.HEARTBEAT}")
    print("Initial election deadlines (randomised timeouts): " +
          ", ".join(f"node {x.id}: t={x._election_deadline}" for x in nodes))

    roles = {x.id: (x.role, x.current_term) for x in nodes}
    mon = runner.SafetyMonitor()
    printed = 0

    def flush():
        nonlocal printed
        for t, ev in net.trace[printed:]:
            print(f"  t={t:4d}  {ev}")
        printed = len(net.trace)

    def advance(live, min_term=0, until_conv=True, ticks=None):
        k = 0
        while True:
            runner.step(net, nodes, mon)
            k += 1
            for x in nodes:
                if roles[x.id] != (x.role, x.current_term):
                    old = roles[x.id]
                    net.trace.append((net.now, f"node {x.id}: {old[0].value}(term {old[1]}) -> "
                                               f"{x.role.value}(term {x.current_term})"))
                    roles[x.id] = (x.role, x.current_term)
            flush()
            if until_conv and runner.converged(live, min_term):
                L = runner.converged(live, min_term)
                print(f"  t={net.now:4d}  CONVERGED: node {L.id} is leader of term "
                      f"{L.current_term}, all live followers accepted its heartbeat")
                return L
            if ticks is not None and k >= ticks:
                return None

    L = advance(nodes)
    if a.scenario == "s2":
        print(f"\n... {runner.CRASH_DELAY} ticks of normal operation (heartbeats) ...")
        net.trace = net.trace  # keep logging
        advance(nodes, until_conv=False, ticks=runner.CRASH_DELAY)
        print()
        net.isolate(L.id)
        print(f"  t={net.now:4d}  *** CRASH: leader {L.id} isolated with net.isolate() ***")
        live = [x for x in nodes if x.id != L.id]
        advance(live, min_term=L.current_term)
    print(f"\nSent messages by type: {dict(net.sent)}")
    print("Leaders seen per term:", {t: sorted(s) for t, s in mon.leaders_by_term.items()},
          "->", "SAFE (at most one leader per term)" if mon.ok else "VIOLATION")


if __name__ == "__main__":
    main()
