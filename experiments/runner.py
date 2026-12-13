"""Experiment runner for SDIS Assignment 9 - Raft: Leader Election and Recovery.

Uses the unmodified raft-py simulator (https://github.com/sauloduttra/raft-py,
commit 22a7f69). The protocol code in raft/ is NOT changed. This runner only:
  * wraps the Network class to COUNT messages (sent and delivered, per type),
  * drives the virtual clock,
  * detects when the election has converged,
  * checks election safety (at most one leader per term) on every tick.

Scenarios (each run with seeds 1..RUNS):
  baseline : 3 replicas, normal election from cold start
  s1       : 5 replicas, normal election from cold start
  s2       : 3 replicas, elect a leader, then "crash" it with the simulator's
             existing failure primitive net.isolate(leader) and measure the
             re-election among the remaining 2 replicas.

Usage:  python experiments/runner.py [--runs 10] [--out results]
"""
from __future__ import annotations

import argparse
import csv
import random
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Windows: avoid UnicodeEncodeError when the console/pipe is not UTF-8
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(errors="replace")

from raft import (AppendEntries, AppendEntriesReply, Network, Node,  # noqa: E402
                  RequestVote, RequestVoteReply, Role)

# ---------------------------------------------------------------- settings --
LATENCY = 1                 # ticks per message hop (fixed network delay)
ELECTION_TIMEOUT = (150, 300)   # simulator default, randomised per node
HEARTBEAT = 50              # simulator default
CRASH_DELAY = 100           # s2: ticks after convergence before leader crash
SAFETY_TAIL = 500           # extra ticks simulated after convergence, safety only
MAX_TICKS = 5000            # give-up limit (never reached in practice)
JITTER = None               # None = fixed LATENCY. e.g. (1, 2): each message takes 1 or 2 ticks (50/50).
                            # Set with --jitter 1,2 . The protocol is not touched; only delivery time changes.

MSG_TYPES = {RequestVote: "RV", RequestVoteReply: "RVR",
             AppendEntries: "AE", AppendEntriesReply: "AER"}


class CountingNetwork(Network):
    """Network that counts messages. Behaviour is identical to Network."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.sent: Counter = Counter()        # every send() call by a node
        self.delivered: Counter = Counter()   # put in the destination inbox
        self.sent_by_src: Counter = Counter() # sends per source node
        self.trace: list | None = None        # optional event log
        self._jitter_rng = random.Random(kw.get("seed", 0) * 104729 + 7)

    def send(self, src, dst, msg):
        kind = MSG_TYPES[type(msg)]
        self.sent[kind] += 1
        self.sent_by_src[src] += 1
        before = len(self._inflight)
        super().send(src, dst, msg)
        if JITTER and len(self._inflight) > before:     # message accepted: draw its own latency
            self._inflight[-1].deliver_at = self.now + self._jitter_rng.choice(JITTER)
        if self.trace is not None:
            dropped = len(self._inflight) == before
            self.trace.append((self.now, f"send {kind:<3} {src}->{dst} "
                               f"term={msg.term}" + ("  [DROPPED: unreachable]" if dropped else "")
                               + _detail(msg)))

    def tick(self):
        sizes = {n: len(q) for n, q in self._inbox.items()}
        super().tick()
        for n, q in self._inbox.items():
            for msg in list(q)[sizes[n]:]:
                self.delivered[MSG_TYPES[type(msg)]] += 1


def _detail(msg) -> str:
    if isinstance(msg, RequestVoteReply):
        return f" granted={msg.vote_granted}"
    if isinstance(msg, AppendEntries):
        return " (heartbeat)" if not msg.entries else f" entries={len(msg.entries)}"
    return ""


def make_cluster(n: int, seed: int):
    net = CountingNetwork(node_ids=list(range(1, n + 1)), latency=LATENCY, seed=seed)
    nodes = [Node(i, [j for j in net.node_ids if j != i], net,
                  election_timeout=ELECTION_TIMEOUT, heartbeat_interval=HEARTBEAT,
                  seed=seed) for i in net.node_ids]
    return net, nodes


class SafetyMonitor:
    """Records every (term, leader) pair ever observed. Election safety holds
    iff no term ever had two different leaders."""

    def __init__(self):
        self.leaders_by_term: dict[int, set[int]] = defaultdict(set)

    def observe(self, nodes):
        for n in nodes:
            if n.role == Role.LEADER:
                self.leaders_by_term[n.current_term].add(n.id)

    @property
    def ok(self) -> bool:
        return all(len(s) <= 1 for s in self.leaders_by_term.values())

    @property
    def max_leaders_per_term(self) -> int:
        return max((len(s) for s in self.leaders_by_term.values()), default=0)


def converged(live, min_term: int = 0):
    """Converged = exactly one leader among the live nodes, with term > min_term,
    and every other live node is a follower in that term that knows the leader
    (i.e. it has accepted the leader's first heartbeat)."""
    leaders = [n for n in live if n.role == Role.LEADER and n.current_term > min_term]
    if len(leaders) != 1:
        return None
    L = leaders[0]
    for n in live:
        if n is L:
            continue
        if not (n.role == Role.FOLLOWER and n.current_term == L.current_term
                and n.leader_id == L.id):
            return None
    return L


def step(net, nodes, mon):
    net.tick()
    for n in nodes:
        n.tick()
    mon.observe(nodes)


def run_election(net, nodes, live, mon, min_term=0):
    """Advance until convergence. Returns (leader, t_first_leader, t_converged)."""
    t_first = None
    for _ in range(MAX_TICKS):
        step(net, nodes, mon)
        if t_first is None and any(n.role == Role.LEADER and n.current_term > min_term
                                   for n in live):
            t_first = net.now
        L = converged(live, min_term)
        if L is not None:
            return L, t_first, net.now
    raise RuntimeError("election did not converge")


def run_once(scenario: str, seed: int, trace: bool = False) -> dict:
    n = 5 if scenario == "s1" else 3
    net, nodes = make_cluster(n, seed)
    if trace:
        net.trace = []
    mon = SafetyMonitor()

    leader, t_first, t_conv = run_election(net, nodes, nodes, mon)
    row = dict(scenario=scenario, n=n, seed=seed,
               leader=leader.id, term=leader.current_term,
               initial_election_time=t_first)

    if scenario in ("baseline", "s1"):
        t0, sent0, deliv0 = 0, Counter(), Counter()
        elected_at, conv_at = t_first, t_conv
        sent_w, deliv_w = net.sent.copy(), net.delivered.copy()
        old_leader_msgs = 0
    else:  # s2: crash the leader, measure re-election
        for _ in range(CRASH_DELAY):
            step(net, nodes, mon)
        old = leader
        t0 = net.now
        sent0, deliv0 = net.sent.copy(), net.delivered.copy()
        old_src0 = net.sent_by_src[old.id]
        net.isolate(old.id)                      # simulator's own failure primitive
        if trace:
            net.trace.append((net.now, f"*** CRASH: leader {old.id} isolated (term {old.current_term}) ***"))
        live = [x for x in nodes if x.id != old.id]
        leader, t_first, t_conv = run_election(net, nodes, live, mon,
                                               min_term=old.current_term)
        elected_at, conv_at = t_first, t_conv
        sent_w, deliv_w = net.sent - sent0, net.delivered - deliv0
        old_leader_msgs = net.sent_by_src[old.id] - old_src0
        row.update(old_leader=old.id, old_term=old.current_term,
                   leader=leader.id, term=leader.current_term)

    # keep simulating a while longer: safety must hold afterwards too
    for _ in range(SAFETY_TAIL):
        step(net, nodes, mon)

    sent_ctrl = sent_w["RV"] + sent_w["RVR"] + sent_w["AE"] + sent_w["AER"]
    row.update(
        t_start=t0,
        election_time=elected_at - t0,          # until a node becomes leader
        convergence_time=conv_at - t0,          # until all live nodes follow it
        msgs_sent=sent_ctrl,
        msgs_delivered=sum(deliv_w.values()),
        msgs_sent_old_leader=old_leader_msgs,     # s2 only: heartbeats lost by isolated leader
        msgs_sent_live=sent_ctrl - old_leader_msgs,
        rv_sent=sent_w["RV"], rvr_sent=sent_w["RVR"],
        ae_sent=sent_w["AE"], aer_sent=sent_w["AER"],
        elections_started=sent_w["RV"] // (n - 1),   # each candidacy sends n-1 RV
        terms_used=leader.current_term - (row.get("old_term") or 0),
        safety_ok=mon.ok,
        max_leaders_per_term=mon.max_leaders_per_term,
    )
    if trace:
        row["trace"] = net.trace
    return row


FIELDS = ["scenario", "n", "seed", "initial_election_time", "old_leader",
          "old_term", "leader", "term", "t_start", "election_time", "convergence_time", "msgs_sent",
          "msgs_delivered", "msgs_sent_live", "msgs_sent_old_leader", "rv_sent", "rvr_sent", "ae_sent", "aer_sent",
          "elections_started", "terms_used", "safety_ok", "max_leaders_per_term"]


def summarise(rows):
    out = []
    for sc in ("baseline", "s1", "s2"):
        r = [x for x in rows if x["scenario"] == sc]
        def ms(k):
            v = [x[k] for x in r]
            return statistics.mean(v), (statistics.stdev(v) if len(v) > 1 else 0.0), min(v), max(v)
        e, c, m = ms("election_time"), ms("convergence_time"), ms("msgs_sent")
        out.append(dict(
            scenario=sc, n=r[0]["n"], runs=len(r),
            election_mean=round(e[0], 1), election_sd=round(e[1], 1),
            election_min=e[2], election_max=e[3],
            convergence_mean=round(c[0], 1), convergence_sd=round(c[1], 1),
            msgs_mean=round(m[0], 1), msgs_sd=round(m[1], 1), msgs_min=m[2], msgs_max=m[3],
            rv_mean=round(statistics.mean(x["rv_sent"] for x in r), 1),
            rvr_mean=round(statistics.mean(x["rvr_sent"] for x in r), 1),
            ae_mean=round(statistics.mean(x["ae_sent"] for x in r), 1),
            aer_mean=round(statistics.mean(x["aer_sent"] for x in r), 1),
            msgs_delivered_mean=round(statistics.mean(x["msgs_delivered"] for x in r), 1),
            msgs_live_mean=round(statistics.mean(x["msgs_sent_live"] for x in r), 1),
            msgs_old_leader_mean=round(statistics.mean(x["msgs_sent_old_leader"] for x in r), 1),
            runs_concurrent_candidates=sum(1 for x in r if x["elections_started"] > 1),
            runs_extra_terms=sum(1 for x in r if x["terms_used"] > 1),
            safety_ok_runs=f"{sum(x['safety_ok'] for x in r)}/{len(r)}",
        ))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--out", default=str(ROOT / "results"))
    ap.add_argument("--jitter", default=None, help="variable latency, e.g. 1,2 (each value equally likely)")
    args = ap.parse_args()
    global JITTER
    if args.jitter:
        JITTER = tuple(int(x) for x in args.jitter.split(","))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    rows = [run_once(sc, seed) for sc in ("baseline", "s1", "s2")
            for seed in range(1, args.runs + 1)]

    with open(out / "runs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    summ = summarise(rows)
    with open(out / "summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summ[0]))
        w.writeheader()
        w.writerows(summ)

    names = {"baseline": "Baseline (3 réplicas)", "s1": "Escenario 1 (5 réplicas)",
             "s2": "Escenario 2 (3 réplicas, caída del líder)"}
    lines = ["| Escenario | Runs | Tiempo de elección (ticks) media ± sd [min–max] | "
             "Mensajes enviados media ± sd [min–max] | Enviados por nodos vivos | "
             "Enviados por el líder aislado | Mensajes entregados (media) | "
             "RV / RVR / AE / AER enviados | Runs con >1 candidato | Runs con >1 término | "
             "≤1 líder por término |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in summ:
        lines.append(
            f"| {names[s['scenario']]} | {s['runs']} | {s['election_mean']} ± {s['election_sd']} "
            f"[{s['election_min']}–{s['election_max']}] | "
            f"{s['msgs_mean']} ± {s['msgs_sd']} [{s['msgs_min']}–{s['msgs_max']}] | "
            f"{s['msgs_live_mean']} | {s['msgs_old_leader_mean']} | {s['msgs_delivered_mean']} | "
            f"{s['rv_mean']} / {s['rvr_mean']} / {s['ae_mean']} / {s['aer_mean']} | "
            f"{s['runs_concurrent_candidates']} | {s['runs_extra_terms']} | {s['safety_ok_runs']} |")
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    if not all(r["safety_ok"] for r in rows):
        print("SAFETY VIOLATION DETECTED", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
