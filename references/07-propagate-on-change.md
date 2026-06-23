# 07 — Propagate-on-Change (Phase 7)

> **Load this file when:** the canonical asset OR an individual atom has changed
> (a hash mismatch against the stored ledger is detected), and you must determine
> exactly which channel outputs are now stale, regenerate ONLY those, and update
> the ledger and traceability matrix. This is the loop that turns the skill from a
> one-shot repurposer into a maintained content supply chain.
>
> **Entry gate:** an edited canonical asset OR an edited atom is detected — i.e.
> the recomputed `canonical.content_hash` or any recomputed atom `hash` differs
> from the value stored in `content-factory/ledger.json`.
>
> **Exit gate:** a change-impact report lists every changed/added/removed atom,
> every downstream output (resolved via `edges[]` / traceability), and a
> `regenerate | review | keep` verdict per output; the affected outputs (and only
> those) are re-run through P3 → P4 → P5; the ledger is updated with new hashes,
> stale outputs are marked, and a `history[]` entry records the propagation.

This is the headline differentiator. One-shot tools cannot do this at all: with
no canonical source and no provenance edges, "the source changed" has no
meaning to them — they would have to regenerate everything from scratch (losing
every hand-edit) or do nothing (leaving stale, contradictory copies live). This
phase does neither. It diffs two ledger states deterministically, walks the
provenance graph, and touches the minimum set of outputs.

---

## 7.1 The cardinal rule: selective, not wholesale

> **Regenerate ONLY the outputs that cite a changed/removed atom (or that should
> cite a newly added atom). Never blindly regenerate the whole set.**

Blind full regeneration is a defect here, not a convenience, for three reasons:

1. **It destroys human edits.** Outputs may have been hand-tuned after Phase 3.
   Wholesale regen silently discards that work.
2. **It hides the blast radius.** The user's real question ("what else do I need
   to update?") is answered by the *list* of affected outputs, not by a pile of
   fresh drafts. The report is the product; the regen is the follow-through.
3. **It is non-deterministic churn.** Re-running unaffected outputs invites new,
   unrelated drift and re-opens already-passed gates for no reason.

The whole point of the traceability edges built in Phase 5 is to make "what is
affected" a graph query, not a guess.

---

## 7.2 Change-detection algorithm (deterministic)

Phase 7 begins by computing a **ledger diff** between two states: the
last-known-good ledger (the stored `content-factory/ledger.json`) and the
recomputed hashes for the current source/atoms. All hashing uses the exact
conventions from `00-canonicalize-source-of-truth.md §0.7` and
`02-atomization-model.md` so results are reproducible across runs and machines.

### Step 1 — Recompute the canonical hash

Rebuild the normalized canonical text (claim_texts in `claim_id` order, joined by
`\n`, UTF-8) and recompute `sha256:` over it. Compare to the stored
`canonical.content_hash`.

- **Match** → the canonical block did not change at the claim level. (Cosmetic
  edits to `canonical.raw` that touched no claim do not fire propagation — this is
  intentional; we hash *meaning*, not the raw blob.) You may still proceed to
  per-atom comparison in case an atom was edited directly.
- **Mismatch** → at least one claim changed/was added/removed. Continue to the
  claim-level diff and then re-derive atom hashes.

### Step 2 — Diff the claim map (when the canonical hash moved)

Compare the new `claim_map[]` to the stored one **by `claim_id`** (IDs are stable
and never renumbered — see `00 §0.4`). Produce three sets:

| Set | Definition | Detection |
| --- | --- | --- |
| `changed_claims` | same `claim_id`, different normalized `claim_text` (or a changed bound stat value) | text/value inequality |
| `added_claims` | a `claim_id` present now, absent before | set difference |
| `removed_claims` | a `claim_id` present before, absent now | set difference |

Stat changes are first-class: a `stat`-type claim whose number/unit changed (e.g.
`STA-003` 35ms → 30ms, or 30% → 45%) is a `changed_claim` even if the surrounding
sentence is identical, because the gate cares about the value.

### Step 3 — Re-derive atom hashes and diff the atoms

Per-atom hashes use the same `sha256:` convention over each atom's normalized
text (`02-atomization-model.md`). Recompute every atom hash from the current
canonical content (or accept a directly-edited atom's new text), then diff
**by atom `id`** (IDs are content-hash-derived and stable). Produce:

| Set | Definition | Maps from |
| --- | --- | --- |
| `changed_atoms` | atom `id` present in both, `hash` differs | a `changed_claim` it derives from, or a direct atom edit |
| `added_atoms` | atom `id` new this run | an `added_claim`, or a new split of an existing claim |
| `removed_atoms` | atom `id` gone this run | a `removed_claim`, or a merge |

> **Stable-ID subtlety.** Because an atom's `id` is `ATM-<TYPE>-<8charSHA1(text)>`,
> editing an atom's text changes its hash AND would change its derived ID. Treat a
> text edit as: the OLD id becomes a `removed_atom` and a NEW id becomes an
> `added_atom`, BUT carry the lineage forward in `notes` (`"supersedes ATM-STAT-1a2b3c4d"`)
> so the edge-walk can still find every output that pointed at the old id. The
> traceability/edge layer keys on the OLD id to locate impacted outputs; the regen
> re-points those edges to the NEW id. Never silently orphan the old edges.

### Step 4 — Emit the deterministic atom-delta

The output of detection is a single structured object (the input to §7.3):

```json
{
  "canonical_hash_before": "sha256:<old>",
  "canonical_hash_after":  "sha256:<new>",
  "changed_atoms":  [{"id": "ATM-STAT-9f3c1d22", "supersedes": null, "old_hash": "sha256:…", "new_hash": "sha256:…", "field": "value", "from": "30", "to": "45", "from_claim": "CLM-003"}],
  "added_atoms":    [],
  "removed_atoms":  []
}
```

Detection is **pure**: no model judgment, no randomness, no timestamps inside the
hash. Identical inputs → identical delta, every run. (The optional helper
`scripts/propagate.py` implements exactly this hash-diff + edge-walk; see §7.9.)

---

## 7.3 Change-impact contract (walk the provenance graph)

For each atom in `changed_atoms ∪ removed_atoms ∪ added_atoms`, resolve the
affected outputs by walking the provenance graph. Two equivalent sources of the
graph exist; use whichever is authoritative in the ledger and cross-check:

1. **`edges[]`** — each edge is `{atom_id, output_id}` (atom → output provenance,
   built in Phase 3/5). For a changed/removed atom, every edge whose `atom_id`
   matches yields an affected `output_id`.
2. **`outputs[].uses_atoms[]`** — the inverse view. Any output whose
   `uses_atoms[]` contains a changed/removed atom id is affected.

These two MUST agree (an integrity invariant — see §7.8 I1). If they disagree,
that is a ledger-corruption finding to surface before propagating.

### Resolving each affected output to a verdict

For every affected output, assign exactly one verdict:

| Verdict | Meaning | Then |
| --- | --- | --- |
| `regenerate` | The change alters a value/claim the output asserts; the output is now wrong or stale. | Re-run P3 (re-draft from current atoms) → P4 (gate) → P5 (refresh edges/matrix). |
| `review` | The change *might* affect the output (e.g. tone/nuance, a reworded supporting claim the output paraphrased), but it is not provably wrong. | Surface to the user with the specific atom and ask; do not auto-regenerate. |
| `keep` | The output does not cite the changed atom (and no added atom belongs in it). | Leave untouched; record that it was checked. |

`added_atoms` are special: they make NO existing output stale by themselves
(nothing cited a not-yet-existing atom). They generate **`review` proposals** —
"new claim CLM-010 (atom ATM-CLAIM-…) is uncovered; should the X thread / blog
incorporate it?" — never silent auto-insertion. New claims also surface as
**uncovered-claim** findings in the refreshed Phase 5 matrix.

`removed_atoms` force `regenerate` (or `review`) on every output that cited them,
because the output now references material that no longer exists in the source —
a provenance violation that the Phase 4 gate would FAIL.

---

## 7.4 Selective-regeneration decision table

Map the *kind* of change to which outputs are affected and the required action.
This is the operational core of Phase 7.

| Change kind | Example | Outputs affected | Required action | Why |
| --- | --- | --- | --- | --- |
| **Stat value changed** | `STA-003` 30% → 45% (atom `ATM-STAT-9f3c…`) | Every output whose `uses_atoms[]` includes that atom id | `regenerate` each; `keep` all others | The asserted number is now wrong in exactly those outputs; others never mentioned it. |
| **Claim reworded (same meaning)** | Tightened phrasing, same proposition, same value | Outputs citing the atom | `review` (often `keep` if they paraphrased loosely) | No factual change; re-draft only if wording materially diverged. |
| **Claim reworded (meaning shifted)** | "cuts latency ~7x" → "cuts latency ~3x" | Outputs citing the atom | `regenerate` | The substance changed; downstream assertions are now inaccurate. |
| **Claim removed** | A retracted benchmark claim deleted from source | Outputs citing the now-deleted atom | `regenerate` (drop/replace the reference) | Output cites material absent from canonical → gate FAIL. |
| **New claim added** | A new stat or section added to the source | None automatically | `review` proposals to in-scope channels; flag as uncovered claim in P5 | Coverage gap, not a contradiction; user decides where it belongs. |
| **Definition / terminology changed** | "HNSW" renamed or its definition edited | Every output using that entity/term | `regenerate` or `review` | Terminology-consistency gate (P4) would otherwise diverge across channels. |
| **CTA changed** | Offer or next-step updated | Outputs whose `cta` derives from that CTA atom | `regenerate` the CTA portion | Stale offer/next-step misleads readers. |
| **Cosmetic raw edit (no claim moved)** | Fixed a typo in `canonical.raw`, no claim_text/value change | None | `keep` all; log "no-op propagation" | Canonical hash unchanged → nothing to do (Step 1). |
| **Voice spec changed** (not a source change) | New banned word / emoji policy | All outputs (voice only) | Route to P4 voice gate, NOT this table | This is a voice-gate pass, not a claim-propagation event; atoms/edges are unchanged. |

**Selectivity invariant:** an output that cites none of the changed/removed atoms
MUST receive `keep`. If your verdict set flags an output that the edge-walk did
not surface, that is a bug — re-derive from `edges[]`, do not pad the list.

---

## 7.5 Ledger update rules (after verdicts, after regen)

Phase 7 mutates the ledger; do it in a disciplined order so the ledger is never
left internally inconsistent.

1. **Update canonical state.** Write the new `canonical.thesis`/`claim_map`/
   `assets` as edited, recompute and store `canonical.content_hash` (§7.2 Step 1).
2. **Update atoms.** For each changed atom: if the edit changed the text (and thus
   the derived id), insert the new atom id and mark the old one superseded
   (`status: "superseded"`, `superseded_by: "<new id>"`); for value-only contexts
   where you keep the id, write the new `hash`. Add `added_atoms`; mark
   `removed_atoms` as `status: "removed"` (retain for audit; do not delete history).
3. **Mark stale outputs BEFORE regenerating.** Set `outputs[].status` to
   `"stale"` for every `regenerate`/`review` verdict so a crash mid-run leaves an
   honest "this is stale" signal, never a silently-wrong "done".
4. **Re-point edges.** For superseded atoms, update affected `edges[]` to the new
   atom id during regen (P3). Never leave an edge pointing at a removed id.
5. **Regenerate selectively.** Re-run P3 → P4 → P5 for `regenerate` outputs only.
   On P4 PASS, set `status: "current"` and stamp the output with the
   `canonical.content_hash` it was generated against (`generated_at_hash`).
6. **Refresh traceability.** Re-run `build_traceability.py` so
   `traceability.md`/`.csv` reflect new edges, and surface orphan atoms / uncovered
   (newly added) claims.
7. **Log to `history[]`.** Append one propagation record (§7.6 schema) capturing
   the before/after hashes, the delta sets, the per-output verdicts, and the regen
   list. The history entry is the audit trail that proves the propagation was
   selective and complete.

**Atomicity guidance:** treat steps 1–7 as a unit. If regeneration of one output
fails its gate (P4 FAIL), leave it `status: "stale"`, finish the others, and
report the failure explicitly — do NOT mark the whole propagation complete with a
silently-broken output. (This mirrors the Rule 9 gate-blocks-the-phase behavior;
the block is scoped to the failing output.)

---

## 7.6 Change-impact report template

The report is the user-facing product of Phase 7 (it answers "what else do I need
to update?"). Emit BOTH a human-readable summary and a machine-readable record
appended to `history[]`.

### 7.6.1 Machine-readable `history[]` record

```json
{
  "phase": "P7",
  "action": "propagate-on-change",
  "canonical_hash_before": "sha256:<old>",
  "canonical_hash_after":  "sha256:<new>",
  "changed_atoms":  ["ATM-STAT-9f3c1d22"],
  "added_atoms":    [],
  "removed_atoms":  [],
  "affected_outputs": [
    {"output_id": "OUT-x_thread-01", "verdict": "regenerate", "via_atom": "ATM-STAT-9f3c1d22", "reason": "cites the changed stat (30→45)"},
    {"output_id": "OUT-linkedin-01", "verdict": "regenerate", "via_atom": "ATM-STAT-9f3c1d22", "reason": "leads with the changed stat"},
    {"output_id": "OUT-blog-01",     "verdict": "keep",       "via_atom": null,               "reason": "does not cite the changed atom"},
    {"output_id": "OUT-newsletter-01","verdict": "keep",      "via_atom": null,               "reason": "story-led; does not cite the changed atom"}
  ],
  "regen_list": ["OUT-x_thread-01", "OUT-linkedin-01"],
  "gate_results_after": [{"output_id": "OUT-x_thread-01", "result": "PASS"}, {"output_id": "OUT-linkedin-01", "result": "PASS"}],
  "summary": "Stat 30%→45% changed atom ATM-STAT-9f3c1d22; 2 of 4 outputs regenerated, 2 kept; matrix refreshed."
}
```

### 7.6.2 Human-readable summary (what to show the user)

```text
PROPAGATE-ON-CHANGE REPORT
──────────────────────────
Source change detected: canonical hash sha256:<old8>… → sha256:<new8>…

Changed atom(s):
  • ATM-STAT-9f3c1d22  "…30% of teams…"  →  "…45% of teams…"   (from claim CLM-003)

Blast radius (via traceability edges):
  REGENERATE  OUT-x_thread-01   — tweet 1 cites the 30% figure
  REGENERATE  OUT-linkedin-01   — opening line leads with 30%
  KEEP        OUT-blog-01       — does not reference this stat
  KEEP        OUT-newsletter-01 — story-led; never cited this stat

Action taken:
  • Re-ran P3 → P4 → P5 for the 2 affected outputs ONLY.
  • Consistency gate: PASS for both regenerated outputs (45% now traces to atom).
  • Traceability matrix refreshed (content-factory/traceability.md/.csv).
  • Ledger updated: new canonical hash + atom hash; history entry logged.

Verification: no derivative still asserts the old "30%". 2 outputs left untouched.

Next action: review the 2 regenerated drafts; nothing was posted or scheduled.
```

---

## 7.7 Worked example — edit one canonical stat (Eval 1)

This is the second spec eval and the skill's signature behavior. Continuing the
running example, the user says:

> "I changed one stat in the source — it's now 45%, not 30%. What else do I need
> to update?"

**Setup (state before the edit).** Suppose the canonical asset asserts a stat
"30% of teams over-index on prompt tuning" captured as a claim and atomized into
`ATM-STAT-9f3c1d22` (`hash: sha256:abc…`). Phase 3 produced four outputs and the
edges below; Phase 5 emitted the matrix.

| edge | atom_id | output_id |
| --- | --- | --- |
| e1 | ATM-STAT-9f3c1d22 | OUT-x_thread-01 |
| e2 | ATM-STAT-9f3c1d22 | OUT-linkedin-01 |
| e3 | ATM-CLAIM-7b2a4f10 | OUT-blog-01 |
| e4 | ATM-STORY-3c9e8d55 | OUT-newsletter-01 |

(Plus other edges; the four above are the ones that matter for this change.)

**Step 1 — detect.** Recompute `canonical.content_hash`: it moved (the claim text
changed `30` → `45`). Claim diff: `CLM-003` is a `changed_claim`
(`field: value, from: "30", to: "45"`). Atom diff: re-derive hashes; the stat
atom's text changed, so its hash moved → `changed_atoms: [ATM-STAT-9f3c1d22]`
(value-bound; id carried forward with the new hash; lineage noted). No
added/removed atoms.

**Step 2 — walk the graph.** Edges with `atom_id == ATM-STAT-9f3c1d22` → e1, e2 →
outputs `OUT-x_thread-01`, `OUT-linkedin-01`. The blog (cites
`ATM-CLAIM-7b2a4f10`) and the newsletter (cites `ATM-STORY-3c9e8d55`) do NOT cite
the changed atom.

**Step 3 — verdicts.**

| output | cites changed atom? | verdict |
| --- | --- | --- |
| OUT-x_thread-01 | yes (e1) | `regenerate` |
| OUT-linkedin-01 | yes (e2) | `regenerate` |
| OUT-blog-01 | no | `keep` |
| OUT-newsletter-01 | no | `keep` |

**Step 4 — selective regen.** Mark the two affected outputs `stale`; re-draft them
from the current atom (now "45%"); re-run `consistency_check.py` on them — both
PASS (45% now traces to `ATM-STAT-9f3c1d22`); re-run `build_traceability.py`.
Stamp each regenerated output with the new `generated_at_hash`; set
`status: current`.

**Step 5 — verify the negative.** Confirm no derivative still contains "30%"
anywhere. (If the blog had also mentioned 30% but the edge had been missing, the
consistency gate on a full audit would catch it — but here the edges were
complete and the blog genuinely never cited the stat.)

**What the user sees:** the §7.6.2 report — exactly two outputs flagged and
regenerated, two explicitly kept, the matrix refreshed, and the explicit
guarantee that nothing still asserts the stale 30%.

**Eval assertions satisfied:**

1. Ran change-impact (did not regenerate everything) — only 2 of 4 touched.
2. Identified the specific changed atom via hash diff — `ATM-STAT-9f3c1d22`.
3. Flagged every downstream output that used it — x_thread + linkedin (both edges).
4. Did NOT flag outputs that did not use it — blog + newsletter kept.
5. Regenerated only the affected outputs and refreshed the matrix.
6. Negative satisfied — no stale "30%" survives in any derivative.

---

## 7.8 Integrity invariants (must hold after Phase 7)

- **I1 — Edge/uses agreement.** For every output, `{edge.atom_id : edge.output_id == OUT}`
  equals `outputs[OUT].uses_atoms`. If they disagree, halt and report ledger
  corruption before propagating.
- **I2 — No dangling edges.** Every `edges[].atom_id` resolves to an existing
  (non-removed) atom after regen. Superseded/removed atoms must have had their
  edges re-pointed (to the new id) or dropped (with the citing output regenerated).
- **I3 — No stale survivors.** No output with `status: current` cites a
  `changed`/`removed` atom version it has not been regenerated against. (A
  `keep` output never cited the changed atom in the first place.)
- **I4 — Hash freshness.** Every regenerated output's `generated_at_hash` equals
  the new `canonical.content_hash`; every `keep` output retains its prior
  `generated_at_hash` (proof it was deliberately untouched, not forgotten).
- **I5 — History completeness.** Exactly one `P7` `history[]` record exists for
  this propagation, listing every changed/added/removed atom and a verdict for
  EVERY existing output (including the `keep`s) — so the audit shows what was
  checked, not just what was changed.
- **I6 — Gate re-pass.** Every regenerated output has a fresh `gate_results[]`
  entry with `result: PASS` (Phase 4 re-run). No output is marked `current`
  without a passing gate result post-regen.

---

## 7.9 `scripts/propagate.py` I/O contract (optional helper)

The deterministic hash-diff + edge-walk can be run by the optional
`scripts/propagate.py`. It is pure Python 3 stdlib (`json`, `hashlib`, `sys`,
`argparse`), no network, no secrets, deterministic.

- **Inputs:**
  - `--ledger content-factory/ledger.json` — the current ledger (with edited
    canonical/atoms already written, OR with the prior state if `--against` is
    used for a two-snapshot diff).
  - `--against <path>` (optional) — a prior ledger snapshot to diff against;
    default behavior recomputes hashes from the current canonical and compares to
    the hashes stored inside the same ledger.
  - `--json` (optional) — emit the machine-readable delta + impact to stdout.
- **Behavior:** recompute `canonical.content_hash` (`00 §0.7` recipe) and per-atom
  hashes (`02` recipe); diff by `claim_id` / atom `id` to produce
  `changed/added/removed` sets; walk `edges[]` to resolve affected outputs;
  assign `regenerate | review | keep` per the §7.4 table (value-bound stat change
  and removed atom → `regenerate`; added atom → `review`/uncovered; reword with
  unchanged value → `review`).
- **Outputs:** the change-impact report to stdout (human + optional JSON); it
  does NOT itself re-draft outputs (that is the model's P3 step) — it flags the
  blast radius and the regen list. It MAY write the `P7` `history[]` skeleton and
  mark affected `outputs[].status = "stale"`.
- **Exit codes:** `0` when no change is detected (no-op) OR when the impact report
  is produced cleanly; non-zero (e.g. `2`) when an integrity invariant fails
  (I1 edge/uses disagreement, I2 dangling edge) so a corrupt ledger blocks
  propagation deterministically rather than producing a misleading report.

> Note: `propagate.py` flags and reports; the model then performs the selective
> P3 → P4 → P5 regeneration. `consistency_check.py` (P4) and
> `build_traceability.py` (P5) are still the authorities for the gate and the
> matrix after regen — Phase 7 does not bypass them.

---

## 7.10 Failure modes (and the rule each violates)

| Failure mode | Symptom | Violated rule / invariant |
| --- | --- | --- |
| Blind full regeneration | Hand-edits lost; unrelated outputs churn | Rule 14 (selective); §7.1 |
| Leaving a stale value in an uncited output that secretly cited it | A "30%" survives somewhere | I3; Eval 1 negative |
| Regenerating an output that did not cite the changed atom | Over-broad blast radius; needless drift | §7.4 selectivity invariant |
| Auto-inserting a new claim into outputs | Unrequested content; possible voice/intent break | §7.3 (added → `review`, not silent insert) |
| Dropping a removed atom's edges without regenerating the citing output | Output cites material no longer in source | I2; Phase 4 gate FAIL |
| Marking outputs `current` without re-running the gate | Unverified "consistency" | Rule 24; I6 |
| Forgetting to refresh the matrix | Provenance now lies about reality | Rule 15; §7.5 step 6 |
| Recomputing hashes over raw blob / with timestamps | Spurious or missed change detection | §7.2; `00 §0.7` |
| No `history[]` entry / verdict only for changed outputs | Audit cannot prove what was checked | I5 |
| Treating a voice-spec change as a propagation event | Atoms/edges needlessly diffed | §7.4 last row (route to P4) |

---

## 7.11 Phase 7 exit checklist (must pass to close the propagation)

Do not declare the propagation done until every item is true. This mirrors the
SKILL.md P7 exit gate.

- [ ] **G7.1** Change detected deterministically: recomputed
      `canonical.content_hash` and/or atom hash(es) diffed against the stored
      ledger; `changed/added/removed` sets produced (§7.2).
- [ ] **G7.2** Every affected output resolved via `edges[]` (and cross-checked
      against `uses_atoms[]`, invariant I1) — not by guessing.
- [ ] **G7.3** Each existing output has exactly one verdict
      (`regenerate | review | keep`); the selectivity invariant holds (no output
      flagged that does not cite a changed/removed atom).
- [ ] **G7.4** Only `regenerate` outputs were re-run through P3 → P4 → P5; `keep`
      outputs were left byte-for-byte unchanged.
- [ ] **G7.5** `consistency_check.py` returns PASS for every regenerated output
      (the new value/claim now traces to its atom); a FAIL leaves that output
      `stale` and is reported, not hidden (I6).
- [ ] **G7.6** Ledger updated per §7.5: new canonical + atom hashes, superseded/
      removed atoms marked, edges re-pointed, regenerated outputs stamped with
      `generated_at_hash` and `status: current`.
- [ ] **G7.7** Traceability matrix refreshed (`build_traceability.py`); orphan
      atoms and any newly-uncovered (added) claims are flagged.
- [ ] **G7.8** Integrity invariants I1–I6 all hold.
- [ ] **G7.9** A single `P7` `history[]` record logs the before/after hashes, the
      delta sets, a verdict for EVERY output, and the regen list (§7.6.1).
- [ ] **G7.10** Negative verified: no derivative still asserts the old/removed
      value, and no unaffected output was touched.
- [ ] **G7.11** The user is shown the change-impact report (§7.6.2) and the
      explicit next action (e.g. "2 outputs regenerated, 2 kept; review the drafts —
      nothing was posted or scheduled").

When all eleven pass, the propagation is complete: the source change has rippled
to exactly the right derivatives, the rest are provably untouched, the matrix and
ledger tell the truth, and nothing was posted. That is maintenance, not
one-and-done.
