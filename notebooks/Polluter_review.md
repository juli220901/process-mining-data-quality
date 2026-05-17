# Pattern fidelity: updates needed

Notes on injected patterns that reproduce the _symptom_ but not the defining
_mechanism_ of the target event-log imperfection pattern, and what to change.

---

## Pattern 1 — Unanchored events

**Status:** `pollute_unanchored_events` only injects **new synthetic events**
with timestamps ±50 yrs / epoch outside the trace span. Covers the symptom
("values outside expected range", out-of-order events) but **not** the actual
cause: inconsistent timestamp formats / parsing across multiple sources.

**What to change** — corrupt **timestamps of existing real events** (do not
insert foreign events):

1. **Day/month ambiguity** — for a fraction of events where `day ≤ 12`, swap
   day and month (`01/09/2013` → Sep 1 vs Jan 9). The core slide example.
2. **Missing timestamps** — drop `time:timestamp` on a fraction of events
   (slide manifestation: "missing timestamp data across many events").
3. **Source offset (optional)** — shift all timestamps of a chosen "source"
   subset by a systematic offset to mimic two sources with diverging time data.

Notes: operate on existing events; keep `concept:name` unchanged; add config
fractions (e.g. `FRAC_DAYMONTH_SWAP`, `FRAC_DROP_TIMESTAMP`). Keep the old
extreme-offset insert as an optional secondary variant if a gross out-of-range
signal is still wanted.

---

## Pattern 2 — Polluted labels

**Status:** `pollute_polluted_labels` replaces `concept:name` entirely with
`POLLUTED_<random hex>`. This reproduces the symptom (label explosion →
overfitting; distinct activities 26 → 6339) but **not** the mechanism. The
slide pattern is: one real activity fragmented because each value is
_immutable boiler-plate_ (the true activity, e.g. "Notification of Loss")
**+ an embedded mutable token** (e.g. an ID). Here the immutable part
(`POLLUTED_`) is a generic marker identical for all events, so the original
activity semantics are destroyed and the prescribed remedy (strip mutable →
keep immutable as activity name) would wrongly **merge unrelated activities**.

**What to change** — keep the original label as the immutable part and
append/embed a per-event mutable token:

```python
label = str(ev.get("concept:name", ""))
ev["concept:name"] = f"{label} - Incident No. {rng.getrandbits(20):05d}"
```

This yields structurally-identical-but-distinct values, drives overfitting,
_and_ makes the slide's remedy (split mutable → attribute, immutable →
activity name) actually applicable. Add a config fraction
(e.g. `FRAC_POLLUTED_LABELS` kept, behaviour changed).

---

## Pattern 3 — Distorted labels

**Status: fine as implemented — no change needed.** `pollute_distorted_labels`
applies minor character-level corruption (swap / substitute / truncate) to a
small fraction of real labels, while the clean labels still dominate. This
faithfully matches the slide pattern: near-duplicate values differing by minor
letter changes, same semantics, causing overfitting (as with Polluted Labels)
and removable via classical wording-unification cleaning.

---

## Pattern 4 — Synonymous labels

**Status:** `pollute_synonymous_labels` maps top-25 activities to
`label + " (equivalent step)"` (a fixed suffix). This reproduces the _effect_
(one activity split into two distinct labels → overfitting) but **not** the
manifestation. The slide pattern needs values that are **syntactically
distinct but semantically similar** (`jsmith` vs `Jonathan Smith`,
`Further Information Required` vs `FIR`). Here the variant contains the
original label verbatim plus a meta-comment tag, so the two strings are
near-identical — structurally the Polluted/Distorted shape again, trivially
matched by substring rather than requiring a synonym knowledge base.

**What to change** — build a real alias map per selected activity that
**replaces** the label with an independently-worded equivalent (acronym,
paraphrase, different-source name), e.g.:

```python
ALIASES = {
    "Further Information Required": "FIR",
    "W_Call after offers": "Outbound follow-up call",
    # ... one alias per selected activity
}
```

Ideally assign each "source" (e.g. a subset of traces) one consistent
vocabulary, so the same activity appears under two unrelated names. Cleaning
then genuinely requires a synonym/alias knowledge base, matching the slide.

---

## Pattern 5 — Collateral events

**Status:** `pollute_collateral_events` inserts dummy events with a **random
unique label** (`COLLATERAL_<hex>`) at the **midpoint** of the gap between
neighbours. This loosely matches the _effect_ (extra spurious noise events) but
misses the mechanism and manifestation: collateral events should refer to the
**same conceptual step** as a real event, sit at **almost the same timestamp**,
and carry **similar/related labels**. The random labels are _too specific_
(each unique → they neither duplicate a real step nor resemble anything; this
also inflates distinct-activity count, a Polluted-Labels symptom) and the
midpoint timestamp can land far from any real event.

**What to change** — anchor collateral events to a real step, as a **layered**
process (order matters):

1. **Split first (primary mechanism — low-granular recorded events):** pick a
   real activity and decompose it into several meaningful finer-grained
   sub-steps that together represent the same conceptual step (e.g.
   `Submit application` → `Open form` / `Fill form` / `Click submit` /
   `Validate`), inserted in sequence, all clustered tightly in time around the
   original. This is the dominant manifestation and the one that matches the
   slide's "trivial low-level activities which do not contribute".
2. **Then duplicate some sub-events :**
   on the resulting low-level sub-events, add 1–2 near-duplicates with the same
   or lightly varied label (`<label>` , `<label> logged`),
   timestamped **within a few seconds**, to model the same sub-operation logged
   by multiple systems or auto-fired.

Note: duplicating the _whole high-level activity_ verbatim is a weak fit (both
copies are still meaningful, contributing activities — not "trivial low-level").
Duplicates belong on the _decomposed sub-events_, not the original activity.
In all cases labels stay _similar/meaningful_ (not random), so detection
genuinely requires timestamp-proximity + domain knowledge, matching the slide.

---

## Pattern 6 — Scattered case

**Status:** `pollute_scattered_case` deep-**copies** a 2–5 event window from
trace A and **inserts** it into trace B (A untouched). This is **cross-trace
contamination** — it _adds_ foreign events and produces an _over-general_ model
(extra paths). The slide pattern is the **opposite**: key events are _missing_
from this log because they are recorded elsewhere, producing **gaps** and an
**incomplete** model, cured by data integration / record linkage. Nothing is
removed here, so no gaps and no missing activities are created.

**What to change** — produce missing events, not extra ones. Two faithful
variants:

1. **Remove (minimal):** delete a consecutive window of events from a trace
   (simulating "recorded elsewhere, not integrated here") → directly yields the
   gap / missing-activities manifestation and an incomplete model.
2. **Split a case across sources (literal scattered case — preferred):**
   _move_ (not copy) a sub-sequence of a trace into a **new trace with a
   different case id**, so neither fragment alone is complete and only record
   linkage reconstructs the full case. This matches the slide's remedy
   (data integration / record linkage) most precisely.

---

## To be added

- Pattern: Elusive Case
- Pattern: Scattered Event
- Pattern: Homonymous Labels
