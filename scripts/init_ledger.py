#!/usr/bin/env python3
# =============================================================================
# init_ledger.py  --  Phase 0 scaffolding for single-source-content-factory
# -----------------------------------------------------------------------------
# PURPOSE
#   Deterministically scaffold a valid, schema-correct content-factory/ledger.json
#   with the canonical block seeded from a claim map and the verbatim raw input,
#   and every downstream container present-but-empty (the Phase 0 seed invariants).
#   It computes canonical.content_hash by the exact recipe in reference 00 so
#   Phase 7 change detection is reproducible.
#
#   This removes hand-editing of JSON from Phase 0: the model supplies the raw
#   text, thesis, and a claim map (as JSON), and this script emits a clean,
#   self-consistent ledger.
#
# USAGE
#   # From files:
#   init_ledger.py --raw-file article.txt --thesis "..." \
#       --claim-map-file claims.json --out content-factory/ledger.json
#
#   # Recompute content_hash for an existing ledger (e.g. after edits):
#   init_ledger.py --rehash --ledger content-factory/ledger.json
#
# OPTIONS
#   --raw-file PATH        File holding the verbatim original input.
#   --raw STRING           Inline raw input (alternative to --raw-file).
#   --thesis STRING        One-sentence canonical thesis.
#   --claim-map-file PATH  JSON array of claim rows
#                          ({claim_id, claim_text, type, source_span, confidence, notes}).
#   --assets-file PATH     Optional JSON object for canonical.assets.
#   --voice-spec-file PATH Optional JSON object for voice_spec.
#   --out PATH             Output ledger path (default: content-factory/ledger.json).
#   --rehash               Recompute content_hash of an existing --ledger in place.
#   --ledger PATH          Existing ledger (used with --rehash).
#   --force                Allow overwriting an existing --out file.
#
# OUTPUT : a valid ledger.json; prints the computed content_hash and a seed
#          invariant checklist result to stdout.
#
# EXIT   : 0 on success; 2 on seed-invariant violation; 3 on bad JSON/IO;
#          4 on usage error; 5 if --out exists and --force not given.
#
# DETERMINISM
#   content_hash = "sha256:" + sha256( "\n".join(claim_text for claim sorted by
#   claim_id) ).hexdigest()  -- identical claim text -> identical hash, always.
#
# SAFETY : No network. No secrets. Refuses to overwrite an existing --out unless
#          --force. Writes only the named file (and its parent dir). Stdlib only.
# =============================================================================

import argparse
import hashlib
import json
import os
import sys

DEFAULT_OUT = "content-factory/ledger.json"
VERSION = "1.0.0"

ASSET_KEYS = ["quotes", "stats", "takeaways", "entities", "definitions", "ctas", "stories"]
EMPTY_CONTAINERS = ["voice_spec", "channels", "atoms", "outputs", "edges",
                    "gate_results", "cadence", "history"]


def fail(msg, code):
    sys.stderr.write("init_ledger: %s\n" % msg)
    sys.exit(code)


def canonical_hash(claim_map):
    """Reproducible content hash per reference 00 section 0.7."""
    ordered = sorted(claim_map, key=lambda c: c.get("claim_id", ""))
    normalized = "\n".join((c.get("claim_text", "") or "").strip() for c in ordered)
    return "sha256:" + hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def read_text(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read()
    except OSError as e:
        fail("cannot read %s: %s" % (path, e), 3)


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        fail("file not found: %s" % path, 3)
    except json.JSONDecodeError as e:
        fail("invalid JSON in %s: %s" % (path, e), 3)
    except OSError as e:
        fail("cannot read %s: %s" % (path, e), 3)


def write_ledger(path, ledger, force):
    if os.path.exists(path) and not force:
        fail("refusing to overwrite existing %s (use --force)" % path, 5)
    parent = os.path.dirname(os.path.abspath(path))
    if parent and not os.path.isdir(parent):
        try:
            os.makedirs(parent, exist_ok=True)
        except OSError as e:
            fail("cannot create directory %s: %s" % (parent, e), 3)
    try:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(ledger, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
    except OSError as e:
        fail("cannot write %s: %s" % (path, e), 3)


def normalize_assets(assets):
    assets = dict(assets or {})
    for k in ASSET_KEYS:
        assets.setdefault(k, [])
    return assets


def check_seed_invariants(ledger):
    """Return a list of (label, ok, detail). Phase 0 seed invariants."""
    canon = ledger.get("canonical", {}) or {}
    cm = canon.get("claim_map", []) or []
    theses = [c for c in cm if c.get("type") == "thesis"]
    checks = [
        ("version set", bool(ledger.get("version")), ledger.get("version", "")),
        ("canonical.raw non-empty", bool(canon.get("raw")), "len=%d" % len(canon.get("raw", "") or "")),
        ("canonical.thesis present", bool(canon.get("thesis")), canon.get("thesis", "")),
        ("content_hash present", str(canon.get("content_hash", "")).startswith("sha256:"),
         canon.get("content_hash", "")),
        ("claim_map non-empty", len(cm) > 0, "%d claim(s)" % len(cm)),
        ("exactly one thesis row", len(theses) == 1, "%d thesis row(s)" % len(theses)),
        ("all 7 asset keys present",
         all(k in (canon.get("assets", {}) or {}) for k in ASSET_KEYS),
         ",".join(k for k in ASSET_KEYS if k in (canon.get("assets", {}) or {}))),
        ("downstream containers present",
         all(k in ledger for k in EMPTY_CONTAINERS),
         ",".join(k for k in EMPTY_CONTAINERS if k in ledger)),
    ]
    return checks


def main():
    ap = argparse.ArgumentParser(description="Scaffold or rehash a content-factory ledger.")
    ap.add_argument("--raw-file")
    ap.add_argument("--raw")
    ap.add_argument("--thesis")
    ap.add_argument("--claim-map-file")
    ap.add_argument("--assets-file")
    ap.add_argument("--voice-spec-file")
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--rehash", action="store_true")
    ap.add_argument("--ledger", default=DEFAULT_OUT)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    # ---- rehash mode -----------------------------------------------------
    if args.rehash:
        ledger = read_json(args.ledger)
        canon = ledger.get("canonical")
        if not canon or not (canon.get("claim_map")):
            fail("ledger has no canonical.claim_map to hash", 2)
        new_hash = canonical_hash(canon["claim_map"])
        old_hash = canon.get("content_hash", "")
        canon["content_hash"] = new_hash
        ledger.setdefault("history", []).append({
            "phase": "P0",
            "action": "rehash",
            "summary": "content_hash %s -> %s" % (old_hash or "(none)", new_hash),
        })
        write_ledger(args.ledger, ledger, force=True)
        print("Rehashed %s" % args.ledger)
        print("  old: %s" % (old_hash or "(none)"))
        print("  new: %s" % new_hash)
        print("  changed: %s" % ("yes" if old_hash != new_hash else "no"))
        sys.exit(0)

    # ---- scaffold mode ---------------------------------------------------
    if not args.claim_map_file:
        fail("--claim-map-file is required when scaffolding (or use --rehash)", 4)
    if args.raw_file and args.raw:
        fail("provide only one of --raw-file / --raw", 4)
    if not args.raw_file and args.raw is None:
        fail("one of --raw-file / --raw is required", 4)

    raw = read_text(args.raw_file) if args.raw_file else args.raw
    claim_map = read_json(args.claim_map_file)
    if not isinstance(claim_map, list) or not claim_map:
        fail("--claim-map-file must be a non-empty JSON array", 2)

    assets = normalize_assets(read_json(args.assets_file) if args.assets_file else {})
    voice_spec = read_json(args.voice_spec_file) if args.voice_spec_file else {}

    thesis = args.thesis
    if not thesis:
        thesis_rows = [c.get("claim_text", "") for c in claim_map if c.get("type") == "thesis"]
        thesis = thesis_rows[0] if thesis_rows else ""
    if not thesis:
        fail("no thesis given and no thesis row in claim map", 2)

    content_hash = canonical_hash(claim_map)

    ledger = {
        "version": VERSION,
        "canonical": {
            "raw": raw,
            "thesis": thesis,
            "content_hash": content_hash,
            "claim_map": claim_map,
            "assets": assets,
        },
        "voice_spec": voice_spec,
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
                "summary": "Seeded ledger from source; %d claim(s)." % len(claim_map),
                "content_hash": content_hash,
            }
        ],
    }

    checks = check_seed_invariants(ledger)
    print("Seed invariants:")
    all_ok = True
    for label, ok, detail in checks:
        all_ok = all_ok and ok
        print("  [%s] %-32s %s" % ("OK" if ok else "XX", label, detail))
    if not all_ok:
        fail("seed invariants failed; ledger not written", 2)

    write_ledger(args.out, ledger, force=args.force)
    print("\nWrote %s" % args.out)
    print("content_hash: %s" % content_hash)
    print("Next: Phase 1 (channel strategy), then atomize.py for Phase 2.")
    sys.exit(0)


if __name__ == "__main__":
    main()
