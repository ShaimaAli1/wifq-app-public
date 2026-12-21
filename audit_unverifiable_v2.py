"""
audit_unverifiable_v2.py
نسخة محدَّثة — تستخدم الحقول الفعليّة: verdict, arabic_key, reason
وتدعم بنيتَين: contract_verified.json + verify_only_report.json

⚠️ قراءة فقط — لا يُعدّل أيّ ملفّ.
"""
import json
from collections import Counter, defaultdict
from pathlib import Path


VERIFIED_DIR = Path("contracts/verified")


def extract_clauses(data):
    """مرن للبنيتَين."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        # contract_verified.json: 'clauses' أو 'verified_clauses' أو 'results'
        for key in ["clauses", "verified_clauses", "results", "verification_results"]:
            if key in data and isinstance(data[key], list):
                return data[key]
        # verify_only_report: قد يكون نتائج مُجمَّعة لـ9 عقود
        # ابحث عن أيّ list فيها clauses
        for k, v in data.items():
            if isinstance(v, list) and v and isinstance(v[0], dict) and "verdict" in v[0]:
                return v
            # nested: contract_X → {clauses: [...]}
            if isinstance(v, dict):
                sub = extract_clauses(v)
                if sub:
                    return sub
    return []


def extract_all_clauses_with_context(data, source_file):
    """يستخرج كل البنود مع تتبّع العقد الأصليّ لو ممكن."""
    clauses = []
    if isinstance(data, list):
        for c in data:
            clauses.append({"contract_id": source_file, "clause": c})
    elif isinstance(data, dict):
        # هل هذا ملفّ عقد واحد؟
        direct = extract_clauses(data)
        if direct:
            for c in direct:
                clauses.append({"contract_id": source_file, "clause": c})
        else:
            # ربّما هيكل nested: {contract_1: {...}, contract_2: {...}}
            for k, v in data.items():
                if isinstance(v, dict):
                    sub_clauses = extract_clauses(v)
                    for c in sub_clauses:
                        clauses.append({"contract_id": f"{source_file}::{k}", "clause": c})
                elif isinstance(v, list) and v and isinstance(v[0], dict):
                    if "verdict" in v[0] or "status" in v[0]:
                        for c in v:
                            clauses.append({"contract_id": f"{source_file}::{k}", "clause": c})
    return clauses


def main():
    print("=" * 70)
    print("  Audit UNVERIFIABLE v2 — تدقيق محدَّث")
    print("=" * 70)

    if not VERIFIED_DIR.exists():
        print(f"❌ {VERIFIED_DIR} غير موجود.")
        return

    files = sorted(VERIFIED_DIR.glob("*.json"))
    print(f"\n📂 {len(files)} ملفّ في {VERIFIED_DIR}:")
    for f in files:
        print(f"  - {f.name} ({f.stat().st_size} bytes)")

    all_clauses = []
    for f in files:
        try:
            with open(f, "r", encoding="utf-8") as fp:
                data = json.load(fp)
            clauses = extract_all_clauses_with_context(data, f.name)
            print(f"  → {f.name}: {len(clauses)} بند مُستخرَج")
            all_clauses.extend(clauses)
        except Exception as e:
            print(f"  ⚠️  {f.name}: {e}")

    if not all_clauses:
        print("\n❌ لا بنود مُستخرَجة. فحصي البنية يدويّاً.")
        return

    # ─── إحصاء ───
    verdict_counter = Counter()
    unverifiable_by_key = Counter()
    unverifiable_by_reason = Counter()
    unverifiable_by_contract = defaultdict(int)
    samples_by_key = defaultdict(list)
    samples_by_reason = defaultdict(list)

    for entry in all_clauses:
        clause = entry["clause"]
        contract_id = entry["contract_id"]

        verdict = clause.get("verdict") or clause.get("status") or "UNKNOWN"
        verdict_counter[verdict] += 1

        if verdict == "UNVERIFIABLE":
            key = clause.get("arabic_key") or clause.get("canonical_key") or "no_key"
            reason = clause.get("reason") or "no_reason"
            unverifiable_by_key[key] += 1
            unverifiable_by_reason[reason] += 1
            unverifiable_by_contract[contract_id] += 1

            if len(samples_by_key[key]) < 2:
                samples_by_key[key].append({
                    "contract": contract_id,
                    "reason": reason,
                    "value": clause.get("arabic_value"),
                })
            if len(samples_by_reason[reason]) < 3:
                samples_by_reason[reason].append({
                    "key": key,
                    "value": clause.get("arabic_value"),
                })

    total = len(all_clauses)
    n_unv = verdict_counter.get("UNVERIFIABLE", 0)

    print(f"\n📊 الإحصاء العامّ ({total} بند)")
    for verdict, count in verdict_counter.most_common():
        pct = (count / total * 100) if total else 0
        print(f"  {verdict}: {count} ({pct:.1f}%)")

    if n_unv == 0:
        return

    # ─── ⭐ التحليل الأهمّ: حسب reason ───
    print(f"\n🎯 UNVERIFIABLE حسب السبب (reason) — الأهمّ للتصنيف:")
    print("─" * 70)
    for i, (reason, count) in enumerate(unverifiable_by_reason.most_common(), 1):
        pct = (count / n_unv * 100) if n_unv else 0
        print(f"\n{i}. [{count} بند، {pct:.1f}%] {reason}")
        sample_keys = list({s["key"] for s in samples_by_reason[reason]})[:5]
        print(f"   عيّنة مفاتيح: {sample_keys}")

    # ─── حسب arabic_key ───
    print(f"\n📋 UNVERIFIABLE حسب arabic_key (أعلى 20 تكراراً)")
    print("─" * 70)
    print(f"{'#':<3} {'arabic_key':<40} {'#':<5} السبب الأشيع")
    for i, (key, count) in enumerate(unverifiable_by_key.most_common(20), 1):
        sample_reason = samples_by_key[key][0]["reason"] if samples_by_key[key] else ""
        sample_reason = sample_reason[:35] + "..." if len(sample_reason) > 35 else sample_reason
        print(f"{i:<3} {key:<40} {count:<5} {sample_reason}")

    # ─── حسب العقد ───
    print(f"\n📋 UNVERIFIABLE حسب العقد/المصدر")
    for cid, count in sorted(unverifiable_by_contract.items()):
        print(f"  {cid}: {count}")

    # ─── حفظ ───
    summary = {
        "total_clauses": total,
        "verdict_breakdown": dict(verdict_counter),
        "unverifiable_total": n_unv,
        "by_reason": {r: c for r, c in unverifiable_by_reason.most_common()},
        "by_key_top20": dict(unverifiable_by_key.most_common(20)),
        "by_contract": dict(unverifiable_by_contract),
    }
    with open("audit_unverifiable_summary_v2.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(f"\n💾 محفوظ: audit_unverifiable_summary_v2.json")
    print("=" * 70)


if __name__ == "__main__":
    main()
