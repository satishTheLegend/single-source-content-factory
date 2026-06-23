# 00 — Canonicalize the Source of Truth (Phase 0)

> **Load this file when:** you are at Phase 0 — ingesting raw input (article,
> transcript, talk outline, doc, PR description, existing thread, URL-as-text,
> or rough notes), establishing the ONE canonical asset, building the
> claim/message map and key-asset inventory, and seeding
> `content-factory/ledger.json`.
>
> **You may not leave Phase 0 until the exit gate at the bottom of this file
> passes.** Everything downstream (atomization, channel adaptation, the gates,
> traceability, propagation) hangs off the artifacts you produce here. A weak
> canonicalization quietly corrupts every later phase.

This is the foundational phase. Its single job: collapse messy, possibly
contradictory raw input into ONE authoritative artifact whose every load-bearing
claim is captured, addressable, hashed, and ready to be atomized. You are not
writing posts here. You are building the ledger that makes "single source of
truth" literally true on disk.

---

## 0.1 Why this phase is non-negotiable

One-shot repurposers skip this step — they read a URL and emit posts. That is
exactly why their outputs drift: there is no captured "truth" to derive from or
diff against. This skill's entire value proposition (provenance, consistency,
propagate-on-change) is structurally impossible without a canonical asset that:

1. **Preserves the original verbatim** so nothing is lost and the user can always
   audit what was actually said.
2. **Extracts a normalized claim/message map** so each assertion is individually
   addressable (later: one atom per claim).
3. **Inventories key assets** (quotes, stats, entities, CTAs) so channel outputs
   can only ever cite real source material.
4. **Computes a content hash** so Phase 7 can detect change deterministically
   instead of guessing.

If any of those four is missing or sloppy, the gates in Phase 4 have nothing
solid to check against and the propagate loop in Phase 7 cannot fire reliably.

---

## 0.2 The canonicalization contract

Apply these rules to ANY raw input form. They are ordered; do them in order.

### Rule C1 — Capture verbatim, first, immutably
Before any interpretation, store the raw input exactly as received into
`canonical.raw`. Never paraphrase, "clean up," or truncate it. If the input is
extremely long, store it in full anyway (it is the audit anchor). The raw block
is **read-only for the rest of the lifecycle**; you normalize into other fields,
never by mutating `raw`.

### Rule C2 — There is exactly ONE canonical asset
Even if the user pasted three drafts, a transcript AND a slide outline, or an
article plus a follow-up comment, you converge to a single canonical asset. If
inputs conflict, you do NOT silently pick one — you record both readings in the
claim map with a `confidence` flag and surface the conflict to the user (see
Rule N4). Multiple raw sources may feed `canonical.raw` (concatenated with clear
source markers), but the claim map is unified.

### Rule C3 — State the thesis in exactly one sentence
Extract the core argument as a single declarative sentence and store it in
`canonical.thesis`. This is the spine every channel must remain faithful to. If
the source has no clear thesis (e.g. raw meeting notes), synthesize the most
defensible one-sentence thesis, mark it `assumed`, assign confidence, and ask the
user to confirm. A factory with no thesis produces incoherent derivatives.

### Rule C4 — Decompose into a normalized claim/message map
Walk the source top to bottom and emit one row per distinct assertion (see the
template in §0.4). "Distinct" means: a statement that could be true or false on
its own, a definition, a statistic, a named opinion, or a call to action. Do not
merge two different assertions into one row; do not split a single assertion
across rows. Granularity here directly seeds atom granularity in Phase 2.

### Rule C5 — Inventory key assets separately from claims
Quotes, raw numbers/stats, named entities, definitions, CTAs, and anecdotes get
their own structured inventory (§0.5) even when they also appear in a claim row.
This is what lets the consistency gate later assert "every number in this
LinkedIn post traces to a real source number."

### Rule C6 — Normalize and dedup (see §0.6)
Merge restated claims, canonicalize numbers/units/dates, resolve pronoun and
entity references, and flag internal contradictions. Normalization makes hashing
stable and atomization clean.

### Rule C7 — Compute the content hash (see §0.7)
Hash the normalized canonical text so Phase 7 has a deterministic change signal.

### Rule C8 — Seed the ledger (see §0.8)
Write the full initial `ledger.json` with the `canonical` block populated and all
downstream arrays present-but-empty. The ledger must be valid JSON and
self-consistent before Phase 0 closes.

### Rule C9 — Never invent source content
If the source lacks a number, a quote, or a CTA, the inventory simply does not
contain it. You do NOT manufacture a placeholder stat or a plausible-sounding
quote. Honesty over completeness — a thin-but-true canonical asset is correct; a
padded one is a defect that will leak fabricated claims into every channel.

---

## 0.3 Input-form playbook (how to canonicalize each raw type)

| Raw input type | Where claims hide | Special handling |
| --- | --- | --- |
| **Long-form article / blog post** | Topic sentences, section headers, bolded lines, the conclusion | H2/H3 headers usually map to supporting claims; the intro/conclusion usually holds the thesis. |
| **Talk / video transcript** | Verbal thesis statements ("the big idea is…"), repeated phrases, the close | Strip filler (um, you know); de-duplicate spoken repetition; speaker emphasis = claim weight. Preserve direct quotes verbatim for the quote inventory. |
| **Talk outline / slide deck** | Slide titles, bullet hierarchy | Bullets are often already atomic claims; titles are section theses. Note where slides imply a claim without stating it (mark `assumed`). |
| **Product/eng doc** | Capability statements, constraints, "supports / does not support" lines | Distinguish facts (stats/specs) from positioning. Specs feed `stat` assets precisely. |
| **PR / release description** | "What changed," "why it matters," metrics | The "why it matters" line is usually the thesis; metrics feed stats; flag any forward-looking claims as `opinion`/projection. |
| **Existing social thread** | The hook tweet, each numbered point, the CTA tweet | Each numbered post is often already an atom-sized claim. Useful when the user wants to *expand* a thread back into a canonical asset. |
| **Rough notes / brain dump** | Fragments, arrows, shorthand | Highest synthesis burden: you must infer thesis (mark `assumed`, low confidence) and ask the user to confirm before proceeding. Do not over-formalize beyond what the notes support. |
| **URL pasted as text** | Treat as whatever the pasted body is (article/doc/etc.) | The skill does not fetch network resources; you work only from the text the user pasted. If only a bare URL with no body was given, ask for the content — do not fabricate it. |

---

## 0.4 Claim/message map template

The claim map is the heart of the canonical block. One row per distinct
assertion. Store it as `canonical.claim_map[]` in the ledger.

**Row schema**

| Field | Type | Meaning |
| --- | --- | --- |
| `claim_id` | string | Stable label `CLM-001`, `CLM-002`, … assigned in source order. Never renumber existing claims; append new ones. |
| `claim_text` | string | The normalized assertion in one clean sentence. |
| `type` | enum | `thesis` \| `supporting` \| `stat` \| `definition` \| `opinion` \| `cta`. |
| `source_span` | string | Where it came from: a quoted snippet, paragraph index, slide number, or transcript timestamp. Makes claims auditable. |
| `confidence` | enum | `stated` (explicit in source) \| `assumed` (inferred by you) \| `conflicted` (source contradicts itself). |
| `notes` | string (optional) | Conflicts, ambiguity, dependencies on other claims. |

**Type definitions**

- **thesis** — the single core argument. Exactly one row should be `thesis`
  (it mirrors `canonical.thesis`).
- **supporting** — an assertion that backs the thesis (reasons, mechanisms,
  examples, consequences).
- **stat** — a claim whose load-bearing element is a number/percentage/
  currency/date/quantity. Always cross-listed in the stat inventory (§0.5).
- **definition** — establishes what a term means ("X is …"). Critical for the
  Phase 4 terminology-consistency check.
- **opinion** — a value judgment, prediction, or recommendation that is not a
  verifiable fact. Channels may soften but not contradict these.
- **cta** — an explicit ask of the reader ("subscribe," "try the beta," "read
  the full guide").

**Worked example** — abbreviated from a ~2,000-word article titled *"Why your
RAG pipeline is slow — and the one fix that matters."*

| claim_id | claim_text | type | source_span | confidence |
| --- | --- | --- | --- | --- |
| CLM-001 | Most RAG latency comes from retrieval, not generation. | thesis | ¶1, "the bottleneck is almost always retrieval" | stated |
| CLM-002 | Teams over-index on prompt tuning while ignoring the vector search step. | supporting | ¶2 | stated |
| CLM-003 | In the author's benchmark, retrieval accounted for 68% of end-to-end p95 latency. | stat | ¶4, "68% of our p95" | stated |
| CLM-004 | Switching from a flat index to HNSW cut median retrieval time from 240ms to 35ms. | stat | ¶6, table 1 | stated |
| CLM-005 | "HNSW" means Hierarchical Navigable Small World, an approximate-nearest-neighbor graph index. | definition | ¶5 | stated |
| CLM-006 | Approximate indexes trade a small recall loss for a large speed gain. | supporting | ¶7 | stated |
| CLM-007 | Recall dropped only 1.2 points (98.9% → 97.7%) after the switch. | stat | ¶7 | stated |
| CLM-008 | The single highest-leverage fix for slow RAG is replacing the index, not the prompt. | thesis-restated → supporting | ¶9 (conclusion) | stated |
| CLM-009 | Readers should audit their own retrieval latency before touching prompts. | cta | ¶10 | stated |

Note CLM-008 restates the thesis in the conclusion — it is recorded as
`supporting` (a restatement), not a second `thesis`, and §0.6 Rule N1 would merge
it into CLM-001 if the wording were identical. Here it is a distinct phrasing, so
it is kept and linked via `notes: "restates CLM-001"`.

---

## 0.5 Key-asset extraction checklist

Run this checklist explicitly. Each asset class becomes structured data that the
later gates and atomizer depend on. Store under `canonical.assets`.

- [ ] **Quotes** — every directly quotable sentence worth reusing, captured
      verbatim with attribution. Schema: `{quote_id, text, speaker, source_span}`.
      Quotes must never be paraphrased in the inventory; channels may trim but
      the canonical record stays exact.
- [ ] **Stats / numbers** — every number, percentage, currency value, ratio,
      date, or quantity, each with its unit and the exact source line. Schema:
      `{stat_id, value, unit, context, source_span}`. This is the single most
      important asset class for the consistency gate — extract them precisely,
      including the unit (35ms ≠ 35s) and the comparison baseline (240ms → 35ms
      is two numbers, capture both).
- [ ] **Takeaways** — the 3–7 things a reader should remember. Often map 1:1 to
      supporting claims but phrased as memorable one-liners.
- [ ] **Named entities** — products, people, companies, technologies, features.
      Record the canonical spelling/casing once (e.g. "HNSW", "p95") so Phase 4
      can enforce terminology consistency. Schema: `{entity_id, canonical_name, aliases[], kind}`.
- [ ] **Definitions** — every "X is/means Y." Pulls double duty as a `definition`
      claim and a terminology anchor.
- [ ] **CTAs** — every explicit ask, with its implied funnel stage
      (awareness / consideration / conversion / retention).
- [ ] **Anecdotes / stories** — narrative passages (a customer story, a war
      story, a before/after). These feed `story` atoms and short-video hooks.
      Schema: `{story_id, summary, beats[], source_span}`.

If an asset class is genuinely empty in the source, record it as an empty array —
do not pad it (Rule C9). An empty `stories[]` is a legitimate signal to Phase 1
that channels needing narrative (e.g. short-video) may be poorly supported.

**Stat inventory worked example** (from the RAG article):

| stat_id | value | unit | context | source_span |
| --- | --- | --- | --- | --- |
| STA-001 | 68 | percent | share of p95 latency from retrieval | ¶4 |
| STA-002 | 240 | milliseconds | median retrieval time, flat index (baseline) | ¶6 table 1 |
| STA-003 | 35 | milliseconds | median retrieval time, HNSW (after) | ¶6 table 1 |
| STA-004 | 98.9 | percent | recall before switch | ¶7 |
| STA-005 | 97.7 | percent | recall after switch | ¶7 |
| STA-006 | 1.2 | points | recall drop (98.9 → 97.7) | ¶7 |

Capturing 240→35 as two separate stats (STA-002, STA-003) plus the derived delta
context is deliberate: a channel might cite "cut to 35ms" or "a 7x speedup," and
the gate must be able to verify each against a real captured number.

---

## 0.6 Normalization & dedup rules

Apply after the first-pass claim map and asset inventory. These make hashing
stable and atomization clean.

- **N1 — Merge restated claims.** If two rows assert the same proposition with
  trivially different wording, merge into one `claim_id` and note the alternate
  phrasing. Distinct phrasings that carry different emphasis are kept separate but
  cross-linked in `notes`.
- **N2 — Canonicalize numbers and units.** Normalize representation: "68 percent"
  and "68%" → store value `68`, unit `percent`. Express baselines and afters
  explicitly (don't collapse "240ms to 35ms" into a single "35ms"). Keep the
  source's precision; do not round 1.2 to 1.
- **N3 — Resolve references.** Replace pronouns and vague references ("it," "this
  approach," "the company") with the canonical entity name in `claim_text`, so a
  claim is meaningful out of context (it will be reused out of context).
- **N4 — Flag internal contradictions.** If the source says "35ms" in one place
  and "30ms" in another for the same metric, do NOT pick one silently. Record
  both with `confidence: conflicted`, note the conflict, and surface it to the
  user as a Phase 0 finding requiring resolution. An unresolved internal
  contradiction is a blocking ambiguity, not a detail.
- **N5 — Canonicalize terminology.** Choose one spelling/casing per entity
  (record aliases) so every channel renders the term identically. This is the
  raw material for the Phase 4 terminology gate.
- **N6 — Strip noise without losing meaning.** For transcripts/notes: remove
  filler and repetition in the claim map (NOT in `canonical.raw`, which stays
  verbatim per C1).
- **N7 — Preserve confidence honestly.** Anything you inferred rather than read
  stays `assumed`. Do not promote `assumed` to `stated` to look more complete.

---

## 0.7 Content-hash rule

Phase 7 (propagate-on-change) needs a deterministic signal that the source
changed. That signal is `canonical.content_hash`.

**Computation (must be reproducible):**

1. Build the **normalized canonical text**: concatenate, in `claim_id` order,
   each `claim_text` joined by `\n`. (Use the normalized claim text, not the raw
   blob — this hashes *meaning*, so cosmetic edits to `raw` that don't change a
   claim don't trigger spurious regeneration, while a changed claim does.)
2. Encode as UTF-8.
3. `content_hash = "sha256:" + sha256(normalized_text).hexdigest()`.

Store both the hash and the exact normalization recipe is implied by this file so
any later run recomputes identically. Per-atom hashes (Phase 2) use the same
sha256 convention over each atom's normalized text, enabling atom-level diffs in
Phase 7.

Reference implementation (matches `scripts/atomize.py` / `propagate.py`
conventions):

```python
import hashlib

def canonical_hash(claim_map):
    # claim_map: list of dicts with "claim_id" and "claim_text"
    ordered = sorted(claim_map, key=lambda c: c["claim_id"])
    normalized = "\n".join(c["claim_text"].strip() for c in ordered)
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return "sha256:" + digest
```

Determinism requirement: identical claim text → identical hash, every run, every
machine. No timestamps, no randomness, no dict-ordering dependence (sorted by
`claim_id`).

---

## 0.8 Ledger seed schema

At the close of Phase 0 the ledger MUST exist as valid JSON with the `canonical`
block fully populated and every downstream container present but empty. This is
the contract the rest of the skill and all scripts rely on.

```json
{
  "version": "1.0.0",
  "canonical": {
    "raw": "<the full original input, verbatim, never mutated>",
    "thesis": "Most RAG latency comes from retrieval, not generation.",
    "content_hash": "sha256:<64-hex-chars>",
    "claim_map": [
      {
        "claim_id": "CLM-001",
        "claim_text": "Most RAG latency comes from retrieval, not generation.",
        "type": "thesis",
        "source_span": "¶1",
        "confidence": "stated",
        "notes": ""
      }
    ],
    "assets": {
      "quotes": [],
      "stats": [
        {"stat_id": "STA-001", "value": 68, "unit": "percent",
         "context": "share of p95 latency from retrieval", "source_span": "¶4"}
      ],
      "takeaways": [],
      "entities": [
        {"entity_id": "ENT-001", "canonical_name": "HNSW",
         "aliases": ["Hierarchical Navigable Small World"], "kind": "technology"}
      ],
      "definitions": [],
      "ctas": [],
      "stories": []
    }
  },
  "voice_spec": {},
  "channels": [],
  "atoms": [],
  "outputs": [],
  "edges": [],
  "gate_results": [],
  "cadence": {},
  "history": [
    {
      "phase": "P0",
      "action": "canonicalize",
      "summary": "Seeded ledger from source; 9 claims, 6 stats captured.",
      "content_hash": "sha256:<64-hex-chars>"
    }
  ]
}
```

**Seed invariants (all must hold before leaving Phase 0):**

- `version` is set.
- `canonical.raw` is non-empty and equals the original input.
- `canonical.thesis` is one sentence.
- `canonical.content_hash` is present and computed per §0.7.
- `canonical.claim_map` is non-empty; exactly one row is `type: thesis`.
- `canonical.assets` has all seven keys present (arrays, possibly empty).
- `voice_spec`, `channels`, `atoms`, `outputs`, `edges`, `gate_results`,
  `cadence`, `history` all exist; only `history` is non-empty at this point.
- The file path is exactly `content-factory/ledger.json` relative to the working
  directory.

---

## 0.9 Down-scope path (don't over-build for a trivial ask)

If the user clearly wants a single one-off output with no reuse intent (Eval 4:
"just give me one tweet about this paragraph"), do NOT run the full extraction
ritual. Instead:

1. Capture the paragraph verbatim into `canonical.raw`.
2. Extract only the claims/stats the single output will actually touch.
3. Write a **minimal** ledger (valid schema, small claim map) so future reuse is
   possible without redoing the work.
4. Proceed straight to a grounded single output — but still never assert a number
   or quote absent from the source.

The minimal ledger is the floor, not the full canonicalization. The point is to
keep the door open for reuse without forcing an eight-phase lifecycle onto a tweet.

---

## 0.10 Common failure modes (and the rule each violates)

| Failure mode | Symptom | Violated rule |
| --- | --- | --- |
| Paraphrasing the original into `raw` | Audit trail lost; user can't verify | C1 |
| Picking one reading of a conflict silently | Downstream channels confidently wrong | C2, N4 |
| No single-sentence thesis | Incoherent, off-spine derivatives | C3 |
| Claims merged too coarsely | Atoms too big; channels can't cite precisely | C4, Phase 2 granularity |
| Stats captured without units/baselines | Gate can't verify "35ms" vs "35s" | C5, N2 |
| Inventing a missing stat/quote to look complete | Fabricated claims leak to every channel | C9 |
| Hash computed over raw blob with timestamps | Spurious or missed change detection in P7 | C7, §0.7 |
| Leaving downstream arrays absent (not empty) | Scripts crash on missing keys | C8, seed invariants |

---

## 0.11 Phase 0 exit gate (must pass to advance to Phase 1)

Do not advance until every item is true. This mirrors the SKILL.md P0 exit gate.

- [ ] **G0.1** `content-factory/ledger.json` exists and is valid JSON.
- [ ] **G0.2** `canonical.raw` holds the original input verbatim (Rule C1).
- [ ] **G0.3** `canonical.thesis` states the core argument in exactly one
      sentence; if synthesized, it is marked `assumed` and confirmed/flagged.
- [ ] **G0.4** `canonical.claim_map` is non-empty, with exactly one `thesis`
      row, and every load-bearing assertion has a row with `source_span` and
      `confidence`.
- [ ] **G0.5** `canonical.assets` is populated per §0.5 (all seven keys present;
      every number in the source captured in `stats` with unit + source line).
- [ ] **G0.6** Normalization/dedup applied (§0.6); any internal contradiction is
      flagged `conflicted` and surfaced to the user, not silently resolved.
- [ ] **G0.7** `canonical.content_hash` is computed per §0.7 and recorded in both
      `canonical` and the P0 `history` entry.
- [ ] **G0.8** All downstream containers (`voice_spec`, `channels`, `atoms`,
      `outputs`, `edges`, `gate_results`, `cadence`, `history`) exist; only
      `history` is non-empty.
- [ ] **G0.9** No fabricated content anywhere in the canonical block (Rule C9).
- [ ] **G0.10** The explicit next action is stated to the user (e.g. "Canonical
      asset seeded: 9 claims, 6 stats, 1 thesis. Next: Phase 1 — choose target
      channels.").

When all ten pass, hand off to `references/01-channel-strategy.md`.

---

## 0.12 End-to-end worked example (abbreviated)

**Raw input:** a ~2,000-word article, *"Why your RAG pipeline is slow — and the
one fix that matters"* (the running example above).

**Phase 0 output:**

1. `canonical.raw` ← the full 2,000 words, verbatim.
2. `canonical.thesis` ← "Most RAG latency comes from retrieval, not generation."
3. `canonical.claim_map` ← CLM-001 … CLM-009 (table in §0.4).
4. `canonical.assets.stats` ← STA-001 … STA-006 (table in §0.5), each with unit
   and source line; baselines (240ms) and afters (35ms) both captured.
5. `canonical.assets.definitions` ← "HNSW = Hierarchical Navigable Small World,
   an ANN graph index" (also CLM-005).
6. `canonical.assets.entities` ← ENT-001 HNSW (alias spelled out), p95, recall.
7. `canonical.assets.ctas` ← "Audit your retrieval latency before touching
   prompts" (also CLM-009).
8. Normalization: CLM-008 noted as a restatement of CLM-001; no internal
   contradictions found; "68 percent" normalized to value 68 / unit percent.
9. `content_hash` ← sha256 over the 9 normalized claim texts in `claim_id` order.
10. Ledger seeded with all downstream arrays empty; P0 logged to `history`.

**Next action surfaced to user:** "Canonical asset established — thesis + 9
claims + 6 stats + 3 entities captured, ledger seeded and hashed. Nothing has
been generated yet. Next: Phase 1, where we pick which channels this source can
honestly support (blog summary, newsletter, LinkedIn, X thread, etc.)."

At this point Phase 0 is complete: there is exactly one canonical asset, it is
fully captured and addressable, every number is inventoried with a source line,
the content is hashed for change detection, and nothing has been fabricated or
posted. The factory has its source of truth.
