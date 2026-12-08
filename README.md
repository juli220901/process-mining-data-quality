# Process Mining under Poor Data Quality

**How robust are process discovery and conformance checking when the event log is dirty, and how much can heuristic cleaning recover?**

This project takes a real-world event log (the loan application process from the
[BPI Challenge 2017](https://doi.org/10.4121/uuid:5f3067df-f10b-45da-b98b-86ae4c7a310b)),
deliberately injects nine well-known data quality issues, repairs them with a heuristic
cleaner and then compares how discovered process models and conformance metrics behave
on the **clean**, **noised** and **recovered** log.

![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![PM4Py](https://img.shields.io/badge/PM4Py-2.7-0A7BBB)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![Jupyter](https://img.shields.io/badge/Jupyter-F37626?logo=jupyter&logoColor=white)

<p align="center">
  <img src="docs/images/heuristics_net_clean.png" width="45%" alt="Heuristics net discovered from the clean log">
  &nbsp;
  <img src="docs/images/heuristics_net_noised.png" width="45%" alt="Heuristics net discovered from the noised log">
  <br>
  <em>Heuristics net from the clean log (left) vs. the same miner on the polluted log (right).</em>
</p>

## Pipeline

```mermaid
flowchart LR
    A[BPI 2017<br/>clean log] --> B[Polluter<br/>9 imperfection patterns]
    B --> C[Noised log]
    C --> D[Cleaner<br/>log-only heuristics]
    D --> E[Recovered log]
    A & C & E --> F[Discovery<br/>Alpha · Heuristics · Inductive]
    F --> G[Conformance<br/>token replay · alignments]
    G --> H[Enhancement<br/>bottlenecks · model repair]
```

| Milestone | Focus | Notebooks |
| --- | --- | --- |
| 1 | Data exploration, log pollution and cleaning | [`milestone1/`](notebooks/milestone1) |
| 2 | Process discovery with three miners, quality metrics | [`milestone2/`](notebooks/milestone2) |
| 3 | Conformance checking: token-based replay and optimal alignments | [`milestone3/`](notebooks/milestone3) |
| 4 | Enhancement: waiting-time bottlenecks and model repair | [`milestone4/`](notebooks/milestone4) |

## 1 · Polluting and cleaning the log

The polluter injects nine event log imperfection patterns (after Suriadi et al., 2017).
The cleaner recovers them using **log-only detection**: it has no access to the
polluter's dictionaries, markers or attribute names.

| # | Pattern | What the polluter does | How the cleaner detects it |
| --- | --- | --- | --- |
| 1 | Unanchored events | Swaps day/month, drops or offsets timestamps | Missing timestamps, non-monotonic traces, modal-hour clustering |
| 2 | Polluted labels | Appends unique tokens to labels | Rare labels shaped `<frequent stem> <separator> <token>` |
| 3 | Distorted labels | Swaps, substitutes or truncates characters | Small edit distance to a frequent label |
| 4 | Synonymous labels | Replaces activities with aliases in a subset of traces | Labels that never co-occur but sit in the same position |
| 5 | Collateral events | Adds sub-step events tightly around an anchor event | Rare events right next to a frequent anchor event |
| 6 | Scattered case | Splits a case across several ids | Case-id suffixes producing duplicate base ids |
| 7 | Homonymous labels | Merges distinct activities under one label | Short labels contained in several frequent labels |
| 8 | Scattered event | Folds start events into their complete events, hiding the start time in an attribute | Attributes whose values parse as timestamps |
| 9 | Elusive case | Pools traces into case-less streams under a generic id | Oversized traces with a varying case-like attribute |

| Log | Cases | Distinct activities |
| --- | ---: | ---: |
| Clean | 31,509 | 26 |
| Noised | 28,692 | 2,594 |
| Recovered | 31,509 | 100 |

## 2 · Process discovery

Quality of the models discovered by each miner (token-based fitness, precision,
generalisation, simplicity):

| Miner | Log | Fitness | Precision | Generalisation | Simplicity | Places / Transitions |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Alpha | clean | 0.40 | 0.09 | 0.98 | 0.53 | 12 / 26 |
| | noised | 0.25 | 0.24 | 0.87 | 0.23 | 111 / 136 |
| | recovered | 0.25 | 0.26 | 0.74 | 0.41 | 43 / 100 |
| Heuristics | clean | 0.94 | **0.67** | 0.94 | 0.52 | 42 / 80 |
| | noised | 0.94 | 0.48 | 0.79 | 0.46 | 252 / 672 |
| | recovered | 0.93 | 0.61 | 0.81 | 0.50 | 125 / 278 |
| Inductive | clean | **0.98** | 0.24 | 0.95 | 0.64 | 46 / 71 |
| | noised¹ | 0.99 | 0.07 | 0.75 | 0.61 | 202 / 325 |
| | recovered | 0.99 | 0.07 | 0.79 | 0.61 | 188 / 304 |

¹ Discovered on a 5 % case sample because of the label explosion.

**Takeaway:** Noise barely shows up in fitness. The Inductive Miner stays near 1.0
by design, but it pays for that with collapsing precision and models four times as
large. The Heuristics Miner is the most robust and the one where cleaning clearly helps.

## 3 · Conformance checking

Optimal alignments against a reference model (Inductive Miner on the clean log):

| Log | Cases | Fitness |
| --- | ---: | ---: |
| Clean | 31,504 | **0.93** |
| Noised | 28,386 | 0.66 |
| Recovered | 31,509 | 0.83 |

The cleaner recovers roughly **two thirds** of the fitness lost to pollution.
Token-based replay is computed for comparison in
[`BPI17_token_replay.ipynb`](notebooks/milestone3/BPI17_token_replay.ipynb), and the
deviation hotspots per activity are in [`milestone3/outputs/`](notebooks/milestone3/outputs).

## 4 · Enhancement

- **Bottlenecks:** Ranked by total waiting time, the largest contributors in the
  clean log are *A_Cancelled* (Ø ≈ 25.5 days), *A_Validating* (Ø ≈ 3.2 days) and
  *W_Validate application* (Ø ≈ 6.8 days). The analysis is repeated on the noised
  and recovered logs to see whether the bottlenecks survive the pollution.
- **Model repair:** Repairing the reference model raises alignment fitness from
  0.930 to **0.949** with unchanged precision (0.236).

<p align="center">
  <img src="docs/images/repaired_petri_net.png" width="100%" alt="Repaired Petri net">
  <br><em>Repaired Petri net (milestone 4).</em>
</p>

## Repository structure

```
notebooks/
  milestone1/   log analysis, polluter, cleaner
  milestone2/   Alpha, Heuristics and Inductive Miner + outputs (Petri nets, metrics)
  milestone3/   token replay, alignments (run_alignments.py for long runs)
  milestone4/   performance analysis and model repair
data/           cleaner manifest; the XES logs are not tracked (size)
reviews/        review notes on the polluter design
```

## Running it

```bash
pip install -r requirements.txt
```

1. Download the BPI Challenge 2017 event log from
   [4TU.ResearchData](https://doi.org/10.4121/uuid:5f3067df-f10b-45da-b98b-86ae4c7a310b)
   and save it as `data/BPI17-clean.xes`.
2. Run `milestone1/BPI17_polluter.ipynb` and then `BPI17_cleaner.ipynb`. They create
   `data/BPI17-noised.xes` and `data/BPI17-cleaned.xes`.
3. Run milestones 2 to 4 in order. Each milestone reads the outputs of the previous one.

Computing alignments on the full logs takes a long time; `milestone3/run_alignments.py`
runs them outside Jupyter.

## Background

Built as a team project for the *Process Mining* course at TU Berlin (2026).

**Reference:** S. Suriadi, R. Andrews, A. H. M. ter Hofstede, M. T. Wynn (2017).
*Event log imperfection patterns for process mining: Towards a systematic approach
to cleaning event logs.* Information Systems 64, 132–150.
