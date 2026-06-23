<a name="top"></a>

<div align="center">

<img src="assets/banner.svg" alt="single-source-content-factory — Claude Code Skill" width="100%" />

<br/>
<br/>

[![Claude Code Skill](https://img.shields.io/badge/Claude%20Code-Skill-a855f7?style=for-the-badge&logo=anthropic&logoColor=white)](https://github.com/satishTheLegend/single-source-content-factory)
[![License: MIT](https://img.shields.io/badge/License-MIT-success?style=for-the-badge)](https://github.com/satishTheLegend/single-source-content-factory/blob/main/LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-blueviolet?style=for-the-badge)](https://github.com/satishTheLegend/single-source-content-factory/pulls)
[![Content Supply Chain](https://img.shields.io/badge/Content-Source%20of%20Truth%20%2B%20Traceability-c084fc?style=for-the-badge)](https://github.com/satishTheLegend/single-source-content-factory)

<br/>

[![Stars](https://img.shields.io/github/stars/satishTheLegend/single-source-content-factory?style=flat-square)](https://github.com/satishTheLegend/single-source-content-factory/stargazers)
[![Forks](https://img.shields.io/github/forks/satishTheLegend/single-source-content-factory?style=flat-square)](https://github.com/satishTheLegend/single-source-content-factory/network/members)
[![Issues](https://img.shields.io/github/issues/satishTheLegend/single-source-content-factory?style=flat-square)](https://github.com/satishTheLegend/single-source-content-factory/issues)
[![Last Commit](https://img.shields.io/github/last-commit/satishTheLegend/single-source-content-factory?style=flat-square)](https://github.com/satishTheLegend/single-source-content-factory/commits)

<br/>

[![⭐ Star this repo](https://img.shields.io/badge/⭐%20Star%20this%20repo-1b1f3b?style=for-the-badge)](https://github.com/satishTheLegend/single-source-content-factory/stargazers)
[![🍴 Fork](https://img.shields.io/badge/🍴%20Fork-1b1f3b?style=for-the-badge)](https://github.com/satishTheLegend/single-source-content-factory/fork)
[![🐛 Report a bug](https://img.shields.io/badge/🐛%20Report%20a%20bug-1b1f3b?style=for-the-badge)](https://github.com/satishTheLegend/single-source-content-factory/issues/new)

<br/>

**[🎯 Purpose](#-purpose) · [✨ What it does](#-what-it-does) · [📦 Installation](#-installation) · [🚀 How it works](#-how-it-works) · [💡 Examples](#-usage-examples) · [🤝 Contributing](#-contributing)**

</div>

---

## 🎯 Purpose

Publishing one core idea across many channels is a mass-market pain — and the popular "content repurposing" tools all solve it the shallow way. They take a URL and spit out platform posts in a **one-shot**: no canonical source, no traceability, no consistency guarantee. So claims diverge across channels, updates to the original never propagate, and there is no record of what was derived from what. Teams end up with contradictory versions of the same message scattered across platforms and no way to update them coherently.

The real pain is not *"generate posts"* (already solved) — it is **"keep a content set coherent and updatable from a single truth."**

`single-source-content-factory` owns that hard half. It treats content as a **supply chain**: one canonical asset → addressable atoms → channel deliverables, with explicit provenance edges and a propagate-on-change loop.

> **canonicalize → channel strategy → atomize → channel adaptation → voice & claim gate → traceability matrix → cadence plan → propagate-on-change.**

Its defensible specialty is **statefulness and provenance**: no one-shot repurposer keeps a single source of truth, traces every channel atom back to a canonical claim, gates channels against contradiction, and regenerates *only what changed* when the source is edited. It composes around your existing drafting and brand tooling — it does not reinvent post generation.

---

## ✨ What it does

- 🧬 **Establishes ONE canonical asset** — ingests any raw input (transcript, draft, talk, doc, PR, thread, URL-as-text) and builds a normalized claim/message map plus key assets (quotes, stats, takeaways, entities, CTAs) as the single source of truth.
- ⚛️ **Atomizes with stable IDs** — decomposes the canonical asset into reusable content atoms (claims, hooks, stories, data points, quotes) with deterministic IDs, so every channel **draws from atoms** instead of re-deriving from scratch.
- 📡 **Adapts per channel, natively** — generates each deliverable (blog, newsletter, LinkedIn, X/Twitter thread, short-video script, email) from the atoms, respecting each platform's length, format, hook, and link constraints.
- 🛡️ **Gates voice + claim-consistency** — runs every output through a brand-voice check and a claim-consistency check so **no channel asserts a number absent from the source** and no two channels contradict each other. A FAIL blocks the phase.
- 🗺️ **Emits a traceability matrix** — produces an atom→output provenance matrix (Markdown + CSV) so every channel output maps back to the canonical claims it uses, and orphan atoms / uncovered claims are flagged.
- 🗓️ **Plans cross-channel cadence** — sequences a teaser → main → follow-up rollout with per-channel relative timing and dependencies. **Plan only — nothing is posted or scheduled.**
- 🔁 **Propagates on change** — when the canonical asset or an atom changes, runs change-impact across the traceability edges and flags **exactly which channel outputs must be regenerated** — true maintenance, not one-and-done.

---

## 📋 Metadata

| Field | Value |
|---|---|
| **Skill name** | `single-source-content-factory` |
| **Command** | `/single-source-content-factory` |
| **Type** | content supply-chain orchestrator (phase-gated, ledger-backed, provenance-traced) |
| **Format** | Claude Code Skill (`SKILL.md` + references + scripts) |
| **License** | MIT |

---

## 📦 Installation

Clone into your personal skills directory so it is available across all projects:

```bash
git clone https://github.com/satishTheLegend/single-source-content-factory.git ~/.claude/skills/single-source-content-factory
```

Or install it **per-project** (committed alongside your repo):

```bash
git clone https://github.com/satishTheLegend/single-source-content-factory.git .claude/skills/single-source-content-factory
```

Prefer to track upstream updates? Add it as a **git submodule**:

```bash
git submodule add https://github.com/satishTheLegend/single-source-content-factory.git .claude/skills/single-source-content-factory
git submodule update --init --recursive
```

Once installed, Claude Code auto-discovers the skill — no extra configuration needed.

---

## 🚀 How it works

`single-source-content-factory` **auto-activates** the moment your task involves taking one core piece of content to more than one place — even if you never say "atomize", "repurpose", or "source of truth". If you share one asset and show *any* hint of multi-channel intent, it activates rather than scattering one-off posts.

**Explicit triggers:**

- "repurpose / atomize this article / talk / transcript across channels"
- "turn one post into blog + newsletter + LinkedIn + X + video script"
- "keep my content consistent across platforms"
- "I updated the source — what else needs to change"
- "build a content distribution / multi-channel plan from one asset"
- "single source of truth for my content"

**Implicit triggers (it activates anyway):** pasting a long article and asking for "a few posts", sharing a talk transcript before a launch, or handing it an existing `ledger.json` to continue or update.

It then runs a **phase-gated lifecycle** — gates decided by **deterministic scripts + an on-disk ledger** (`content-factory/ledger.json`), never by assertion. A phase may not begin until the prior phase's exit gate is green:

| Phase | Gate |
|---|---|
| **0** Canonicalize | `ledger.json` has a `canonical` block + `content_hash` + non-empty claim/message map; one-sentence thesis confirmed |
| **1** Channel Strategy | ≥1 channel recorded with intent + constraints + CTA; no channel the source can't honestly support |
| **2** Atomization 🔒 | `atomize.py` has run; every atom has a stable deterministic ID + type + source span + hash; no orphan claims |
| **3** Channel Adaptation | each channel has an output declaring its `uses_atoms[]`; no claim/number/name/quote absent from cited atoms |
| **4** Voice & Claim Gate 🔒 | `consistency_check.py` returns PASS for every output; voice checklist passes or deviations justified |
| **5** Traceability Matrix 🔒 | `build_traceability.py` emits `traceability.md` + `.csv`; orphan atoms + uncovered claims flagged |
| **6** Cadence & Sequencing | a plan artifact with sequence + timing + dependencies, carrying a "nothing was posted" disclaimer |
| **7** Propagate-on-Change | change-impact report lists every changed atom, downstream outputs, and a regenerate/review/keep verdict each |

> **State lives on disk, not in conversation.** A `content-factory/ledger.json` working file (canonical asset, voice spec, channels, atoms, outputs, provenance edges, gate results, cadence, history) survives across sessions and is diffable in git. The canonical `content_hash` is deterministic, so on resume the skill knows whether to continue the last phase or jump straight to propagate-on-change.

> **Composition boundary (honest about scope):** "generate posts" is the commodity 80% one-shot tools already do. This skill owns the differentiated 20% — canonicalization, atomization with stable IDs, the voice + claim gates, the traceability matrix, and propagate-on-change — and **composes** with your existing drafting / brand / design tooling rather than replacing it.

---

## 💡 Usage examples

### Turn one article into a coherent multi-channel set

> "Here's my 2,000-word launch article. Give me a blog summary, a newsletter, a LinkedIn post, and an X thread — and keep them all consistent."

Produces a single canonical claim map with stable atom IDs, derives all four channel outputs **from those atoms** (each declaring the atom IDs it uses), runs the claim-consistency gate so no channel asserts a number absent from the source, emits a traceability matrix mapping every output back to its atoms, and adds a cadence plan — without posting anything.

### Propagate a source edit to only what's affected

> "I just corrected one stat in the source — the user count was wrong. What else needs to change?"

Detects the hash mismatch, runs change-impact across the traceability edges, and returns a report flagging **exactly** which channel outputs used that atom — then re-runs only those through channel adaptation → voice & claim gate → traceability refresh, leaving every untouched output alone. The ledger is updated with new hashes and a `history[]` entry.

### Audit an existing scattered content set for drift

> "We've got a blog, newsletter, and a few posts already out about this — are they even consistent with each other?"

Runs the consistency gate and traceability build over the current ledger and reports drift: contradictory claims, unsupported numbers, orphan atoms (used by no channel), and canonical claims covered by no output — so you can see exactly where the message diverged.

---

## 🗂️ Skill structure

```text
single-source-content-factory/
├── SKILL.md
├── README.md
├── assets/
│   └── banner.svg
├── references/
│   ├── 00-canonicalize-source-of-truth.md
│   ├── 01-channel-strategy.md
│   ├── 02-atomization-model.md
│   ├── 03-channel-format-specs.md
│   ├── 04-voice-and-claim-consistency-gate.md
│   ├── 05-traceability-matrix.md
│   ├── 06-cadence-and-sequencing.md
│   └── 07-propagate-on-change.md
├── scripts/
│   ├── atomize.py             # parse canonical asset into atoms w/ stable IDs (Phase 2)
│   ├── consistency_check.py   # diff outputs vs canonical claims for contradictions (Phase 4)
│   ├── build_traceability.py  # emit the atom→output provenance matrix (Phase 5)
│   ├── propagate.py           # hash-diff change-impact + selective regen (Phase 7)
│   ├── init_ledger.py         # seed content-factory/ledger.json (Phase 0)
│   └── ledger_status.py       # report current phase + gate state from the ledger
└── evals/
    └── evals.json
```

Inside a target project, the skill creates a `content-factory/` working directory whose `ledger.json` holds the canonical asset (verbatim input + claim map + `content_hash`), the brand-voice spec, the channel plan, the atoms, the channel outputs, the atom→output provenance edges, gate results, the cadence plan, and a decision/change history.

---

## 🤝 Contributing

Contributions are welcome! Whether it's a new channel format spec, a sharper atomization heuristic, a tighter claim-consistency rule, a brand-voice gate improvement, or a bug fix:

1. 🍴 Fork the repo
2. 🌿 Create a branch (`git checkout -b feature/your-idea`)
3. 💾 Commit your changes
4. 🚀 Open a [pull request](https://github.com/satishTheLegend/single-source-content-factory/pulls)

Found a gate that's too strict, a false contradiction flag, or a platform constraint that needs correcting? Please [open an issue](https://github.com/satishTheLegend/single-source-content-factory/issues/new).

---

## ⭐ Show your support

If this skill helped you keep one idea coherent across every channel — and update it without re-doing everything — please consider giving it a star. It helps others find it.

[![⭐ Star this repo](https://img.shields.io/badge/⭐%20Star%20this%20repo-a855f7?style=for-the-badge)](https://github.com/satishTheLegend/single-source-content-factory/stargazers)

---

## 📄 License

Released under the **MIT License**. See [LICENSE](https://github.com/satishTheLegend/single-source-content-factory/blob/main/LICENSE) for details.

---

<div align="center">

Made with 💜 for the Claude Code community

[⬆ Back to top](#top)

</div>
