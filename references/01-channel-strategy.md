# 01 — Channel Strategy (Phase 1)

> **Loaded when:** You have a passing Phase 0 exit (a `content-factory/ledger.json`
> exists with a `canonical` block, a `content_hash`, and a non-empty claim/message
> map) and you are about to choose which channels this one canonical asset will feed.
> **Phase 1 governs only selection and intent.** Platform-native formatting and hard
> length limits live in `references/03-channel-format-specs.md`; atom decomposition lives
> in `references/02-atomization-model.md`. Do NOT draft outputs here — Phase 1 ends with a
> recorded `channels[]` plan in the ledger and nothing more.

The mistake commodity repurposers make is starting from the channel ("give me a LinkedIn
post") and reverse-engineering content to fill it. This skill starts from the **canonical
asset's actual content** and asks, for each candidate channel: *can the source honestly
support this format, for this audience, toward this goal?* A channel that the asset cannot
feed without fabrication MUST NOT be selected. This file is the gate that enforces that.

---

## 1. Phase 1 contract (entry → work → exit)

**Entry gate (must all be true before you begin):**

- [ ] `content-factory/ledger.json` exists and `canonical.content_hash` is populated.
- [ ] `canonical.claim_map[]` is non-empty (Phase 0 produced it).
- [ ] `canonical.thesis` is a single sentence, confirmed by the user or assumed-with-confidence.
- [ ] You have read this file AND `references/03-channel-format-specs.md` for any channel
      you intend to propose.

**Work product of this phase:** a `channels[]` array written to the ledger. Each entry is
a *decision record*, not a draft. No prose, no posts.

**Exit gate (must all be true before advancing to Phase 2):**

- [ ] At least one channel is recorded in `channels[]`.
- [ ] Each channel has: `intent`, `audience`, `hook_style`, `cta`, `link_policy`,
      `constraints_ref`, and a `supportability` verdict of `supported`.
- [ ] No channel was selected whose Section 5 supportability check returns
      `unsupported` or `needs-source` without the gap being explicitly logged to the user.
- [ ] Every channel's `intent` is one of the four canonical intents (Section 3).
- [ ] The plan is reconciled with the user: they have seen the channel list and the
      reason each was chosen or rejected.

If you cannot fill any required field for a channel, you cannot select that channel. Drop
it or downscope, and tell the user why.

---

## 2. Channel catalog

These six channels are the spec's first-class targets. Each has a one-line identity, the
canonical-asset ingredients it consumes, and a pointer to its format card. **Extensibility:**
to add a channel (e.g. Threads, Mastodon, YouTube community post, Reddit, Slack/Discord
announcement, internal changelog), copy the row shape below, define its hard constraints in
`references/03-channel-format-specs.md`, and run it through the same Section 5 gate. Never
add a channel without a format card — an output with no constraint spec cannot be gated.

| Channel | Identity in one line | Primary ingredients it consumes | Format card |
| --- | --- | --- | --- |
| `blog` | Canonical-adjacent long/medium form; the "home base" the others link to. | thesis, supporting claims, definitions, stats, takeaways, structure | `03 §blog` |
| `newsletter` | Owned-audience push; permission-based, relationship-led. | thesis, 2–4 supporting claims, one story, one CTA | `03 §newsletter` |
| `linkedin` | Professional social; single-idea, value-forward, comment-bait. | one hook + one claim/story + one takeaway + one CTA | `03 §linkedin` |
| `x_thread` | Public social; multi-tweet narrative, high-velocity, shareable. | hook + 3–7 claims/stats as beats + closing CTA | `03 §x_thread` |
| `short_video` | Spoken-script format (Shorts/Reels/TikTok); needs a narrative arc + strong open. | hook + 2–4 beats + payoff + CTA, timed | `03 §short_video` |
| `email` | 1:1 or segmented direct send (nurture/announce/cold-warm), distinct from broadcast newsletter. | one job-to-be-done claim + one proof + one ask | `03 §email` |

`blog` and `newsletter` are sometimes conflated. Keep them separate: a blog is a pull asset
(SEO/link target, indefinitely live); a newsletter is a push asset (dated, inbox, one send).
A newsletter that merely pastes the blog wastes the channel — see anti-patterns (Section 8).

---

## 3. The four canonical intents

Every channel selection MUST be tagged with exactly one **primary** intent. Intent drives
hook style, CTA, link policy, and later (Phase 6) cadence ordering. Do not let a single
channel try to do all four — that is how outputs become unfocused.

| Intent | The output's one job | Success signal | Typical channels | Default CTA family |
| --- | --- | --- | --- | --- |
| `awareness` | A cold reader learns the idea exists and why it matters. | reach, saves, shares, new followers | x_thread, short_video, linkedin | "follow / read the full piece" |
| `engagement` | A warm reader reacts, replies, or discusses. | comments, replies, DMs, quote-posts | linkedin, x_thread | "what's your take / reply with X" |
| `conversion` | A ready reader takes a measurable next step. | clicks to offer, signups, demo, purchase | email, blog (mid/late CTA) | "start / book / buy / try" |
| `nurture` | An existing relationship is deepened over time. | open rate, reply rate, retention | newsletter, email | "reply / read next / save for later" |

**Rule:** if you cannot name the one intent a channel serves, you are not ready to select
it. A channel with a muddy intent fails the exit gate.

---

## 4. Channel-selection decision table

Read your `canonical.claim_map` and `canonical` key assets, then match rows top-to-bottom.
Columns mark a channel as **R = recommended**, **O = optional/secondary**, **— = skip
unless a strong reason**. This is a starting recommendation, not an override of Section 5 —
a recommended channel that fails supportability is still dropped.

| If the asset is… / If the goal is… | blog | newsletter | linkedin | x_thread | short_video | email |
| --- | :--: | :--: | :--: | :--: | :--: | :--: |
| Long-form article / definitive guide | R | R | R | R | O | O |
| Conference talk / webinar transcript | R | O | R | R | R | O |
| Product launch / release / changelog | R | R | R | R | O | R |
| Opinion / hot take / POV essay | O | O | R | R | O | — |
| Tutorial / how-to / step sequence | R | R | O | R | R | O |
| Customer story / case study | R | R | R | O | O | R |
| Data / research / benchmark report | R | R | R | R | O | O |
| Personal narrative / lesson learned | O | R | R | R | R | — |
| **Goal: maximize reach (cold audience)** | O | — | R | R | R | — |
| **Goal: drive a specific conversion** | O | O | O | — | — | R |
| **Goal: nurture existing list** | — | R | — | — | — | R |
| **Goal: spark professional discussion** | — | — | R | R | — | — |

**Source-content prerequisites (a channel needs the ingredient or it cannot be fed):**

| Channel | Hard prerequisite from the canonical asset |
| --- | --- |
| `blog` | ≥3 supporting claims and a structure (the asset is or can become sectioned). |
| `newsletter` | A through-line thesis + at least one concrete CTA-worthy next step. |
| `linkedin` | At least one self-contained insight that stands alone in <1300 chars. |
| `x_thread` | A hook claim + ≥3 sequenceable beats (claims/stats/steps). |
| `short_video` | A **narrative arc OR a strong hook** + a payoff; pure reference lists fail this. |
| `email` | A single job-to-be-done + a credible proof point + one clear ask. |

If a prerequisite is missing, the channel goes to Section 5 as `needs-source` — you may
either drop it or tell the user what the source must add to support it. You may NOT
fabricate the missing ingredient.

---

## 5. The "Can the source support this channel?" gate

This is the heart of Phase 1 and the thing one-shot tools skip. For **each** candidate
channel, walk this checklist against the actual `canonical.claim_map` and key assets. Record
the verdict in the channel's ledger entry.

```text
SUPPORTABILITY CHECK  — run per candidate channel
─────────────────────────────────────────────────
[ ] Q1  Does the asset contain the channel's hard prerequisite (Section 4 table)?
[ ] Q2  Is there at least one atom-able claim/hook/stat that fits this format's length?
[ ] Q3  Can the chosen INTENT be honestly served by what the source actually says?
        (e.g. don't pick `conversion` if the source has no offer / next step)
[ ] Q4  Can a real CTA be grounded in the source? (no invented offers, no fake urgency)
[ ] Q5  Will this channel require NO claim, number, name, date, or quote that is
        absent from canonical? (if it would, that's fabrication → fail)
[ ] Q6  Is this channel materially different from the others chosen, or is it a
        near-duplicate that adds no reach/intent value? (avoid redundant channels)

VERDICT:
  supported     → all of Q1–Q5 pass, Q6 adds value     → SELECT
  needs-source  → Q1/Q2/Q4 fails for a fixable reason   → tell user what source must add
  unsupported   → Q3/Q5 fails (would require fabrication or wrong intent) → DROP, explain
```

**Worked verdicts (against the Section 9 sample asset):**

- `x_thread` → Q1 pass (hook + 5 beats available), Q5 pass (every stat is in canonical) →
  **supported**.
- `short_video` for a pure stat-dump source with no arc → Q1 fails (no narrative/hook) →
  **needs-source**: "Add a one-line hook or a before/after framing and this becomes viable."
- `email` with `conversion` intent on an asset with no product/offer → Q3+Q4 fail →
  **unsupported**: "The source has no offer to convert toward; an awareness-intent
  newsletter is the honest alternative."

**Hard rule:** never let channel ambition pull a claim into existence. If the user wants a
channel the source cannot feed, the correct move is to surface the gap (`needs-source`),
not to invent supporting material. This is the same honesty-over-completeness rule the
Phase 4 claim gate enforces downstream — catching it here saves a regeneration loop.

---

## 6. Per-channel intent matrix (defaults)

Use these as defaults; override per asset and record the override reason in `history[]`.
This matrix is what you fill the ledger fields from.

| Channel | Default intent | Audience temperature | Hook style (Section 7) | CTA type (Section 7) | Link policy |
| --- | --- | --- | --- | --- | --- |
| `blog` | awareness→conversion | cold→warm | curiosity-gap / problem-first | internal next-step / soft offer | canonical home; links out freely |
| `newsletter` | nurture | warm (subscribers) | personal / behind-the-scenes | read-more / reply / one offer | 1 primary link; minimal others |
| `linkedin` | engagement | warm-ish (network) | contrarian / pattern-interrupt | question / "agree?" / soft follow | **link in first comment**, not body |
| `x_thread` | awareness | cold (public) | bold claim / number / promise | follow + final-tweet link | link in **last** tweet only |
| `short_video` | awareness | cold (algorithmic) | first-3-seconds shock/promise | "follow for part 2" / verbal CTA | link in bio/caption, not spoken |
| `email` | conversion / nurture | warm-hot | benefit-led subject + curiosity | single primary button/ask | 1 dominant CTA link |

**Link policy matters.** Several platforms suppress reach for posts with outbound links in
the body (notably LinkedIn and X). The recorded `link_policy` tells Phase 3 where the link
goes; violating it is a format failure caught in Phase 4. Record it now, don't relitigate it
at draft time.

---

## 7. Hook taxonomy & CTA taxonomy

Phase 1 records *which* hook/CTA family a channel will use; Phase 3 writes the actual words
from atoms. Recording the family now constrains drafting and keeps channels distinct.

### 7.1 Hook taxonomy (`hook_style`)

| Hook family | What it does | Pattern | Example (grounded in a real claim) |
| --- | --- | --- | --- |
| `curiosity-gap` | Opens a loop the reader must close. | "The real reason X happens isn't what you think." | "Most teams blame tooling for content drift. It's actually provenance." |
| `bold-claim` | Asserts a strong, defensible position up front. | "X is dead / X is the only thing that matters." | "One-shot repurposing is why your channels contradict each other." |
| `number-led` | Leads with a concrete figure from a stat atom. | "<N><unit>, and here's what it means." | "73% of derivatives drift from the source within a month." |
| `problem-first` | Names the reader's pain in their words. | "If you've ever <painful situation>…" | "If you've updated a stat and forgotten which posts used it…" |
| `contrarian` | Inverts conventional wisdom. | "Everyone says X. They're wrong because Y." | "Everyone optimizes the post. The asset is the leverage point." |
| `story-open` | Drops into a moment (needs a `story` atom). | "Last quarter we shipped X and then…" | "We changed one number and broke four posts. Here's the fix." |
| `pattern-interrupt` | Breaks scroll with an unexpected frame. | short, punchy, line-break heavy. | "Stop repurposing. Start atomizing." |
| `promise` | States the payoff of reading. | "By the end of this you'll <benefit>." | "By the end you'll never ship a contradictory stat again." |

A hook MUST be derivable from an existing or plannable `hook`/`claim`/`stat` atom. If no
atom can ground the hook style you chose, change the style — don't manufacture a claim.

### 7.2 CTA taxonomy (`cta`)

| CTA family | Intent it serves | Pattern | When to use |
| --- | --- | --- | --- |
| `follow` | awareness | "Follow for more on X." | Cold social (x_thread, short_video, linkedin). |
| `read-more` | awareness→conversion | "Full breakdown: <link>." | Drives to the blog (the canonical home). |
| `reply-prompt` | engagement | "What's your take? / Reply with X." | linkedin, x_thread, newsletter. |
| `subscribe` | nurture | "Get these weekly: <link>." | Top of awareness funnel → owned list. |
| `soft-offer` | conversion | "If you want help with X, <ask>." | newsletter/email/blog, low pressure. |
| `direct-offer` | conversion | "Start your trial / Book a demo." | email, blog late-CTA — only if source has a real offer. |
| `share` | awareness | "Repost if this was useful." | x_thread, linkedin. |
| `none` | nurture/awareness | (no explicit ask) | Pure value posts where any ask would cheapen it. |

**A CTA must be honest.** `direct-offer` requires the canonical asset to actually contain an
offer/next step. If it does not, downgrade to `read-more`, `subscribe`, or `none`. An
invented offer is a fabrication and will fail Section 5 Q4.

---

## 8. Anti-patterns (reject these in Phase 1)

- **Channel-first thinking.** Picking "we need a TikTok" and then forcing the asset to fit.
  Start from what the source supports.
- **Copy-paste channels.** Selecting both `newsletter` and `email` (or `blog` and
  `newsletter`) when they'll carry identical content and intent. Differentiate intent or
  drop one (Section 5 Q6).
- **Intent overload.** Tagging one channel with awareness + engagement + conversion. Pick
  one primary; the rest are at best incidental.
- **Fabrication-by-ambition.** Selecting a `conversion` email when the source has no offer,
  then "needing" to invent a benefit. Forbidden — see Section 5 Q3/Q4/Q5.
- **Ignoring link policy.** Selecting LinkedIn/X with a body-link CTA. Record the
  link-in-comment / link-in-last-tweet policy now.
- **Over-channeling a thin asset.** A 200-word note does not need six channels. Match
  channel count to the asset's depth; redundant channels dilute and contradict.
- **Skipping the supportability gate** because the decision table "recommended" the
  channel. The table recommends; Section 5 decides.

---

## 9. Ledger write contract (`channels[]`)

Phase 1 mutates exactly one top-level key: `channels`. Append one object per selected
channel. Do not touch `atoms`, `outputs`, or `edges` here. Schema:

```json
{
  "channels": [
    {
      "name": "x_thread",
      "intent": "awareness",
      "audience": "cold public devs/PMMs scrolling X",
      "hook_style": "number-led",
      "cta": "read-more",
      "link_policy": "link in final tweet only",
      "constraints_ref": "references/03-channel-format-specs.md#x_thread",
      "supportability": "supported",
      "supportability_notes": "hook claim + 5 sequenceable stat/claim atoms available; all stats in canonical",
      "rationale": "asset is a data-rich guide; thread maximizes cold reach toward the blog",
      "selected_at_hash": "<canonical.content_hash at selection time>"
    }
  ]
}
```

Field rules:

| Field | Required | Constraint |
| --- | --- | --- |
| `name` | yes | Must match a catalog channel (Section 2) or a documented extension with a format card. |
| `intent` | yes | One of `awareness` \| `engagement` \| `conversion` \| `nurture`. |
| `audience` | yes | Concrete, not "everyone". Temperature implied. |
| `hook_style` | yes | One of Section 7.1 families; must be groundable in an atom. |
| `cta` | yes | One of Section 7.2 families; `direct-offer` requires a real source offer. |
| `link_policy` | yes | Explicit placement rule (body / first-comment / last-tweet / bio / single-button). |
| `constraints_ref` | yes | Anchor into `references/03-channel-format-specs.md`. |
| `supportability` | yes | `supported` (selectable) \| `needs-source` \| `unsupported`. |
| `supportability_notes` | yes | Evidence from the Section 5 check. |
| `rationale` | yes | Why this channel, one line. |
| `selected_at_hash` | yes | The `canonical.content_hash` at selection (lets Phase 7 detect strategy made against a since-changed source). |

Only `supportability: "supported"` channels proceed to Phase 2/3. `needs-source` and
`unsupported` entries MAY be recorded (so the gap is logged) but must NOT generate outputs.
Append a one-line decision to `history[]`: `"P1: selected [x_thread, blog, newsletter];
dropped short_video (needs-source: no narrative arc); reason: ..."`.

---

## 10. Worked example — channel plan for the sample article

**Sample canonical asset (abbreviated):** a ~2,000-word guide, *"Why your content drifts
across channels — and the source-of-truth fix."* Phase 0 produced a claim map whose
relevant entries are:

| claim_id | type | text (abbrev) |
| --- | --- | --- |
| C1 | thesis | Content drift comes from one-shot repurposing with no canonical source. |
| C2 | stat | 73% of channel derivatives diverge from the source within one month. |
| C3 | supporting | A canonical asset + stable atom IDs makes every post traceable. |
| C4 | supporting | Propagate-on-change regenerates only the affected derivatives. |
| C5 | story | One team changed a single stat and silently broke four live posts. |
| C6 | cta | Adopt a single-source workflow before scaling channels. |

Goal stated by user: **maximize reach to DevRel/PMM teams and drive readers to the blog.**

**Decision-table pass:** asset = "data/research report" + "long-form guide"; goal =
"maximize reach". Recommended: blog (R), newsletter (R), linkedin (R), x_thread (R),
short_video (O), email (O for this goal).

**Supportability gate results:**

| Channel | Q1 | Q3 (intent) | Q4 (CTA) | Q5 (no fabrication) | Verdict |
| --- | --- | --- | --- | --- | --- |
| blog | pass (3+ claims, structured) | awareness→conversion ok | read-more (to itself = canonical home) | pass | **supported** |
| newsletter | pass (thesis + C6 next step) | nurture ok | soft-offer/read-more ok | pass | **supported** |
| linkedin | pass (C3/C5 stand alone) | engagement ok | reply-prompt ok | pass | **supported** |
| x_thread | pass (C1 hook + C2/C3/C4/C5 beats) | awareness ok | read-more (last tweet) | pass | **supported** |
| short_video | pass (C5 gives an arc; C2 hook) | awareness ok | follow ok | pass | **supported (optional)** |
| email | Q3 fail: no real product offer; goal is reach not conversion | — | — | — | **unsupported for conversion** |

**Resulting `channels[]` (selected four core, per the primary eval):**

```json
{
  "channels": [
    { "name": "blog",       "intent": "awareness",  "audience": "DevRel/PMM searching the problem", "hook_style": "problem-first", "cta": "soft-offer",   "link_policy": "canonical home; links out freely",   "constraints_ref": "references/03-channel-format-specs.md#blog",       "supportability": "supported", "supportability_notes": "C1–C6 cover thesis+structure+CTA", "rationale": "canonical home + SEO/link target", "selected_at_hash": "<hash>" },
    { "name": "newsletter", "intent": "nurture",    "audience": "existing subscribers (warm)",       "hook_style": "story-open",   "cta": "read-more",    "link_policy": "1 primary link to blog",             "constraints_ref": "references/03-channel-format-specs.md#newsletter", "supportability": "supported", "supportability_notes": "C5 story + C6 next step", "rationale": "deepen warm list, route to blog", "selected_at_hash": "<hash>" },
    { "name": "linkedin",   "intent": "engagement", "audience": "professional network (warm-ish)",   "hook_style": "contrarian",   "cta": "reply-prompt", "link_policy": "link in first comment",              "constraints_ref": "references/03-channel-format-specs.md#linkedin",   "supportability": "supported", "supportability_notes": "C3 stands alone <1300 chars", "rationale": "spark professional discussion", "selected_at_hash": "<hash>" },
    { "name": "x_thread",   "intent": "awareness",  "audience": "cold public devs/PMMs",             "hook_style": "number-led",   "cta": "read-more",    "link_policy": "link in final tweet only",           "constraints_ref": "references/03-channel-format-specs.md#x_thread",   "supportability": "supported", "supportability_notes": "C2 hook + C1/C3/C4/C5 beats; all stats canonical", "rationale": "max cold reach → blog", "selected_at_hash": "<hash>" }
  ]
}
```

**`history[]` entry:**
`"P1: selected [blog, newsletter, linkedin, x_thread] toward reach→blog goal; short_video held as optional (supported but not in core four); email dropped (unsupported: conversion intent has no offer in source). Hashes recorded for P7."`

**Next action handed forward:** "Channel plan recorded (4 channels). Proceeding to Phase 2 —
atomization — to decompose C1–C6 into stable-ID atoms that these four channels will draw
from. No drafts written yet."

---

## 11. Phase 1 exit checklist (copy into your response)

- [ ] `channels[]` written to `content-factory/ledger.json` with ≥1 `supported` channel.
- [ ] Every selected channel has all required fields (Section 9) filled — no blanks.
- [ ] Each channel's `intent` is one of the four canonical intents.
- [ ] Each channel passed the Section 5 supportability gate (`supported`), or any
      `needs-source`/`unsupported` channel was logged and NOT selected.
- [ ] No channel requires a claim/number/name/date/quote absent from canonical.
- [ ] No two selected channels are redundant in both content and intent.
- [ ] `link_policy` recorded for every channel.
- [ ] `selected_at_hash` set to the current `canonical.content_hash` for each channel.
- [ ] A `history[]` line records what was selected, what was dropped, and why.
- [ ] The user has seen the channel list with rationale; the explicit next action is stated.

Only when every box is checked may you advance to **Phase 2 — Atomization**
(`references/02-atomization-model.md`).
