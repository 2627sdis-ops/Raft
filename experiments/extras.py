"""Two extra experiments. Same simulator (raft/ untouched), same safety monitor and the same
measuring rules as runner.py. Failures always use the simulator's own primitives
(partition / heal / isolate / drop_rate).

  loss       message loss with the simulator's drop_rate (0-50 %)
  partition  network partition and heal: leader in the minority / leader in the majority

Usage:  python experiments/extras.py all|loss|partition [--runs 200]
Output: results/extras/<experiment>/runs.csv and summary.csv
"""
from __future__ import annotations

import argparse
import csv
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner  # noqa: E402
from runner import Node, Role, SafetyMonitor, converged, step  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(errors="replace")

OUT = runner.ROOT / "results" / "extras"
CAP = 3000          # give up waiting for a leader after this many ticks (reported as "no leader")


# ----------------------------------------------------------------- helpers --
def build(n, seed, timeout=runner.ELECTION_TIMEOUT, drop=0.0, jitter=None):
    runner.JITTER = jitter
    net = runner.CountingNetwork(node_ids=list(range(1, n + 1)), latency=runner.LATENCY,
                                 drop_rate=drop, seed=seed)
    nodes = [Node(i, [j for j in net.node_ids if j != i], net, election_timeout=timeout,
                  heartbeat_interval=runner.HEARTBEAT, seed=seed) for i in net.node_ids]
    return net, nodes


def elect(net, nodes, live, mon, min_term=0, cap=CAP):
    """Like runner.run_election, but returns (None, None, None) instead of failing after `cap` ticks."""
    t0, t_first = net.now, None
    while net.now - t0 < cap:
        step(net, nodes, mon)
        if t_first is None and any(x.role == Role.LEADER and x.current_term > min_term for x in live):
            t_first = net.now
        L = converged(live, min_term)
        if L is not None:
            return L, t_first, net.now
    return None, None, None


def run(n, steps, net, nodes, mon):
    for _ in range(steps):
        step(net, nodes, mon)


def current_leader(nodes):
    ls = [x for x in nodes if x.role == Role.LEADER]
    return max(ls, key=lambda x: x.current_term) if ls else None


def save(name, rows, summary):
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    for fn, data in (("runs.csv", rows), ("summary.csv", summary)):
        keys = list(dict.fromkeys(k for r in data for k in r))
        with open(d / fn, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            w.writerows(data)
    print(f"\n== {name} ==")
    for s in summary:
        print("  " + "  ".join(f"{k}={v}" for k, v in s.items()))
    bad = [r for r in rows if not r.get("safety_ok", True)]
    if bad:
        print(f"  SAFETY VIOLATIONS: {len(bad)}", file=sys.stderr)


def mean_or_none(vals, nd=2):
    v = [x for x in vals if x is not None]
    return round(statistics.mean(v), nd) if v else None


def stats(vals):
    v = [x for x in vals if x is not None]
    if not v:
        return dict(mean=None, median=None, p90=None, sd=None)
    v.sort()
    return dict(mean=round(statistics.mean(v), 1), median=statistics.median(v),
                p90=v[min(len(v) - 1, int(0.9 * len(v)))], sd=round(statistics.stdev(v), 1) if len(v) > 1 else 0)


# ------------------------------------------------------------ message loss --
LOSS = [0.0, 0.05, 0.10, 0.20, 0.30, 0.40, 0.50]
STABLE = 1000


def exp_loss(runs):
    """N=5. Elect; STABLE ticks of normal operation (count spurious elections); crash leader; re-elect."""
    rows = []
    for p in LOSS:
        for seed in range(1, runs + 1):
            net, nodes = build(5, seed, drop=p)
            mon = SafetyMonitor()
            sent0 = sum(net.sent.values())
            L, t1, c1 = elect(net, nodes, nodes, mon)
            r = dict(loss=p, seed=seed, e1_time=t1, e1_msgs=sum(net.sent.values()) - sent0,
                     e1_terms=L.current_term if L else None)
            if L:
                term_e1 = L.current_term
                term0 = max(x.current_term for x in nodes)
                changes, prev = 0, L.id
                for _ in range(STABLE):
                    step(net, nodes, mon)
                    cur = current_leader(nodes)
                    if cur is not None and cur.current_term > term0 and cur.id != prev:
                        changes += 1
                        prev, term0 = cur.id, cur.current_term
                r["spurious_terms"] = max(x.current_term for x in nodes) - term_e1
                r["leader_changes_stable"] = changes
                Lc = current_leader(nodes) or L
                term_c = Lc.current_term
                tc = net.now
                s0 = sum(net.sent.values())
                net.isolate(Lc.id)
                live = [x for x in nodes if x.id != Lc.id]
                L2, t2, _ = elect(net, nodes, live, mon, min_term=max(x.current_term for x in live))
                r.update(e2_time=(t2 - tc) if L2 else None, e2_msgs=sum(net.sent.values()) - s0,
                         e2_terms=(L2.current_term - term_c) if L2 else None)
            r["safety_ok"] = mon.ok
            rows.append(r)
    summary = []
    for p in LOSS:
        rr = [r for r in rows if r["loss"] == p]
        s1, s2 = stats([r["e1_time"] for r in rr]), stats([r.get("e2_time") for r in rr])
        summary.append(dict(
            loss_pct=int(p * 100), runs=len(rr),
            e1_mean=s1["mean"], e1_p90=s1["p90"], e2_mean=s2["mean"], e2_p90=s2["p90"],
            e2_no_leader=sum(r.get("e2_time") is None for r in rr),
            e1_msgs_mean=round(statistics.mean(r["e1_msgs"] for r in rr), 1),
            e1_runs_extra_terms=sum((r["e1_terms"] or 0) > 1 for r in rr),
            stable_spurious_terms_mean=round(statistics.mean(r.get("spurious_terms", 0) for r in rr), 2),
            stable_runs_leader_changed=sum(r.get("leader_changes_stable", 0) > 0 for r in rr),
            safety=f"{sum(r['safety_ok'] for r in rr)}/{len(rr)}"))
    save("loss", rows, summary)


# --------------------------------------------------------------- partition --
PART = 1000


def exp_partition(runs):
    """N=5. a) leader + 1 follower cut off (minority side). b) 2 followers cut off, leader stays in majority.
    The partition lasts PART ticks, then heal()."""
    rows = []
    for case in ("a_leader_in_minority", "b_leader_in_majority"):
        for seed in range(1, runs + 1):
            net, nodes = build(5, seed)
            mon = SafetyMonitor()
            L, _, _ = elect(net, nodes, nodes, mon)
            run(5, runner.CRASH_DELAY, net, nodes, mon)
            others = [x.id for x in nodes if x.id != L.id]
            if case.startswith("a"):
                minority = [L.id, others[0]]
            else:
                minority = others[:2]
            majority = [i for i in net.node_ids if i not in minority]
            byid = {x.id: x for x in nodes}
            term_before = L.current_term
            tp = net.now
            net.partition([minority, majority])
            # during partition
            t_maj_leader = None
            minority_new_leader = False
            for _ in range(PART):
                step(net, nodes, mon)
                for i in majority:
                    x = byid[i]
                    if t_maj_leader is None and x.role == Role.LEADER and x.current_term > term_before:
                        t_maj_leader = net.now - tp
                for i in minority:
                    x = byid[i]
                    if x.role == Role.LEADER and x.current_term > term_before:
                        minority_new_leader = True
            maj_leader = current_leader([byid[i] for i in majority])
            min_term = max(byid[i].current_term for i in minority)
            maj_term = max(byid[i].current_term for i in majority)
            old_still_leader = byid[L.id].role == Role.LEADER
            leader_before_heal = maj_leader.id if maj_leader else None
            # heal
            th = net.now
            net.heal()
            t_old_steps_down = None
            t_reconv = None
            for _ in range(CAP):
                step(net, nodes, mon)
                if t_old_steps_down is None and case.startswith("a") and byid[L.id].role != Role.LEADER:
                    t_old_steps_down = net.now - th
                Lf = converged(nodes)
                if Lf is not None:
                    t_reconv = net.now - th
                    break
            run(5, runner.SAFETY_TAIL, net, nodes, mon)
            final = current_leader(nodes)
            rows.append(dict(
                case=case, seed=seed, old_leader=L.id, minority=" ".join(map(str, minority)),
                majority_new_leader_after=t_maj_leader, minority_elected_new_leader=minority_new_leader,
                old_leader_still_leader_during_partition=old_still_leader,
                term_before=term_before, minority_max_term=min_term, majority_max_term=maj_term,
                old_steps_down_after_heal=t_old_steps_down, reconverge_after_heal=t_reconv,
                leader_before_heal=leader_before_heal, leader_after_heal=final.id if final else None,
                leader_changed_by_heal=(final.id if final else None) != leader_before_heal,
                safety_ok=mon.ok))
    summary = []
    for case in ("a_leader_in_minority", "b_leader_in_majority"):
        rr = [r for r in rows if r["case"] == case]
        summary.append(dict(
            case=case, runs=len(rr),
            majority_new_leader_runs=sum(r["majority_new_leader_after"] is not None for r in rr),
            majority_new_leader_mean=stats([r["majority_new_leader_after"] for r in rr])["mean"],
            minority_new_leader_runs=sum(r["minority_elected_new_leader"] for r in rr),
            old_leader_still_leader_runs=sum(r["old_leader_still_leader_during_partition"] for r in rr),
            minority_term_inflation_mean=round(statistics.mean(r["minority_max_term"] - r["term_before"] for r in rr), 1),
            old_steps_down_mean=stats([r["old_steps_down_after_heal"] for r in rr])["mean"],
            reconverge_mean=stats([r["reconverge_after_heal"] for r in rr])["mean"],
            reconverge_max=stats([r["reconverge_after_heal"] for r in rr])["p90"],
            leader_changed_by_heal_runs=sum(r["leader_changed_by_heal"] for r in rr),
            safety=f"{sum(r['safety_ok'] for r in rr)}/{len(rr)}"))
    save("partition", rows, summary)


EXPS = {"loss": exp_loss, "partition": exp_partition}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("which", choices=["all", *EXPS])
    ap.add_argument("--runs", type=int, default=200)
    a = ap.parse_args()
    for name, fn in EXPS.items():
        if a.which in ("all", name):
            fn(a.runs)


if __name__ == "__main__":
    main()
