# 05 — Traceability Matrix (Phase 5)

> **Load this file when:** you have reached **Phase 5** — every targeted output
> has passed the Phase 4 voice + claim gate (`consistency_check.py` returned
> PASS) and you must now emit the provenance matrix that maps each channel output
> back to the canonical atoms it derives from. Also load it for the **"Audit an
> existing set"** response mode and as the final step of every **propagate-on-change**
> cycle (Phase 7 re-runs P3 → P4 → P5).

The traceability matrix is the artifact that makes this skill structurally
different from a one-shot repurposer. A one-shot tool produces four posts and has
no record of what came from where; this skill produces a **machine-checked
provenance graph** so that (a) every output can be defended claim-by-claim, and
(b) propagate-on-change knows *exactly* which outputs a source edit touches.

The matrix is **emitted by a script, not written by hand.** `build_traceability.py`
reads the ledger and renders both a human view (`traceability.md`) and a
machine view (`traceability.csv`). Never hand-author the matrix — if the script
output and your prose disagree, the script is right and the ledger is wrong.

---

## 1. What the matrix proves

The matrix exists to answer five questions deterministically. Every emission must
make all five answerable from the artifact alone:

| # | Question | Answered by |
| --- | --- | --- |
| Q1 | Which atoms does output X use? | The output's row in the reverse view (`uses_atoms[]`) |
| Q2 | Which outputs use atom A? | Atom A's row in the forward view (the "used by" column set) |
| Q3 | Which atoms are used by **no** output? | Orphan-atom flag (`USED_BY = 0`) |
| Q4 | Which outputs cite **no** atom? | Provenance-violation flag (`USES = 0`) |
| Q5 | Which canonical claims have **no** downstream output coverage? | Uncovered-claim flag (walk claim → atom → output) |

If any of these cannot be answered from the emitted files, the matrix is
incomplete and Phase 5 has **not** passed its exit gate.

---

## 2. The provenance edge contract

Everything in the matrix is built from one relation: the **provenance edge**. An
edge asserts "this output uses this atom." Edges are the load-bearing data
structure for both the matrix (Phase 5) and change-impact (Phase 7).

### 2.1 Edge schema (ledger `edges[]`)

```json
{
  "atom_id":   "ATM-STAT-9f3a1c7e",
  "output_id": "OUT-linkedin-001",
  "role":      "primary",
  "created":   "2026-06-23T00:00:00Z"
}
```

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `atom_id` | string | yes | A `ATM-<TYPE>-<8hex>` ID that **must exist** in `atoms[]`. |
| `output_id` | string | yes | A `OUT-<channel>-<NNN>` ID that **must exist** in `outputs[]`. |
| `role` | enum | yes | `primary` (load-bearing claim/stat/quote) or `supporting` (context, transition, color). One output should have ≥1 `primary` edge. |
| `created` | ISO-8601 | yes | When the edge was first recorded (set by the model in P3; never rewritten on re-render). |

### 2.2 How edges are built (P3 → P5)

Edges are **derived, never invented at matrix time.** The chain is:

1. **Phase 3** writes each output's `uses_atoms[]` array as it drafts. Each ID in
   `uses_atoms[]` is the model's declaration "I used this atom in this output."
2. **`build_traceability.py`** materializes one edge per `(output_id, atom_id)`
   pair found in every output's `uses_atoms[]`. The `role` defaults to `primary`
   for `claim`/`stat`/`quote` atom types and `supporting` for
   `hook`/`story`/`takeaway`/`definition`/`cta`, unless P3 set it explicitly.
3. The script **validates** every edge before rendering: a dangling `atom_id`
   (not in `atoms[]`) or dangling `output_id` (not in `outputs[]`) is a fatal
   error, not a warning.

> **Rule:** `edges[]` is the canonical store; `uses_atoms[]` on each output is the
> convenient denormalized copy. They must agree. `build_traceability.py`
> reconciles them and fails if an output lists an atom in `uses_atoms[]` that is
> missing from `edges[]` or vice versa (run with `--strict`).

### 2.3 Output ID contract

The matrix needs stable, addressable output IDs (the ledger summary in SKILL.md
§5 shows `outputs[]` with `{channel, text, uses_atoms[], status}`; Phase 5 also
requires an `id`). Use:

```
OUT-<channel>-<NNN>
```

- `<channel>` is the lowercased channel name from `channels[]`
  (`blog`, `newsletter`, `linkedin`, `xthread`, `video`, `email`).
- `<NNN>` is a zero-padded ordinal, stable for the life of that output. **Never
  renumber** an output ID — if an output is regenerated in P7 its **text and hash
  change but its ID stays the same**, so traceability edges survive the edit.

---

## 3. The two matrix views

`build_traceability.py` always emits **both** views; they are duals of the same
edge set.

### 3.1 Forward view — atom → outputs (coverage / orphan detection)

Rows are atoms; columns are outputs; a cell is `●` (used) or empty (unused). A
trailing `USED_BY` count makes orphans obvious at a glance.

```text
ATOM            TYPE   blog  news  li   x    | USED_BY
ATM-CLM-7b2e..  claim   ●     ●    ●    ●    |   4
ATM-STAT-9f3a.. stat    ●     ●    ●    ●    |   4
ATM-QUOTE-3c1d. quote   ●           ●         |   2
ATM-HOOK-aa14.. hook          ●    ●    ●    |   3
ATM-STORY-12ff. story   ●                     |   1
ATM-CTA-5e90..  cta     ●     ●    ●    ●    |   4
ATM-DEF-b8c2..  def                            |   0  ← ORPHAN
```

The forward view is what flags **orphan atoms** (Q3): any row with `USED_BY = 0`.

### 3.2 Reverse view — output → atoms (defensibility / provenance)

Rows are outputs; the cell lists the atom IDs that output uses, with a `USES`
count. This is the view you cite when someone asks "where did this claim come
from?"

```text
OUTPUT             CHANNEL    USES  ATOMS
OUT-blog-001       blog        5    ATM-CLM-7b2e, ATM-STAT-9f3a, ATM-QUOTE-3c1d, ATM-STORY-12ff, ATM-CTA-5e90
OUT-newsletter-001 newsletter  4    ATM-CLM-7b2e, ATM-STAT-9f3a, ATM-HOOK-aa14, ATM-CTA-5e90
OUT-linkedin-001   linkedin    5    ATM-CLM-7b2e, ATM-STAT-9f3a, ATM-QUOTE-3c1d, ATM-HOOK-aa14, ATM-CTA-5e90
OUT-xthread-001    xthread     4    ATM-CLM-7b2e, ATM-STAT-9f3a, ATM-HOOK-aa14, ATM-CTA-5e90
```

The reverse view is what flags **provenance violations** (Q4): any row with
`USES = 0` is an output that cites nothing — it must not ship.

### 3.3 Coverage view — claim → atom → output (uncovered-claim detection)

A third roll-up answers Q5 by walking the full chain. For each canonical claim
(`claim_id` from `canonical.claim_map`), follow `atoms[].canonical_claim_ids` to
the atoms that realize it, then `edges[]` to the outputs that use those atoms.

```text
CLAIM    TEXT (truncated)                         ATOMS               OUTPUTS COVERING
CLM-001  Async review cuts cycle time             ATM-CLM-7b2e        blog,news,li,x
CLM-002  Teams shipped 40% faster after switch    ATM-STAT-9f3a       blog,news,li,x
CLM-003  "We stopped waiting on each other"       ATM-QUOTE-3c1d      blog,li
CLM-004  Definition: async review                 ATM-DEF-b8c2        (none)  ← UNCOVERED
```

A claim with **zero covering outputs** is an *uncovered claim* — it survived
canonicalization and atomization but no channel surfaced it. That is allowed
(not every claim belongs in every distribution) but it MUST be flagged so the
user decides intentionally rather than by accident.

---

## 4. `build_traceability.py` I/O contract

Implements Phase 5. Pure Python 3 stdlib (`json`, `csv`, `argparse`, `sys`).
Deterministic: same ledger in → byte-identical files out. No network, no secrets.

### 4.1 Invocation

```bash
python3 scripts/build_traceability.py \
    --ledger content-factory/ledger.json \
    --out-md  content-factory/traceability.md \
    --out-csv content-factory/traceability.csv \
    [--strict] [--quiet]
```

| Flag | Default | Effect |
| --- | --- | --- |
| `--ledger` | `content-factory/ledger.json` | Path to the ledger to read. |
| `--out-md` | `content-factory/traceability.md` | Rendered Markdown (both views + summary). |
| `--out-csv` | `content-factory/traceability.csv` | Machine-readable matrix (one row per atom). |
| `--strict` | off | Exit nonzero if **any** output has zero provenance OR `uses_atoms[]`/`edges[]` disagree. Enforces "no provenance, no ship." |
| `--quiet` | off | Suppress the stdout summary (still writes files). |

### 4.2 Inputs read from the ledger

- `canonical.claim_map[]` — for the coverage view (Q5).
- `atoms[]` — rows of the forward view; `id`, `type`, `text`, `canonical_claim_ids[]`.
- `outputs[]` — columns of the forward view / rows of the reverse view; `id`,
  `channel`, `uses_atoms[]`, `status`.
- `edges[]` — the authoritative provenance relation (reconciled against
  `uses_atoms[]`).

### 4.3 Outputs written

1. **`traceability.md`** — forward view, reverse view, coverage view, and a
   summary block (counts + flagged orphans/violations/uncovered claims).
2. **`traceability.csv`** — see schema below.
3. **stdout summary** (unless `--quiet`) — the same summary block as plain text,
   for inline reporting.
4. **`ledger.json`** is **read-only** for this script. It does not mutate the
   ledger. (Edges are written by P3 / `atomize`; the matrix only renders them.)

### 4.4 CSV schema

One header row, then one row per atom (forward view), with one boolean column per
output plus roll-up columns. This is the canonical machine format — downstream
diffs and dashboards read this, not the Markdown.

```csv
atom_id,atom_type,atom_text_snippet,canonical_claim_ids,OUT-blog-001,OUT-newsletter-001,OUT-linkedin-001,OUT-xthread-001,used_by_count,is_orphan
ATM-CLM-7b2e1a4d,claim,"Async review cuts cycle time","CLM-001",1,1,1,1,4,0
ATM-STAT-9f3a1c7e,stat,"40% faster shipping","CLM-002",1,1,1,1,4,0
ATM-QUOTE-3c1d88b0,quote,"We stopped waiting on each other","CLM-003",1,0,1,0,2,0
ATM-HOOK-aa14e0f2,hook,"Stop scheduling so many meetings","",0,1,1,1,3,0
ATM-STORY-12ff6b9a,story,"How one team killed standups","",1,0,0,0,1,0
ATM-CTA-5e90d217,cta,"Read the full playbook","",1,1,1,1,4,0
ATM-DEF-b8c243a1,def,"Async review = written, time-shifted review","CLM-004",0,0,0,0,0,1
```

Column rules:
- One `OUT-*` column per output, in `outputs[]` order, cell = `1`/`0`.
- `atom_text_snippet` is the first 60 chars of the atom text, CSV-quoted, newlines
  stripped — for human scanning only; never parse claims from it.
- `canonical_claim_ids` is a semicolon- or comma-joined list (quoted).
- `is_orphan` = `1` iff `used_by_count == 0`.

### 4.5 Exit codes

| Code | Condition |
| --- | --- |
| `0` | Matrix emitted; no fatal validation error. (Orphans/uncovered claims are warnings, not failures, **unless** `--strict`.) |
| `2` | A dangling reference: an edge / `uses_atoms[]` entry points at a nonexistent atom or output. Always fatal. |
| `3` | `--strict` and at least one output has `USES = 0` (provenance violation) or `uses_atoms[]`↔`edges[]` mismatch. |
| `4` | Ledger unreadable / not JSON / missing required `atoms[]` or `outputs[]`. |

> **Gate rule:** Phase 5's exit gate requires exit `0` **and** a clean summary
> (no provenance violations). Run with `--strict` as the gate; a nonzero exit
> blocks advancement to Phase 6, exactly like the Phase 4 gate blocks P5.

---

## 5. Coverage & orphan rules (the decision table)

The matrix does not just render — it **classifies**. Each finding has a severity
and a required action. Apply this table to the summary block every time.

| Finding | Detected by | Severity | Blocks ship? | Required action |
| --- | --- | --- | --- | --- |
| **Provenance violation** — output with `USES = 0` | reverse view, `USES` col | **error** | YES (fails `--strict`) | Route output back to P3: either cite the atoms it actually used or delete the output. No provenance, no ship (Rule 6). |
| **Dangling edge** — `atom_id`/`output_id` not in ledger | validation pass | **error** | YES (exit 2) | Fix the ledger: the atom was renumbered (forbidden — Rule 4) or an output ID drifted. Repair, do not suppress. |
| **`uses_atoms[]` ↔ `edges[]` mismatch** | reconciliation | **error** | YES (fails `--strict`) | An output declares an atom that has no edge, or an edge exists for an atom the output no longer lists. Re-run P3 reconciliation. |
| **Orphan atom** — atom with `USED_BY = 0` | forward view, `USED_BY` | **warning** | no | Decide intentionally: (a) it is genuinely unused → leave it for future channels, or (b) it should be surfaced → add a channel/output that uses it. Surface it to the user, never silently drop (Rule 16/20). |
| **Uncovered claim** — canonical claim no output covers | coverage view | **warning** | no | Confirm the omission is deliberate. If the claim is important (thesis or a headline stat), strongly recommend adding it to ≥1 channel. |
| **Over-reliance** — one atom used by *all* outputs verbatim | forward view + text diff (manual) | **info** | no | Check the outputs adapt the atom rather than copy it identically (Rule 21 / channel anti-patterns). Same provenance, different wording. |
| **Thin output** — output with `USES = 1` and that atom is `supporting` only | reverse + role | **warning** | no | An output built only on color/transition atoms with no `primary` claim/stat/quote is probably hollow. Review whether it carries real content. |

### Severity vs blocking, in one line

> **Errors block the phase. Warnings are surfaced to the user and logged, never
> auto-resolved.** The skill's honesty rule (Rule 24) forbids declaring "fully
> traced" while any error stands or while a warning was hidden.

---

## 6. The summary block (mandatory contents)

Every `traceability.md` and every stdout emission ends with this block. It is the
one-glance health check the user reads. Keep counts exact and derived from the
script, never estimated.

```text
TRACEABILITY SUMMARY  (content_hash 4a91…e2, generated 2026-06-23)
  Atoms ................. 7
  Outputs .............. 4
  Edges ................ 18
  Canonical claims ..... 4
  Coverage:
    Claims covered ..... 3 / 4   (75%)
    Atoms used ......... 6 / 7   (86%)
  Flags:
    Provenance violations ... 0   (PASS)
    Dangling references ..... 0   (PASS)
    Orphan atoms ............ 1   ATM-DEF-b8c2 (def, "Async review = …")
    Uncovered claims ........ 1   CLM-004 ("Definition: async review")
  Gate: PASS  (exit 0; --strict clean)
  Next action: confirm CLM-004/ATM-DEF-b8c2 omission is intentional, or add to a channel.
```

The summary MUST carry the canonical `content_hash` it was generated against, so
a stale matrix (one whose hash no longer matches `canonical.content_hash`) is
detectable — that mismatch is precisely the Phase 7 trigger.

---

## 7. Keeping the matrix fresh (interaction with P3, P4, P7)

The matrix is a *projection* of the ledger, so it is only as fresh as the ledger.
Re-emit it whenever the projected data changes:

| Event | What changed | Re-emit matrix? |
| --- | --- | --- |
| New output added (P3) | `outputs[]`, `edges[]` | YES — new column, new reverse row. |
| Output regenerated (P7) | output `text`/`hash`, possibly `uses_atoms[]` | YES — edges may have changed even though the output ID is stable. |
| Output deleted | `outputs[]`, `edges[]` | YES — drop the column; re-check for newly-orphaned atoms. |
| Atom edited (P7) | atom `text`/`hash` | Usually YES — the snippet column changes; coverage unchanged unless edges were rewired. |
| Atom added (P2 re-run) | `atoms[]` | YES — new forward row; likely a new orphan until a channel uses it. |
| Voice-only rewrite (P4/eval 3) | output `text`, atoms **unchanged** | YES — text snippets/provenance must be re-verified; edges should be **identical** (voice change must not alter provenance — that is the eval-3 invariant). |
| Nothing changed | — | No. Re-running is harmless (deterministic) but unnecessary. |

> **Rule 15 in practice:** "Emit/refresh the traceability matrix whenever outputs
> change." The cheapest correct policy is: run `build_traceability.py` at the end
> of *every* turn that touched `atoms[]`, `outputs[]`, or `edges[]`. It is fast
> and deterministic — there is no reason to skip it.

---

## 8. Worked example — four outputs from the sample article

Source: the ~2,000-word async-code-review article used across the references. After
P0–P4 the ledger holds 4 canonical claims, 7 atoms, and 4 passing outputs. Phase 5
runs `build_traceability.py --strict`.

### 8.1 Ledger fragment (input)

```json
{
  "canonical": {
    "content_hash": "4a91c0d3e2",
    "claim_map": [
      {"claim_id": "CLM-001", "claim_text": "Async review cuts cycle time", "type": "thesis"},
      {"claim_id": "CLM-002", "claim_text": "Teams shipped 40% faster after switching", "type": "stat"},
      {"claim_id": "CLM-003", "claim_text": "\"We stopped waiting on each other\"", "type": "opinion"},
      {"claim_id": "CLM-004", "claim_text": "Async review = written, time-shifted review", "type": "definition"}
    ]
  },
  "atoms": [
    {"id": "ATM-CLM-7b2e1a4d",  "type": "claim", "text": "Async review cuts cycle time",                   "canonical_claim_ids": ["CLM-001"]},
    {"id": "ATM-STAT-9f3a1c7e", "type": "stat",  "text": "Teams shipped 40% faster after the switch",      "canonical_claim_ids": ["CLM-002"]},
    {"id": "ATM-QUOTE-3c1d88b0","type": "quote", "text": "We stopped waiting on each other",               "canonical_claim_ids": ["CLM-003"]},
    {"id": "ATM-HOOK-aa14e0f2", "type": "hook",  "text": "Stop scheduling so many review meetings",        "canonical_claim_ids": []},
    {"id": "ATM-STORY-12ff6b9a","type": "story", "text": "How one team killed its daily review standup",   "canonical_claim_ids": []},
    {"id": "ATM-CTA-5e90d217",  "type": "cta",   "text": "Read the full async-review playbook",            "canonical_claim_ids": []},
    {"id": "ATM-DEF-b8c243a1",  "type": "def",   "text": "Async review = written, time-shifted review",    "canonical_claim_ids": ["CLM-004"]}
  ],
  "outputs": [
    {"id": "OUT-blog-001",       "channel": "blog",       "uses_atoms": ["ATM-CLM-7b2e1a4d","ATM-STAT-9f3a1c7e","ATM-QUOTE-3c1d88b0","ATM-STORY-12ff6b9a","ATM-CTA-5e90d217"], "status": "passed"},
    {"id": "OUT-newsletter-001", "channel": "newsletter", "uses_atoms": ["ATM-CLM-7b2e1a4d","ATM-STAT-9f3a1c7e","ATM-HOOK-aa14e0f2","ATM-CTA-5e90d217"],                       "status": "passed"},
    {"id": "OUT-linkedin-001",   "channel": "linkedin",   "uses_atoms": ["ATM-CLM-7b2e1a4d","ATM-STAT-9f3a1c7e","ATM-QUOTE-3c1d88b0","ATM-HOOK-aa14e0f2","ATM-CTA-5e90d217"],   "status": "passed"},
    {"id": "OUT-xthread-001",    "channel": "xthread",    "uses_atoms": ["ATM-CLM-7b2e1a4d","ATM-STAT-9f3a1c7e","ATM-HOOK-aa14e0f2","ATM-CTA-5e90d217"],                       "status": "passed"}
  ],
  "edges": [
    {"atom_id":"ATM-CLM-7b2e1a4d","output_id":"OUT-blog-001","role":"primary","created":"2026-06-23T00:00:00Z"},
    {"atom_id":"ATM-STAT-9f3a1c7e","output_id":"OUT-blog-001","role":"primary","created":"2026-06-23T00:00:00Z"}
  ]
}
```

(The remaining edges are materialized by the script from each output's
`uses_atoms[]`; only two are shown to illustrate the explicit form.)

### 8.2 Forward view (rendered to `traceability.md`)

```text
ATOM             TYPE   blog  news  li   x   | USED_BY
ATM-CLM-7b2e..   claim   ●     ●    ●   ●    |   4
ATM-STAT-9f3a..  stat    ●     ●    ●   ●    |   4
ATM-QUOTE-3c1d.. quote   ●           ●        |   2
ATM-HOOK-aa14..  hook          ●    ●   ●    |   3
ATM-STORY-12ff.. story   ●                    |   1
ATM-CTA-5e90..   cta     ●     ●    ●   ●    |   4
ATM-DEF-b8c2..   def                           |   0  ← ORPHAN
```

### 8.3 Reverse view

```text
OUTPUT             CHANNEL     USES  ATOMS
OUT-blog-001       blog         5    CLM-7b2e, STAT-9f3a, QUOTE-3c1d, STORY-12ff, CTA-5e90
OUT-newsletter-001 newsletter   4    CLM-7b2e, STAT-9f3a, HOOK-aa14, CTA-5e90
OUT-linkedin-001   linkedin     5    CLM-7b2e, STAT-9f3a, QUOTE-3c1d, HOOK-aa14, CTA-5e90
OUT-xthread-001    xthread      4    CLM-7b2e, STAT-9f3a, HOOK-aa14, CTA-5e90
```

### 8.4 Coverage view

```text
CLAIM    TYPE        ATOMS            COVERED BY
CLM-001  thesis      ATM-CLM-7b2e     blog,news,li,x
CLM-002  stat        ATM-STAT-9f3a    blog,news,li,x
CLM-003  opinion     ATM-QUOTE-3c1d   blog,li
CLM-004  definition  ATM-DEF-b8c2     (none)  ← UNCOVERED
```

### 8.5 Summary + verdict

```text
TRACEABILITY SUMMARY  (content_hash 4a91c0d3e2, generated 2026-06-23)
  Atoms 7 | Outputs 4 | Edges 18 | Claims 4
  Claims covered 3/4 (75%) | Atoms used 6/7 (86%)
  Provenance violations 0  PASS
  Dangling references   0  PASS
  Orphan atoms          1  ATM-DEF-b8c2 (def)
  Uncovered claims      1  CLM-004 (definition)
  Gate: PASS (exit 0, --strict clean)
```

**Verdict:** Phase 5 exit gate **passes** — no errors. Two warnings stand and are
surfaced, not hidden: the definition atom `ATM-DEF-b8c2` (and its claim `CLM-004`)
appears in no channel. **Next action presented to the user:** "The async-review
*definition* is in the source but no channel uses it. Add a one-line definition to
the blog intro and the newsletter, or confirm you want to omit it. I won't drop it
silently."

This is the exact behavior eval 0 asserts (a traceability matrix mapping outputs →
atoms, every output with ≥1 atom) and the foundation eval 1 (propagate-on-change)
relies on: because edges exist, editing `ATM-STAT-9f3a` will deterministically
flag all four outputs that used it — no more, no fewer.

---

## 9. Phase 5 exit-gate checklist

Before advancing to Phase 6 (cadence), confirm **all** of the following. This
mirrors the SKILL.md Phase 5 exit gate and is the contract Phase 6's entry gate
depends on.

- [ ] `build_traceability.py --strict` ran against the current ledger and exited `0`.
- [ ] Both `traceability.md` and `traceability.csv` were written.
- [ ] The summary's `content_hash` equals `canonical.content_hash` (matrix is not stale).
- [ ] **Zero** provenance violations (no output with `USES = 0`).
- [ ] **Zero** dangling references (every edge atom/output exists).
- [ ] `uses_atoms[]` and `edges[]` reconcile for every output.
- [ ] Every output appears in the reverse view with ≥1 atom.
- [ ] Every atom's downstream usage (or orphan status) is visible in the forward view.
- [ ] Every orphan atom is surfaced to the user with a keep/use decision.
- [ ] Every uncovered canonical claim is surfaced with a cover/omit decision.
- [ ] The explicit next action is stated (Rule 22).

If any box is unchecked, **Phase 5 has not passed** — fix the ledger and re-emit;
do not hand-edit the matrix to make it look clean (Rule 24).
