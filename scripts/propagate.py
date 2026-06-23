#!/usr/bin/env python3
# =============================================================================
# propagate.py  --  Phase 7 (propagate-on-change) of single-source-content-factory
# -----------------------------------------------------------------------------
# PURPOSE
#   The headline differentiator, made deterministic. Given the CURRENT ledger
#   (with a freshly re-canonicalized / re-atomized canonical block) and a PRIOR
#   ledger snapshot, compute the exact change-impact:
#     - which atoms changed / were added / were removed (by atom id + hash diff),
#     - which downstream channel outputs cited those atoms (via edges[] and
#       outputs[].uses_atoms[]),
#     - a per-output verdict: regenerate | review | keep.
#
#   This is a pure hash-diff + edge-walk over two ledger states -- no model
#   guessing -- so "what else do I need to update?" is answered selectively
#   (only affected outputs), never by blindly regenerating everything.
#
# USAGE
#   propagate.py --current content-factory/ledger.json --prior .snapshots/prev.json
#   propagate.py --current L --prior P --json
#   propagate.py --current L --prior P --write   # mark stale outputs in --current
#
# OPTIONS
#   --current PATH   The up-to-date ledger (new canonical/atoms). Required.
#   --prior PATH     The previous ledger snapshot to diff against. Required.
#   --json           Emit the change-impact report as JSON to stdout.
#   --write          Write the impact verdicts into --current: mark affected
#                    outputs status="stale", append a P7 history entry.
#
# INPUT  : two ledger.json files.
# OUTPUT : a change-impact report to stdout (changed/added/removed atoms,
#          affected outputs, per-output verdict, regenerate list).
#
# EXIT   : 0 if no change detected;
#          10 if changes detected (so a caller can branch on "needs regen");
#          3 on bad ledger/JSON; 4 on usage/IO error.
#   (Note: 10 is informational, NOT a failure -- detected change is a normal,
#    expected outcome that the lifecycle acts on.)
#
# SAFETY : No network. No secrets. Reads two ledgers; only --write mutates
#          --current (non-destructively: sets status + appends history). Stdlib.
# =============================================================================

import argparse
import json
import sys

VERDICT_REGEN = "regenerate"
VERDICT_REVIEW = "review"
VERDICT_KEEP = "keep"


def fail(msg, code):
    sys.stderr.write("propagate: %s\n" % msg)
    sys.exit(code)


def load_ledger(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        fail("ledger not found: %s" % path, 3)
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


def output_id(out, idx):
    return out.get("id") or ("OUT-%03d" % (idx + 1))


def atom_hashes(ledger):
    """Return {atom_id: hash}."""
    return {a.get("id"): a.get("hash") for a in (ledger.get("atoms") or []) if a.get("id")}


def usage_map(ledger):
    """Return {output_id: set(atom_ids)} from edges[] + uses_atoms[]."""
    usage = {}
    outputs = ledger.get("outputs") or []
    for idx, out in enumerate(outputs):
        oid = output_id(out, idx)
        usage[oid] = set(out.get("uses_atoms", []) or [])
    for e in ledger.get("edges") or []:
        oid = e.get("output_id")
        aid = e.get("atom_id")
        if oid is not None and aid is not None:
            usage.setdefault(oid, set()).add(aid)
    return usage, outputs


def main():
    ap = argparse.ArgumentParser(description="Diff two ledgers and emit change-impact.")
    ap.add_argument("--current", required=True)
    ap.add_argument("--prior", required=True)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    cur = load_ledger(args.current)
    prior = load_ledger(args.prior)

    cur_hashes = atom_hashes(cur)
    prior_hashes = atom_hashes(prior)

    cur_ids = set(cur_hashes)
    prior_ids = set(prior_hashes)

    added = sorted(cur_ids - prior_ids)
    removed = sorted(prior_ids - cur_ids)
    changed = sorted(aid for aid in (cur_ids & prior_ids)
                     if cur_hashes[aid] != prior_hashes[aid])

    # Canonical-level change signal (independent of atom diff).
    cur_ch = (cur.get("canonical") or {}).get("content_hash", "")
    prior_ch = (prior.get("canonical") or {}).get("content_hash", "")
    canonical_changed = cur_ch != prior_ch

    impacted_atoms = set(added) | set(removed) | set(changed)

    # Edge-walk: any output that cited a changed/removed atom is affected.
    # We use the PRIOR usage for removed atoms (the citation existed there) and
    # the CURRENT usage for changed/added atoms.
    cur_usage, cur_outputs = usage_map(cur)
    prior_usage, _ = usage_map(prior)

    affected = {}  # output_id -> {reasons:set, verdict}
    def touch(oid, reason):
        rec = affected.setdefault(oid, {"reasons": set()})
        rec["reasons"].add(reason)

    for oid, atoms_used in cur_usage.items():
        for aid in atoms_used:
            if aid in changed:
                touch(oid, "cites changed atom %s" % aid)
            if aid in added:
                touch(oid, "cites new atom %s" % aid)
    for oid, atoms_used in prior_usage.items():
        for aid in atoms_used:
            if aid in removed:
                touch(oid, "cited removed atom %s" % aid)

    # Verdict policy:
    #   changed/removed atom cited  -> regenerate
    #   only new atom available     -> review (output may want to incorporate it)
    for oid, rec in affected.items():
        reasons = rec["reasons"]
        if any("changed atom" in r or "removed atom" in r for r in reasons):
            rec["verdict"] = VERDICT_REGEN
        else:
            rec["verdict"] = VERDICT_REVIEW

    all_out_ids = [output_id(o, i) for i, o in enumerate(cur_outputs)]
    for oid in all_out_ids:
        if oid not in affected:
            affected.setdefault(oid, {"reasons": set(), "verdict": VERDICT_KEEP})

    regen_list = sorted(oid for oid, r in affected.items() if r["verdict"] == VERDICT_REGEN)
    review_list = sorted(oid for oid, r in affected.items() if r["verdict"] == VERDICT_REVIEW)

    any_change = bool(impacted_atoms) or canonical_changed

    # --- report -----------------------------------------------------------
    print("Change-impact report (current vs prior)")
    print("  canonical content_hash changed : %s" % ("yes" if canonical_changed else "no"))
    print("  atoms changed : %s" % (", ".join(changed) if changed else "none"))
    print("  atoms added   : %s" % (", ".join(added) if added else "none"))
    print("  atoms removed : %s" % (", ".join(removed) if removed else "none"))
    print("\n  per-output verdict:")
    for oid in all_out_ids:
        rec = affected[oid]
        reasons = "; ".join(sorted(rec["reasons"])) if rec["reasons"] else "no cited atom changed"
        print("    %-10s %-11s (%s)" % (oid, rec["verdict"], reasons))
    print("\n  REGENERATE: %s" % (", ".join(regen_list) if regen_list else "none"))
    print("  REVIEW    : %s" % (", ".join(review_list) if review_list else "none"))

    if args.json:
        report = {
            "canonical_changed": canonical_changed,
            "atoms_changed": changed,
            "atoms_added": added,
            "atoms_removed": removed,
            "outputs": {oid: {"verdict": affected[oid]["verdict"],
                              "reasons": sorted(affected[oid]["reasons"])}
                        for oid in all_out_ids},
            "regenerate": regen_list,
            "review": review_list,
        }
        print("\n" + json.dumps(report, indent=2, ensure_ascii=False))

    if args.write:
        for idx, out in enumerate(cur_outputs):
            oid = output_id(out, idx)
            if affected[oid]["verdict"] == VERDICT_REGEN:
                out["status"] = "stale"
        cur.setdefault("history", []).append({
            "phase": "P7",
            "action": "propagate",
            "summary": "Changed:%d Added:%d Removed:%d; regenerate=%s" % (
                len(changed), len(added), len(removed),
                ",".join(regen_list) if regen_list else "none"),
        })
        write_ledger(args.current, cur)
        print("\nMarked %d output(s) stale in %s." % (len(regen_list), args.current))

    sys.exit(10 if any_change else 0)


if __name__ == "__main__":
    main()
