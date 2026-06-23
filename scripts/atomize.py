#!/usr/bin/env python3
# =============================================================================
# atomize.py  --  Phase 2 of single-source-content-factory
# -----------------------------------------------------------------------------
# PURPOSE
#   Decompose the canonical asset (canonical.claim_map + canonical.assets) into
#   reusable, addressable atoms with STABLE, deterministic IDs and per-atom
#   content hashes, then write them into the ledger's atoms[] array. Every atom
#   carries the canonical_claim_ids it derives from so later phases (channel
#   adaptation, the consistency gate, traceability, propagate-on-change) have a
#   machine-readable provenance backbone.
#
#   The model PROPOSES atoms; this script ADJUDICATES their identity. IDs are
#   derived purely from normalized text, so re-running on unchanged content
#   reproduces the same IDs (no ad-hoc renumbering, ever).
#
# USAGE
#   atomize.py --ledger content-factory/ledger.json
#   atomize.py --ledger content-factory/ledger.json --types claim,stat,quote
#   atomize.py --ledger content-factory/ledger.json --dry-run
#
# OPTIONS
#   --ledger PATH   Path to ledger.json (default: content-factory/ledger.json).
#   --types LIST    Comma-separated atom types to emit (default: all derivable).
#   --dry-run       Print the atom list but DO NOT write the ledger.
#   --json          Emit the resulting atoms[] as JSON to stdout.
#
# INPUT  : ledger.json with a populated canonical block (claim_map + assets).
# OUTPUT : same ledger with atoms[] populated; human-readable atom list to
#          stdout; orphan-claim warnings for any claim with no atom.
#
# EXIT   : 0 on success; 2 if claim_map is missing/empty; 3 on bad ledger/JSON;
#          4 on a usage/IO error.
#
# DETERMINISM
#   Atom id  : ATM-<TYPE>-<first 8 hex of SHA1(normalized_text)>
#   Atom hash: "sha256:" + SHA256(normalized_text).hexdigest()
#   normalized_text = lowercased, whitespace-collapsed, stripped.
#   Collisions (same id, different text) are resolved with a -2, -3 suffix.
#   No timestamps, no randomness, no dict-order dependence.
#
# SAFETY
#   No network. No secrets. Reads/writes ONLY the named ledger file. Never
#   deletes; refuses to overwrite without an explicit (default) write. Use
#   --dry-run to preview. Stdlib only.
# =============================================================================

import argparse
import hashlib
import json
import re
import sys

DEFAULT_LEDGER = "content-factory/ledger.json"

# Atom types this script can derive deterministically from the canonical block.
KNOWN_TYPES = ["claim", "stat", "quote", "definition", "cta", "takeaway", "story", "hook"]

# Map a claim_map row 'type' to the atom type it seeds.
CLAIM_TYPE_TO_ATOM = {
    "thesis": "claim",
    "supporting": "claim",
    "stat": "stat",
    "definition": "definition",
    "opinion": "claim",
    "cta": "cta",
}

# Regex for detecting numeric/stat-bearing text (percent, currency, plain
# numbers with optional units, dates). Used to cross-tag claims as stats.
_NUM_RE = re.compile(
    r"""(?:
        \$\s?\d[\d,]*(?:\.\d+)?            # currency e.g. $1,200.50
      | \d[\d,]*(?:\.\d+)?\s?%             # percentage e.g. 68%
      | \b\d{4}-\d{2}-\d{2}\b              # iso date
      | \b\d[\d,]*(?:\.\d+)?\s?[a-zA-Z]+\b # number + unit e.g. 35ms, 240 ms
      | \b\d[\d,]*(?:\.\d+)?\b             # bare number
    )""",
    re.VERBOSE,
)

_QUOTE_RE = re.compile(r'[“"]([^”"]{3,})[”"]')


def fail(msg, code):
    sys.stderr.write("atomize: %s\n" % msg)
    sys.exit(code)


def normalize(text):
    """Deterministic normalization used for both id and hash derivation."""
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def atom_id(atom_type, normalized_text):
    h = hashlib.sha1(normalized_text.encode("utf-8")).hexdigest()[:8]
    return "ATM-%s-%s" % (atom_type.upper(), h)


def atom_hash(normalized_text):
    return "sha256:" + hashlib.sha256(normalized_text.encode("utf-8")).hexdigest()


def load_ledger(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        fail("ledger not found: %s (run Phase 0 first)" % path, 3)
    except json.JSONDecodeError as e:
        fail("ledger is not valid JSON: %s" % e, 3)
    except OSError as e:
        fail("cannot read ledger: %s" % e, 4)


def write_ledger(path, ledger):
    try:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(ledger, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
    except OSError as e:
        fail("cannot write ledger: %s" % e, 4)


def build_atom(atom_type, text, claim_ids, source_span, seen):
    """Construct one atom dict, resolving id collisions deterministically."""
    norm = normalize(text)
    if not norm:
        return None
    base_id = atom_id(atom_type, norm)
    aid = base_id
    suffix = 1
    # Collision = same id already used for DIFFERENT normalized text.
    while aid in seen and seen[aid] != norm:
        suffix += 1
        aid = "%s-%d" % (base_id, suffix)
    seen[aid] = norm
    return {
        "id": aid,
        "type": atom_type,
        "text": text.strip(),
        "source_span": source_span or "",
        "canonical_claim_ids": sorted(set(claim_ids)),
        "hash": atom_hash(norm),
    }


def derive_atoms(canonical, type_filter):
    """Derive atoms from the canonical block. Deterministic ordering."""
    atoms = []
    seen = {}  # id -> normalized_text, for collision resolution
    claim_map = canonical.get("claim_map", [])
    assets = canonical.get("assets", {}) or {}

    def want(t):
        return t in type_filter

    # --- 1. One atom per claim row (typed via CLAIM_TYPE_TO_ATOM) ----------
    for claim in sorted(claim_map, key=lambda c: c.get("claim_id", "")):
        cid = claim.get("claim_id", "")
        ctext = claim.get("claim_text", "")
        ctype = claim.get("type", "supporting")
        atom_type = CLAIM_TYPE_TO_ATOM.get(ctype, "claim")
        if want(atom_type):
            a = build_atom(atom_type, ctext, [cid], claim.get("source_span", ""), seen)
            if a:
                atoms.append(a)
        # Cross-tag: a claim whose text carries a number also seeds a stat atom
        # (unless it already is one), so the gate can verify the figure.
        if atom_type != "stat" and want("stat") and _NUM_RE.search(ctext):
            a = build_atom("stat", ctext, [cid], claim.get("source_span", ""), seen)
            if a:
                atoms.append(a)
        # Cross-tag: a quoted span inside a claim seeds a quote atom.
        if want("quote"):
            for m in _QUOTE_RE.finditer(ctext):
                a = build_atom("quote", m.group(1), [cid], claim.get("source_span", ""), seen)
                if a:
                    atoms.append(a)

    # --- 2. Asset-derived atoms (stats, quotes, takeaways, ctas, stories,
    #        definitions). These reference no specific claim_id by default
    #        unless the asset carries one. -------------------------------------
    if want("stat"):
        for s in assets.get("stats", []) or []:
            val = s.get("value", "")
            unit = s.get("unit", "")
            ctx = s.get("context", "")
            text = ("%s %s %s" % (val, unit, ctx)).strip()
            a = build_atom("stat", text, [], s.get("source_span", ""), seen)
            if a:
                atoms.append(a)

    if want("quote"):
        for q in assets.get("quotes", []) or []:
            a = build_atom("quote", q.get("text", ""), [], q.get("source_span", ""), seen)
            if a:
                atoms.append(a)

    if want("takeaway"):
        for t in assets.get("takeaways", []) or []:
            text = t if isinstance(t, str) else t.get("text", "")
            span = "" if isinstance(t, str) else t.get("source_span", "")
            a = build_atom("takeaway", text, [], span, seen)
            if a:
                atoms.append(a)

    if want("cta"):
        for c in assets.get("ctas", []) or []:
            text = c if isinstance(c, str) else c.get("text", "")
            span = "" if isinstance(c, str) else c.get("source_span", "")
            a = build_atom("cta", text, [], span, seen)
            if a:
                atoms.append(a)

    if want("definition"):
        for d in assets.get("definitions", []) or []:
            text = d if isinstance(d, str) else d.get("text", "")
            span = "" if isinstance(d, str) else d.get("source_span", "")
            a = build_atom("definition", text, [], span, seen)
            if a:
                atoms.append(a)

    if want("story"):
        for st in assets.get("stories", []) or []:
            text = st if isinstance(st, str) else st.get("summary", "")
            span = "" if isinstance(st, str) else st.get("source_span", "")
            a = build_atom("story", text, [], span, seen)
            if a:
                atoms.append(a)

    # Deduplicate atoms sharing an id by merging claim ids (stable order).
    merged = {}
    order = []
    for a in atoms:
        if a["id"] in merged:
            existing = merged[a["id"]]
            existing["canonical_claim_ids"] = sorted(
                set(existing["canonical_claim_ids"]) | set(a["canonical_claim_ids"])
            )
        else:
            merged[a["id"]] = a
            order.append(a["id"])
    return [merged[i] for i in order]


def orphan_claims(claim_map, atoms):
    """Claims covered by no atom (provenance gaps that must be flagged)."""
    covered = set()
    for a in atoms:
        covered.update(a.get("canonical_claim_ids", []))
    return [c.get("claim_id", "") for c in claim_map if c.get("claim_id", "") not in covered]


def main():
    ap = argparse.ArgumentParser(description="Atomize the canonical asset into stable atoms.")
    ap.add_argument("--ledger", default=DEFAULT_LEDGER)
    ap.add_argument("--types", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.types.strip():
        type_filter = [t.strip() for t in args.types.split(",") if t.strip()]
        bad = [t for t in type_filter if t not in KNOWN_TYPES]
        if bad:
            fail("unknown atom type(s): %s (known: %s)" % (", ".join(bad), ", ".join(KNOWN_TYPES)), 4)
    else:
        type_filter = list(KNOWN_TYPES)

    ledger = load_ledger(args.ledger)
    canonical = ledger.get("canonical") or {}
    claim_map = canonical.get("claim_map") or []
    if not claim_map:
        fail("canonical.claim_map is missing or empty; cannot atomize (Phase 0 incomplete)", 2)

    atoms = derive_atoms(canonical, type_filter)
    orphans = orphan_claims(claim_map, atoms)

    # Human-readable listing.
    print("Atomized %d claim(s) into %d atom(s):" % (len(claim_map), len(atoms)))
    for a in atoms:
        src = (" <- %s" % ",".join(a["canonical_claim_ids"])) if a["canonical_claim_ids"] else ""
        snippet = a["text"] if len(a["text"]) <= 70 else a["text"][:67] + "..."
        print("  %-22s [%-10s] %s%s" % (a["id"], a["type"], snippet, src))

    if orphans:
        print("\nWARNING: %d canonical claim(s) have NO atom (orphan claims):" % len(orphans))
        for cid in orphans:
            print("  - %s" % cid)
        print("Resolve before leaving Phase 2: every claim must map to >= 1 atom.")

    if args.json:
        print("\n" + json.dumps(atoms, indent=2, ensure_ascii=False))

    if args.dry_run:
        print("\n[dry-run] ledger NOT written.")
        return

    ledger["atoms"] = atoms
    hist = ledger.setdefault("history", [])
    hist.append({
        "phase": "P2",
        "action": "atomize",
        "summary": "Produced %d atoms from %d claims; %d orphan claim(s)."
                   % (len(atoms), len(claim_map), len(orphans)),
    })
    write_ledger(args.ledger, ledger)
    print("\nLedger updated: atoms[] now holds %d atom(s). -> %s" % (len(atoms), args.ledger))


if __name__ == "__main__":
    main()
