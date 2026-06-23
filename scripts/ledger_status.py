#!/usr/bin/env python3
# =============================================================================
# ledger_status.py  --  detection + validation for single-source-content-factory
# -----------------------------------------------------------------------------
# PURPOSE
#   The deterministic "where am I?" helper that backs the SKILL.md automatic
#   start sequence. It (1) DETECTS whether a ledger exists, (2) VALIDATES it
#   against the ledger contract (schema keys, seed invariants, provenance
#   integrity), (3) detects DRIFT (canonical content_hash vs the hash recomputed
#   from the live claim_map), and (4) reports the resume point (which lifecycle
#   phase is the next incomplete one).
#
#   Use it at the top of any session to decide: seed (P0), resume at last
#   incomplete phase, or jump to propagate-on-change (P7).
#
# USAGE
#   ledger_status.py --ledger content-factory/ledger.json
#   ledger_status.py --ledger content-factory/ledger.json --json
#   ledger_status.py --ledger content-factory/ledger.json --strict
#
# OPTIONS
#   --ledger PATH   Ledger path (default: content-factory/ledger.json).
#   --json          Emit the status report as JSON to stdout.
#   --strict        Exit nonzero if validation finds ANY error.
#
# INPUT  : ledger.json (or its absence).
# OUTPUT : a human-readable status block; with --json, a machine report.
#
# EXIT   : 0  ledger present and valid (or validly absent in non-strict mode);
#          1  ledger missing  -> caller should run Phase 0 (init_ledger.py);
#          2  ledger present but INVALID (schema/invariant/provenance errors)
#             [also returned under --strict on any error];
#          7  ledger valid but DRIFTED (content_hash != recomputed) -> Phase 7;
#          3  bad JSON; 4 on IO error.
#
# SAFETY : Read-only. No network, no secrets, never writes. Stdlib only.
# =============================================================================

import argparse
import hashlib
import json
import os
import sys

DEFAULT_LEDGER = "content-factory/ledger.json"

TOP_KEYS = ["version", "canonical", "voice_spec", "channels", "atoms",
            "outputs", "edges", "gate_results", "cadence", "history"]
ASSET_KEYS = ["quotes", "stats", "takeaways", "entities", "definitions", "ctas", "stories"]


def canonical_hash(claim_map):
    ordered = sorted(claim_map, key=lambda c: c.get("claim_id", ""))
    normalized = "\n".join((c.get("claim_text", "") or "").strip() for c in ordered)
    return "sha256:" + hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def output_id(out, idx):
    return out.get("id") or ("OUT-%03d" % (idx + 1))


def validate(ledger):
    """Return (errors, warnings) lists of strings against the ledger contract."""
    errors, warnings = [], []

    for k in TOP_KEYS:
        if k not in ledger:
            errors.append("missing top-level key: %s" % k)

    canon = ledger.get("canonical") or {}
    if not canon.get("raw"):
        errors.append("canonical.raw is empty (verbatim input must be preserved)")
    if not canon.get("thesis"):
        errors.append("canonical.thesis is empty")
    ch = str(canon.get("content_hash", ""))
    if not ch.startswith("sha256:"):
        errors.append("canonical.content_hash missing or malformed")
    cm = canon.get("claim_map") or []
    if not cm:
        errors.append("canonical.claim_map is empty")
    else:
        theses = [c for c in cm if c.get("type") == "thesis"]
        if len(theses) != 1:
            warnings.append("expected exactly one thesis claim, found %d" % len(theses))
        seen = set()
        for c in cm:
            cid = c.get("claim_id")
            if not cid:
                errors.append("a claim_map row has no claim_id")
            elif cid in seen:
                errors.append("duplicate claim_id: %s" % cid)
            else:
                seen.add(cid)
    assets = canon.get("assets") or {}
    for k in ASSET_KEYS:
        if k not in assets:
            warnings.append("canonical.assets missing key: %s" % k)

    # Provenance integrity over atoms/outputs/edges (if those phases ran).
    atoms = ledger.get("atoms") or []
    atom_ids = set()
    for a in atoms:
        aid = a.get("id")
        if not aid:
            errors.append("an atom has no id")
            continue
        if aid in atom_ids:
            errors.append("duplicate atom id: %s" % aid)
        atom_ids.add(aid)
        if not str(a.get("hash", "")).startswith("sha256:"):
            errors.append("atom %s has no sha256 hash" % aid)

    outputs = ledger.get("outputs") or []
    for idx, out in enumerate(outputs):
        oid = output_id(out, idx)
        uses = out.get("uses_atoms", []) or []
        if not uses:
            warnings.append("output %s cites zero atoms (no provenance)" % oid)
        for aid in uses:
            if aid not in atom_ids:
                errors.append("output %s uses_atoms references unknown atom %s" % (oid, aid))

    for e in ledger.get("edges") or []:
        aid, oid = e.get("atom_id"), e.get("output_id")
        if aid is not None and aid not in atom_ids:
            errors.append("edge references unknown atom %s" % aid)
        if oid is None:
            warnings.append("an edge has no output_id")

    return errors, warnings


def resume_phase(ledger):
    """Best-effort next-incomplete-phase pointer."""
    canon = ledger.get("canonical") or {}
    if not (canon.get("claim_map") and str(canon.get("content_hash", "")).startswith("sha256:")):
        return "P0 (canonicalize)"
    if not ledger.get("channels"):
        return "P1 (channel strategy)"
    if not ledger.get("atoms"):
        return "P2 (atomize)"
    if not ledger.get("outputs"):
        return "P3 (channel adaptation)"
    if not ledger.get("gate_results"):
        return "P4 (voice & claim gate)"
    # P5+ are file-emitting; treat presence of outputs+gate as ready for P5/P6.
    cadence = ledger.get("cadence") or {}
    if not cadence:
        return "P6 (cadence plan)"
    return "complete (audit / await source change for P7)"


def main():
    ap = argparse.ArgumentParser(description="Detect, validate, and locate the resume point of a ledger.")
    ap.add_argument("--ledger", default=DEFAULT_LEDGER)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    # ---- detection -------------------------------------------------------
    if not os.path.exists(args.ledger):
        msg = "No ledger at %s -> start Phase 0 (init_ledger.py / canonicalize)." % args.ledger
        if args.json:
            print(json.dumps({"present": False, "next": "P0 (canonicalize)"}, indent=2))
        else:
            print(msg)
        sys.exit(1)

    try:
        with open(args.ledger, "r", encoding="utf-8") as fh:
            ledger = json.load(fh)
    except json.JSONDecodeError as e:
        sys.stderr.write("ledger_status: ledger is not valid JSON: %s\n" % e)
        sys.exit(3)
    except OSError as e:
        sys.stderr.write("ledger_status: cannot read ledger: %s\n" % e)
        sys.exit(4)

    errors, warnings = validate(ledger)

    # ---- drift detection -------------------------------------------------
    canon = ledger.get("canonical") or {}
    cm = canon.get("claim_map") or []
    stored = str(canon.get("content_hash", ""))
    recomputed = canonical_hash(cm) if cm else ""
    drifted = bool(cm) and stored.startswith("sha256:") and recomputed != stored

    nxt = resume_phase(ledger)

    # ---- report ----------------------------------------------------------
    print("Ledger: %s" % args.ledger)
    print("  status: %s" % ("VALID" if not errors else "INVALID"))
    print("  drift : %s" % ("YES (content_hash mismatch -> Phase 7)" if drifted else "no"))
    print("  atoms : %d | outputs: %d | channels: %d"
          % (len(ledger.get("atoms") or []), len(ledger.get("outputs") or []),
             len(ledger.get("channels") or [])))
    print("  next  : %s" % nxt)
    if errors:
        print("  errors:")
        for e in errors:
            print("    - %s" % e)
    if warnings:
        print("  warnings:")
        for w in warnings:
            print("    - %s" % w)

    if args.json:
        print(json.dumps({
            "present": True,
            "valid": not errors,
            "drifted": drifted,
            "stored_hash": stored,
            "recomputed_hash": recomputed,
            "errors": errors,
            "warnings": warnings,
            "next": nxt,
        }, indent=2, ensure_ascii=False))

    if errors:
        sys.exit(2)
    if drifted:
        sys.exit(7)
    sys.exit(0)


if __name__ == "__main__":
    main()
