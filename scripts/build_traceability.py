#!/usr/bin/env python3
# =============================================================================
# build_traceability.py  --  Phase 5 of single-source-content-factory
# -----------------------------------------------------------------------------
# PURPOSE
#   Emit the provenance matrix that proves "single source of truth" on disk:
#   an atom x channel-output table showing which atoms feed which deliverables.
#   It also surfaces the three coverage defects a one-shot tool cannot see:
#     - ORPHAN ATOMS            : atoms used by zero outputs.
#     - PROVENANCE-LESS OUTPUTS : outputs that cite zero atoms.
#     - UNCOVERED CLAIMS        : canonical claims with zero downstream output.
#
#   Provenance is read from outputs[].uses_atoms[] and/or edges[] (atom_id ->
#   output_id). Both are honored; edges[] is treated as authoritative and is
#   reconciled with uses_atoms[] (their union forms the matrix).
#
# USAGE
#   build_traceability.py --ledger content-factory/ledger.json
#   build_traceability.py --ledger L --out-md M.md --out-csv M.csv
#   build_traceability.py --ledger L --strict        # nonzero on any defect
#   build_traceability.py --ledger L --stdout-only    # print, write nothing
#
# OPTIONS
#   --ledger PATH    Ledger path (default: content-factory/ledger.json).
#   --out-md PATH    Markdown matrix output (default: content-factory/traceability.md).
#   --out-csv PATH   CSV matrix output     (default: content-factory/traceability.csv).
#   --strict         Exit nonzero if any output has zero provenance
#                    (enforces "no provenance, no ship").
#   --stdout-only    Print the summary only; write no files.
#
# INPUT  : ledger.json (reads atoms[], outputs[], edges[], canonical.claim_map).
# OUTPUT : traceability.md (rendered table + coverage summary) and
#          traceability.csv (machine-readable); summary to stdout.
#
# EXIT   : 0 normally; 1 if --strict and any output has zero provenance;
#          2 if there are no atoms/outputs; 3 on bad ledger/JSON; 4 on IO error.
#
# SAFETY : No network. No secrets. Writes ONLY the two named output files (which
#          default under content-factory/). Never deletes the ledger. Stdlib only.
# =============================================================================

import argparse
import csv
import json
import os
import sys

DEFAULT_LEDGER = "content-factory/ledger.json"
DEFAULT_MD = "content-factory/traceability.md"
DEFAULT_CSV = "content-factory/traceability.csv"


def fail(msg, code):
    sys.stderr.write("build_traceability: %s\n" % msg)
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


def output_id(out, idx):
    return out.get("id") or ("OUT-%03d" % (idx + 1))


def usage_map(outputs, edges):
    """Return {output_id: set(atom_ids)} merging uses_atoms[] and edges[]."""
    usage = {}
    id_for = {}
    for idx, out in enumerate(outputs):
        oid = output_id(out, idx)
        id_for[idx] = oid
        usage[oid] = set(out.get("uses_atoms", []) or [])
    # edges[] entries: {"atom_id": ..., "output_id": ...} (authoritative union).
    for e in edges or []:
        oid = e.get("output_id")
        aid = e.get("atom_id")
        if oid is None or aid is None:
            continue
        usage.setdefault(oid, set()).add(aid)
    return usage, id_for


def ensure_parent(path):
    parent = os.path.dirname(os.path.abspath(path))
    if parent and not os.path.isdir(parent):
        try:
            os.makedirs(parent, exist_ok=True)
        except OSError as e:
            fail("cannot create directory %s: %s" % (parent, e), 4)


def snippet(text, n=48):
    text = (text or "").replace("\n", " ").strip()
    return text if len(text) <= n else text[: n - 3] + "..."


def main():
    ap = argparse.ArgumentParser(description="Build the atom->output traceability matrix.")
    ap.add_argument("--ledger", default=DEFAULT_LEDGER)
    ap.add_argument("--out-md", default=DEFAULT_MD)
    ap.add_argument("--out-csv", default=DEFAULT_CSV)
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--stdout-only", action="store_true")
    args = ap.parse_args()

    ledger = load_ledger(args.ledger)
    atoms = ledger.get("atoms") or []
    outputs = ledger.get("outputs") or []
    edges = ledger.get("edges") or []
    claim_map = (ledger.get("canonical") or {}).get("claim_map") or []

    if not atoms:
        fail("no atoms[] in ledger (run atomize.py / Phase 2 first)", 2)
    if not outputs:
        fail("no outputs[] in ledger (run Phase 3 first)", 2)

    usage, id_for = usage_map(outputs, edges)
    out_ids = [id_for[i] for i in range(len(outputs))]
    out_label = {}
    for idx, out in enumerate(outputs):
        out_label[id_for[idx]] = out.get("channel", id_for[idx])

    atom_ids = [a.get("id") for a in atoms if a.get("id")]
    atom_by_id = {a.get("id"): a for a in atoms if a.get("id")}

    # Matrix: atom row -> per output X/.
    used_by = {aid: [] for aid in atom_ids}
    for oid in out_ids:
        for aid in usage.get(oid, set()):
            if aid in used_by:
                used_by[aid].append(oid)

    # Defect sets.
    orphan_atoms = [aid for aid in atom_ids if not used_by[aid]]
    provenanceless = [oid for oid in out_ids if not usage.get(oid)]
    covered_claims = set()
    for aid in atom_ids:
        if used_by[aid]:
            covered_claims.update(atom_by_id[aid].get("canonical_claim_ids", []))
    uncovered_claims = [c.get("claim_id") for c in claim_map
                        if c.get("claim_id") not in covered_claims]

    # --- stdout summary ---------------------------------------------------
    print("Traceability matrix: %d atom(s) x %d output(s)." % (len(atom_ids), len(out_ids)))
    print("  orphan atoms (used nowhere)        : %d" % len(orphan_atoms))
    print("  outputs with zero provenance       : %d" % len(provenanceless))
    print("  canonical claims with no coverage  : %d" % len(uncovered_claims))
    if orphan_atoms:
        print("  ! orphan atoms: %s" % ", ".join(orphan_atoms))
    if provenanceless:
        print("  ! no-provenance outputs: %s" % ", ".join(provenanceless))
    if uncovered_claims:
        print("  ! uncovered claims: %s" % ", ".join(uncovered_claims))

    if not args.stdout_only:
        # --- Markdown -----------------------------------------------------
        ensure_parent(args.out_md)
        header = ["atom_id", "type", "text"] + out_ids
        lines = []
        lines.append("# Traceability matrix\n")
        lines.append("Atom -> channel-output provenance. `X` = atom feeds that output.\n")
        lines.append("| " + " | ".join(header) + " |")
        lines.append("| " + " | ".join("---" for _ in header) + " |")
        for aid in atom_ids:
            a = atom_by_id[aid]
            cells = [aid, a.get("type", ""), snippet(a.get("text", ""))]
            for oid in out_ids:
                cells.append("X" if oid in used_by[aid] else "")
            lines.append("| " + " | ".join(cells) + " |")
        lines.append("\n## Output legend\n")
        for oid in out_ids:
            lines.append("- **%s** - %s" % (oid, out_label[oid]))
        lines.append("\n## Coverage summary\n")
        lines.append("- Atoms: %d | Outputs: %d" % (len(atom_ids), len(out_ids)))
        lines.append("- Orphan atoms (used by no output): %s"
                     % (", ".join(orphan_atoms) if orphan_atoms else "none"))
        lines.append("- Outputs citing zero atoms (provenance violation): %s"
                     % (", ".join(provenanceless) if provenanceless else "none"))
        lines.append("- Canonical claims with no downstream output: %s"
                     % (", ".join(uncovered_claims) if uncovered_claims else "none"))
        try:
            with open(args.out_md, "w", encoding="utf-8") as fh:
                fh.write("\n".join(lines) + "\n")
        except OSError as e:
            fail("cannot write markdown: %s" % e, 4)

        # --- CSV ----------------------------------------------------------
        ensure_parent(args.out_csv)
        try:
            with open(args.out_csv, "w", encoding="utf-8", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["atom_id", "type", "text"] + out_ids)
                for aid in atom_ids:
                    a = atom_by_id[aid]
                    row = [aid, a.get("type", ""), (a.get("text", "") or "").replace("\n", " ")]
                    for oid in out_ids:
                        row.append("X" if oid in used_by[aid] else "")
                    w.writerow(row)
        except OSError as e:
            fail("cannot write csv: %s" % e, 4)

        print("\nWrote %s and %s." % (args.out_md, args.out_csv))

    if args.strict and provenanceless:
        sys.stderr.write("build_traceability: --strict and %d output(s) have zero provenance.\n"
                         % len(provenanceless))
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
