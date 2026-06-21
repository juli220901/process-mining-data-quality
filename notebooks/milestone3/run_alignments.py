#!/usr/bin/env python
"""Milestone 3, Task 2 — alignment runner (parallel, headless).

Headless accelerator for BPI17_alignments.ipynb: same reference model, same
logs, same outputs, but alignments are computed across worker processes so the
full 3-log run finishes in a few hours instead of ~12.

Key choices (see the notebook for the rationale):
  * Dijkstra (no-heuristic) alignment — exact, but ~100x faster than the default
    A*/marking-equation on this IMf net.
  * align once per trace variant (deduplicated), weight by case frequency.
  * unit costs recomputed from the move list (move = 1, tau = 0), per Lecture 10.
  * per-trace timeout caps the pathological long-trace tail; timeouts are
    reported and excluded.

Reference model = ../milestone2/outputs/clean/inductive_petri.pnml (IM from clean.xes).
Logs (same as Task 1): clean, noised, recovered.

Usage:
  cd notebooks/milestone3
  <venv-with-pm4py>/bin/python run_alignments.py [clean|noised|recovered ...]
"""
from __future__ import annotations

import gc
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd
import pm4py
from pm4py.objects.log.obj import EventLog, Trace, Event
from pm4py.algo.conformance.alignments.petri_net import algorithm as ali

ACT = "concept:name"
SKIP = ">>"

HERE = Path(__file__).resolve().parent
DATA = HERE / "../../data"     # same convention as the notebook + Task 1
REF_NET = HERE / "../milestone2/outputs/clean/inductive_petri.pnml"
OUT = HERE / "outputs"
OUT.mkdir(parents=True, exist_ok=True)

LOGS = {
    "clean":     DATA / "BPI17-clean.xes",
    "noised":    DATA / "BPI17-noised.xes",
    "recovered": DATA / "BPI17-cleaned.xes",
}
ORDER = ["clean", "recovered", "noised"]

N_WORKERS = 6
TIMEOUT = 30          # per-trace seconds
VAR = ali.Variants.VERSION_DIJKSTRA_NO_HEURISTICS
PAR = {VAR.value.Parameters.PARAM_MAX_ALIGN_TIME_TRACE: TIMEOUT}


def stamp() -> str:
    return time.strftime("%H:%M:%S")


def parse_moves(alignment):
    n_log = n_model = 0
    log_acts, model_acts, parts = [], [], []
    for lm, mm in alignment:
        if lm != SKIP and mm != SKIP:
            parts.append(str(lm))
        elif mm == SKIP:
            n_log += 1; log_acts.append(lm); parts.append(f"L:{lm}")
        elif lm == SKIP and mm is None:
            pass
        elif lm == SKIP:
            n_model += 1; model_acts.append(mm); parts.append(f"M:{mm}")
    return n_log, n_model, log_acts, model_acts, " | ".join(parts)


def align_chunk(args):
    """Worker: align a chunk of (index, variant-tuple) pairs. Reloads the (tiny) net."""
    chunk, ref_path = args
    net, im, fm = pm4py.read_pnml(ref_path)
    out = []
    for idx, acts in chunk:
        tr = Trace()
        for a in acts:
            tr.append(Event({ACT: a}))
        r = ali.apply(tr, net, im, fm, variant=VAR, parameters=PAR)
        if r is None:
            out.append((idx, None))
        else:
            out.append((idx, parse_moves(r["alignment"])))
    return out


def l_min() -> int:
    net, im, fm = pm4py.read_pnml(str(REF_NET))
    r = ali.apply(Trace(), net, im, fm, variant=VAR)
    return sum(1 for lm, mm in r["alignment"] if lm == SKIP and mm not in (SKIP, None))


def process_log(name: str, L_MIN: int, agg_rows: list) -> None:
    print(f"\n{'='*60}\n[{stamp()}] {name}\n{'='*60}", flush=True)
    t0 = time.time()
    log = pm4py.convert_to_event_log(pm4py.read_xes(str(LOGS[name])))
    vc = Counter(tuple(e[ACT] for e in tr) for tr in log)
    n_cases = sum(vc.values())
    del log; gc.collect()
    variants = list(vc.keys())
    print(f"[{stamp()}] {name}: {n_cases} cases, {len(variants)} variants "
          f"(loaded in {time.time()-t0:.0f}s) — aligning on {N_WORKERS} workers", flush=True)

    indexed = list(enumerate(variants))
    chunks = [indexed[i::N_WORKERS] for i in range(N_WORKERS)]
    ta = time.time()
    parsed = [None] * len(variants)
    done = 0
    with ProcessPoolExecutor(max_workers=N_WORKERS) as ex:
        for res in ex.map(align_chunk, [(c, str(REF_NET)) for c in chunks]):
            for idx, val in res:
                parsed[idx] = val
            done += 1
            print(f"[{stamp()}]   worker batch {done}/{N_WORKERS} returned "
                  f"({time.time()-ta:.0f}s)", flush=True)
    print(f"[{stamp()}] {name}: aligned in {time.time()-ta:.0f}s", flush=True)

    rows = []
    model_moves: Counter = Counter()
    log_moves: Counter = Counter()
    n_timeout = 0
    for acts, val in zip(variants, parsed):
        freq = vc[acts]
        if val is None:
            n_timeout += 1
            continue
        n_log, n_model, log_a, model_a, move_str = val
        cost = n_log + n_model
        wc = len(acts) + L_MIN
        rows.append({"variant": ",".join(acts), "cases": freq, "alignment_cost": cost,
                     "model_moves": n_model, "log_moves": n_log, "worst_case": wc,
                     "fitness": 1 - cost / wc if wc else 1.0, "move_sequence": move_str})
        for a in log_a:   log_moves[a]   += freq
        for a in model_a: model_moves[a] += freq

    pv = pd.DataFrame(rows).sort_values("cases", ascending=False).reset_index(drop=True)
    # per-variant table is large (verbose move_sequence) -> gzip (~40x smaller, git-friendly)
    pv.to_csv(OUT / f"align_per_variant_{name}.csv.gz", index=False)

    cov = int(pv["cases"].sum())
    tot_cost = int((pv["alignment_cost"] * pv["cases"]).sum())
    tot_wc = int((pv["worst_case"] * pv["cases"]).sum())
    agg_rows.append({
        "log": name, "cases": cov, "timeouts": n_timeout,
        "total_cost": tot_cost, "worst_case": tot_wc,
        "normalised_fitness": round(1 - tot_cost / tot_wc, 4),
        "absolute_fitness": round(float((pv["fitness"] * pv["cases"]).sum() / cov), 4),
        "perfect_ratio": round(float((pv["alignment_cost"] == 0).mul(pv["cases"]).sum() / cov), 4),
    })
    pd.DataFrame(agg_rows).to_csv(OUT / "align_aggregate_per_log.csv", index=False)

    acts = set(model_moves) | set(log_moves)
    ht = pd.DataFrame([{"activity": a, "model_moves": int(model_moves.get(a, 0)),
                        "log_moves": int(log_moves.get(a, 0)),
                        "total": int(model_moves.get(a, 0) + log_moves.get(a, 0))} for a in acts])
    ht = ht.sort_values("total", ascending=False).head(5).reset_index(drop=True)
    ht.to_csv(OUT / f"align_hotspots_{name}.csv", index=False)

    print(f"[{stamp()}] {name} DONE: {n_timeout} timeouts | "
          f"norm={agg_rows[-1]['normalised_fitness']} abs={agg_rows[-1]['absolute_fitness']} "
          f"perfect={agg_rows[-1]['perfect_ratio']} | {time.time()-t0:.0f}s total", flush=True)
    print(f"  top hotspots:\n{ht.to_string(index=False)}", flush=True)


def main() -> None:
    targets = [a for a in sys.argv[1:] if a in LOGS] or list(ORDER)
    print(f"[{stamp()}] alignment runner — pm4py {pm4py.__version__} — logs: {targets}", flush=True)
    L_MIN = l_min()
    print(f"[{stamp()}] L_MIN (shortest model run) = {L_MIN}", flush=True)
    agg_rows: list = []
    for name in [n for n in ORDER if n in targets]:
        process_log(name, L_MIN, agg_rows)
    print(f"\n[{stamp()}] ALL DONE. -> {OUT}/align_aggregate_per_log.csv", flush=True)


if __name__ == "__main__":
    main()
