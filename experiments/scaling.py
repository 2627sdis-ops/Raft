"""Extra experiment: how far does "more nodes -> faster election" go?

For each cluster size N and each seed:
  1. cold start until a leader is elected        -> initial election (time + messages)
  2. CRASH_DELAY ticks of normal operation
  3. isolate the leader with net.isolate()       -> re-election among N-1 nodes (time + messages)
  4. SAFETY_TAIL extra ticks, checking at most one leader per term the whole time

Same simulator, parameters and measuring rules as runner.py (it reuses its functions).

Usage:  python experiments/scaling.py [--runs 10] [--out results/scaling]
"""
from __future__ import annotations

import argparse
import csv
import random
import statistics
from collections import deque
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner  # noqa: E402
from runner import CRASH_DELAY, SAFETY_TAIL, run_election, step, SafetyMonitor  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(errors="replace")

SIZES = [3, 5, 7, 9, 11, 15, 21, 31, 51, 75, 101, 151, 201, 301, 501]
LO, HI = runner.ELECTION_TIMEOUT


class ShuffledNetwork(runner.CountingNetwork):
    """Variant (--shuffle): messages that arrive at the same node in the same tick are put in random order.
    In the original simulator they always arrive in send order (lower node id first), so when several
    candidates start in the same tick every voter votes for the same one. A real network gives no such
    order. Protocol code is untouched; only same-tick arrival order changes."""

    def __init__(self, *a, seed=0, **kw):
        super().__init__(*a, seed=seed, **kw)
        self._order_rng = random.Random(seed * 7919 + 1)

    def tick(self):
        sizes = {n: len(q) for n, q in self._inbox.items()}
        super().tick()
        for n, q in self._inbox.items():
            if len(q) - sizes[n] > 1:
                old, new = list(q)[:sizes[n]], list(q)[sizes[n]:]
                self._order_rng.shuffle(new)
                self._inbox[n] = deque(old + new)


SHUFFLE = False


def make_cluster(n, seed):
    if not SHUFFLE:
        return runner.make_cluster(n, seed)
    net = ShuffledNetwork(node_ids=list(range(1, n + 1)), latency=runner.LATENCY, seed=seed)
    nodes = [runner.Node(i, [j for j in net.node_ids if j != i], net,
                         election_timeout=runner.ELECTION_TIMEOUT, heartbeat_interval=runner.HEARTBEAT,
                         seed=seed) for i in net.node_ids]
    return net, nodes


def window(net, s0, d0, src0=None, old=None):
    sent = net.sent - s0
    out = dict(sent=sum(sent.values()), delivered=sum((net.delivered - d0).values()),
               rv=sent["RV"], rvr=sent["RVR"], ae=sent["AE"], aer=sent["AER"])
    if old is not None:
        out["old_leader"] = net.sent_by_src[old] - src0
    return out


def run_once(n: int, seed: int) -> dict:
    net, nodes = make_cluster(n, seed)
    mon = SafetyMonitor()
    # 1. initial election
    L1, t1, c1 = run_election(net, nodes, nodes, mon)
    w1 = window(net, type(net.sent)(), type(net.sent)())
    # 2. normal operation, 3. crash + re-election
    for _ in range(CRASH_DELAY):
        step(net, nodes, mon)
    t_crash = net.now
    s0, d0, src0 = net.sent.copy(), net.delivered.copy(), net.sent_by_src[L1.id]
    net.isolate(L1.id)
    live = [x for x in nodes if x.id != L1.id]
    L2, t2, c2 = run_election(net, nodes, live, mon, min_term=L1.current_term)
    w2 = window(net, s0, d0, src0, L1.id)
    # 4. safety tail
    for _ in range(SAFETY_TAIL):
        step(net, nodes, mon)
    return dict(
        n=n, seed=seed,
        e1_time=t1, e1_conv=c1, e1_msgs=w1["sent"], e1_delivered=w1["delivered"],
        e1_candidates=w1["rv"] // (n - 1), e1_terms=L1.current_term,
        e2_time=t2 - t_crash, e2_conv=c2 - t_crash, e2_msgs=w2["sent"],
        e2_msgs_live=w2["sent"] - w2["old_leader"], e2_msgs_old_leader=w2["old_leader"],
        e2_delivered=w2["delivered"], e2_candidates=w2["rv"] // (n - 1),
        e2_terms=L2.current_term - L1.current_term,
        leader1=L1.id, leader2=L2.id, safety_ok=mon.ok,
    )


def theory_time(k):           # mean of the minimum of k U(LO, HI) timers + 2 ticks (RV + reply)
    return LO + (HI - LO) / (k + 1) + 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--out", default=str(runner.ROOT / "results" / "scaling"))
    ap.add_argument("--sizes", default=",".join(map(str, SIZES)))
    ap.add_argument("--shuffle", action="store_true",
                    help="random arrival order of same-tick messages (see ShuffledNetwork)")
    ap.add_argument("--jitter", default=None, help="variable latency, e.g. 1,2 (each value equally likely)")
    a = ap.parse_args()
    global SHUFFLE
    SHUFFLE = a.shuffle
    if a.jitter:
        runner.JITTER = tuple(int(x) for x in a.jitter.split(","))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    sizes = [int(x) for x in a.sizes.split(",")]

    rows = []
    for n in sizes:
        for seed in range(1, a.runs + 1):
            rows.append(run_once(n, seed))
        print(f"N={n:4d} done", file=sys.stderr)

    with open(out / "runs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)

    summ = []
    for n in sizes:
        r = [x for x in rows if x["n"] == n]
        mean = lambda k: round(statistics.mean(x[k] for x in r), 2)  # noqa: E731
        sd = lambda k: round(statistics.stdev(x[k] for x in r), 2) if len(r) > 1 else 0.0  # noqa: E731
        summ.append(dict(
            n=n, runs=len(r),
            e1_time_mean=mean("e1_time"), e1_time_sd=sd("e1_time"), e1_theory=round(theory_time(n), 2),
            e2_time_mean=mean("e2_time"), e2_time_sd=sd("e2_time"), e2_theory=round(theory_time(n - 1), 2),
            e1_msgs_mean=mean("e1_msgs"), e1_msgs_theory=4 * (n - 1),
            e2_msgs_live_mean=mean("e2_msgs_live"), e2_msgs_live_theory=4 * n - 6,
            e2_msgs_old_leader_mean=mean("e2_msgs_old_leader"),
            e1_runs_multi_candidates=sum(x["e1_candidates"] > 1 for x in r),
            e2_runs_multi_candidates=sum(x["e2_candidates"] > 1 for x in r),
            e1_runs_extra_terms=sum(x["e1_terms"] > 1 for x in r),
            e2_runs_extra_terms=sum(x["e2_terms"] > 1 for x in r),
            safety_ok=f"{sum(x['safety_ok'] for x in r)}/{len(r)}",
        ))
    with open(out / "summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summ[0]))
        w.writeheader(); w.writerows(summ)
    for s in summ:
        print(s)
    if not all(x["safety_ok"] for x in rows):
        print("SAFETY VIOLATION DETECTED", file=sys.stderr); sys.exit(1)


if __name__ == "__main__":
    main()
