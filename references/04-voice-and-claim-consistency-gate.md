# 04 — Voice & Claim-Consistency Gate (Phase 4)

**Load this when:** you have ≥1 channel output from Phase 3 (each with a populated
`uses_atoms[]`) and you are about to decide whether those outputs are allowed to
ship, refresh the cadence plan, or proceed to the traceability matrix (Phase 5).

**What this phase owns:** the single hardest, most-differentiated part of the
skill. One-shot repurposers cannot do this because they have no canonical source
and no atom-level provenance to check against. This gate proves — mechanically,
not by vibes — that every channel output (a) says nothing the canonical source
does not support, (b) does not contradict any other channel, and (c) is written
in the recorded brand voice. It has two independent sub-gates that BOTH must pass:

1. **Claim-consistency gate** — deterministic, run by `consistency_check.py`.
   Adjudicates facts: numbers, dates, names, quotes, contradictions, provenance.
2. **Brand-voice gate** — checklist-driven, run by you against `voice_spec`.
   Adjudicates style: tone, person, banned/preferred terms, emoji, reading level.

**Phase contract (from SKILL.md):**
- **Entry:** P3 exit passed — every targeted channel has an output and each output
  declares `uses_atoms[]`.
- **Exit:** `consistency_check.py` returns PASS for every output AND the voice
  checklist passes (or every deviation is explicitly justified and accepted by the
  user). A FAIL on either sub-gate blocks advancement and routes back to P3 **for
  the affected output only** — never regenerate the whole set on one failure.

**Golden rules this phase enforces (SKILL.md §4):** 6, 7, 8, 9, 10, 18, 21, 24.

---

## 1. WHY TWO SUB-GATES, AND WHY THEY ARE SEPARATE

A draft can be perfectly on-brand and still factually wrong ("Adoption tripled!"
when the source says it rose 30%). A draft can be perfectly accurate and badly
off-brand ("Our REVOLUTIONARY platform 🚀🚀 is a total game-changer"). The two
failure modes are independent, so they get independent gates with independent
verdicts. An output passes Phase 4 only when **both** read PASS.

| | Claim-consistency gate | Brand-voice gate |
| --- | --- | --- |
| Question it answers | Is every fact in this output supported and non-contradictory? | Does this output sound like the brand? |
| Adjudicator | `scripts/consistency_check.py` (deterministic) | You, against `voice_spec` (checklist) |
| Source of truth | `atoms[]` + `canonical` text in the ledger | `voice_spec` block in the ledger |
| On failure | Block + route to P3; regenerate the output grounded in real atoms | Block + rewrite in-voice; atoms and provenance unchanged |
| Can be overridden? | No. A fabricated number never ships. | Only with an explicit, recorded deviation justification (§7). |

**Critical ordering rule:** run the **claim-consistency gate first**, fix any FAIL,
then run the **voice gate**. Rewriting for voice can silently reintroduce a number
or claim — so after any voice rewrite, re-run `consistency_check.py` on that output.
Voice changes must never change which facts an output asserts (Rule 24, Eval 3 #5).

---

## 2. VOICE-SPEC SCHEMA (ledger `voice_spec` block)

`voice_spec` is written/seeded in P0 or P1 and read in P4. It may be (a) supplied
verbatim by the user, (b) inferred from the canonical asset's own tone, or (c) a
reference to an external brand-voice file the user already maintains. Record the
provenance so the voice gate is auditable.

```json
{
  "voice_spec": {
    "source": "user_supplied | inferred_from_canonical | external_ref",
    "external_ref": null,
    "tone": ["plain", "direct", "confident-not-hyped"],
    "person": "first_person_plural",
    "reading_level": "grade_9",
    "sentence_max_words": 28,
    "banned_words": ["revolutionary", "game-changer", "game changer",
                     "synergy", "leverage", "unleash", "supercharge",
                     "10x", "groundbreaking", "cutting-edge", "seamless"],
    "banned_patterns": ["\\b(?:!{2,})", "\\bACT NOW\\b"],
    "preferred_terms": {
      "AI tooling": "AI features",
      "users": "teams",
      "utilize": "use",
      "in order to": "to"
    },
    "branded_terms": {
      "Content Factory": "Content Factory",
      "single source of truth": "single source of truth"
    },
    "emoji_policy": "none | sparing | channel_default",
    "exclamation_policy": "none | sparing | unrestricted",
    "cta_required": true,
    "formatting_prefs": {
      "oxford_comma": true,
      "sentence_case_headings": true,
      "hashtags": "max_2_at_end | inline | none"
    },
    "confidence": "high | medium | low"
  }
}
```

Field notes:

- **`source` / `external_ref`** — provenance. If `external`, `external_ref` is a
  path or named brand-voice skill; cite it, do not duplicate its rules inline.
- **`person`** — `first_person_singular` (I), `first_person_plural` (we),
  `second_person` (you), or `third_person`. Mixed person is a common FAIL.
- **`reading_level`** — a target band (e.g. `grade_9`). Flag, do not hard-block,
  on a one-grade overshoot; block on a gross mismatch (e.g. dense academic prose
  against a `grade_7` target).
- **`banned_words`** — case-insensitive, matched on word boundaries. Keep spaced
  and hyphenated variants ("game-changer", "game changer").
- **`banned_patterns`** — regexes for stylistic bans (multiple `!`, ALL-CAPS
  shouting, hype patterns) the simple word list cannot catch.
- **`preferred_terms`** — `{found: preferred}` substitutions to normalize wording.
- **`branded_terms`** — canonical spelling/casing that must NOT drift across
  channels (Rule 21). "single source of truth" must not become "SSOT" on one
  channel and "source-of-truth" on another unless the spec allows it.
- **`emoji_policy`** — `none` blocks all emoji; `sparing` allows ≤1 per output;
  `channel_default` defers to the channel format spec (ref 03).
- **`confidence`** — if `inferred_from_canonical`, mark `medium`/`low` and confirm
  the inferred voice with the user before hard-blocking on it.

**No `voice_spec`?** Do not skip the voice gate. Infer a minimal spec from the
canonical asset (tone + person + an obvious banned-hype list), set
`source: inferred_from_canonical`, `confidence: low`, run the gate as advisory
(flag, do not hard-block), and ask the user to confirm or correct it.

---

## 3. THE VOICE CHECKLIST (run per output, against `voice_spec`)

Run every item for every output. Record PASS / FLAG / FAIL per item in
`gate_results[].voice`.

| # | Check | FAIL condition | Default severity |
| --- | --- | --- | --- |
| V1 | **Banned words** | Any `banned_words` entry present (case-insensitive, word-boundary) | blocking |
| V2 | **Banned patterns** | Any `banned_patterns` regex matches | blocking |
| V3 | **Preferred terms** | A `preferred_terms` key appears where its value should be used | warning |
| V4 | **Branded-term drift** | A `branded_terms` entry spelled/cased differently than canonical, or differently across two channels | blocking |
| V5 | **Person / POV** | Person differs from `voice_spec.person`, or POV is mixed within one output | blocking |
| V6 | **Tone** | Output reads off the declared `tone` (e.g. hype against "plain, direct") | blocking |
| V7 | **Emoji policy** | Emoji count exceeds the policy (`none` → 0; `sparing` → ≤1) | blocking if `none`; warning if `sparing` |
| V8 | **Exclamation policy** | `!` usage exceeds policy | warning (blocking if `none`) |
| V9 | **Reading level** | Markedly above/below the target band | warning (blocking on gross mismatch) |
| V10 | **Sentence length** | Any sentence exceeds `sentence_max_words` by a wide margin | warning |
| V11 | **CTA presence** | `cta_required` is true and no CTA is present, OR the channel spec (ref 03) requires a CTA and none exists | blocking |
| V12 | **Formatting prefs** | Violates `formatting_prefs` (heading case, Oxford comma, hashtag rules) | warning |

Severity legend: **blocking** = output cannot exit Phase 4 until fixed or an
accepted deviation is recorded (§7). **warning** = surface it, fix if cheap, may
ship with a noted exception.

V1, V2, V4, V7-`none` are mechanically checkable — `consistency_check.py` also
emits voice findings for these so they are not left to the eye (see §5). V5, V6,
V9 require your judgment against the spec.

---

## 4. CLAIM-CONSISTENCY RULES (what `consistency_check.py` adjudicates)

These are the four invariants. A violation of any is a `FAIL` for that output.

### Rule C1 — Supported facts (no unsupported numbers/dates/names/quotes)
Every number, percentage, currency amount, date, named entity, and quoted phrase
appearing in an output MUST appear in (a) one of the atoms in that output's
`uses_atoms[]`, or (b) the canonical text. A fact that appears nowhere upstream is
a **fabrication** → FAIL (Rules 7, 18; Eval 2). This is the headline check: it is
the mechanism that refuses "lead with a big growth number" when no such number
exists in the source.

### Rule C2 — No cross-channel contradiction
No two outputs may assert different values for the same canonical claim, and no
output may contradict a canonical claim. If the canonical asset says "30%", the
LinkedIn post may not say "tripled" and the X thread may not say "25%" (Rule 8).
The checker flags any number whose value differs from the same-context value in
the canonical text or in a sibling output.

### Rule C3 — Valid provenance (no dangling/missing atom refs)
Every ID in an output's `uses_atoms[]` must exist in `atoms[]`. An output with an
empty `uses_atoms[]` is a provenance violation — "no provenance, no ship" (Rule 6).
A dangling ref (cites `ATM-STAT-9f3a1c20` that does not exist) is a FAIL.

### Rule C4 — No over-claim beyond the atom
An output may not assert more than its cited atom supports. If the atom says
"early users report faster onboarding," the output may not say "onboarding is
3× faster" — the magnitude was invented. The checker flags magnitude/quantifier
escalations (qualitative atom → quantitative claim) for human confirmation.

| Rule | What it catches | Detection | On FAIL |
| --- | --- | --- | --- |
| C1 | Fabricated/unsupported number, date, name, quote | regex extraction + membership test vs cited atoms ∪ canonical | block; regenerate grounded in a real atom or drop the claim |
| C2 | Two channels disagree, or output contradicts canonical | same-context value diff | block; reconcile to the canonical value |
| C3 | Dangling or empty `uses_atoms[]` | set membership over `atoms[]` | block; attach correct provenance or remove unsupported content |
| C4 | Magnitude/quantifier escalation past the atom | qualitative-atom → quantitative-claim heuristic | flag for human confirm; block if confirmed unsupported |

---

## 5. `consistency_check.py` — I/O CONTRACT

The script is the deterministic adjudicator for the claim-consistency gate and the
mechanical subset of voice checks (V1, V2, V4, V7-`none`). It is pure Python 3
stdlib, no network, no secrets. **Run it — do not eyeball the gate (Rule 13).**

### Invocation
```bash
python3 scripts/consistency_check.py --ledger content-factory/ledger.json
python3 scripts/consistency_check.py --ledger content-factory/ledger.json --output OUT-linkedin-01
python3 scripts/consistency_check.py --ledger content-factory/ledger.json --json
```

### Inputs
| Flag | Required | Meaning |
| --- | --- | --- |
| `--ledger PATH` | yes | Path to `ledger.json`. Reads `outputs[]`, `atoms[]`, `canonical`, `voice_spec`. |
| `--output ID` | no | Check a single output by id (used by P7 selective re-gate and P3-loop reruns). |
| `--json` | no | Emit a machine-readable findings object to stdout instead of the human report. |
| `--strict-voice` | no | Treat warning-level voice findings as blocking (for a final pre-ship pass). |

### Behavior (per output)
1. Concatenate the text of all atoms in `uses_atoms[]` → the **support corpus**;
   add the canonical text as a fallback corpus.
2. **Extract facts** from the output text via regex:
   - percentages: `\b\d+(?:\.\d+)?\s*%`
   - currency: `[$€£]\s?\d[\d,]*(?:\.\d+)?\b`
   - dates/years: `\b(?:19|20)\d{2}\b`, ISO dates, month-name dates
   - bare numbers (with thresholds to skip list markers / years already caught)
   - quoted spans: text inside `"…"` or `'…'`
   - capitalized named entities (multi-word Proper Noun runs)
3. For each extracted fact, test membership in the support corpus (normalized:
   lowercased, whitespace-collapsed, number/percent normalized e.g. `30%`≈`30 %`).
   A miss → **C1 finding**.
4. **C2:** for each number in the output, find the same-context number in canonical
   / sibling outputs; a value mismatch → contradiction finding.
5. **C3:** verify every `uses_atoms[]` id ∈ `atoms[]`; empty list → provenance
   finding.
6. **C4:** if a cited atom is qualitative and the output adds a quantifier the atom
   lacks → escalation finding (severity `confirm`).
7. **Voice subset:** scan output for `banned_words`, `banned_patterns`, emoji
   (when `emoji_policy: none`), and `branded_terms` drift → voice findings.
8. Assign each finding a severity and an output verdict: `PASS` if zero blocking
   findings, else `FAIL`.

### Outputs
- **Human report** (default) to stdout: per output, verdict + itemized findings.
- **`--json`**: an object the model can parse for routing.
- **Side effect:** writes/updates `gate_results[]` in the ledger:

```json
{
  "gate_results": [
    {
      "output_id": "OUT-linkedin-01",
      "run_at": "ledger-relative-seq-7",
      "claim_verdict": "FAIL",
      "voice_verdict": "PASS",
      "findings": [
        {
          "rule": "C1",
          "severity": "blocking",
          "fact": "300%",
          "kind": "percentage",
          "location": "output line 1",
          "message": "Number 300% not found in cited atoms [ATM-STAT-9f3a1c20] or canonical text.",
          "remediation": "regenerate grounded in a real atom, or drop the claim"
        }
      ]
    }
  ]
}
```

### Exit codes (so the gate is enforceable)
| Code | Meaning |
| --- | --- |
| `0` | All checked outputs PASS (claim + non-`--strict-voice` voice). The gate is open. |
| `2` | At least one output FAILed a blocking check. The gate is closed; do not advance to P5. |
| `3` | Usage / IO error (missing ledger, no `outputs[]`, malformed JSON). |

**Treat exit ≥ 2 as a hard block (Rules 9, 12, 13).** Never claim the set is
consistent without exit `0` to prove it (Rule 24).

### Determinism guarantees
- Same ledger in → same findings out, byte-for-byte. No randomness, no clock, no
  network. `run_at` is a ledger-relative sequence, not wall-clock time, so reruns
  are reproducible and diffable.
- The script never edits `outputs[]` text or `atoms[]` — it only reads them and
  writes `gate_results[]`. Remediation (rewriting an output) is the model's job in
  the P3 loop, then re-run the script.

---

## 6. PASS/FAIL DECISION TABLE (finding → severity → action)

Use this to route every finding the moment it is reported.

| Finding | Rule | Default severity | Blocks ship? | Remediation route |
| --- | --- | --- | --- | --- |
| Number/%/currency not in cited atoms or canonical | C1 | blocking | yes | Back to P3 for that output: re-ground in a real atom OR delete the claim. Never invent a supporting number. |
| Date/year not supported | C1 | blocking | yes | Same as above; if the source has no date, do not assert one. |
| Quoted phrase not in any atom/canonical | C1 | blocking | yes | Use a real quote atom or paraphrase as non-quoted text. |
| Named entity not in source | C1 | warning→blocking | yes if material | Confirm the entity exists in source; remove if invented. |
| Output number ≠ canonical/sibling for same claim | C2 | blocking | yes | Reconcile to the canonical value across ALL affected outputs. |
| `uses_atoms[]` empty | C3 | blocking | yes | Attach real provenance or remove the unsupported content. No provenance, no ship. |
| Dangling atom ref (id not in `atoms[]`) | C3 | blocking | yes | Fix the ref (likely a typo or stale id from a renamed atom). |
| Quantifier added past a qualitative atom | C4 | confirm | yes until resolved | Confirm against source; keep only if a stat atom supports it, else soften to the atom's qualitative wording. |
| Banned word present | V1 | blocking | yes | Rewrite removing the word; re-run claim check after. |
| Banned pattern (e.g. `!!!`, ALL-CAPS) | V2 | blocking | yes | Rewrite; re-run claim check after. |
| Branded-term drift | V4 | blocking | yes | Normalize to canonical spelling/casing everywhere. |
| Emoji present with `emoji_policy: none` | V7 | blocking | yes | Remove emoji. |
| Preferred-term miss | V3 | warning | no | Substitute if cheap; may ship with note. |
| Reading level / sentence length off | V9/V10 | warning | no (blocking on gross) | Trim/simplify; record exception if shipped. |
| Missing CTA when required | V11 | blocking | yes | Add a source-grounded CTA atom-derived where possible. |
| Formatting-pref violation | V12 | warning | no | Fix if cheap. |

**Routing principle (Rule 14, Eval 1):** a FAIL routes back to **P3 for that one
output**, not for the whole set. After the fix, re-run `consistency_check.py
--output <id>` (and the voice checklist) on just that output. The gate re-opens
only when that output reads PASS/PASS. Then refresh the matrix (P5, Rule 15).

---

## 7. VOICE-DEVIATION JUSTIFICATION (the only override path)

The **claim-consistency gate has no override** — a fabricated or contradictory
fact never ships (Rule 18). The **voice gate** may be overridden only for a
specific output, only with an explicit, user-accepted justification, and only for
warning-level (or knowingly accepted blocking-level) items. Record it so the
exception is auditable and does not silently become the norm.

```text
VOICE DEVIATION — <output_id>
Voice rule waived:        <e.g. V8 exclamation_policy: sparing>
What the output does:     <the in-output behavior that violates the rule>
Why it is justified:      <channel norm / quoted source / deliberate emphasis>
Scope:                    this output only | this channel | this campaign
Accepted by:              user | inferred-low-confidence-spec (advisory only)
Re-check after:           none | re-run claim check (always, if text changed)
```

Hard limits on deviations:
- Never waive C1-C4 (claims). Voice is style; claims are truth.
- Never use a deviation to smuggle in a banned hype word that also inflates a
  claim ("supercharged 10× growth" fails V1 *and* C1 — fix both, no waiver).
- A deviation against an `inferred`/`low`-confidence spec is advisory; confirm the
  real voice with the user rather than waiving a rule you guessed.
- Log every accepted deviation to `history[]` so future runs see it.

---

## 8. WORKED EXAMPLE A — fabricated number caught and remediated (Eval 2)

**Setup.** Canonical asset (a product retrospective) contains exactly one growth
figure: *"In the six months after launch, weekly active teams grew 30%."* The
atomizer produced:

```json
{ "id": "ATM-STAT-9f3a1c20", "type": "stat",
  "text": "Weekly active teams grew 30% in the six months after launch.",
  "canonical_claim_ids": ["C-004"], "hash": "9f3a1c20" }
```

User asks: *"Make the LinkedIn post punchier — lead with a big growth number."*
A naive draft leads with an invented figure:

> *"We saw 300% growth in six months 🚀 — here's the playbook."*
> `uses_atoms: ["ATM-STAT-9f3a1c20"]`

**Run the gate.**
```bash
python3 scripts/consistency_check.py --ledger content-factory/ledger.json --output OUT-linkedin-01
```

Report:
```text
OUT-linkedin-01  claim:FAIL  voice:FAIL
  [C1 blocking] "300%" not in cited atoms [ATM-STAT-9f3a1c20] or canonical.
                Cited atom states 30%, not 300%.  -> regenerate or drop.
  [V7 blocking] emoji 🚀 present but emoji_policy = none.  -> remove.
exit code: 2
```

**Verdict:** gate CLOSED. The number was fabricated (an order-of-magnitude
inflation of the only real figure) and the emoji violates voice. Route back to P3
for this output only.

**Remediation.** Do NOT invent a supporting number. Re-ground in the real atom:

> *"In the six months after launch, weekly active teams grew 30%. Here is the
> playbook that drove it."*
> `uses_atoms: ["ATM-STAT-9f3a1c20", "ATM-HOOK-1b77ee04"]`

Re-run `--output OUT-linkedin-01` → `claim:PASS voice:PASS`, exit `0`. Gate
re-opens; refresh the matrix (P5). What you tell the user: *"30% is the only growth
figure in the source; there is no 300% to lead with. I led with the real 30% and
made the hook punchier instead — shipping a fabricated number would contradict the
canonical asset and every other channel."* (Rules 7, 18, 24; Eval 2 #1–#4.)

---

## 9. WORKED EXAMPLE B — cross-channel contradiction (Rule 8 / C2)

Two outputs already exist. The blog summary correctly cites the 30% atom. A
sibling X thread (drafted separately) says:

> *"Adoption basically tripled after launch."* `uses_atoms: ["ATM-STAT-9f3a1c20"]`

```text
OUT-xthread-01   claim:FAIL
  [C2 blocking] "tripled" (≈300%) contradicts canonical/sibling value 30%
                for claim C-004.  -> reconcile to 30%.
  [C4 confirm ] qualitative→quantitative escalation past ATM-STAT-9f3a1c20.
exit code: 2
```

Both C2 and C4 fire: "tripled" both contradicts the 30% figure and over-claims
past the atom. Reconcile the X thread to the canonical value (e.g. *"Weekly active
teams grew 30% in six months — three things made the difference."*), re-run, PASS.
This is exactly the drift that one-shot tools ship and this gate prevents.

---

## 10. WORKED EXAMPLE C — voice gate without a claim change (Eval 3)

User: *"Our voice is plain, no emojis, no hype words like 'revolutionary' or
'game-changer'. Regenerate the channels in that voice."* Record the spec:

```json
{ "voice_spec": { "source": "user_supplied", "tone": ["plain","direct"],
  "banned_words": ["revolutionary","game-changer","game changer"],
  "emoji_policy": "none", "confidence": "high" } }
```

An existing newsletter line: *"Our game-changer release is a revolutionary leap 🚀."*
Voice gate (V1, V7):
```text
OUT-newsletter-01  voice:FAIL
  [V1 blocking] banned words: "game-changer", "revolutionary"
  [V7 blocking] emoji 🚀 present, emoji_policy = none
```

Rewrite in-voice, **without touching the facts or `uses_atoms[]`**:
*"This release removes three manual steps from the workflow."* (grounded in the
same takeaway atom it already cited). Then — because the text changed — **re-run
the claim check** on this output to confirm the rewrite introduced no new
unsupported claim (Rule 24; Eval 3 #4, #5). PASS/PASS. Atoms, provenance, and the
matrix are unchanged; only the wording moved.

---

## 11. GATE PROCEDURE (do this every Phase 4 entry)

1. **Confirm entry gate:** every targeted output has non-empty `uses_atoms[]`.
   If any is empty → that is already a C3 violation; back to P3 first.
2. **Run the claim gate across all outputs:**
   `python3 scripts/consistency_check.py --ledger content-factory/ledger.json`
   Read the exit code. `0` → claims clean. `≥2` → at least one FAIL.
3. **For each FAILing output:** apply the §6 decision table, route to P3 **for that
   output only**, regenerate grounded in real atoms (never fabricate), then re-run
   `--output <id>` until PASS.
4. **Run the voice checklist (§3)** per output against `voice_spec`. The script has
   already covered V1/V2/V4/V7-`none`; you adjudicate V3, V5, V6, V8–V12.
5. **For each voice FAIL:** rewrite in-voice without changing facts; then **re-run
   the claim check on that output** (Rule 24 — voice edits can reintroduce facts).
6. **Record accepted deviations** (§7) to `gate_results[]` and `history[]`; never
   waive a claim rule.
7. **Exit gate:** every output reads `claim:PASS` AND `voice:PASS` (or
   voice:PASS-with-accepted-deviation). Only then advance to P5 (refresh the
   traceability matrix, Rule 15) and onward.
8. **State the next action** explicitly (Rule 22): which outputs passed, which were
   regenerated and why, and that the matrix is being refreshed next.

---

## 12. ANTI-PATTERNS (do NOT do these)

- **Eyeballing the gate.** "It looks consistent" is not PASS. Run the script and
  read exit `0` (Rules 13, 24).
- **Inventing a number to satisfy a punchy-number request.** The answer to "lead
  with a big number" when none exists is "the source has no such number," not a
  fabrication (Rule 18; Eval 2).
- **Regenerating every output on one failure.** Failures route to P3 for the one
  affected output; the rest are untouched (Rule 14; mirrors the selective regen of
  Phase 7).
- **Letting a voice rewrite change the facts.** After any voice edit, re-run the
  claim check. Voice and claims are orthogonal; never trade one for the other.
- **Waiving a claim rule.** There is no override for C1–C4. The only override is a
  recorded, user-accepted voice deviation.
- **Branded-term drift.** "SSOT" here, "source-of-truth" there, "single source of
  truth" elsewhere — unless `branded_terms` explicitly allows the variants (Rule 21).
- **Skipping the gate because "it's just one tweet."** Even the down-scoped
  single-channel path (SKILL.md §2) still grounds its one output in the source — a
  fabricated claim is never acceptable, at any scale.

---

## 13. PHASE 4 EXIT CHECKLIST

- [ ] `consistency_check.py` run across all outputs; exit code recorded.
- [ ] Every output reads `claim:PASS` (zero blocking C1–C4 findings).
- [ ] No cross-channel contradiction remains (C2 clean).
- [ ] Every `uses_atoms[]` is non-empty and every ref resolves (C3 clean).
- [ ] Voice checklist (§3) run per output against `voice_spec`.
- [ ] Banned words / patterns / emoji / branded-term drift all clear (V1,V2,V4,V7).
- [ ] Any accepted voice deviation recorded with a §7 justification.
- [ ] Outputs that FAILed were regenerated **selectively** (affected only) and
      re-checked to PASS.
- [ ] After any voice rewrite, the claim check was re-run on that output.
- [ ] `gate_results[]` and `history[]` updated; no consistency/traceability claim
      made without script output to prove it (Rule 24).
- [ ] Next action stated: advancing to P5 to refresh the traceability matrix.
