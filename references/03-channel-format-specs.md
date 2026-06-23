# Reference 03 — Channel Format Specs

> **Loaded in:** Phase 1 (Channel strategy) and Phase 3 (Channel adaptation).
> **Purpose:** the per-channel format contract. Each channel deliverable is
> rendered from atoms (never re-derived from scratch) and MUST conform to the
> hard constraints, required elements, and native best practices on that
> channel's spec card. This file supplies the constraint tables, fill-in
> templates, best-practice checklists, anti-patterns, and a single worked
> example threaded through every channel.

This reference does NOT decide *which* channels to use — that is reference 01
(channel strategy). It decides *how* each chosen channel is formatted, what
atom types feed it, and what hard limits gate it. In Phase 1 you read the
constraint tables to set per-channel `constraints_ref`; in Phase 3 you read the
spec cards + templates to produce the actual output and record `uses_atoms[]`.

---

## 0. How to use this file (the loop)

For each channel in `ledger.channels[]`:

1. Open the matching **spec card** below.
2. Pull the atom types the card lists under **Feeds from** out of `ledger.atoms[]`.
3. Fill the card's **template** using only those atoms — no new claims, numbers,
   dates, names, or quotes that are not in a cited atom (Golden Rule 7).
4. Check the output against the card's **hard constraints** (length/char limits,
   structure, link policy) and the **best-practice checklist**.
5. Avoid every listed **anti-pattern**.
6. Record `{channel, text, uses_atoms[], status:"draft"}` in `ledger.outputs[]`
   and add one `edges[]` entry per cited atom (`atom_id → output_id`).
7. Hand off to Phase 4 (`consistency_check.py`) — never mark `status:"ready"`
   until the gate returns PASS for that output.

**Provenance is mandatory.** Every output template ends with a
`uses_atoms:` line. An output with an empty `uses_atoms[]` is a provenance
violation and cannot ship (`build_traceability.py --strict` fails it).

**Adapt, do not copy.** The same atom rendered across channels must be reworded
for the platform. Identical wording across all channels is an anti-pattern
(it reads as spam and dilutes per-platform performance). The *claim* is stable;
the *expression* is platform-native.

---

## 1. Cross-channel constraint table (quick reference)

Hard limits are platform-enforced or platform-strongly-recommended ceilings.
Treat **hard cap** as a fail-the-output threshold; treat **sweet spot** as the
target range that performs.

| Channel | Hard cap | Sweet spot | Primary unit | Links | Media |
| --- | --- | --- | --- | --- | --- |
| Blog summary | none (SEO) | 600–1,200 words | words | inline OK, 1 canonical | hero + inline |
| Newsletter | none (deliverability) | 200–500 words body | words | 1 primary CTA link | 1 hero, sparse |
| LinkedIn post | 3,000 chars | 900–1,500 chars | characters | link in 1st comment or end | 1 image/doc/video |
| X/Twitter thread | 280 chars/tweet | 5–9 tweets | chars per tweet | link in last tweet only | 1 media early |
| Short-video script | 60–90 s read | 30–60 s spoken | seconds | none on-screen; bio/caption | n/a (it is the media) |
| Email (1:1 / sales) | none | 50–125 words | words | ≤1 link | none |

**Char vs word rule of thumb:** ~5–6 chars per word including the space. A
1,500-char LinkedIn post is roughly 250–280 words. A 280-char tweet is roughly
40–50 words. Count characters for X and LinkedIn (they enforce chars); count
words/seconds elsewhere.

**Spoken-word timing:** budget **~140 words per minute** for a calm narrated
short-video script and **~160 wpm** for energetic talking-head. A 45-second
script is therefore ~105–120 spoken words.

---

## 2. Atom-type → channel feed map

Which atom types typically feed which channel. Use this in Phase 3 to decide
which atoms to pull. Atom types are the eight defined in reference 02 /
SKILL.md: `claim`, `hook`, `stat`, `quote`, `story`, `definition`, `takeaway`,
`cta`.

| Atom type | Blog | Newsletter | LinkedIn | X thread | Video | Email |
| --- | :-: | :-: | :-: | :-: | :-: | :-: |
| `hook` | opener | subject + opener | line 1 | tweet 1 | sec 0–3 | subject |
| `claim` | body | body | body | tweet 2–n | beat | body |
| `stat` | proof | proof | proof | 1 per tweet | on-screen | proof |
| `quote` | pull-quote | inline | inline (own line) | own tweet | VO line | rarely |
| `story` | section | 1 short | 1 short | 1–2 tweets | A-roll arc | 1 line |
| `definition` | inline/aside | optional | optional | own tweet | lower-third | optional |
| `takeaway` | conclusion | bullets | bullet list | penultimate | closing | bullets |
| `cta` | end | the CTA | last line | last tweet | last 3 s | the ask |

**Density rule:** at most **one `stat` atom per tweet** and at most **two `stat`
atoms per LinkedIn post** — numbers stacked together stop being persuasive and
start triggering skepticism. Spread proof across the structure.

---

## 3. Spec cards

Each card: **Feeds from → Hard constraints → Required elements → Structure →
Native best practices → Link policy → Anti-patterns → Template.**

---

### 3.1 Blog summary / repost

**Feeds from:** `hook`, `claim` (most), `stat`, `quote`, `story`, `takeaway`,
`cta`. This is the highest-fidelity derivative; it can carry the most atoms.

**Hard constraints**

| Field | Limit |
| --- | --- |
| Title / `<h1>` | 1, ≤ 60 chars (SEO truncation) |
| Meta description | 140–160 chars |
| Slug | kebab-case, ≤ 5 words |
| Subheads (`<h2>`/`<h3>`) | every 150–300 words |
| Body length (summary) | 600–1,200 words |
| Canonical link | exactly 1 (`rel=canonical` to source if syndicated) |

**Required elements:** title; meta description; ≥ 2 `<h2>` subheads; an opening
hook in the first 2 sentences; at least one proof `stat` or `quote`; a closing
`takeaway`; one `cta`.

**Structure (inverted pyramid):**
1. Hook + thesis in the first paragraph (answer first; this is not a mystery).
2. 2–4 subhead sections, each one `claim` + its proof (`stat`/`quote`/`story`).
3. Conclusion: `takeaway` synthesis + `cta`.

**Native best practices**
- [ ] Thesis appears above the fold (first 100 words).
- [ ] One idea per subhead; subheads are scannable and keyword-bearing.
- [ ] Paragraphs ≤ 4 lines; use lists where the source has enumerations.
- [ ] Meta description contains the primary keyword and a benefit.
- [ ] Title is a benefit/curiosity hook, not the raw article filename.
- [ ] If syndicated from a source, set `rel=canonical` to avoid SEO dilution.
- [ ] Alt text on the hero image describes content, not "image1".

**Link policy:** inline links allowed; exactly one canonical/primary link to the
authoritative source or product; do not stuff outbound links.

**Anti-patterns**
- Burying the thesis under a 200-word warm-up.
- A wall of text with no subheads (kills scannability + SEO).
- Stacking every `stat` atom into one paragraph.
- Title that mismatches the body (clickbait → bounce).

**Template**
```markdown
title: <≤60-char benefit/curiosity title>   <!-- from hook atom -->
meta_description: <140–160 chars, primary keyword + benefit>
slug: <kebab-case-≤5-words>

# <H1 = title>

<Opening: hook atom + one-sentence thesis (claim atom).>

## <Subhead 1 — claim phrased as benefit>
<claim 1 + proof: stat/quote/story atom.>

## <Subhead 2 — claim phrased as benefit>
<claim 2 + proof.>

## What this means for you
<takeaway atom(s) synthesized.>

<cta atom as a closing sentence with the single canonical link.>

<!-- uses_atoms: [ATM-HOOK-…, ATM-CLAIM-…, ATM-STAT-…, ATM-TAKE-…, ATM-CTA-…] -->
```

---

### 3.2 Newsletter

**Feeds from:** `hook` (subject + opener), `claim`, `stat`, `takeaway`, `cta`.
One `story` max; keep it tighter than the blog.

**Hard constraints**

| Field | Limit |
| --- | --- |
| Subject line | ≤ 50 chars (mobile inbox truncates ~40) |
| Preview / preheader text | 40–90 chars (do NOT leave empty) |
| Body length | 200–500 words |
| Primary CTA | exactly 1 button/link |
| Sections | 1–3 |
| Hero image | 0–1 (deliverability: text-to-image ratio stays high) |

**Required elements:** subject; preheader; greeting/opener (hook); body
delivering the core `claim` + one proof; a scannable `takeaway` block (bullets);
exactly one `cta`; an unsubscribe-respecting tone (no false urgency).

**Structure:**
1. Subject (hook, ≤ 50 chars) + preheader (extends/contrasts the subject).
2. One-line opener that earns the open.
3. Body: the single main idea (one `claim` + one proof). One idea per send.
4. 2–4 bullet `takeaway`s.
5. One CTA, one link.

**Native best practices**
- [ ] Subject and preheader are different sentences (preheader is not a repeat).
- [ ] First line works as the preview even if the image fails to load.
- [ ] One CTA, one job — multiple CTAs split attention and lower click-through.
- [ ] Text-heavy, image-light → better deliverability and dark-mode rendering.
- [ ] Personal "I/we → you" voice; newsletters are a 1:1 relationship at scale.
- [ ] No "Hi {first_name}" merge-tag fallbacks left raw — set a default.
- [ ] Keep it skimmable: short paragraphs, bolded key phrase per section.

**Link policy:** one primary CTA link. Secondary links (≤ 2) allowed only in a
clearly separated "more reading" footer.

**Anti-patterns**
- Empty preheader (the inbox shows raw HTML/"View in browser").
- Three competing CTAs.
- Reusing the blog title verbatim as the subject (different medium, different
  hook discipline).
- A 900-word essay — that is a blog, not a newsletter.

**Template**
```text
SUBJECT (≤50): <hook atom, compressed>
PREHEADER (40–90): <complementary tease, not a repeat>

Hi there,

<One-line opener (hook), earns the open.>

<Body: claim atom in plain language + ONE proof (stat/quote/story).>

Quick takeaways:
- <takeaway atom 1>
- <takeaway atom 2>
- <takeaway atom 3>

<cta atom as a single sentence.>
[Primary CTA button → single link]

— <signature>

uses_atoms: [ATM-HOOK-…, ATM-CLAIM-…, ATM-STAT-…, ATM-TAKE-…, ATM-CTA-…]
```

---

### 3.3 LinkedIn post

**Feeds from:** `hook`, one or two `claim`, ≤ 2 `stat`, optional `quote`, one
`story` works very well, `takeaway` (as a list), `cta`.

**Hard constraints**

| Field | Limit |
| --- | --- |
| Total length | ≤ 3,000 chars (hard cap) |
| Sweet spot | 900–1,500 chars |
| "See more" fold | ~140 chars on mobile / ~210 desktop |
| Hashtags | 3–5, end of post |
| Media | 1 (image, native doc/carousel, or native video) |
| Hard `stat` count | ≤ 2 |

**Required elements:** a hook in the first line (above the "see more" fold); 1–2
line "paragraphs" with blank lines between (LinkedIn collapses double spacing
poorly otherwise); a single core idea; a `cta` (comment prompt or link); 3–5
relevant hashtags.

**Structure (line-break-driven):**
1. **Line 1 = the hook** (it must work alone — everything else is hidden behind
   "see more"). One sentence, high tension or specificity.
2. Blank line.
3. 2–5 short "paragraphs" (1–2 sentences each), each its own line block,
   carrying one `claim` + proof or one `story` beat.
4. A `takeaway` list (line per item, em dash or arrow prefix).
5. `cta` (ask a question to drive comments, OR point to link in first comment).
6. 3–5 hashtags.

**Native best practices**
- [ ] Front-load the hook; assume the reader only sees the first line.
- [ ] Use single-sentence lines and whitespace — dense blocks die in the feed.
- [ ] Put the outbound link in the **first comment** (or end), not mid-body —
      in-body links suppress reach. State this as the chosen `link_policy`.
- [ ] End on a question to invite comments (engagement compounds reach).
- [ ] Native media (carousel/doc/video) outperforms a bare link preview.
- [ ] No more than 5 hashtags; mix 1 broad + 2–3 niche.

**Link policy:** prefer "link in first comment"; if the link is essential to the
body, accept reduced reach and place it once at the end. Never multiple links.

**Anti-patterns**
- A hook hidden on line 3 (it is below the fold; nobody expands).
- One giant paragraph.
- Outbound link in the second sentence (reach throttle).
- Stacking 4 stats in a row (skeptic trigger; cap at 2).
- Copy-pasting the X thread (different rhythm and length norms).

**Template**
```text
<HOOK atom — one punchy line. Must stand alone above the fold.>

<claim 1, 1–2 sentences.>

<proof: one stat OR quote OR story beat.>

<claim 2 / story beat, 1–2 sentences.>

What I'd take away:
→ <takeaway 1>
→ <takeaway 2>
→ <takeaway 3>

<cta — a question that invites comments, or "link in first comment".>

#tag1 #tag2 #tag3

uses_atoms: [ATM-HOOK-…, ATM-CLAIM-…, ATM-STAT-…, ATM-STORY-…, ATM-TAKE-…, ATM-CTA-…]
```

---

### 3.4 X / Twitter thread

**Feeds from:** `hook` (tweet 1), `claim` (1 per tweet), `stat` (≤ 1 per tweet),
`quote` (own tweet), `definition` (own tweet), `takeaway` (penultimate), `cta`
(last tweet).

**Hard constraints**

| Field | Limit |
| --- | --- |
| Chars per tweet | ≤ 280 (hard) |
| Thread length | 5–9 tweets (sweet spot) |
| Hook tweet | must not need the thread to make sense |
| Links | last tweet only |
| Media | 1 strong image/GIF, placed early (tweet 1 or 2) |
| One idea per tweet | yes — never two claims in one tweet |

**Required elements:** a standalone hook tweet; explicit numbering convention
(see below); one idea per tweet; a payoff/takeaway tweet; a final tweet with the
single link + the ask.

**Numbering convention (pick one, be consistent across the thread):**
- `1/`, `2/`, … `n/` (classic; readers know the length when you use `1/9`).
- `🧵` only on tweet 1, no per-tweet numbers (cleaner, modern).
- Default for this skill: **`k/n` on every tweet** (e.g. `1/7`) — it sets
  length expectations and survives out-of-order rendering.

**Structure:**
- **Tweet 1 (hook):** the single most arresting `hook`/`claim`. Promises the
  payoff. Must read well even if nobody taps "Show thread".
- **Tweets 2…n-2 (body):** one `claim` per tweet, each with at most one `stat`
  or one `quote` as proof. One idea per tweet.
- **Tweet n-1 (payoff):** the `takeaway` — the synthesized "so what".
- **Tweet n (CTA):** recap line + single link + the `cta` ask
  (follow / reply / read full piece).

**Native best practices**
- [ ] Tweet 1 stands alone (it is the only one most people see).
- [ ] Exactly one idea per tweet; if a tweet has two ideas, split it.
- [ ] Keep each tweet ≤ 280 chars *including* the `k/n` marker and any link.
- [ ] Links only in the last tweet (in-body links suppress reach on X).
- [ ] Put media on tweet 1 or 2 to win the scroll.
- [ ] Numbers get their own tweet for emphasis; never stack stats.
- [ ] No hashtag soup — 0–1 hashtag total on X reads as native.

**Link policy:** link in the **last tweet only**. A link in the hook tweet
throttles the whole thread's reach.

**Anti-patterns**
- Two claims crammed into one tweet (reader loses the thread of argument).
- A link in tweet 1.
- A hook that requires the rest of the thread to parse.
- Exceeding 280 (the tweet silently fails to post / gets truncated).
- A thread longer than ~9 tweets for a single canonical asset (drop-off).

**Template**
```text
1/7  <HOOK atom — standalone, promises payoff. ≤280 incl. "1/7".>
[attach 1 image/GIF]

2/7  <claim 1, one idea, ≤280.>

3/7  <claim 2 + one stat as proof, ≤280.>

4/7  <quote atom, attributed, ≤280.>

5/7  <claim 3 / definition, ≤280.>

6/7  <takeaway atom — the "so what", ≤280.>

7/7  <cta atom + single link, ≤280.>

uses_atoms: [ATM-HOOK-…, ATM-CLAIM-…, ATM-STAT-…, ATM-QUOTE-…, ATM-TAKE-…, ATM-CTA-…]
```

---

### 3.5 Short-video script (Reel / Short / TikTok)

**Feeds from:** `hook` (sec 0–3), `claim` (beats), `stat` (on-screen text),
`story` (A-roll arc), `takeaway` (close), `cta` (last 3 s).

**Hard constraints**

| Field | Limit |
| --- | --- |
| Spoken duration | 30–60 s (hard ceiling ~90 s) |
| Hook window | first 3 seconds (decides retention) |
| Spoken words | ~140 wpm narrated / ~160 wpm energetic |
| 45-second budget | ~105–120 spoken words |
| On-screen text | every key `stat`/`claim` mirrored as a caption |
| CTA | last 3 seconds, one ask |

**Required elements:** a hook in the first 3 seconds; explicit beat timing
markers (`[0:00–0:03]`); voice-over (VO) lines; on-screen text cues for every
number; a B-roll/visual note per beat; a single closing `cta`; caption +
on-screen captions (accessibility + sound-off viewing).

**Structure (beat sheet):**
| Time | Beat | Source atom | Note |
| --- | --- | --- | --- |
| 0:00–0:03 | Hook | `hook` | Pattern interrupt; state the payoff. |
| 0:03–0:10 | Setup | `claim` | The problem / context in one line. |
| 0:10–0:35 | Proof | `claim`+`stat`+`story` | 2–3 beats, each ≤ 8 s. |
| 0:35–0:50 | Payoff | `takeaway` | The "so what". |
| 0:50–0:60 | CTA | `cta` | One ask + handle. |

**Native best practices**
- [ ] Hook in the first 3 seconds — no logo intro, no "hey guys".
- [ ] One beat per visual; cut every 3–8 seconds to hold attention.
- [ ] Every number spoken is ALSO shown on-screen (recall + sound-off).
- [ ] Burn-in captions for the full VO (most viewers watch muted).
- [ ] Vertical 9:16 framing; keep critical text out of the UI safe zones.
- [ ] CTA is verbal + on-screen in the last 3 seconds, single ask.
- [ ] Read the script aloud against a timer before shipping — trim to fit.

**Link policy:** no clickable on-screen links; direct viewers to the bio/caption
link verbally in the CTA. The caption may carry the single link.

**Anti-patterns**
- A slow intro that wastes the 3-second hook window.
- Cramming the full article — pick ONE claim + ONE proof.
- Numbers spoken but never shown (lost on muted viewers).
- No captions (excludes deaf/HoH viewers and the silent majority).
- Over-budget scripts that get rushed/clipped at the end (CTA lost).

**Template**
```text
TITLE: <working title>
DURATION TARGET: 45s  (~110 spoken words)

[0:00–0:03] HOOK
  VO: "<hook atom, compressed to ~8 words>"
  ON-SCREEN: <hook as bold caption>
  B-ROLL: <pattern-interrupt visual>

[0:03–0:10] SETUP
  VO: "<claim 1 — the problem>"
  ON-SCREEN: <key phrase>
  B-ROLL: <visual>

[0:10–0:35] PROOF (2–3 beats, ≤8s each)
  VO: "<claim 2 + stat>"
  ON-SCREEN: <THE NUMBER, large>
  B-ROLL: <visual>

[0:35–0:50] PAYOFF
  VO: "<takeaway atom>"
  ON-SCREEN: <takeaway phrase>

[0:50–0:60] CTA
  VO: "<cta atom — one ask>"
  ON-SCREEN: <@handle / "link in bio">

CAPTION (post): <1–2 lines + single link + 3 hashtags>

uses_atoms: [ATM-HOOK-…, ATM-CLAIM-…, ATM-STAT-…, ATM-TAKE-…, ATM-CTA-…]
```

---

### 3.6 Email (1:1 / outreach / sales)

**Feeds from:** `hook` (subject), one `claim`, ≤ 1 `stat`, `takeaway`, `cta`.
Deliberately minimal — this is the leanest derivative.

**Hard constraints**

| Field | Limit |
| --- | --- |
| Subject | ≤ 50 chars (≤ 40 for mobile-safe) |
| Body | 50–125 words |
| Paragraphs | 2–3, ≤ 3 lines each |
| CTA | exactly 1, one verb |
| Links | ≤ 1 |

**Required elements:** a specific subject (not the blog title); a one-line
relevance opener; the single core `claim` in plain language; one `cta` framed as
a low-friction ask; a sign-off.

**Structure:**
1. Subject (specific, ≤ 50 chars).
2. One-line "why I'm writing you specifically" opener.
3. The core idea in 1–2 sentences (one `claim` + at most one `stat`).
4. A single, low-friction `cta` (a yes/no question converts best).
5. Sign-off.

**Native best practices**
- [ ] Subject is specific and lowercase-casual converts better than ALL-CAPS.
- [ ] First line is relevance, not "I hope this email finds you well".
- [ ] One ask. A single, easy-to-answer CTA outperforms a menu.
- [ ] Plain text feel; minimal/zero formatting and zero images for 1:1.
- [ ] Short enough to read on a phone lock-screen preview.
- [ ] No tracking-heavy footers for cold 1:1 outreach (deliverability).

**Link policy:** at most one link, and only if it lowers friction; cold 1:1
emails often convert better with zero links and a reply-based CTA.

**Anti-patterns**
- A newsletter-length essay in a 1:1 email.
- Multiple asks ("reply, and also book a call, and also read this").
- Generic opener with no personalization.
- Reusing the blog meta description as the email body.

**Template**
```text
SUBJECT (≤50): <specific hook for THIS recipient>

Hi <name>,

<One line of specific relevance — why them, why now.>

<Core claim in plain language + at most one stat.>

<cta — single low-friction yes/no ask.>

<sign-off>

uses_atoms: [ATM-HOOK-…, ATM-CLAIM-…, ATM-STAT-…, ATM-CTA-…]
```

---

## 4. The `outputs[]` write contract (Phase 3)

When a card is filled, write to the ledger:

```json
{
  "channel": "linkedin",
  "text": "<the rendered output, exactly as it will publish>",
  "uses_atoms": ["ATM-HOOK-3f8a1c2b", "ATM-CLAIM-9d44e017", "ATM-STAT-1aa2bb90"],
  "constraints_ref": "03#3.3",
  "status": "draft"
}
```

And one `edges[]` entry per cited atom:

```json
{ "atom_id": "ATM-STAT-1aa2bb90", "output_id": "OUT-linkedin-001" }
```

Rules:
- `uses_atoms[]` MUST be non-empty (Golden Rule 6).
- Every ID in `uses_atoms[]` MUST exist in `ledger.atoms[]` (else
  `consistency_check.py` fails the output).
- `status` is `draft` until Phase 4 returns PASS, then `ready`.
- `constraints_ref` points back to the spec-card section used (audit trail).
- Do not include an atom ID you did not actually render text from — a phantom
  citation is a traceability lie (Golden Rule 24).

---

## 5. Decision table — output too long / over the hard cap

| Situation | Do this |
| --- | --- |
| LinkedIn draft > 3,000 chars | Cut to one core claim + one proof; move the rest to a second post or the blog. Never truncate mid-thought. |
| Tweet > 280 chars | Split into two tweets (one idea each) and renumber `k/n`. |
| Thread > 9 tweets | The source is too rich for one thread; split into two threads or promote to blog. |
| Video script > 60 s on the timer | Cut a proof beat, not the hook or CTA. Drop secondary claims first. |
| Newsletter > 500 words | One idea per send — split into two newsletter editions, sequence in Phase 6. |
| Email > 125 words | This is the wrong channel for the content; it likely wants the newsletter. |

**Never** solve a length problem by inventing a shorter but unsupported claim,
and **never** drop a *canonical* claim silently (Golden Rule 20) — if a claim
will not fit any chosen channel, flag it as uncovered for Phase 5.

---

## 6. Worked example

**Canonical asset (abbreviated):** a ~2,000-word article, *"Why your CI is slow
and the one fix that cut our build time"*. The relevant atoms produced in
Phase 2 (reference 02):

| Atom ID | Type | Text (snippet) |
| --- | --- | --- |
| `ATM-HOOK-3f8a1c2b` | hook | "Your CI is slow because it rebuilds what never changed." |
| `ATM-CLAIM-9d44e017` | claim | "Most CI pipelines re-run the full test suite on every commit, even when only docs changed." |
| `ATM-CLAIM-7c0fd5e1` | claim | "Path-based test selection runs only the tests affected by the diff." |
| `ATM-STAT-1aa2bb90` | stat | "Build time dropped from 22 minutes to 6 minutes." |
| `ATM-STAT-5e9b3c7d` | stat | "CI compute cost fell 64%." |
| `ATM-STORY-2bd4af66` | story | "Our team waited on 22-minute builds 40 times a day before the change." |
| `ATM-TAKE-8f1c0a93` | takeaway | "Selective test execution is the highest-leverage CI fix for most teams." |
| `ATM-CTA-44a7e210` | cta | "Read the full breakdown and the config we used." |

> Every claim/number below traces to one of these atoms. No new numbers are
> introduced. The same atoms are reworded per channel (adapt, not copy).

### 6.1 Blog summary (excerpt)
```markdown
title: The one CI fix that cut our build time from 22 to 6 minutes
meta_description: Most CI pipelines re-run every test on every commit. Path-based
test selection cut our build time 73% and compute cost 64%. Here's how.
slug: ci-test-selection-fix

# The one CI fix that cut our build time from 22 to 6 minutes

Your CI is slow because it rebuilds what never changed. Most pipelines re-run the
full test suite on every commit — even when only the docs changed.

## Run only the tests the diff touched
Path-based test selection runs only the tests affected by the change. For us,
build time dropped from 22 minutes to 6.

## The cost side
Selective execution also cut our CI compute cost by 64%.

## What this means for you
Selective test execution is the highest-leverage CI fix for most teams.

Read the full breakdown and the config we used → [link]

<!-- uses_atoms: [ATM-HOOK-3f8a1c2b, ATM-CLAIM-9d44e017, ATM-CLAIM-7c0fd5e1,
     ATM-STAT-1aa2bb90, ATM-STAT-5e9b3c7d, ATM-TAKE-8f1c0a93, ATM-CTA-44a7e210] -->
```

### 6.2 Newsletter (excerpt)
```text
SUBJECT (≤50): We cut our CI build time 73%
PREHEADER: One config change, 22 min → 6 min. The exact setup inside.

Hi there,

Your CI is probably slow for one boring reason: it re-runs every test on every
commit, even when only the docs changed.

We switched to path-based test selection — running only the tests the diff
touches. Build time went from 22 minutes to 6.

Quick takeaways:
- Full-suite-on-every-commit is the default, and it's wasteful.
- Path-based selection runs only affected tests.
- It's the highest-leverage CI fix for most teams.

Read the full breakdown and the config we used.
[Read the breakdown → link]

— The team

uses_atoms: [ATM-HOOK-3f8a1c2b, ATM-CLAIM-9d44e017, ATM-CLAIM-7c0fd5e1,
ATM-STAT-1aa2bb90, ATM-TAKE-8f1c0a93, ATM-CTA-44a7e210]
```

### 6.3 LinkedIn post (excerpt)
```text
Your CI is slow because it rebuilds what never changed.

Most pipelines re-run the full test suite on every commit — even when only the
docs changed.

We switched to path-based test selection: run only the tests the diff touches.

Build time dropped from 22 minutes to 6.

What I'd take away:
→ Full-suite-on-every-commit is the silent tax on your team.
→ Selective execution is the highest-leverage CI fix for most teams.

What's your current build time? (Config + full write-up in the first comment.)

#cicd #devex #engineering

uses_atoms: [ATM-HOOK-3f8a1c2b, ATM-CLAIM-9d44e017, ATM-CLAIM-7c0fd5e1,
ATM-STAT-1aa2bb90, ATM-TAKE-8f1c0a93, ATM-CTA-44a7e210]
```
Note: exactly one `stat` atom used (`ATM-STAT-1aa2bb90`); the 64% cost stat is
held back to respect the ≤ 2-stat rule and avoid number-stacking. Link policy =
first comment.

### 6.4 X thread (excerpt)
```text
1/6  Your CI is slow because it rebuilds what never changed.
     We cut our build time from 22 minutes to 6. Here's the one fix. 🧵
[attach build-time chart]

2/6  Most pipelines re-run the FULL test suite on every commit —
     even when only the docs changed.

3/6  The fix: path-based test selection.
     Run only the tests the diff actually touches.

4/6  Result: build time 22 min → 6 min.

5/6  Bonus: CI compute cost fell 64%.

6/6  Selective test execution is the highest-leverage CI fix for most teams.
     Full breakdown + the exact config → [link]

uses_atoms: [ATM-HOOK-3f8a1c2b, ATM-CLAIM-9d44e017, ATM-CLAIM-7c0fd5e1,
ATM-STAT-1aa2bb90, ATM-STAT-5e9b3c7d, ATM-TAKE-8f1c0a93, ATM-CTA-44a7e210]
```
Note: one idea per tweet; one stat per tweet (the 22→6 stat and the 64% stat are
on separate tweets, 4/6 and 5/6); link only in 6/6.

### 6.5 Why these four pass the Phase 4 gate
- Every number (22, 6, 64%) appears in a cited atom (`ATM-STAT-1aa2bb90`,
  `ATM-STAT-5e9b3c7d`). No unsupported numbers → no `consistency_check.py` FAIL.
- No two channels contradict (all say 22→6 and 64%; the "73%" in the blog title
  and newsletter subject is the same reduction expressed as a percentage of 22 —
  it is derived arithmetic from the same stat atom; if `consistency_check.py`
  cannot derive it, add a derived-stat atom in Phase 2 rather than asserting it
  raw, so it has a citable source).
- Wording is adapted per channel, never copy-pasted.
- Every output's `uses_atoms[]` is non-empty and every ID exists → traceability
  matrix (Phase 5) shows full provenance, zero orphan outputs.

> **Practitioner note on derived numbers:** the "73%" example is the classic
> place a channel quietly drifts from source. The discipline: any number that
> does not appear verbatim in an atom (including computed reductions/percentages)
> must be backed by a *derived-stat atom* created in Phase 2, or it is treated as
> an unsupported claim and FAILS the gate. Do the arithmetic once, in an atom —
> never re-derive it ad hoc in a channel.

---

## 7. Card-completion checklist (run before handoff to Phase 4)

For EACH output:
- [ ] Within the channel's hard cap (chars/words/seconds).
- [ ] Hook is present and in the right position (line 1 / tweet 1 / first 3 s).
- [ ] Required structural elements present (subheads / subject+preheader /
      numbering / beat timings / single CTA).
- [ ] At most the allowed `stat` density (1/tweet, ≤ 2 LinkedIn).
- [ ] Link policy honored (count + placement).
- [ ] No claim, number, date, name, or quote that is not in a cited atom.
- [ ] Wording adapted, not copy-pasted from another channel.
- [ ] `uses_atoms[]` non-empty; every ID exists in `ledger.atoms[]`.
- [ ] `edges[]` written (one per cited atom); `status:"draft"`.
- [ ] No anti-pattern from the card present.

When all boxes are checked for all outputs, advance to Phase 4 and run
`consistency_check.py`. Do not mark any output `ready` before the gate PASSes.
