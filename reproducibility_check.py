"""
reproducibility_check.py
اختبار قابلية إعادة الإنتاج (byte-level) للطبقة الحتمية Layer 1 عبر SHA-256.

الفكرة:
  - لكل عقد مُقطّع في contracts/segmented/contract*_clauses.json:
      * نبني السياق والقيم بنفس مسار الإنتاج (build_context_from_metadata + flatten_extracted_values)
      * نُشغّل verify_contract() عدّة مرّات (N_RUNS)
      * نحسب SHA-256 لكلّ تقرير ناتج (تسلسل JSON قانوني: sort_keys + ensure_ascii=False)
      * نتحقّق أنّ كلّ الـ digests متطابقة لنفس المدخل
  - مخرجات verify_contract حتميّة ولا تحتوي طوابع زمنية، لذا تُجزّأ مباشرة دون حذف أي حقول.

التشغيل (من جذر المشروع، مع .env فعّال لاتصال Supabase):
    python reproducibility_check.py

الناتج:
    - جدول في الـ Terminal
    - contracts/verified/reproducibility_metrics.json
"""

import os
import sys
import json
import hashlib
from pathlib import Path

# نفس الدوال المستخدمة في batch_test.py — لضمان مطابقة مسار الإنتاج
from test_verifier_on_contract import (
    build_context_from_metadata,
    flatten_extracted_values,
)
from compliance_verifier import verify_contract

# ============================================================
# الإعدادات
# ============================================================
SEGMENTED_DIR = Path("contracts/segmented")
OUTPUT_PATH   = Path("contracts/verified/reproducibility_metrics.json")
N_RUNS        = 5   # عدد التشغيلات المستقلّة لكلّ عقد


def canonical_digest(report: dict) -> str:
    """SHA-256 لتسلسل JSON قانوني للتقرير الحتمي."""
    payload = json.dumps(report, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def run_once(clauses_path: Path) -> str:
    """يبني المدخلات ويشغّل verify_contract مرّة واحدة ويعيد الـ digest."""
    with open(clauses_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    metadata = data["contract_metadata"]
    clauses  = data["clauses"]
    context  = build_context_from_metadata(metadata, clauses)
    combined_values, _, _ = flatten_extracted_values(clauses)
    report = verify_contract(combined_values, context)
    return canonical_digest(report)


def main():
    files = sorted(SEGMENTED_DIR.glob("contract*_clauses.json"))
    if not files:
        print(f"❌ لا توجد ملفات في {SEGMENTED_DIR}")
        sys.exit(1)

    print("=" * 70)
    print(f"  Reproducibility check — {len(files)} عقد × {N_RUNS} تشغيلات")
    print("=" * 70)

    per_contract = {}
    all_reproducible = True

    for path in files:
        cid = path.name.removesuffix("_clauses.json")
        digests = []
        for _ in range(N_RUNS):
            digests.append(run_once(path))
        identical = len(set(digests)) == 1
        all_reproducible = all_reproducible and identical
        per_contract[cid] = {
            "runs": N_RUNS,
            "identical_across_runs": identical,
            "distinct_digests": len(set(digests)),
            "digest": digests[0],
        }
        mark = "✅" if identical else "❌"
        print(f"  {mark} {cid:12s} | distinct digests: {len(set(digests))} | {digests[0][:16]}…")

    summary = {
        "n_contracts": len(files),
        "n_runs_per_contract": N_RUNS,
        "total_executions": len(files) * N_RUNS,
        "all_reproducible": all_reproducible,
        "per_contract": per_contract,
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("-" * 70)
    print(f"  النتيجة: {'كل العقود متطابقة عبر التشغيلات ✅' if all_reproducible else 'يوجد اختلاف ❌'}")
    print(f"  عدد العقود: {len(files)} | تشغيلات لكل عقد: {N_RUNS} | إجمالي التنفيذ: {len(files)*N_RUNS}")
    print(f"  حُفظت المخرجات في: {OUTPUT_PATH}")
    print("=" * 70)


if __name__ == "__main__":
    main()
