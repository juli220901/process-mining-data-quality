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

## Pattern 7 — Homonymous labels

**Status: fine as implemented — faithful to the slide.** `pollute_homonymous_labels`
is the **inverse of Pattern 4**: instead of splitting one activity into several
labels, it **collapses 2+ semantically distinct activities onto one identical
shared label** (`HOMONYM_GROUPS`, e.g. `O_Sent (mail and online)` +
`O_Sent (online only)` → `O_Sent`; the two `W_Call` variants → `W_Call`;
`A_Accepted` + `O_Accepted` → `Accepted`). Only `concept:name` is touched;
timestamps and order are unchanged. This reproduces the slide mechanism (values
syntactically similar but semantically different — here a coarse source drops a
distinguishing qualifier) and its manifestation: activities that should be
different are shown as one, so in a discovered model the merged label gains
**many incoming arcs and self-loop arcs** (the `O_Sent` / `W_Call` groups repeat
and sit adjacent, so the collapse produces direct self-loops). Detection needs
domain knowledge, and the slide remedy (relabel with a context-sensitive name)
genuinely requires it: the original activity is no longer recoverable from the
label alone.

**Realism — partial, random collapse.** Controlled by `FRAC_HOMONYMOUS_EVENTS`
(default `0.5`): only a random fraction of matching events is collapsed, so the
true labels and the merged homonym **coexist** (e.g. `O_Sent`, `O_Sent (online
only)` and `O_Sent (mail and online)` all appear). This mirrors a real log where
only one source / period uses the ambiguous generic label rather than uniform
corruption. Note this pattern _reduces_ the distinct-activity count (merging) —
opposite to Polluted / Synonymous labels.

**Interaction with Pattern 4 (synonymous) — intentional.** The homonym group
members are also synonym-map keys, and that overlap is deliberate and realistic: a
single real activity can be paraphrased by one source (synonym) **and**
over-generalized by another (homonym), so across the log it appears canonical,
aliased _and_ merged. Because synonyms run first (per-trace, on a 20% "source"
subset) and homonyms key on the canonical label, the two end up cleanly
**partitioned** — synonym-source traces escape homonyms and vice-versa. That
partition is a mild simplification: for maximum fidelity each source would carry
its own independent mix (achievable by also collapsing the alias strings, or
sampling both patterns independently across all traces). Kept as-is — fidelity
over benchmark-cleanliness.

---

## Pattern 8 — Scattered event

**Status: implemented (mild variant) — faithful to the slide's mechanism.**
`pollute_scattered_event` models **form-based capture**: for a random fraction
(`FRAC_SCATTERED_EVENTS`, default `0.15`) of work-item executions it folds the
separate `start` and `complete` lifecycle events of the same `concept:name` into a
**single record**. The `complete` event is kept (retains the activity label and its
primary `time:timestamp`); the `start` event's timestamp is buried in a
`StartTimestamp` **date attribute** and the standalone `start` event is removed.
This reproduces the slide's core (information for what was a separate event is
**scattered into an attribute that can be interpreted as a timestamp**) and its
add-on framing: extracting `StartTimestamp` **re-derives** the start event and
enriches the log. The fold is the **inverse of Pattern 5 (Collateral)** — instead
of splitting one step into many extra events, it collapses several events into one
record's payload.

**Why keep `complete` / hide `start`.** The surviving event preserves the activity
in the control-flow model, so this is *not* a missing activity (that is Pattern 6,
Scattered *case*). It manifests as one event carrying a **second timestamp** — the
genuine Scattered Event signature, in a dimension (event payload attributes) that
patterns 1–7 never touch.

**Matching robustness.** Pairing is by `concept:name` + (lower-cased)
`lifecycle:transition`; the matching `start` is consumed on **every** `complete`
(regardless of the fold draw), so an unfolded complete cannot leave a stale start
for a later complete of the same name to cross-pair with — important because W_
work items repeat start/complete within a trace. Residual edge case: Pattern 7
(homonyms) merges two *distinct* activities under one name, whose lifecycle events
can interleave; the popping logic prevents orphaning but cannot disambiguate
already-merged names. Rare and accepted.

**Known limitation — mild end of the pattern.** The buried timestamp belongs to the
*same* activity's own `start` (a lifecycle phase), so recovery yields a finer view
of an activity that is **already present**, not a *distinct hidden activity*. This
demonstrates the recoverable-timestamp mechanism but is the gentle form of Scattered
Event; a stronger variant would bury a timestamp from which a **different** activity
is derived. Per the slide, a generic automatic fix is unlikely — extraction needs
attribute-name domain knowledge and largely manual effort.

---

## Pattern 9 — Elusive case

**Status: implemented — faithful to the slide's mechanism.** `pollute_elusive_case`
models a **non-process-aware source** whose events lost their case key. For a subset
of traces (`FRAC_ELUSIVE_SOURCE_TRACES`, default `0.10`) it **dissolves the explicit
case grouping**: their events are pooled into shared, generic **case-less `stream_`
buckets** (≈`ELUSIVE_BUCKET_SIZE` cases each, interleaved by timestamp) under a
non-discriminative bucket case id, while each event's true case id is stashed in a
recoverable **`SourceCaseRef`** attribute. The authoritative written case id is the
trace-level `concept:name`, so the function sets that to the bucket id and drops the
inherited per-case trace attributes — the obscuring is real in the exported XES.

**Manifestation & recovery.** Keyed normally (`case:concept:name`) the pooled events
form a handful of giant tangled pseudo-cases → a meaningless model; re-keyed on
`SourceCaseRef` the original process re-emerges — exactly the slide's "just try out
some attributes" / "identify the correct case ID from existing data". The optional
`FRAC_ELUSIVE_UNRECOVERABLE` leaves some events without the stash, modeling the
slide's "may not be possible for all events". Trace count drops by
`elusive_source_traces − elusive_buckets`.

**Distinct from Pattern 6 (Scattered case).** Scattered *case* splits one case across
*known* new case ids (record linkage reconstructs it); Elusive *case* removes the key
entirely and collapses many cases into undifferentiated streams, with the real key
hidden in a non-case attribute.

**Known simplification.** The recoverable key is a clearly-named `SourceCaseRef`, so
detection is easier than a real elusive case where the analyst must guess among
generic attributes. The *mechanism* (case key removed, recoverable only from a
non-case attribute, possibly not for all events) is faithful; the obviousness of the
hint is the gentle part. Per the slide, a fully generic automatic fix is unlikely —
identifying the right attribute (sometimes by adding a second source) needs domain
knowledge.
