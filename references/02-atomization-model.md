# Reference 02 — Atomization Model

**Phase:** P2 — Atomization.
**Load this file when:** you are decomposing the canonical asset into reusable
atoms with stable IDs, and you need the atom taxonomy, the `atoms[]` schema, the
stable-ID rules, granularity heuristics, the coverage/orphan-claim check, the
`atomize.py` I/O contract, or a worked example.

**Entry gate (must already be true):** P0 has produced a `ledger.json` whose
`canonical` block contains a non-empty `claim_map[]` and a `content_hash`.

**Exit gate (this phase produces):** `atomize.py` has run; the ledger holds an
`atoms[]` array where each atom has a stable deterministic ID, a type, text, a
source span, the `canonical_claim_ids[]` it derives from, and a `hash`; every
canonical claim maps to ≥1 atom (no orphan claims).

> **Why this phase is the moat.** One-shot repurposers re-derive each platform
> post directly from the source text every time, so two posts can silently say
> different things and an edit to the source touches nothing. Atomization
> inserts an addressable, hashed intermediate layer between the source and the
> channels. Channels cite atom IDs, not paragraphs; the consistency gate (P4)
> checks outputs against atoms; propagate-on-change (P7) diffs atom hashes. None
> of P4/P5/P7 work without correct, stable atoms. Get this phase wrong and the
> whole provenance chain is fiction. The model proposes atom boundaries and
> types; **`atomize.py` assigns the IDs and hashes** — never assign them by hand.

---

## 1. What an atom is (and is not)

An **atom** is the smallest reusable unit of meaning that a channel output can
cite as a whole. It is the join key between the canonical source and every
derivative.

An atom **is**:

- **Self-contained** — it carries its own meaning without the surrounding
  paragraph. "Churn dropped 18% after onboarding was rewritten" is an atom; "It
  dropped 18%" is not (the referent is missing).
- **Single-purpose** — exactly one assertion, one number, one quote, one
  narrative beat, or one call to action. Not a paragraph.
- **Verifiable against the source** — its `text` is supported by a real
  `source_span` in the canonical asset (a `claim_id`, a character range, or a
  line reference). Atoms are never invented to fill a channel.
- **Addressable** — it has a stable ID that survives re-runs and edits to other
  atoms, so channels can cite it and P7 can track it.
- **Hashed** — it carries a content hash so P7 can detect when its meaning
  changed.

An atom **is not**:

- a finished post, a headline you wrote, or platform-formatted copy (that is P3);
- a paragraph or a section (too coarse — split it);
- a fragment that only makes sense in context (too fine or context-dependent —
  merge or rewrite to be self-contained);
- a fabricated stat, source, or quote (forbidden by Golden Rule 18).

---

## 2. Atom taxonomy

Eight atom types. Every atom has exactly one `type`. Pick the most specific type
that fits; when an atom could be two types, use the precedence order below
(`quote` > `stat` > `definition` > `claim` ...) so typing is deterministic.

| type | What it is | When to mint one | Channels it typically feeds | Precedence |
| --- | --- | --- | --- | --- |
| `quote` | A verbatim quotation from a named (or clearly attributable) speaker, taken word-for-word from the source. | The source contains quotation marks or an attributable spoken/written line worth reusing verbatim. | LinkedIn, X, video (pull-quote), blog | 1 (highest) |
| `stat` | Exactly one quantitative fact: a number, percentage, currency amount, ratio, count, or date, **with its unit and what it measures**. | The source states a measurable figure. One number per stat atom — split "grew 3x to $4M" into two stats. | All channels (proof), X hook, newsletter | 2 |
| `definition` | A precise definition of a term, concept, or branded name as the source uses it. | The source defines or coins a term that must stay consistent across channels (Golden Rule 21). | Blog, newsletter, video setup | 3 |
| `claim` | One assertion of fact or causation that is not itself a stat, quote, or definition. The default type. | The source asserts something ("X causes Y", "A is better than B") that channels will repeat. One assertion per atom. | All channels | 4 |
| `story` | One narrative beat: a single anecdote, case, scenario, or before/after with a subject, a turn, and an outcome. | The source tells a concrete story or example worth retelling. One beat per atom; a multi-beat story → multiple linked story atoms. | LinkedIn, X, video, blog | 5 |
| `takeaway` | One actionable lesson, recommendation, or "so what" the reader should leave with. | The source offers practical guidance or a summary insight. | Newsletter bullets, LinkedIn, X thread payoff | 6 |
| `hook` | One attention-opening line: a question, contrarian statement, or curiosity gap. **May be source-derived or composed** (see §4 note). | A channel needs an opener; derive from the thesis, a stat, or a story. | First line of X/LinkedIn, blog title, video cold open | 7 |
| `cta` | One call to action the source intends (subscribe, read, try, reply, book). | The source contains or clearly implies a desired next action. | Every channel ends with one | 8 (lowest) |

**Type-precedence rule.** If a span qualifies as more than one type, assign the
lower-numbered (higher-precedence) type. Example: a quotation that also contains a
number is a single `quote` atom (precedence 1), and the number inside it is
covered by that quote for consistency-gate purposes; only mint a separate `stat`
atom if a channel needs to cite the figure **without** the quote attribution.

---

## 3. The `atoms[]` schema (ledger contract)

Each element of the ledger's `atoms[]` array conforms exactly to this shape.
`atomize.py` writes it; downstream phases read it; never hand-edit `id` or `hash`.

```jsonc
{
  "id": "ATM-STAT-3f9a1c2e",        // stable, deterministic; see §4. NEVER hand-assigned.
  "type": "stat",                    // one of the 8 taxonomy types
  "text": "Churn dropped 18% in the quarter after onboarding was rewritten.",
  "source_span": {                   // where in the canonical asset this came from
    "claim_id": "C-007",            // the canonical claim_map id it derives from
    "char_start": 1840,              // optional char offsets into canonical.raw
    "char_end": 1902,
    "line": 42                       // optional line reference for human review
  },
  "canonical_claim_ids": ["C-007"], // ≥1 claim_map id; the coverage join (§6)
  "hash": "9b2d4e7a",                // sha1(normalized_text)[:8]; P7 change key
  "normalized_text": "churn dropped 18% in the quarter after onboarding was rewritten",
  "value": {                         // ONLY for type=stat: extracted machine value
    "raw": "18%",
    "number": 18.0,
    "unit": "percent",
    "measures": "churn",
    "direction": "decrease"
  },
  "attribution": "VP of Product",   // ONLY for type=quote: speaker/source
  "composed": false,                 // true if not 1:1 from source (hooks only; §4 note)
  "tags": ["onboarding", "retention"], // optional, free-form, for channel selection
  "created_run": "2026-06-23T...",  // first run that minted this atom (provenance)
  "status": "active"                 // active | superseded | removed (set by P7)
}
```

**Field rules.**

- `id`, `hash`, `normalized_text`, `value` (for stats): **machine-set by
  `atomize.py`.** Do not type these yourself.
- `text`: human-readable, self-contained, lightly cleaned (resolve pronouns,
  expand referents) but faithful to the source. The cleaned form is what
  channels see.
- `canonical_claim_ids[]`: at least one. This is how the coverage check (§6) and
  the traceability matrix (ref 05) join atoms to canonical claims. An atom with
  an empty `canonical_claim_ids[]` and `composed=false` is invalid.
- `composed`: only `hook` atoms may set this `true`, and only when the hook is
  not lifted verbatim from a single source span (e.g. a question synthesized from
  the thesis). A composed hook MUST still cite the `canonical_claim_ids[]` whose
  content it leans on, so the consistency gate can verify it asserts nothing new.
- `status`: `active` by default. P7 sets `superseded` (replaced by an edited
  version) or `removed` (the source dropped this claim). Superseded/removed atoms
  are **kept in the ledger** for history — never deleted.

---

## 4. Stable-ID rules

IDs are the spine of provenance. They must be **deterministic** (same atom →
same ID on every run), **stable** (an edit to one atom does not renumber others),
and **collision-free**.

### 4.1 ID format

```
ATM-<TYPE>-<shorthash>
```

- `ATM-` literal prefix.
- `<TYPE>` = the uppercased atom type: `CLAIM`, `HOOK`, `STAT`, `QUOTE`,
  `STORY`, `DEFINITION` → `DEF`, `TAKEAWAY` → `TAKE`, `CTA`.
- `<shorthash>` = `sha1(normalized_text).hexdigest()[:8]` — the first 8 hex chars
  of the SHA-1 of the **normalized** atom text (see §4.3).

Example: `ATM-STAT-3f9a1c2e`, `ATM-CLAIM-a17b9e04`, `ATM-QUOTE-c0ffee12`.

### 4.2 Why content-derived, not sequential

Sequential IDs (`ATM-001`, `ATM-002`) break the moment the source is re-ingested
or atoms are re-ordered: atom 5 becomes atom 4, every downstream `uses_atoms[]`
reference rots, and the traceability matrix lies. Content-derived IDs are
**idempotent**: re-running `atomize.py` on unchanged text yields the identical
IDs, so channel citations and edges survive re-runs untouched. This is what makes
P7 (propagate-on-change) tractable.

### 4.3 Normalization (the hashable form)

Before hashing, `atomize.py` normalizes the atom text so trivial differences do
not produce different IDs:

1. Lowercase.
2. Collapse all runs of whitespace to a single space; strip leading/trailing.
3. Strip surrounding quotation marks and trailing sentence punctuation (`.`, `!`,
   `?`, `,`, `;`, `:`).
4. Normalize unicode quotes/dashes to ASCII (`"` `"` → `"`, `—` → `-`).
5. Do **not** alter numbers, units, or word order — those carry meaning and must
   change the hash when they change (that is how P7 detects a stat edit).

The normalized string is stored as `normalized_text` and is the input to both the
ID short-hash and the `hash` field. (`hash` and the ID's `<shorthash>` are the
same 8 chars by construction; `hash` exists as a stable, type-independent key for
P7's diff.)

### 4.4 Stability under editing

- Editing atom A's text changes **only** A's `normalized_text`, `hash`, and ID's
  short-hash component. Every other atom's ID is untouched. (See ref 07 for how
  the old ID is marked `superseded` and channels re-pointed.)
- Re-ordering atoms changes **nothing** — IDs are content-derived, not positional.
- Re-running `atomize.py` on identical canonical text is a no-op: same atoms, same
  IDs, same hashes. The run is idempotent by design; rely on this.

### 4.5 Collision resolution

A true collision (two **different** atoms whose normalized text hashes to the same
8 hex chars) is astronomically unlikely but handled deterministically:

- If two atoms produce the same `ATM-<TYPE>-<shorthash>` **and** have identical
  `normalized_text`, they are the **same atom** — dedup to one (merge their
  `canonical_claim_ids[]`).
- If they produce the same ID but have **different** `normalized_text` (a real
  hash collision), append a deterministic 2-char suffix: order the two by their
  full SHA-1, leave the first as-is, and give the second `-<2 more hex chars>`
  (i.e. extend the short-hash to 10 chars for the loser). Determinism is
  preserved because the ordering is by full hash, not by run order.

---

## 5. Granularity heuristics — split vs merge

The single most common atomization error is granularity. Use these rules.

### 5.1 The split rules (one X per atom)

- **One assertion per `claim`.** "Onboarding was too long and support was
  overloaded" → two claim atoms.
- **One number per `stat`.** "We grew 3x to $4M ARR in 18 months" → three stat
  atoms (`3x growth`, `$4M ARR`, `18-month span`). Each is independently citable
  and independently checkable by the gate.
- **One narrative beat per `story`.** A before→intervention→after story is three
  story atoms, linked by shared `tags`/`canonical_claim_ids`, so a short X post
  can cite just the "after" beat while the blog cites all three.
- **One action per `cta`.** "Subscribe and share with your team" → two cta atoms.
- **One term per `definition`.**

### 5.2 The merge rules (do not over-atomize)

- Do **not** split a single quantitative fact from its unit and subject. "18% drop
  in churn" is **one** stat atom, not a `18`, a `%`, and a `churn`. The `value`
  object holds the parts.
- Do **not** atomize sub-clauses that are meaningless alone. If a fragment needs
  the previous sentence to be understood, rewrite it to be self-contained or
  merge it into the parent atom.
- Do **not** mint duplicate atoms for restated claims. If the source says the
  same thing twice (intro and conclusion), that is **one** atom with two
  `canonical_claim_ids[]` (or two source spans) — dedup by normalized text.
- Do **not** split a verbatim quote that the source presents as one quotation,
  even if it contains multiple sentences — a `quote` atom is the quotation as
  given.

### 5.3 Split-vs-merge decision table

| Situation | Verdict | Resulting atoms |
| --- | --- | --- |
| Sentence asserts two independent facts | **Split** | one `claim` per fact |
| Sentence contains two numbers measuring different things | **Split** | one `stat` per number |
| Sentence contains a number that is part of a verbatim quote | **Keep in quote** (precedence 1); add a separate `stat` only if cited without attribution | usually one `quote` |
| Same claim appears twice in the source | **Merge** | one `claim`, two `canonical_claim_ids` / spans |
| A fragment needs prior context to parse | **Rewrite self-contained, then keep as one** | one atom with cleaned `text` |
| A number with its unit and subject ("18% churn drop") | **Merge** | one `stat`, parts in `value` |
| A 3-beat anecdote | **Split** | three linked `story` atoms |
| "Subscribe and tell a friend" | **Split** | two `cta` atoms |

### 5.4 Volume sanity check

For a ~2,000-word source, expect roughly **25–60 atoms**. Far fewer (<15) usually
means paragraphs were left un-split (channels will struggle to recombine). Far
more (>80) usually means over-atomization into context-dependent fragments. These
are guidelines, not gates — a dense data report legitimately yields more stats; a
narrative essay yields more story/claim atoms.

---

## 6. Coverage & orphan-claim check (exit-gate enforcement)

The P2 exit gate requires **full coverage**: every canonical claim maps to ≥1
atom. This is mechanical and `atomize.py` enforces it.

- **Orphan claim** = a `claim_map[]` entry whose `claim_id` appears in **no**
  atom's `canonical_claim_ids[]`. Orphan claims mean the source said something
  that no channel can ever cite — a silent dropped claim (Golden Rule 20).
  `atomize.py` lists every orphan claim and the phase **does not exit** until each
  is resolved by:
  1. minting an atom for it, or
  2. explicitly recording in `history[]` that the claim is intentionally excluded
    (with a reason and confidence), per the user's decision.
- **Orphan atom** at this stage is normal and not blocked here — an atom used by no
  *output* is detected later in P5 (ref 05). At P2 the only orphan we gate on is
  the **claim** side.
- **Coverage is many-to-many.** One claim may feed several atoms (a claim plus a
  stat plus a quote derived from the same source sentence); one atom may serve
  several claims (a thesis atom covering an intro and a conclusion claim). The
  `canonical_claim_ids[]` array captures both directions.

Coverage summary `atomize.py` prints:

```
Claims in map:        17
Claims covered:       17  (100%)
Orphan claims:         0
Atoms minted:         34   (claim 12 | stat 6 | quote 3 | story 5 | take 4 | def 2 | hook 1 | cta 1)
Duplicates merged:     2
COVERAGE GATE: PASS
```

A nonzero orphan-claim count prints `COVERAGE GATE: FAIL` and exits nonzero, so
the phase gate is deterministic.

---

## 7. `atomize.py` I/O contract

`atomize.py` is the deterministic authority for P2. The model proposes atom
boundaries and types in the conversation; the script assigns IDs/hashes, dedups,
checks coverage, and writes the ledger. Two operating modes:

- **Apply mode (default):** read a proposed-atoms staging block, finalize IDs and
  hashes, dedup, run the coverage check, write `atoms[]` back to the ledger.
- **Verify/re-run mode (`--verify`):** recompute IDs/hashes from existing
  `atoms[]` text and confirm they match (idempotency self-test); fail if any
  stored ID/hash disagrees with what the text produces (catches hand-edits).

### 7.1 Invocation

```
python3 scripts/atomize.py --ledger content-factory/ledger.json [options]
```

| Flag | Meaning | Default |
| --- | --- | --- |
| `--ledger PATH` | Path to the ledger JSON (read + write in place). | required |
| `--proposals PATH` | JSON file of model-proposed atoms to finalize (apply mode). | `canonical.atom_proposals` in ledger if present |
| `--types T1,T2` | Restrict to these atom types (e.g. re-run only `stat`). | all types |
| `--verify` | Verify-only: recompute IDs/hashes, do not mutate; nonzero exit on mismatch. | off |
| `--json` | Emit the run report as JSON to stdout instead of text. | off |
| `--dry-run` | Compute everything, print the report, but do not write the ledger. | off |

### 7.2 Input

- **Reads** `canonical.raw` (for char-offset source spans), `canonical.claim_map[]`
  (for coverage), and either `--proposals` or `canonical.atom_proposals` — a list
  of `{type, text, canonical_claim_ids[], source_span?, attribution?, composed?,
  tags?}` objects proposed by the model. `id`, `hash`, `normalized_text`, and
  `value` are **omitted** from proposals; the script computes them.

### 7.3 Behavior (deterministic, ordered)

1. Validate the ledger has a non-empty `canonical.claim_map[]`; if not → exit 2.
2. For each proposal: normalize text (§4.3), compute `normalized_text`, `hash`,
   and the ID; for `stat` proposals, extract `value` via the stat regex
   (numbers / `%` / currency / ratios like `3x` / dates).
3. Dedup by identical `normalized_text` (merge `canonical_claim_ids[]` and spans);
   resolve any true hash collision per §4.5.
4. Validate every atom has ≥1 `canonical_claim_ids[]` (composed hooks included);
   any without → exit 3 with the offending atom listed.
5. Run the coverage check (§6); compute orphan claims.
6. Preserve existing atoms whose text is unchanged (idempotency); mark vanished
   atoms `status: removed` rather than deleting (so P7 history survives).
7. Write `atoms[]` to the ledger and append a `history[]` entry
   (`{phase: "P2", run, atoms_minted, merged, orphan_claims, gate}`).

### 7.4 Output

- **stdout:** the human-readable atom list grouped by type, plus the coverage
  summary (§6). With `--json`, a machine report `{atoms[], coverage{}, orphans[],
  gate}`.
- **ledger:** populated `atoms[]`, updated `history[]`.

### 7.5 Exit codes (phase-gate enforcement)

| Code | Meaning |
| --- | --- |
| `0` | Success; coverage gate PASS. |
| `2` | Missing/empty `canonical.claim_map[]` (entry gate violated). |
| `3` | An atom lacks `canonical_claim_ids[]` (invalid provenance). |
| `4` | Coverage gate FAIL (≥1 orphan claim unresolved). |
| `5` | `--verify` mismatch (stored ID/hash disagrees with recomputed — hand-edit detected). |

Treat any nonzero exit as a **hard P2 block**. Do not advance to P3 until exit 0.

---

## 8. Worked example

Abbreviated canonical claim map (output of P0) for a fictional article,
"We cut churn by rewriting onboarding."

`canonical.claim_map[]` (excerpt):

| claim_id | claim_text | type |
| --- | --- | --- |
| C-001 | Most SaaS churn happens in the first 14 days. | thesis |
| C-003 | Our old onboarding took users 9 steps before first value. | supporting |
| C-004 | We rewrote onboarding to reach first value in 3 steps. | supporting |
| C-007 | Churn dropped 18% in the quarter after the rewrite. | stat |
| C-008 | "Activation is the only growth lever that compounds," said our VP of Product. | quote |
| C-011 | The lesson: measure time-to-first-value, not signups. | takeaway |

Model-proposed atoms (note: no `id`/`hash` — the script sets them):

```jsonc
[
  {"type":"claim","text":"Most SaaS churn happens in the first 14 days.","canonical_claim_ids":["C-001"]},
  {"type":"stat","text":"Old onboarding took 9 steps before a user reached first value.","canonical_claim_ids":["C-003"]},
  {"type":"stat","text":"Rewritten onboarding reaches first value in 3 steps.","canonical_claim_ids":["C-004"]},
  {"type":"stat","text":"Churn dropped 18% in the quarter after onboarding was rewritten.","canonical_claim_ids":["C-007"]},
  {"type":"quote","text":"Activation is the only growth lever that compounds.","attribution":"VP of Product","canonical_claim_ids":["C-008"]},
  {"type":"takeaway","text":"Measure time-to-first-value, not signups.","canonical_claim_ids":["C-011"]},
  {"type":"hook","text":"You are not losing customers in month six. You are losing them in week two.","composed":true,"canonical_claim_ids":["C-001"]}
]
```

After `atomize.py` (apply mode) — finalized `atoms[]` (excerpt):

```jsonc
[
  {
    "id":"ATM-CLAIM-1a2b3c4d","type":"claim",
    "text":"Most SaaS churn happens in the first 14 days.",
    "normalized_text":"most saas churn happens in the first 14 days",
    "hash":"1a2b3c4d","canonical_claim_ids":["C-001"],
    "source_span":{"claim_id":"C-001"},"composed":false,"status":"active"
  },
  {
    "id":"ATM-STAT-7e8f9a0b","type":"stat",
    "text":"Old onboarding took 9 steps before a user reached first value.",
    "normalized_text":"old onboarding took 9 steps before a user reached first value",
    "hash":"7e8f9a0b","canonical_claim_ids":["C-003"],
    "value":{"raw":"9","number":9,"unit":"steps","measures":"old onboarding","direction":null},
    "source_span":{"claim_id":"C-003"},"status":"active"
  },
  {
    "id":"ATM-STAT-c1d2e3f4","type":"stat",
    "text":"Rewritten onboarding reaches first value in 3 steps.",
    "normalized_text":"rewritten onboarding reaches first value in 3 steps",
    "hash":"c1d2e3f4","canonical_claim_ids":["C-004"],
    "value":{"raw":"3","number":3,"unit":"steps","measures":"new onboarding","direction":null},
    "status":"active"
  },
  {
    "id":"ATM-STAT-9b2d4e7a","type":"stat",
    "text":"Churn dropped 18% in the quarter after onboarding was rewritten.",
    "normalized_text":"churn dropped 18% in the quarter after onboarding was rewritten",
    "hash":"9b2d4e7a","canonical_claim_ids":["C-007"],
    "value":{"raw":"18%","number":18.0,"unit":"percent","measures":"churn","direction":"decrease"},
    "source_span":{"claim_id":"C-007"},"status":"active"
  },
  {
    "id":"ATM-QUOTE-c0ffee12","type":"quote",
    "text":"Activation is the only growth lever that compounds.",
    "normalized_text":"activation is the only growth lever that compounds",
    "hash":"c0ffee12","attribution":"VP of Product","canonical_claim_ids":["C-008"],
    "status":"active"
  },
  {
    "id":"ATM-TAKE-5c6d7e8f","type":"takeaway",
    "text":"Measure time-to-first-value, not signups.",
    "normalized_text":"measure time-to-first-value, not signups",
    "hash":"5c6d7e8f","canonical_claim_ids":["C-011"],"status":"active"
  },
  {
    "id":"ATM-HOOK-aa11bb22","type":"hook",
    "text":"You are not losing customers in month six. You are losing them in week two.",
    "normalized_text":"you are not losing customers in month six. you are losing them in week two",
    "hash":"aa11bb22","composed":true,"canonical_claim_ids":["C-001"],"status":"active"
  }
]
```

Coverage summary printed by the run:

```
Claims in map:        6
Claims covered:       6  (100%)
Orphan claims:        0
Atoms minted:         7   (claim 1 | stat 3 | quote 1 | take 1 | hook 1)
Duplicates merged:    0
COVERAGE GATE: PASS
```

**Note the hash values shown are illustrative** — real SHA-1 short-hashes differ;
what matters is the *shape* and the determinism. Downstream: the X-thread output
in P3 might declare `uses_atoms: ["ATM-HOOK-aa11bb22", "ATM-STAT-9b2d4e7a",
"ATM-QUOTE-c0ffee12", "ATM-TAKE-5c6d7e8f"]`, and that exact list is what the P4
gate checks and the P5 matrix renders.

### 8.1 What propagate-on-change keys on (preview of P7)

If the source later changes "18%" to "45%", the stat atom's `normalized_text`
becomes `churn dropped 45% in the quarter ...`, so its `hash` (and the
`<shorthash>` in its ID) **changes** — from `ATM-STAT-9b2d4e7a` to a new ID. P7
detects the hash mismatch, marks the old atom `superseded`, mints the new one,
and re-points every output whose `uses_atoms[]` cited the old ID. Every other
atom (`ATM-CLAIM-1a2b3c4d`, `ATM-QUOTE-c0ffee12`, ...) is byte-identical, so its
ID is unchanged and any output citing only those is left alone. **That selective
behavior is only possible because IDs and hashes are content-derived here in P2.**

---

## 9. P2 checklist (run before declaring the phase done)

- [ ] Entry gate verified: `canonical.claim_map[]` non-empty and `content_hash` set.
- [ ] Every minted atom has exactly one `type` from the taxonomy (§2), assigned by
      precedence where ambiguous.
- [ ] Every atom's `text` is self-contained (passes the "makes sense alone" test).
- [ ] Granularity respected: one assertion / one number / one beat / one action
      per atom; no context-dependent fragments; no duplicate atoms (§5).
- [ ] Each atom cites ≥1 `canonical_claim_ids[]` (composed hooks included).
- [ ] `atomize.py` has run and exited `0`; IDs/hashes are script-assigned, not
      hand-written.
- [ ] Coverage gate PASS — zero orphan claims, or every excluded claim logged in
      `history[]` with a reason and confidence.
- [ ] `stat` atoms carry a populated `value` object.
- [ ] `quote` atoms carry `attribution`.
- [ ] Atoms that vanished vs a prior run are marked `status: removed`, not deleted.
- [ ] Ledger `atoms[]` and `history[]` written; next action stated explicitly.

**Next action after P2:** proceed to P3 (Channel adaptation, ref 03), drawing
every output from these atom IDs — never re-deriving from the source text.
