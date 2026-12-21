"""
abstention_metrics.py
=====================

Computes Abstention Rate (decomposed) and Selective Accuracy for Layer 1
contract verification across all 9 Qiwa contracts in the Labor-Chatbot project.

Outputs
-------
    outputs/abstention_metrics.csv  : per-contract + overall metrics (UTF-8 BOM, Excel-friendly)
    outputs/abstention_metrics.json : full data dump + engineering audit + diagnostics
    Console summary table.

Methodology
-----------
1. Abstention Rate is decomposed into 3 reason categories detected via substring
   matching on the `reason` field of each UNVERIFIABLE clause:
     - AR_dict    : "مفتاح غير معروف" — canonical-field dictionary coverage gap
     - AR_context : "عتبة السياق" or "غير متوفر" — contextual preconditions not
                    satisfied (applies_when guard mismatch OR required input
                    fields such as monthly_wage missing from the contract)
     - AR_unit    : "يتطلب unit=" or "الوحدة غير معروفة" — unit incompatibility
                    (operator requires specific unit OR value parsing failed to
                    recognise the unit token)
   A fourth bucket (AR_other) catches any unexpected pattern and surfaces it
   in the JSON output for manual review.

2. Selective Accuracy is computed under the Qiwa Enforcement Assumption
   (Option A): any verdict produced by the deterministic engine that is not
   UNVERIFIABLE is accepted as ground truth. By construction this yields ~100%
   and primarily validates the absence of false non-compliance findings.
   This limitation MUST be documented in the thesis Limitations section.

3. Engineering Correctness (Option B) re-computes the comparison from raw
   contract_value, threshold value, and operator for every non-UNVERIFIABLE
   verdict whose operator belongs to {min, max, max_extended, exact}. Any
   mismatch between the recomputed verdict and the recorded verdict is logged
   as a potential engineering bug.
   Special operators (ll84_rate_check, min_x_monthly_wage, …) are NOT
   recomputable from the JSON alone and are excluded from this audit; their
   counts are reported separately.

Author : Shaima — Master's thesis project (Labor-Chatbot)
Date   : 2026-05-17
Python : 3.12 (standard library only)
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional
import csv
import json
import sys


# ============================================================
# Configuration
# ============================================================
VERIFIED_DIR: Path = Path(r"C:\labor-chatbot\contracts\verified")
OUTPUT_DIR:   Path = Path(r"C:\labor-chatbot\src\evaluation\outputs")

CSV_PATH:  Path = OUTPUT_DIR / "abstention_metrics.csv"
JSON_PATH: Path = OUTPUT_DIR / "abstention_metrics.json"

# Substring patterns for classifying UNVERIFIABLE reasons.
# Each category accepts multiple alternative patterns; first match wins.
# Patterns avoid Arabic diacritics because the corpus contains both diacritised
# ("لم تُطابق") and undiacritised ("لم تطابق") variants of the same message.
REASON_PATTERNS: dict[str, list[str]] = {
    "AR_dict":    ["مفتاح غير معروف"],
    "AR_context": ["عتبة السياق",        # applies_when guard mismatch
                   "غير متوفر"],          # required input data missing (broadened)
    "AR_unit":    ["يتطلب unit=",         # operator requires a specific unit
                   "الوحدة غير معروفة"],  # value parsing: unit token not recognised
}

# Operators whose comparison logic can be reproduced from the JSON alone.
RECOMPUTABLE_OPERATORS: set[str] = {"min", "max", "max_extended", "exact"}


# ============================================================
# 1. Data Loading
# ============================================================
def load_verified_contracts(directory: Path) -> dict[str, dict]:
    """
    Load all contract*_verified.json files in `directory`.

    Skips:
        - any subdirectory (e.g., archive/)
        - any file whose name does not match `contract*_verified.json` exactly
        - any .bak file

    Returns
    -------
    dict[str, dict]
        Mapping from contract_id (e.g., "contract1") to parsed JSON content.

    Raises
    ------
    FileNotFoundError
        If `directory` does not exist.
    RuntimeError
        If no verified contract files are found.
    """
    if not directory.exists():
        raise FileNotFoundError(f"Directory not found: {directory}")

    contracts: dict[str, dict] = {}
    for path in sorted(directory.iterdir()):
        if not path.is_file():
            continue
        name = path.name
        if ".bak" in name:
            continue
        if not (name.startswith("contract") and name.endswith("_verified.json")):
            continue

        contract_id = name.removesuffix("_verified.json")
        with open(path, "r", encoding="utf-8") as f:
            contracts[contract_id] = json.load(f)

    if not contracts:
        raise RuntimeError(f"No verified contract files found in {directory}")

    return contracts


# ============================================================
# 2. Reason Classification
# ============================================================
def classify_abstention_reason(reason: Optional[str]) -> str:
    """
    Classify an UNVERIFIABLE reason string.

    Returns one of: "AR_dict", "AR_context", "AR_unit", "AR_other".
    """
    if not reason:
        return "AR_other"
    for category, patterns in REASON_PATTERNS.items():
        if any(p in reason for p in patterns):
            return category
    return "AR_other"


# ============================================================
# 3. Per-Contract Abstention
# ============================================================
def compute_per_contract_abstention(contract_id: str, data: dict) -> dict:
    """
    Compute abstention metrics for a single contract.

    Returns a dict with:
        contract_id, total, compliant, non_compliant, unverifiable,
        abstention_rate (0.0–1.0),
        ar_decomposition_count : raw counts per AR_* category,
        ar_dict_pct, ar_context_pct, ar_unit_pct, ar_other_pct
            : each as a fraction of UNVERIFIABLE (not of total),
        ar_other_samples : list of clauses falling into AR_other.
    """
    clauses = data.get("clauses", [])
    total = len(clauses)

    counts = {"COMPLIANT": 0, "NON_COMPLIANT": 0, "UNVERIFIABLE": 0}
    ar_counts = {"AR_dict": 0, "AR_context": 0, "AR_unit": 0, "AR_other": 0}
    ar_other_samples: list[dict] = []

    for clause in clauses:
        verdict = clause.get("verdict", "UNVERIFIABLE")
        if verdict not in counts:
            verdict = "UNVERIFIABLE"
        counts[verdict] += 1

        if verdict == "UNVERIFIABLE":
            category = classify_abstention_reason(clause.get("reason"))
            ar_counts[category] += 1
            if category == "AR_other":
                ar_other_samples.append({
                    "contract_id":  contract_id,
                    "arabic_key":   clause.get("arabic_key"),
                    "reason":       clause.get("reason"),
                })

    unverifiable = counts["UNVERIFIABLE"]
    abstention_rate = unverifiable / total if total else 0.0

    if unverifiable > 0:
        ar_pct = {f"{k.lower()}_pct": v / unverifiable for k, v in ar_counts.items()}
    else:
        ar_pct = {f"{k.lower()}_pct": 0.0 for k in ar_counts}

    return {
        "contract_id":            contract_id,
        "total":                  total,
        "compliant":              counts["COMPLIANT"],
        "non_compliant":          counts["NON_COMPLIANT"],
        "unverifiable":           unverifiable,
        "abstention_rate":        abstention_rate,
        "ar_decomposition_count": ar_counts,
        **ar_pct,
        "ar_other_samples":       ar_other_samples,
    }


# ============================================================
# 4. Qiwa Ground Truth (Option A)
# ============================================================
def apply_qiwa_ground_truth(verdict: str) -> str:
    """
    Qiwa Enforcement Assumption:
        For any non-UNVERIFIABLE verdict, GT == verdict.

    Under this assumption Selective Accuracy is bounded by the assumption
    itself. The metric primarily validates absence of false non-compliance
    findings — not the model's correctness in an absolute legal sense.
    """
    return verdict


# ============================================================
# 5. Engineering Correctness (Option B)
# ============================================================
def verify_engineering_correctness(clause: dict) -> tuple[Optional[bool], str]:
    """
    Re-compute the comparison from raw values and operator, then check if the
    recomputed verdict matches the recorded `verdict` field.

    Returns
    -------
    (True,  "ok")           : recomputation matches → no bug
    (False, explanation)    : mismatch → potential engine bug, surface it
    (None,  explanation)    : operator/values not recomputable; skip from audit
    """
    verdict = clause.get("verdict")
    if verdict not in ("COMPLIANT", "NON_COMPLIANT"):
        return (None, "not a non-UNVERIFIABLE verdict")

    threshold = clause.get("threshold_applied")
    if not threshold:
        return (None, "no threshold_applied attached")

    operator = threshold.get("operator")
    if operator not in RECOMPUTABLE_OPERATORS:
        return (None, f"non-recomputable operator: {operator}")

    contract_value = clause.get("contract_value")
    threshold_value = threshold.get("value")
    if contract_value is None or threshold_value is None:
        return (None, "missing contract_value or threshold value")

    try:
        c_val = float(contract_value)
        t_val = float(threshold_value)
    except (TypeError, ValueError):
        return (None, "non-numeric values")

    if operator in ("max", "max_extended"):
        expected = "COMPLIANT" if c_val <= t_val else "NON_COMPLIANT"
    elif operator == "min":
        expected = "COMPLIANT" if c_val >= t_val else "NON_COMPLIANT"
    elif operator == "exact":
        expected = "COMPLIANT" if c_val == t_val else "NON_COMPLIANT"
    else:
        # Should be unreachable given RECOMPUTABLE_OPERATORS guard
        return (None, f"unhandled operator: {operator}")

    if expected == verdict:
        return (True, "ok")
    return (False, f"expected {expected} but got {verdict}")


# ============================================================
# 6. Per-Contract Selective Accuracy
# ============================================================
def compute_per_contract_selective_accuracy(contract_id: str, data: dict) -> dict:
    """
    Compute Selective Accuracy (Option A) and Engineering Correctness (Option B)
    for a single contract.

    Returns a dict with:
        non_unverifiable_count,
        selective_correct_count,    : numerator under Qiwa GT
        selective_accuracy,         : selective_correct_count / non_unverifiable_count
        engineering_checked,        : verdicts with recomputable operator
        engineering_consistent,     : among checked, how many matched
        engineering_correctness,    : engineering_consistent / engineering_checked
        engineering_bugs,           : list of inconsistent clauses (full detail)
        non_recomputable_operators, : {operator_name: count} of skipped verdicts
    """
    clauses = data.get("clauses", [])
    non_unverifiable = [c for c in clauses if c.get("verdict") in ("COMPLIANT", "NON_COMPLIANT")]
    n = len(non_unverifiable)

    # ---- Selective Accuracy (Option A) ----
    correct = 0
    for clause in non_unverifiable:
        verdict = clause.get("verdict")
        if verdict == apply_qiwa_ground_truth(verdict):
            correct += 1
    selective_accuracy = correct / n if n else 1.0

    # ---- Engineering Correctness (Option B) ----
    checked = 0
    consistent = 0
    bugs: list[dict] = []
    non_recomputable: dict[str, int] = {}

    for clause in non_unverifiable:
        is_ok, msg = verify_engineering_correctness(clause)
        if is_ok is None:
            op = (clause.get("threshold_applied") or {}).get("operator", "unknown")
            non_recomputable[op] = non_recomputable.get(op, 0) + 1
            continue
        checked += 1
        if is_ok:
            consistent += 1
        else:
            bugs.append({
                "contract_id":      contract_id,
                "arabic_key":       clause.get("arabic_key"),
                "verdict_recorded": clause.get("verdict"),
                "mismatch":         msg,
                "contract_value":   clause.get("contract_value"),
                "threshold_value":  (clause.get("threshold_applied") or {}).get("value"),
                "operator":         (clause.get("threshold_applied") or {}).get("operator"),
            })

    engineering_correctness = consistent / checked if checked else 1.0

    return {
        "non_unverifiable_count":     n,
        "selective_correct_count":    correct,
        "selective_accuracy":         selective_accuracy,
        "engineering_checked":        checked,
        "engineering_consistent":     consistent,
        "engineering_correctness":    engineering_correctness,
        "engineering_bugs":           bugs,
        "non_recomputable_operators": non_recomputable,
    }


# ============================================================
# 7. Aggregation
# ============================================================
def aggregate_metrics(per_contract: dict[str, dict]) -> dict:
    """
    Aggregate per-contract metrics into an Overall row + global diagnostics.
    """
    total          = sum(m["total"]          for m in per_contract.values())
    compliant      = sum(m["compliant"]      for m in per_contract.values())
    non_compliant  = sum(m["non_compliant"]  for m in per_contract.values())
    unverifiable   = sum(m["unverifiable"]   for m in per_contract.values())

    abstention_rate = unverifiable / total if total else 0.0

    ar_totals = {"AR_dict": 0, "AR_context": 0, "AR_unit": 0, "AR_other": 0}
    for m in per_contract.values():
        for k, v in m["ar_decomposition_count"].items():
            ar_totals[k] += v

    if unverifiable > 0:
        ar_pct = {f"{k.lower()}_pct": v / unverifiable for k, v in ar_totals.items()}
    else:
        ar_pct = {f"{k.lower()}_pct": 0.0 for k in ar_totals}

    total_non_unv      = sum(m["non_unverifiable_count"]    for m in per_contract.values())
    total_correct_gt   = sum(m["selective_correct_count"]   for m in per_contract.values())
    total_checked      = sum(m["engineering_checked"]       for m in per_contract.values())
    total_consistent   = sum(m["engineering_consistent"]    for m in per_contract.values())

    overall_selective    = total_correct_gt  / total_non_unv if total_non_unv else 1.0
    overall_engineering  = total_consistent  / total_checked if total_checked else 1.0

    all_bugs:          list[dict] = []
    all_non_rec:       dict[str, int] = {}
    all_ar_other:      list[dict] = []
    for m in per_contract.values():
        all_bugs.extend(m["engineering_bugs"])
        for op, c in m["non_recomputable_operators"].items():
            all_non_rec[op] = all_non_rec.get(op, 0) + c
        all_ar_other.extend(m["ar_other_samples"])

    return {
        "contract_id":                "Overall",
        "total":                      total,
        "compliant":                  compliant,
        "non_compliant":              non_compliant,
        "unverifiable":               unverifiable,
        "abstention_rate":            abstention_rate,
        "ar_decomposition_count":    ar_totals,
        **ar_pct,
        "non_unverifiable_count":     total_non_unv,
        "selective_correct_count":    total_correct_gt,
        "selective_accuracy":         overall_selective,
        "engineering_checked":        total_checked,
        "engineering_consistent":     total_consistent,
        "engineering_correctness":    overall_engineering,
        "engineering_bugs":           all_bugs,
        "non_recomputable_operators": all_non_rec,
        "ar_other_samples":           all_ar_other,
    }


# ============================================================
# 8. Output
# ============================================================
CSV_COLUMNS: list[str] = [
    "contract_id", "total", "compliant", "non_compliant", "unverifiable",
    "abstention_rate",
    "ar_dict_pct", "ar_context_pct", "ar_unit_pct", "ar_other_pct",
    "selective_accuracy", "engineering_correctness",
]


def _fmt(v):
    """Format floats to 4 decimal places; pass through other types."""
    return f"{v:.4f}" if isinstance(v, float) else v


def write_csv(rows: list[dict], overall: dict, path: Path) -> None:
    """Write per-contract rows + Overall row to CSV (UTF-8 BOM for Excel)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: _fmt(row.get(k)) for k in CSV_COLUMNS})
        writer.writerow({k: _fmt(overall.get(k)) for k in CSV_COLUMNS})


def write_json(per_contract: dict, overall: dict, path: Path) -> None:
    """Write full metrics dump (per_contract + overall + diagnostics) to JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"overall": overall, "per_contract": per_contract}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def print_summary(rows: list[dict], overall: dict) -> None:
    """Print a formatted ASCII table to console."""
    print()
    print("=" * 112)
    print("Abstention Rate + Selective Accuracy  —  Layer 1 Verification Audit")
    print("=" * 112)
    header = (
        f"{'Contract':<12}{'Total':>6}{'COMP':>6}{'NC':>4}{'UNV':>5}"
        f"{'Abst%':>8}{'ARdict%':>9}{'ARctx%':>9}{'ARunit%':>9}"
        f"{'SelAcc%':>9}{'EngCor%':>9}"
    )
    print(header)
    print("-" * 112)

    def _row(r: dict) -> str:
        return (
            f"{r['contract_id']:<12}"
            f"{r['total']:>6}{r['compliant']:>6}{r['non_compliant']:>4}{r['unverifiable']:>5}"
            f"{r['abstention_rate']*100:>7.1f}%"
            f"{r['ar_dict_pct']*100:>8.1f}%"
            f"{r['ar_context_pct']*100:>8.1f}%"
            f"{r['ar_unit_pct']*100:>8.1f}%"
            f"{r['selective_accuracy']*100:>8.1f}%"
            f"{r['engineering_correctness']*100:>8.1f}%"
        )

    for r in rows:
        print(_row(r))
    print("-" * 112)
    print(_row(overall))
    print("=" * 112)

    # Diagnostics
    print()
    print(f"Engineering audit: {overall['engineering_consistent']}/{overall['engineering_checked']} "
          f"recomputable verdicts consistent.")
    bugs = overall.get("engineering_bugs", [])
    if bugs:
        print(f"  [!] {len(bugs)} potential engineering inconsistencies — see JSON.")
    else:
        print("  [OK] No engineering inconsistencies detected.")

    non_rec = overall.get("non_recomputable_operators", {})
    if non_rec:
        non_rec_str = ", ".join(f"{op}={c}" for op, c in sorted(non_rec.items()))
        print(f"Non-recomputable operators (excluded from EngCor): {non_rec_str}")

    ar_other = overall.get("ar_other_samples", [])
    if ar_other:
        print(f"[!] {len(ar_other)} clauses in AR_other (unexpected reason patterns) — see JSON.")


# ============================================================
# 9. Main
# ============================================================
def main() -> None:
    print(f"Loading verified contracts from: {VERIFIED_DIR}")
    contracts = load_verified_contracts(VERIFIED_DIR)
    print(f"  Loaded {len(contracts)} contracts: {', '.join(sorted(contracts.keys()))}")

    rows:         list[dict] = []
    per_contract: dict[str, dict] = {}

    for cid in sorted(contracts.keys()):
        data = contracts[cid]
        abst = compute_per_contract_abstention(cid, data)
        sel  = compute_per_contract_selective_accuracy(cid, data)
        combined = {**abst, **sel}
        rows.append(combined)
        per_contract[cid] = combined

    overall = aggregate_metrics(per_contract)

    write_csv(rows, overall, CSV_PATH)
    write_json(per_contract, overall, JSON_PATH)
    print_summary(rows, overall)

    print()
    print(f"[OK] CSV written:  {CSV_PATH}")
    print(f"[OK] JSON written: {JSON_PATH}")


if __name__ == "__main__":
    # Best-effort UTF-8 on Windows console
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass
    main()
