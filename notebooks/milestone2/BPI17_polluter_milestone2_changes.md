# BPI17 polluter — milestone-2 variant: what changed and why

This document explains the differences between the original milestone-1 polluter
([`../milestone1/BPI17_polluter.ipynb`](../milestone1/BPI17_polluter.ipynb)) and the
milestone-2 variant ([`BPI17_polluter_milestone2.ipynb`](BPI17_polluter_milestone2.ipynb)),
and the reasoning behind every change.

**TL;DR** — The milestone-2 polluter is byte-for-byte the milestone-1 polluter except for a few
targeted tractability tweaks on **two independent axes**. Two tweaks bound the *label cardinality*
of two patterns so the noised log has **≤ ~141 distinct activities (≤ 150)** instead of ~2 600. A
third shrinks the **Elusive-case** stream buckets so the alpha notebook's conformance metrics
(token-based-replay precision) finish in minutes instead of 20+ min. Together they make the α-,
heuristics-, and inductive miners — *and their metrics* — runnable in reasonable time, which they
are **not** on the milestone-1 noised log.

---

## 1. Why a separate variant was needed

The milestone-2 alpha notebook ([`BPI17_alpha.ipynb`](BPI17_alpha.ipynb)) has to discover a
Workflow Net from the **noised** log and compute conformance metrics on it. With the
milestone-1 noised log this is intractable:

| Log | Distinct activities | Footprint cells (n²) |
|-----|--------------------:|---------------------:|
| clean | 26 | 676 |
| **noised (milestone-1)** | **~2 599** | **~6.7 million** |
| cleaned (recovered) | ~100 | ~10 000 |

The α-algorithm's cost is driven by the **number of distinct activities** (the alphabet),
not the number of events:

- the footprint / directly-follows matrix is `O(n²)` in the alphabet size,
- candidate-place generation searches over sets of activities related by `→`,
- token-based replay then runs against a Petri net with one transition per activity.

At ~2 600 activities the footprint alone is ~6.7 M cells, and the alpha miner produces a net
with ~2 600 transitions — effectively unreadable and far too slow to mine and replay.
That is why the original notebook simply skipped the noised log (`LOGS_without_noised`).

The fix is to keep **every** imperfection pattern present, but stop the log from exploding to
thousands of activities.

## 2. Root cause: two patterns mint a near-unique label per event

The clean log has 26 activities. The noised log had ~2 599. Looking at the final pollution
counts, the explosion comes almost entirely from **two label patterns that create a fresh,
essentially unique label for every event they touch**:

| Pattern | Mechanism (milestone-1) | New distinct labels |
|---------|-------------------------|--------------------:|
| **2 — polluted labels** | appends `… - Incident No. {20-bit random}` → a unique token per event | ~1 518 |
| **3 — distorted labels** | random per-event typo (swap / substitute / truncate) | ~1 204 |

`1 518 + 1 204 ≈ 2 722`, which after collisions and homonym merges lands at ~2 599. Every one
of those extra labels typically occurs **once** (a singleton activity) — the worst possible
input for the α-algorithm, since each singleton becomes its own transition with its own
surrounding places.

A third, smaller contributor is **Pattern 5 (collateral)**, which—besides 33 fixed sub-step
labels—also minted a `"<substep> logged"` variant for ~half of its near-duplicates, adding
another ~33 labels.

### Why the other patterns are *not* a problem

The remaining patterns add only a **bounded** number of labels, regardless of how many events
or traces they affect, because they draw from **fixed vocabularies**:

| Pattern | Bounded by | New labels |
|---------|-----------|-----------:|
| 1 — unanchored events | only edits timestamps | 0 |
| **4 — synonymous labels** | size of the alias map (`SYNONYM_ALIASES`) | ≤ 26 |
| 5 — collateral sub-steps | fixed `COLLATERAL_SPLITS` vocabulary | 33 |
| 6 — scattered case | edits case ids, not labels | 0 |
| 7 — homonymous labels | **merges** labels (4 groups) | ≤ 4 |
| 8 — scattered event | folds start→complete, no new label | 0 |
| 9 — elusive case | edits case ids, not labels | 0 |

Note in particular **Pattern 4 (synonymous)**: it relabels ~83 680 *events*, but those events
can only ever take one of the 26 alias strings, so it adds at most 26 labels. The
`FRAC_SYNONYMOUS_SOURCE_TRACES` fraction controls *how many events* are aliased, **not** how
many distinct labels appear. So synonyms are deliberately left untouched.

## 3. The changes

Four things differ from milestone-1. Everything else — all nine patterns, the apply order, the
helper functions — is identical. The first three (3.1–3.3) keep the **alphabet** small (≤ 150
activities); the fourth (3.4) keeps the downstream **token-based-replay precision** fast.

### 3.1 New output file (does not overwrite milestone-1)

```python
OUTPUT_XES = "../../data/BPI17-noised-milestone2.xes"
```

The milestone-1 `data/BPI17-noised.xes` is left intact.

### 3.2 Cap the label variants of patterns 2 and 3

A new config knob:

```python
MAX_LABEL_VARIANTS: Optional[int] = 1   # None = original unbounded behaviour
```

- **Pattern 2 (polluted)** now draws the embedded token from `rng.randrange(MAX_LABEL_VARIANTS)`
  instead of a fresh 20-bit value, so each base activity fragments into at most
  `MAX_LABEL_VARIANTS` ID-suffixed variants (`… - Incident No. 00000`).
- **Pattern 3 (distorted)** caches the corrupted forms per base label
  (`_distort_string_bounded`) and reuses at most `MAX_LABEL_VARIANTS` distinct typo'd spellings
  per base label.

The patterns still fire on the **same number of events** (~1 518 / ~1 204) — they remain
statistically and visually present — they just collapse onto a small, fixed set of variants.

### 3.3 Collateral near-duplicates reuse the same label

A new config knob:

```python
COLLATERAL_DUPLICATE_VARIED_LABEL = False   # True = original "<substep> logged" variants
```

When `False`, the near-duplicate sub-events reuse the sub-step's own label instead of also
minting `"<substep> logged"`. The collateral imperfection (a step decomposed into low-level
sub-events, some of them near-duplicated within seconds) is preserved; only the extra ~33
label variants are dropped.

### 3.4 Shrink the Elusive-case stream buckets (replay-cost fix)

This one is about **compute time, not the alphabet**. Config (Pattern 9):

```python
ELUSIVE_BUCKET_SIZE = 3            # was 50 — real cases pooled per case-less "stream_" bucket
FRAC_ELUSIVE_SOURCE_TRACES = 0.05  # was 0.10 — fraction of traces dissolved into streams
```

Even with the alphabet capped at ~140, the alpha notebook's **token-based-replay precision** took
20+ minutes on the noised log, while the recovered log (similar activity count) finished quickly.
The culprit was Pattern 9: with `ELUSIVE_BUCKET_SIZE = 50` it pooled ~50 real cases' events into
each case-less `stream_` bucket, producing **~1 900-event "mega-traces"** (a normal BPI17 case is
~38 events; the milestone-1 counts show 120 964 pooled events across only 64 buckets). Those are
replay poison for two reasons:

1. **Token-based replay is super-linear in trace length** — a 1 900-event trace generates 1 900
   prefixes, each replayed through a large accumulated token state.
2. **Interleaving 50 unrelated cases floods the directly-follows graph** with spurious cross-case
   edges, so the alpha net becomes large and "flower-like" (loose) — and then *every* prefix replay
   (not just the buckets') explores a maximal number of escaping edges, which is the expensive part
   of precision.

Shrinking the bucket to ~3 cases keeps the Elusive-case pattern fully present (events are still
pooled into case-less streams, still recoverable via `SourceCaseRef`) but with short streams and
far less DF pollution, so the discovered net is tighter and precision runs in minutes. Halving
`FRAC_ELUSIVE_SOURCE_TRACES` further reduces the number of pooled (long-prefix) events.

This does **not** change the distinct-activity count — Elusive case never added labels (see §2) — so
the ≤ 141 guarantee in §4 is unaffected.

## 4. Resulting guarantee: ≤ 141 distinct activities

With `MAX_LABEL_VARIANTS = 1` and `COLLATERAL_DUPLICATE_VARIED_LABEL = False`, the alphabet has
a hard, RNG-independent upper bound:

| Source | Upper bound | Bounded by |
|--------|------------:|------------|
| base alphabet | 26 | the clean log |
| polluted variants (Pattern 2) | ≤ 26 | 26 base × K=1 |
| distorted variants (Pattern 3) | ≤ 26 | 26 base × K=1 |
| synonym aliases (Pattern 4) | ≤ 26 | alias-map size |
| collateral sub-steps (Pattern 5) | 33 | fixed vocabulary |
| collateral `logged` variants | 0 | dropped |
| homonym shared labels (Pattern 7) | ≤ 4 | 4 groups |
| **Total** | **≤ 141** | **≤ 150 ✓** |

The realised number is typically lower (~130), because not every base activity is hit by both
the polluted and the distorted sampler. The notebook prints the actual value as
`Distinct activities (noised): …` in the final cell — check it there.

At ~130–141 activities the noised log is in the same range as the recovered/cleaned log (~100),
which all three miners already handle, so the α-, heuristics-, and inductive miners run in
reasonable time.

## 5. What this preserves and what it trades off

**Preserved**

- All nine imperfection patterns are still injected.
- The *number of events* affected by every pattern is unchanged (same fractions, same seed).
- Each polluted / distorted / collateral activity is still fragmented into multiple labels — so
  the α-model still sees the structural damage these patterns cause (extra transitions, broken
  causality, lower precision/fitness). That degradation is exactly what part (c) of the alpha
  assignment is meant to demonstrate.

**Traded off (the honest caveat)**

- A real "polluted label" (an embedded incident/case id) is genuinely unique per case, so
  capping it to one variant makes Pattern 2 look more like "one fixed source-system suffix"
  than "thousands of unique ids". The same applies to the distorted typos.
- Unbounded singleton labels are not mineable by the α-algorithm anyway, so this is a
  deliberate fidelity-for-tractability concession. It is consistent with the known polluter
  realism gaps already documented for this project.

## 6. Is the bounded log still realistic?

A fair question: does capping the label cardinality make the noised log artificial?

Short answer — it stays realistic in *kind* (every imperfection type is still present and still
damages the discovered model), but it sacrifices realistic *magnitude* for two of the label
patterns. Which framing is "correct" depends on where in the data pipeline you place the log.

### The core tension

You cannot have **both** realistic high-cardinality label noise **and** an α-mineable log — they
are mutually exclusive. The canonical "polluted label" (an embedded order / ticket / incident id)
is genuinely *unique per case*, which is exactly why it explodes into thousands of labels, and
exactly why the α-algorithm cannot handle it. In practice nobody runs α on such a raw log: the
first preprocessing step is always to strip the mutable token and filter rare labels (label
abstraction).

So both logs are "real" — they just sit at different pipeline stages:

- **Milestone-1 noised log (~2 600 labels)** — realistic *raw* dump, and correspondingly
  unmineable by α.
- **Milestone-2 noised log (~140 labels)** — realistic of a *partially preprocessed* log (or one
  whose label noise happens to be low-cardinality), and mineable.

### Per-pattern fidelity after the change

| Pattern | Real-world fidelity after the change |
|---------|--------------------------------------|
| **2 — polluted (K=1)** | Weakest. The "embedded unique id" is gone; a single constant suffix (`… Incident No. 00000`) reads like a *fixed source-system tag on a subset of events*, not a mutable per-case id. Plausible, but the mild version. |
| **3 — distorted (K=1)** | Repurposed. One fixed typo per activity models *systematic* corruption (a bad mapping-table entry, a mislabeled dropdown) well — but **not** sporadic human typos, which vary per event. |
| **5 — collateral (no `logged`)** | Mostly fine. Exact-duplicate sub-events within seconds (→ self-loops) is a real double-logging signature; only the "a second system labels it slightly differently" sub-case is lost. |
| **9 — elusive (smaller buckets)** | Severity reduced, not removed. Streams now pool ~3 cases instead of ~50 — still a realistic "events lost their case key" scenario (arguably more so than a 50-case tangle), just less extreme. Changed for replay speed (§3.4), not for realism. |
| 1, 4, 6, 7, 8 | Unchanged — full milestone-1 fidelity. |

The structural damage α actually sees (extra transitions, broken causality, self-loops, duplicate
paths, parallel synonym branches) is still genuine. What is artificial is only the *cardinality
ceiling* on labels.

### The lever: activity cap vs. realism

`K = 1` is forced almost entirely by the hard **≤ 150** target, not by the miners. The recovered
log already mines fine at ~100 activities; heuristics and inductive handle 300–500 trivially, and
α handles ~300 in a minute or two. Relaxing the cap to **~300** allows **K = 3–5**, which makes
Pattern 2 look like "a handful of source systems / batch tags" and Pattern 3 produce a few distinct
typos each — noticeably closer to reality — while staying mineable. (Reaching "thousands of unique
ids" is impossible for *any* α-mineable log.)

- Keep **≤ 150 / K = 1** if the activity-count ceiling is a hard requirement; accept that
  patterns 2/3 are the *systematic / low-cardinality* variant.
- Relax to **~300 / K = 3** for a better realism-vs-tractability balance.

Either way this is a deliberate fidelity-for-tractability concession, consistent with the project's
documented polluter realism gaps (magnitude imbalance).

## 7. Reproducibility and how to revert

- Noise is reproducible: `RNG_SEED = 42` and a fixed apply order. (The variant consumes the RNG
  stream slightly differently from milestone-1, so the two noised files are not identical — but
  each is deterministic on its own.)
- To recover **exact** milestone-1 behaviour in this notebook, set:

  ```python
  MAX_LABEL_VARIANTS = None
  COLLATERAL_DUPLICATE_VARIED_LABEL = True
  ELUSIVE_BUCKET_SIZE = 50
  FRAC_ELUSIVE_SOURCE_TRACES = 0.10
  ```

- To make the log even leaner or slightly richer, change `MAX_LABEL_VARIANTS` (e.g. `2` →
  roughly +26 labels). Each `+1` adds at most ~26 + ~26 labels (polluted + distorted).

## 8. How to use it

1. Run [`BPI17_polluter_milestone2.ipynb`](BPI17_polluter_milestone2.ipynb) top-to-bottom to
   produce `data/BPI17-noised-milestone2.xes`. Confirm the printed
   `Distinct activities (noised):` is ≤ 150.
2. In [`BPI17_alpha.ipynb`](BPI17_alpha.ipynb), point the `noised` entry of `LOGS` at
   `BPI17-noised-milestone2.xes`, and switch parts (b)/(c) from `LOGS_without_noised` back to
   `LOGS` so the noised Workflow Net and its metrics are actually produced.
