# 06 — Cadence & Sequencing (Phase 6, plan only)

> **Loaded when:** you have reached **Phase 6** of the lifecycle. P5 (Traceability
> Matrix) must be complete — every output traces to ≥1 atom and `traceability.md`
> exists. This reference turns a set of gate-passed, traceable channel outputs
> into a **cross-channel cadence/sequence plan**: what publishes, in what order,
> at what relative time, gated by what dependencies.
>
> **PLAN ONLY.** This phase never posts, never schedules against a platform API,
> never asks for or stores platform credentials, and never emits absolute
> wall-clock timestamps tied to a real calendar unless the user explicitly
> anchors a date. Timing is **relative** (T0, T+1d, …). The output is a document
> the human (or their existing scheduler) executes. See §8 for the mandatory
> disclaimer that must appear verbatim-equivalent in every cadence artifact.

---

## 0. Purpose, inputs, outputs

**Purpose.** Decide the *publishing order* and *spacing* of the channel outputs so
the content set reinforces itself (teaser builds demand for the pillar; pillar
feeds the atomized derivatives; follow-ups re-surface the pillar to late arrivers)
instead of dumping everything at once and cannibalizing reach.

**Inputs (read from `content-factory/ledger.json`):**

| Field | Used for |
| --- | --- |
| `outputs[]` (`{channel, text, uses_atoms[], status}`) | the units to sequence; only `status: "pass"` outputs are schedulable |
| `channels[]` (`{name, intent, link_policy, …}`) | per-channel intent (awareness/engagement/conversion/nurture) drives ordering and cadence norms |
| `edges[]` / traceability matrix | **dependency inference** — an output that links to another output's URL must publish after it |
| `canonical.thesis` | the "main" the teaser teases and the follow-ups re-surface |
| `gate_results[]` (P4) | confirmation each output is PASS before it enters a plan |

**Output (written to `ledger.json` under the `cadence` key, plus an optional
`content-factory/cadence.md` human artifact):**

```json
"cadence": {
  "pattern": "teaser-main-followup",
  "anchor": "relative",
  "disclaimer": "PLAN ONLY — nothing was posted, scheduled, or sent. No platform credentials were used or requested.",
  "steps": [
    {
      "step": 1,
      "output_ref": "OUT-x-thread",
      "channel": "x_thread",
      "role": "teaser",
      "relative_time": "T0",
      "window": "morning",
      "depends_on": [],
      "notes": "Hook-only teaser; promises the full breakdown. No link yet (pillar not live)."
    }
  ]
}
```

**Hard exit gate for Phase 6 (all must hold before advancing / declaring done):**

1. A `cadence` object exists in the ledger with a non-empty `steps[]`.
2. Every `pass`-status output appears in exactly one step (no output silently dropped; no duplicate steps for the same output_ref).
3. Every step has `relative_time` and `depends_on` (possibly empty `[]`).
4. No step's `relative_time` is earlier than any step it `depends_on`.
5. No dependency cycle exists (see §4 cycle check).
6. The mandatory no-posting disclaimer (§8) is present in `cadence.disclaimer` and in the human artifact.
7. `pattern` and `anchor` are set; `anchor` is `relative` unless the user explicitly supplied a calendar anchor date.

---

## 1. Sequencing patterns (pick one; combine only with reason)

A *pattern* is the high-level shape of the campaign. Choose by the dominant
channel intent and the asset's nature, using the decision table in §2.

### 1.1 Teaser → Main → Follow-up (default)

The reference pattern. A short, high-frequency channel **teases** before the
pillar; the **main** publishes the canonical-heavy long-form; **follow-ups** mine
remaining atoms to re-surface the pillar to people who missed it.

```text
T0          T+0..2h        T+1d            T+3d              T+7d
TEASER  →   MAIN       →   AMPLIFY     →   FOLLOW-UP     →   EVERGREEN RESURFACE
X teaser    Blog (pillar)  LinkedIn post   X thread (deep)   Newsletter recap
(no link)   Newsletter     (links blog)    (links blog)      (links blog)
```

- **Teaser** = 1 channel, hook atom only, *no link* (pillar isn't live yet).
- **Main** = the pillar long-form (blog) + the primary push (newsletter) — the
  canonical home everything else will link to.
- **Amplify / Follow-up** = derivatives that *link back* to the pillar, spaced so
  each gets its own attention window.

**Use when:** there is a clear long-form "pillar" output (blog/newsletter) and the
goal mixes awareness + conversion. This is the safe default for an article →
multi-channel job.

### 1.2 Pillar-then-derivatives (simultaneous pillar, staggered atoms)

Publish the pillar first, then drip every derivative off it on a spacing cadence.
No teaser. Faster to "live," lower orchestration.

```text
T0              T+1d        T+2d          T+4d         T+6d
PILLAR (blog)   LinkedIn    X thread      Newsletter   Short-video script
```

**Use when:** the user wants the source live immediately (e.g. an announcement,
a launch, a time-sensitive PR) and the teaser/demand-building step is not worth
the delay.

### 1.3 Drip / evergreen (no hard pillar dependency)

Each output stands alone and is spaced over a longer horizon to maximize
individual reach; cross-links are optional. Used for evergreen educational atoms.

```text
T0      T+3d     T+7d     T+14d    T+21d
Out A   Out B    Out C    Out D    Out E   (order by intent priority, not dependency)
```

**Use when:** outputs do not depend on each other (no "links to the blog"
relationship), the topic is evergreen, and the user wants a low-frequency,
sustainable posting rhythm rather than a campaign burst.

### 1.4 Burst / launch-day (everything in a tight window)

All outputs ship inside one day around a moment (launch, event, embargo lift).
Highest risk of self-cannibalization; only justified by a real moment.

```text
T0 09:00   T0 09:15      T0 10:00     T0 13:00      T0 16:00
Blog       Newsletter    LinkedIn     X thread      Short-video
(links order still enforced: anything that links the blog comes after the blog)
```

**Use when:** there is a genuine synchronized moment and reach concentration is
the goal. Otherwise prefer 1.1 or 1.2 — bursts waste the long tail.

---

## 2. Pattern-selection decision table

Read top to bottom; first matching row wins. "Pillar?" = does a long-form
canonical-heavy output (blog or newsletter carrying the full thesis) exist among
the gate-passed outputs?

| Dominant intent (`channels[].intent`) | Pillar exists? | Time-sensitive moment? | Outputs interlinked (link_policy → other output)? | → Pattern |
| --- | --- | --- | --- | --- |
| awareness + conversion mix | yes | no | yes | **Teaser→Main→Follow-up** (1.1) |
| any | yes | **yes** (launch/PR/embargo) | yes | **Burst** (1.4) if reach concentration is wanted, else **Pillar-then-derivatives** (1.2) |
| conversion-led | yes | mild | yes | **Pillar-then-derivatives** (1.2) |
| nurture / education | no clear pillar | no | no | **Drip / evergreen** (1.3) |
| engagement-led, short channels only (X + LinkedIn, no blog) | no | no | no | **Drip** (1.3), order by per-channel intent priority |
| single output only | n/a | n/a | n/a | **No cadence needed** — emit a one-line plan, skip pattern machinery |

**Down-scope rule:** if there is exactly one schedulable output, do NOT
manufacture a multi-step campaign. Record a single-step `cadence` with
`pattern: "single"` and the disclaimer, and move on. (This mirrors the SKILL.md
single-channel down-scope rule.)

---

## 3. Relative-timing model

Timing is **relative and unitless-where-possible**, expressed as day-offsets from
an unspecified anchor T0. The human anchors T0 to a real date at execution time.

### 3.1 Notation

| Token | Meaning |
| --- | --- |
| `T0` | the campaign start (first publish). Never a real timestamp unless the user anchors it. |
| `T+Nd` | N days after T0 (`T+1d`, `T+3d`, `T+7d`). |
| `T+Nh` | N hours after T0 — use only inside a single day (e.g. teaser then main 2h later). |
| `window` | a coarse time-of-day hint: `morning` \| `midday` \| `afternoon` \| `evening`. Optional, advisory only. |
| `anchor` | `relative` (default) or `calendar:<YYYY-MM-DD>` only if the user explicitly supplies a date. |

**Never** emit specific clock times (e.g. "9:07 AM PST") — that implies scheduling
precision this skill does not own. `window` is the maximum granularity within a
day; cross-day spacing uses `T+Nd`.

### 3.2 Per-channel cadence norms (advisory defaults; user overrides win)

These are spacing/frequency conventions, not laws. They inform the default
offsets; record any user-stated cadence in `channels[]` and prefer it.

| Channel | Typical role | Default offset from pillar | Notes |
| --- | --- | --- | --- |
| Blog (pillar) | Main | `T0` or `T+0..2h` after teaser | The canonical home; most other outputs link to it. |
| Newsletter | Main / primary push | same day as blog, after blog is live | One send; do not re-send the same issue. Links the blog. |
| LinkedIn post | Amplify | `T+1d` | Give the pillar a day; LinkedIn rewards standalone value + one link. |
| X/Twitter thread | Teaser **and/or** deep-dive | teaser `T0`; deep-dive `T+2..3d` | A teaser thread can precede the pillar (no link); the deep thread links it after. |
| Short-video script | Amplify / evergreen | `T+3..5d` | Production lead time assumed; treat as a later beat. |
| Email (1:1 / drip) | Nurture | `T+5..7d` or campaign-tail | Re-surface to a warm list after the public push. |

**Spacing guardrails:**

- Do not place two *same-channel* outputs closer than 24h apart by default.
- Do not stack more than 2 outputs in the same `window` of the same day (burst
  pattern 1.4 may relax this only with an explicit moment justification noted in
  `notes`).
- Total default campaign horizon for a 4–6 output set: ~7 days. Compress for
  bursts; extend for drip.

---

## 4. Dependency rules (the part that must be deterministic)

Dependencies, not vibes, fix the *order*. Timing then spreads the ordered set.

### 4.1 How a dependency is established

A step `B` `depends_on` step `A` if **any** of these hold:

1. **Link dependency.** B's text (or `channels[].link_policy`) references A's
   published URL — e.g. "full breakdown on the blog →". B cannot go live before A
   exists. *This is inferable from the traceability/edges + the output text: if an
   output's link target is another output, add the dependency automatically.*
2. **Narrative dependency.** B is the *follow-up* in a teaser→main→follow-up arc
   and A is its teaser/main (role ordering: `teaser` < `main` < `amplify`/`follow-up` < `evergreen`).
3. **Asset dependency.** B requires an artifact A produces (e.g. a video that
   embeds the blog's diagram). Record in `notes`.
4. **User-stated dependency.** The user said "X must go out before Y." Always
   honored; record the source in `notes`.

### 4.2 Ordering constraints

- A teaser (`role: teaser`) with no link MUST precede the `main` it teases.
- Any output that links another output MUST have `relative_time` ≥ the target's
  `relative_time` (and strictly after if same-day, via a later `window` or `T+Nh`).
- The pillar (`main`) is published before anything that links to it.
- A follow-up that re-surfaces the pillar publishes after the pillar.

### 4.3 Cycle check (deterministic; run before declaring the plan done)

Treat `depends_on` as a directed graph (step → its dependencies). Run a
topological sort:

1. Build the graph from `steps[].depends_on`.
2. Repeatedly remove any node with no outstanding dependencies.
3. If nodes remain when none can be removed → **cycle** → FAIL the exit gate;
   report the cycle (e.g. `OUT-blog → OUT-newsletter → OUT-blog`) and fix by
   removing the offending edge or re-deciding roles.

A valid plan is a DAG. After topo-sort, assign `relative_time` so each node's time
is ≥ the max time of its dependencies (+ at least one spacing unit if same-day).

### 4.4 Worked dependency derivation

Given (from the worked set in §6): the blog is the pillar; the LinkedIn post and
the deep X thread both link the blog; the X teaser links nothing; the newsletter
links the blog.

```text
Edges (depends_on):
  OUT-x-teaser   → []                         (teaser, no link)
  OUT-blog       → []                         (pillar)
  OUT-newsletter → [OUT-blog]                 (links blog)
  OUT-linkedin   → [OUT-blog]                 (links blog)
  OUT-x-thread   → [OUT-blog]                 (deep dive, links blog)
Topo order: x-teaser, blog, {newsletter, linkedin, x-thread}
No cycle. Valid DAG. ✓
```

---

## 5. Cadence plan template

Fill one row per gate-passed output. This is the canonical shape written to the
ledger `cadence.steps[]` and rendered into `cadence.md`.

```text
| Step | Output ref     | Channel        | Role       | Rel. time | Window    | Depends on        | Notes |
|------|----------------|----------------|------------|-----------|-----------|-------------------|-------|
| 1    | <output_ref>   | <channel>      | teaser     | T0        | morning   | —                 | <why/constraints> |
| 2    | <output_ref>   | <channel>      | main       | T+0h..2h  | morning   | <step1 ref>       | <link policy> |
| ...  |                |                |            |           |           |                   |       |
```

**Column contract:**

- `Step` — 1-based sequence index after topo-sort; ordering, not priority.
- `Output ref` — the `outputs[]` identifier; MUST exist and be `status: pass`.
- `Role` — one of `teaser | main | amplify | follow-up | evergreen`.
- `Rel. time` — `T+Nd` / `T+Nh` token from §3.1.
- `Window` — optional coarse time-of-day; omit with `—` if not advised.
- `Depends on` — list of output_refs or step numbers; `—` if none.
- `Notes` — link policy, production lead time, user constraints, embargo, the
  reason a teaser carries no link, etc.

Always render the §8 disclaimer block directly beneath the table.

---

## 6. Worked example — 4-output article campaign

**Context.** Source: a ~2,000-word article, *"Why your incident retros keep
failing — and the 3-question fix."* P0–P5 already produced the canonical thesis,
atoms, four gate-passed outputs, and the traceability matrix. The four outputs
(from the running example used across these references) are a blog summary, a
newsletter, a LinkedIn post, and an X/Twitter thread. We additionally split the X
work into a pre-pillar **teaser thread** and a post-pillar **deep thread**, both
derived from existing atoms (no new claims), so two X steps appear.

**Relevant outputs in the ledger (abbreviated):**

```json
"outputs": [
  {"channel": "blog",       "id": "OUT-blog",       "uses_atoms": ["ATM-THESIS-9f3a1c2d","ATM-STAT-7b1e44a0","ATM-CLAIM-2c9d5e10","ATM-CTA-5a0b7711"], "status": "pass"},
  {"channel": "newsletter", "id": "OUT-newsletter", "uses_atoms": ["ATM-THESIS-9f3a1c2d","ATM-STAT-7b1e44a0","ATM-TAKEAWAY-4d8c1a90","ATM-CTA-5a0b7711"], "status": "pass"},
  {"channel": "linkedin",   "id": "OUT-linkedin",   "uses_atoms": ["ATM-HOOK-1f2a3b4c","ATM-CLAIM-2c9d5e10","ATM-TAKEAWAY-4d8c1a90"], "status": "pass"},
  {"channel": "x_thread",   "id": "OUT-x-thread",   "uses_atoms": ["ATM-HOOK-1f2a3b4c","ATM-STAT-7b1e44a0","ATM-CLAIM-2c9d5e10","ATM-QUOTE-8e2f0c33"], "status": "pass"}
]
```

**Pattern choice.** Intent mix is awareness + conversion; a pillar (blog) exists;
outputs interlink (newsletter/LinkedIn/X all link the blog); no hard launch
moment. Decision table §2 → **Teaser → Main → Follow-up (1.1)**.

**Cadence plan:**

| Step | Output ref       | Channel      | Role       | Rel. time | Window    | Depends on    | Notes |
|------|------------------|--------------|------------|-----------|-----------|---------------|-------|
| 1    | OUT-x-teaser     | x_thread     | teaser     | T0        | morning   | —             | Hook atom `ATM-HOOK-1f2a3b4c` only. **No link** — pillar not live. Promise: "full breakdown tomorrow." |
| 2    | OUT-blog         | blog         | main       | T+0h..2h  | morning   | —             | Pillar / canonical home. Carries thesis + stat + CTA. All later links point here. |
| 3    | OUT-newsletter   | newsletter   | main       | T+0h..2h  | midday    | OUT-blog      | Single send; links the blog. Same-day, later window than blog. |
| 4    | OUT-linkedin     | linkedin     | amplify    | T+1d      | morning   | OUT-blog      | Standalone value + one link to blog. Give pillar a day before competing. |
| 5    | OUT-x-thread     | x_thread     | follow-up  | T+3d      | afternoon | OUT-blog      | Deep thread; links blog. Re-surfaces to people who missed teaser/pillar. |

**Cycle check:** edges = {teaser→[], blog→[], newsletter→blog, linkedin→blog,
x-thread→blog}. Topo-sort succeeds; no cycle. ✓
**Spacing check:** two X-channel steps are 3 days apart (>24h) ✓; blog+newsletter
same day but different windows, only 2 in that day ✓.
**Coverage check:** all 5 schedulable outputs appear exactly once ✓.

**Ledger write (`cadence`):**

```json
"cadence": {
  "pattern": "teaser-main-followup",
  "anchor": "relative",
  "disclaimer": "PLAN ONLY — nothing was posted, scheduled, or sent. No platform credentials were used or requested.",
  "steps": [
    {"step":1,"output_ref":"OUT-x-teaser","channel":"x_thread","role":"teaser","relative_time":"T0","window":"morning","depends_on":[],"notes":"Hook only; no link (pillar not live); promise full breakdown."},
    {"step":2,"output_ref":"OUT-blog","channel":"blog","role":"main","relative_time":"T+0h","window":"morning","depends_on":[],"notes":"Pillar / canonical home; all links point here."},
    {"step":3,"output_ref":"OUT-newsletter","channel":"newsletter","role":"main","relative_time":"T+2h","window":"midday","depends_on":["OUT-blog"],"notes":"Single send; links the blog."},
    {"step":4,"output_ref":"OUT-linkedin","channel":"linkedin","role":"amplify","relative_time":"T+1d","window":"morning","depends_on":["OUT-blog"],"notes":"Standalone value + one link to blog."},
    {"step":5,"output_ref":"OUT-x-thread","channel":"x_thread","role":"follow-up","relative_time":"T+3d","window":"afternoon","depends_on":["OUT-blog"],"notes":"Deep thread; links blog; re-surfaces pillar."}
  ]
}
```

---

## 7. Phase-6 checklist (run before declaring the cadence done)

- [ ] Only `status: pass` outputs were scheduled (no `fail`/`stale`/`draft`).
- [ ] Every schedulable output appears in exactly one step (no drop, no dup).
- [ ] A `pattern` is chosen and justified against the §2 decision table.
- [ ] `anchor` is `relative` unless the user explicitly anchored a calendar date.
- [ ] Every step has `relative_time`, `role`, and `depends_on` (possibly `[]`).
- [ ] All link/narrative/asset/user dependencies are captured in `depends_on`.
- [ ] Topological sort succeeds → **no dependency cycle** (§4.3).
- [ ] No step is timed before any step it depends on; same-day link deps use a
      later `window`/`T+Nh`.
- [ ] Same-channel outputs are ≥24h apart (unless a justified burst, noted).
- [ ] No absolute clock times emitted; granularity is `T+Nd` / `T+Nh` / `window`.
- [ ] The mandatory no-posting disclaimer (§8) is in `cadence.disclaimer` AND the
      rendered `cadence.md`.
- [ ] `cadence` written to the ledger; `history[]` appended with the decision.
- [ ] Response ends with the explicit next action (e.g. "Hand this plan to your
      scheduler, or tell me you edited the source and I'll run propagate-on-change").

---

## 8. MANDATORY no-posting disclaimer

Every cadence artifact — the `cadence.disclaimer` field, the rendered
`cadence.md`, and the chat summary of the plan — MUST carry this statement
(wording may be tightened but the four guarantees must all appear):

> **This is a publishing PLAN, not an action.** Nothing was posted, scheduled,
> sent, or queued. No platform credentials or API tokens were used, requested, or
> stored. All times are **relative** (T0, T+1d, …); anchor them to real dates in
> your own scheduler when you choose to execute.

Rationale (do not omit, this is a safety boundary):

- The skill owns canonicalization, atomization, gating, traceability, and
  propagation — **not** distribution. Posting is the user's (or their scheduler's)
  responsibility.
- Plan-only keeps the skill credential-free and portable, and trustworthy for the
  serious DevRel/PMM teams that actually rely on the provenance guarantees.
- If a user asks the skill to *actually post* or to *connect an account*, refuse
  the network/credential action and hand back the plan: "I produce the cadence
  plan only; post it through your own tool — I won't request platform credentials."

---

## 9. Interaction with later edits (handoff to Phase 7)

The cadence plan is **derived state**: it depends on which outputs are
`status: pass`. When Phase 7 (propagate-on-change) marks an output `stale` or
regenerates it:

- A step whose `output_ref` was regenerated keeps its **slot** (role, relative
  time, dependencies) by default — only the content changed, not the plan shape.
- If an output is **removed** in propagation, remove its step and re-run the cycle
  + coverage checks; do not leave a dangling `depends_on` pointing at a deleted
  output_ref.
- If a **new** output is added (e.g. a new claim spawned a new channel piece),
  insert a step, re-derive dependencies (§4), and re-run the §7 checklist.
- Always re-emit the disclaimer and append a `history[]` entry noting the cadence
  was re-planned because of a source change.

Do **not** silently keep a cadence that references a deleted or failing output.
The cadence is only valid against the current gate-passed output set.
