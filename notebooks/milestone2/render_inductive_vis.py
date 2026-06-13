#!/usr/bin/env python
"""Render the Inductive-Miner PNG figures from saved artifacts (Step 3 appendix).

The discovery run skips PNGs when the Graphviz `dot` binary is missing. After
`brew install graphviz`, run this script to render every figure from the saved
inductive_dfg.json / inductive_tree.ptml / inductive_petri.pnml — WITHOUT
reloading the 580 MB logs or re-running discovery.

  cd notebooks/milestone2
  <venv-with-pm4py>/bin/python render_inductive_vis.py

Per log it (re)creates:
  inductive_dfg.png        (clean/cleaned: full; noised: top-30 activities)
  inductive_tree.png
  inductive_petri.png
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pm4py

HERE = Path(__file__).resolve().parent
OUT = HERE / "outputs"
LOGS = ["clean", "cleaned", "noised"]
PNG_FULL_DFG = {"clean", "cleaned"}   # noised DFG too large → top-N only
TOP_N_DFG = 30


def load_dfg_json(path: Path):
    p = json.loads(path.read_text(encoding="utf-8"))
    dfg = {(a, b): c for a, b, c in p["edges"]}
    return dfg, p["start_activities"], p["end_activities"]


def filter_dfg_top(dfg, sa, ea, top_n: int):
    freq: Counter = Counter()
    for (a, b), c in dfg.items():
        freq[a] += c; freq[b] += c
    for a, c in sa.items(): freq[a] += c
    for a, c in ea.items(): freq[a] += c
    top = {a for a, _ in freq.most_common(top_n)}
    top |= {a for a, _ in Counter(sa).most_common(3)}
    top |= {a for a, _ in Counter(ea).most_common(3)}
    return ({k: v for k, v in dfg.items() if k[0] in top and k[1] in top},
            {a: c for a, c in sa.items() if a in top},
            {a: c for a, c in ea.items() if a in top})


def render(name: str) -> None:
    d = OUT / name
    print(f"--- {name} ---", flush=True)

    p = d / "inductive_dfg.json"
    if p.exists():
        dfg, sa, ea = load_dfg_json(p)
        try:
            if name in PNG_FULL_DFG:
                pm4py.save_vis_dfg(dfg, sa, ea, str(d / "inductive_dfg.png"))
                print("  inductive_dfg.png", flush=True)
            else:
                f_dfg, f_sa, f_ea = filter_dfg_top(dfg, sa, ea, TOP_N_DFG)
                pm4py.save_vis_dfg(f_dfg, f_sa, f_ea, str(d / f"inductive_dfg_top{TOP_N_DFG}.png"))
                print(f"  inductive_dfg_top{TOP_N_DFG}.png", flush=True)
        except Exception as e:
            print(f"  dfg png failed: {e}", flush=True)

    p = d / "inductive_tree.ptml"
    if p.exists():
        try:
            tree = pm4py.read_ptml(str(p))
            pm4py.save_vis_process_tree(tree, str(d / "inductive_tree.png"))
            print("  inductive_tree.png", flush=True)
        except Exception as e:
            print(f"  tree png failed: {e}", flush=True)

    p = d / "inductive_petri.pnml"
    if p.exists():
        try:
            net, im, fm = pm4py.read_pnml(str(p))
            pm4py.save_vis_petri_net(net, im, fm, str(d / "inductive_petri.png"))
            print("  inductive_petri.png", flush=True)
        except Exception as e:
            print(f"  petri png failed: {e}", flush=True)


if __name__ == "__main__":
    try:
        import shutil
        if shutil.which("dot") is None:
            print("WARNING: Graphviz 'dot' not on PATH — run `brew install graphviz` first.\n")
    except Exception:
        pass
    for name in LOGS:
        render(name)
    print("done.", flush=True)
