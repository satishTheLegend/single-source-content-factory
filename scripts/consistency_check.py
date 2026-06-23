#!/usr/bin/env python3
# =============================================================================
# consistency_check.py  --  Phase 4 gate of single-source-content-factory
# -----------------------------------------------------------------------------
# PURPOSE
#   Mechanically diff every channel output against its cited atoms and the
#   canonical source to catch the failures a stateless drafter cannot police:
#     1. UNSUPPORTED NUMBERS - a number/percent/currency/date in the output that
#        appears in NO cited atom and NOT in the canonical text.
#     2. MISSING ATOM REFS   - a uses_atoms[] id that does not exist in atoms[].
#     3. NO PROVENANCE        - an output that cites zero atoms (no-provenance-no-ship).
#     4. CONTRADICTION HINT   - a number whose value is absent from the cited
#        atoms but a DIFFERENT number for a similar unit IS present (possible
#        stale/contradictory figure), surfaced for human review.
#
#   This is the deterministic gate the lifecycle hangs on: a FAIL returns a
#   nonzero exit code so a phase gate can block advancement without a human
#   eyeballing prose.
#
# USAGE
#   consistency_check.py --ledger content-factory/ledger.json
#   consistency_check.py --ledger content-factory/ledger.json --output OUT-002
#   consistency_check.py --ledger content-factory/ledger.json --json
#   consistency_check.py --ledger content-factory/ledger.json --no-write
#
# OPTIONS
#   --ledger PATH   Ledger path (default: content-factory/ledger.json).
#   --output ID     Check a single output by its id (default: all).
#   --json          Emit the findings report as JSON to stdout.
#   --no-write      Do not write gate_results[] back to the ledger.
#
# INPUT  : ledger.json (reads outputs[], atoms[], canonical).
# OUTPUT : per-output PASS/FAIL report to stdout; gate_results[] written to
#          the ledger (unless --no-write).
#
# EXIT   : 0 if every checked output PASSES;
#          1 if any output FAILS the gate (blocks the phase);
#          2 if there are no outputs to check;
#          3 on bad ledger/JSON; 4 on usage/IO error.
#
# SAFETY : No network. No secrets. Reads/writes ONLY the named ledger file.
#          Non-destructive: only appends/refreshes gate_results[]. Stdlib only.
# =============================================================================

import argparse
import json
import re
import sys

DEFAULT_LEDGER = "content-factory/ledger.json"

# Output id field: outputs[] entries may carry "id"; if absent we synthesize
# OUT-001.. by position so reports are still addressable.
def output_id(out, idx):
    return out.get("id") or ("OUT-%03d" % (idx + 1))


# Numbers we care about for the consistency gate.
_NUM_RE = re.compile(
    r"""(?:
        \$\s?\d[\d,]*(?:\.\d+)?            # currency
      | \d[\d,]*(?:\.\d+)?\s?%             # percentage
      | \b\d{4}-\d{2}-\d{2}\b              # iso date
      | \b\d[\d,]*(?:\.\d+)?\s?[a-zA-Z]+\b # number + unit (35ms)
      | \b\d[\d,]*(?:\.\d+)?\b             # bare number
    )""",
    re.VERBOSE,
)

# Bare numeric core, for value-level matching (strip $, %, commas, units).
_CORE_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")


def fail(msg, code):
    sys.stderr.write("consistency_check: %s\n" % msg)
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


def number_tokens(text):
    """Full numeric tokens as written (e.g. '68%', '35ms')."""
    return [m.group(0).strip() for m in _NUM_RE.finditer(text or "")]


def number_cores(text):
    """Normalized numeric cores (commas stripped) for value-level matching."""
    cores = set()
    for m in _CORE_RE.finditer(text or ""):
        cores.add(m.group(0).replace(",", ""))
    return cores


def canonical_text(canonical):
    """Concatenate all canonical claim texts + stat assets into one haystack."""
    parts = []
    for c in canonical.get("claim_map", []) or []:
        parts.append(c.get("claim_text", ""))
    assets = canonical.get("assets", {}) or {}
    for s in assets.get("stats", []) or []:
        parts.append("%s %s %s" % (s.get("value", ""), s.get("unit", ""), s.get("context", "")))
    for q in assets.get("quotes", []) or []:
        parts.append(q.get("text", ""))
    return "\n".join(str(p) for p in parts)


def check_output(out, idx, atom_by_id, canon_text, canon_cores):
    oid = output_id(out, idx)
    channel = out.get("channel", "?")
    text = out.get("text", "") or ""
    uses = out.get("uses_atoms", []) or []
    findings = []

    # Finding type 3: no provenance.
    if not uses:
        findings.append({"severity": "fail", "kind": "no_provenance",
                         "detail": "output cites zero atoms (uses_atoms is empty)"})

    # Finding type 2: missing atom refs.
    missing = [aid for aid in uses if aid not in atom_by_id]
    for aid in missing:
        findings.append({"severity": "fail", "kind": "missing_atom_ref",
                         "detail": "uses_atoms references non-existent atom %s" % aid})

    # Build the support corpus: text of cited atoms + canonical text.
    cited_text = " ".join(atom_by_id[aid]["text"] for aid in uses if aid in atom_by_id)
    cited_cores = number_cores(cited_text)
    support_cores = cited_cores | canon_cores

    # Finding type 1 + 4: per-number support / contradiction hint.
    for tok in number_tokens(text):
        tok_cores = number_cores(tok)
        if not tok_cores:
            continue
        if tok_cores & support_cores:
            continue  # supported
        # Unsupported. Contradiction hint if cited atoms have OTHER numbers.
        if cited_cores:
            findings.append({"severity": "fail", "kind": "contradiction_hint",
                             "detail": "number '%s' is not in cited atoms, which carry "
                                       "different figures (possible stale/contradictory value)" % tok})
        else:
            findings.append({"severity": "fail", "kind": "unsupported_number",
                             "detail": "number '%s' appears in no cited atom and not in the "
                                       "canonical source" % tok})

    status = "PASS" if not any(f["severity"] == "fail" for f in findings) else "FAIL"
    return {"output_id": oid, "channel": channel, "status": status, "findings": findings}


def main():
    ap = argparse.ArgumentParser(description="Claim/number consistency gate for channel outputs.")
    ap.add_argument("--ledger", default=DEFAULT_LEDGER)
    ap.add_argument("--output", default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args()

    ledger = load_ledger(args.ledger)
    outputs = ledger.get("outputs") or []
    atoms = ledger.get("atoms") or []
    canonical = ledger.get("canonical") or {}

    if not outputs:
        fail("no outputs[] to check (Phase 3 has produced nothing yet)", 2)

    atom_by_id = {a.get("id"): a for a in atoms if a.get("id")}
    canon_text = canonical_text(canonical)
    canon_cores = number_cores(canon_text)

    results = []
    any_fail = False
    for idx, out in enumerate(outputs):
        oid = output_id(out, idx)
        if args.output and oid != args.output:
            continue
        res = check_output(out, idx, atom_by_id, canon_text, canon_cores)
        results.append(res)
        if res["status"] == "FAIL":
            any_fail = True

    if args.output and not results:
        fail("no output with id %s" % args.output, 4)

    # Report.
    print("Consistency gate: %d output(s) checked." % len(results))
    for r in results:
        print("\n[%s] %s (%s)" % (r["status"], r["output_id"], r["channel"]))
        if not r["findings"]:
            print("  - no issues; every number traces to a cited atom or the canonical source.")
        for f in r["findings"]:
            print("  - %-18s %s" % (f["kind"] + ":", f["detail"]))

    n_pass = sum(1 for r in results if r["status"] == "PASS")
    n_fail = len(results) - n_pass
    print("\nSummary: %d PASS, %d FAIL." % (n_pass, n_fail))

    if args.json:
        print(json.dumps({"results": results, "pass": n_pass, "fail": n_fail},
                         indent=2, ensure_ascii=False))

    if not args.no_write:
        ledger["gate_results"] = results
        hist = ledger.setdefault("history", [])
        hist.append({
            "phase": "P4",
            "action": "consistency_check",
            "summary": "Gate: %d PASS, %d FAIL." % (n_pass, n_fail),
        })
        write_ledger(args.ledger, ledger)

    if any_fail:
        sys.stderr.write("consistency_check: FAIL - gate blocks phase advancement.\n")
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
