"""Patch LL_77 — IDEMPOTENT version. Safe to re-run."""

import shutil
import py_compile
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\labor-chatbot")
VERIFIER = ROOT / "compliance_verifier.py"
CANONICAL = ROOT / "canonical_fields.py"

ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
print(f"Timestamp: {ts}\n")

shutil.copy(VERIFIER, ROOT / f"compliance_verifier.py.bak_pre_ll77_{ts}")
shutil.copy(CANONICAL, ROOT / f"canonical_fields.py.bak_pre_ll77_{ts}")
print("OK Backups\n")

v = VERIFIER.read_text(encoding="utf-8")

# (A) Helper
if "def compute_monthly_wage" in v:
    print("SKIP (A) helper exists")
else:
    HELPER = '''
# ============================================================
# LL_77 helper — حساب الأجر الشهري من مكوّنات الأجر
# ============================================================
_WAGE_COMPONENT_KEYS = (
    "الأجر_الأساسي",
    "الأجر_الاساسي",
    "بدل_السكن",
    "بدل_السكن_الشهري",
    "بدل_النقل",
    "بدل_المواصلات",
)


def compute_monthly_wage(extracted_values):
    """يحسب الأجر الشهري (أساسي + بدلات) — float أو None."""
    import re as _re
    if not isinstance(extracted_values, dict):
        return None
    total = 0.0
    found = False
    for key in _WAGE_COMPONENT_KEYS:
        raw = extracted_values.get(key)
        if not raw:
            continue
        match = _re.search(
            r"(\\d{1,3}(?:,\\d{3})*(?:\\.\\d+)?|\\d+(?:\\.\\d+)?)",
            str(raw)
        )
        if match:
            try:
                total += float(match.group(1).replace(",", ""))
                found = True
            except ValueError:
                pass
    return total if found else None


'''
    marker = "def compare_value("
    if v.count(marker) != 1:
        raise RuntimeError(f"compare_value count = {v.count(marker)}")
    v = v.replace(marker, HELPER + marker, 1)
    print("OK (A) helper added")

# (B) Signature
sig_new = "def compare_value(contract_value, contract_unit, threshold, contract_context=None):"
sig_old = "def compare_value(contract_value, contract_unit, threshold):"
if sig_new in v:
    print("SKIP (B) signature already updated")
elif sig_old in v:
    v = v.replace(sig_old, sig_new, 1)
    print("OK (B) signature updated")
else:
    raise RuntimeError("compare_value: no known signature form")

# (C) Dispatch for min_x_monthly_wage
if "min_x_monthly_wage" in v:
    print("SKIP (C) dispatch exists")
else:
    DISPATCH = '''    operator = threshold["operator"]

    # ─── حالة خاصة: min_x_monthly_wage (LL_77) ───
    if operator == "min_x_monthly_wage":
        if contract_context is None:
            contract_context = {}
        monthly_wage = contract_context.get("monthly_wage")
        if monthly_wage is None:
            return {
                "verdict": VERDICT_UNVERIFIABLE,
                "comparison_string": "—",
                "reason": "monthly_wage غير متوفر — مكوّنات الأجر مفقودة.",
            }
        if contract_unit != "sar":
            return {
                "verdict": VERDICT_UNVERIFIABLE,
                "comparison_string": "—",
                "reason": f"min_x_monthly_wage يتطلب unit='sar' (وجد '{contract_unit}').",
            }
        if contract_value is None:
            return {
                "verdict": VERDICT_UNVERIFIABLE,
                "comparison_string": "—",
                "reason": "قيمة العقد مفقودة.",
            }
        required_sar = threshold_value * float(monthly_wage)
        compliant_ll77 = contract_value >= required_sar
        verdict_ll77 = (
            VERDICT_COMPLIANT if compliant_ll77 else VERDICT_NON_COMPLIANT
        )
        return {
            "verdict": verdict_ll77,
            "comparison_string": (
                f"{contract_value} ريال ≥ {threshold_value} × "
                f"{monthly_wage:.2f} = {required_sar:.2f} ريال → {verdict_ll77}"
            ),
            "reason": "مقارنة حتمية ناجحة (min_x_monthly_wage).",
        }
'''
    anchor = '    operator = threshold["operator"]'
    if v.count(anchor) != 1:
        raise RuntimeError(f"anchor count = {v.count(anchor)}")
    v = v.replace(anchor, DISPATCH, 1)
    print("OK (C) dispatch added")

# (D) compare_value calls
def find_calls(content):
    locs = []
    pos = 0
    while True:
        idx = content.find("compare_value(", pos)
        if idx == -1:
            break
        if content[max(0, idx-4):idx] == "def ":
            pos = idx + 1
            continue
        start = idx + len("compare_value(")
        depth = 1
        i = start
        while i < len(content) and depth > 0:
            ch = content[i]
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        if depth == 0:
            locs.append((idx, i))
        pos = i + 1
    return locs

locs = find_calls(v)
to_fix = [(s, e) for s, e in locs if "contract_context" not in v[s+len("compare_value("):e]]
if not to_fix:
    print(f"SKIP (D) all {len(locs)} call(s) have contract_context")
else:
    for start, end in reversed(to_fix):
        v = v[:end] + ", contract_context=contract_context" + v[end:]
    print(f"OK (D) updated {len(to_fix)}/{len(locs)} call(s)")

# (E) monthly_wage injection
if "compute_monthly_wage(extracted_values)" in v:
    print("SKIP (E) injection exists")
else:
    def_marker = "def verify_contract(extracted_values, contract_context=None):"
    def_idx = v.find(def_marker)
    if def_idx == -1:
        raise RuntimeError("verify_contract def not found")
    old_init = '''    if contract_context is None:
        contract_context = {}'''
    NEW_INIT = '''    if contract_context is None:
        contract_context = {}

    # ─── حقن monthly_wage لـ LL_77 ───
    if "monthly_wage" not in contract_context:
        _mw = compute_monthly_wage(extracted_values)
        if _mw is not None:
            contract_context["monthly_wage"] = _mw'''
    init_idx = v.find(old_init, def_idx)
    if init_idx == -1:
        raise RuntimeError("init pattern not found in verify_contract")
    v = v[:init_idx] + NEW_INIT + v[init_idx + len(old_init):]
    print("OK (E) injection added")

VERIFIER.write_text(v, encoding="utf-8")
print(f"\nOK Saved compliance_verifier.py ({len(v):,} bytes)\n")

# (F) canonical_fields
c = CANONICAL.read_text(encoding="utf-8")
if "تعويض_الفسخ" in c:
    print("SKIP (F) تعويض_الفسخ exists")
else:
    ENTRY = '''    "تعويض_الفسخ": {
        "chunk_id": "LL_77",
        "canonical_field_prefix": "termination_compensation_floor",
        "verifiable": True,
        "arabic_label": "تعويض الفسخ التعسّفي",
    },
'''
    start_marker = "CANONICAL_FIELDS_MAP = {"
    start_idx = c.find(start_marker)
    if start_idx == -1:
        raise RuntimeError("CANONICAL_FIELDS_MAP not found")
    brace_pos = start_idx + len(start_marker) - 1
    depth = 1
    i = brace_pos + 1
    while i < len(c) and depth > 0:
        ch = c[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                break
        i += 1
    if depth != 0:
        raise RuntimeError("CANONICAL closing not found")
    insert_pos = i
    while insert_pos > 0 and c[insert_pos - 1] != "\n":
        insert_pos -= 1
    c = c[:insert_pos] + ENTRY + c[insert_pos:]
    print("OK (F) تعويض_الفسخ added")
CANONICAL.write_text(c, encoding="utf-8")
print(f"OK Saved canonical_fields.py ({len(c):,} bytes)\n")

# Syntax
print("=" * 60)
for path in (VERIFIER, CANONICAL):
    try:
        py_compile.compile(str(path), doraise=True)
        print(f"OK syntax: {path.name}")
    except py_compile.PyCompileError as e:
        print(f"FAIL: {path.name}: {e}")
        raise
print("=" * 60)