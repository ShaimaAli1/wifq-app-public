"""
audit_unverifiable.py
تدقيق بنود UNVERIFIABLE في العقود الـ9 المُختبَرة.

⚠️ هذا سكريبت قراءة فقط — لا يُعدّل أيّ ملفّ.

يقرأ من: contracts/verified/*.json
يُنتج: تقرير وحدة الـ console + ملفّ ملخّص JSON اختياريّ.

التشغيل:
  python audit_unverifiable.py
"""
import json
import os
from collections import Counter, defaultdict
from pathlib import Path


VERIFIED_DIR = Path("contracts/verified")


def load_verified_contracts():
    """تحميل كلّ ملفّات العقود المُحقَّقة."""
    if not VERIFIED_DIR.exists():
        print(f"❌ المجلّد {VERIFIED_DIR} غير موجود.")
        print("   عدّلي VERIFIED_DIR في أعلى السكريبت ليُشير للمسار الصحيح.")
        return []

    files = sorted(VERIFIED_DIR.glob("*.json"))
    print(f"📂 وُجد {len(files)} ملفّ عقد في {VERIFIED_DIR}")
    contracts = []
    for f in files:
        try:
            with open(f, "r", encoding="utf-8") as fp:
                data = json.load(fp)
            contracts.append({"file": f.name, "data": data})
        except Exception as e:
            print(f"  ⚠️  تخطّي {f.name}: {e}")
    return contracts


def extract_clauses(contract_data):
    """
    استخراج بنود العقد من البنية — مرن لعدة احتمالات.
    يبحث عن مفاتيح شائعة: 'clauses', 'verified_clauses', 'results', 'items'
    """
    for key in ["clauses", "verified_clauses", "results", "items", "verification_results"]:
        if key in contract_data and isinstance(contract_data[key], list):
            return contract_data[key]
    # محاولة أخيرة: لو الـ JSON نفسه list
    if isinstance(contract_data, list):
        return contract_data
    return []


def get_status(clause):
    """استخراج status من البند — مرن لعدّة أسماء حقول."""
    for key in ["status", "verdict", "compliance_status", "result"]:
        if key in clause:
            return clause[key]
    return None


def get_canonical_key(clause):
    """استخراج canonical_key من البند."""
    for key in ["canonical_key", "key", "field", "clause_key"]:
        if key in clause:
            return clause[key]
    return "unknown"


def get_article(clause):
    """استخراج المادة المرجعيّة."""
    for key in ["article_id", "article", "law_article", "reference_article"]:
        if key in clause:
            return clause[key]
    return None


def main():
    print("=" * 70)
    print("  Audit UNVERIFIABLE — تدقيق البنود غير المتحقَّقة")
    print("=" * 70)

    contracts = load_verified_contracts()
    if not contracts:
        return

    # ─── 1) إحصاء عامّ ───
    total_clauses = 0
    status_counter = Counter()
    unverifiable_by_key = Counter()
    unverifiable_by_contract = defaultdict(int)
    unverifiable_articles = Counter()
    unverifiable_samples = defaultdict(list)  # أمثلة لكلّ key

    for c in contracts:
        clauses = extract_clauses(c["data"])
        for clause in clauses:
            total_clauses += 1
            status = get_status(clause)
            status_counter[status] += 1

            if status == "UNVERIFIABLE":
                key = get_canonical_key(clause)
                article = get_article(clause)
                unverifiable_by_key[key] += 1
                unverifiable_by_contract[c["file"]] += 1
                if article:
                    unverifiable_articles[article] += 1
                # احفظ أوّل 2 من كلّ key للعيّنة
                if len(unverifiable_samples[key]) < 2:
                    unverifiable_samples[key].append({
                        "contract": c["file"],
                        "article": article,
                    })

    # ─── 2) التقرير الإجماليّ ───
    print(f"\n📊 الإحصاء العامّ")
    print(f"  إجماليّ البنود في 9 عقود: {total_clauses}")
    for status, count in status_counter.most_common():
        pct = (count / total_clauses * 100) if total_clauses else 0
        print(f"  {status}: {count} ({pct:.1f}%)")

    n_unverifiable = status_counter.get("UNVERIFIABLE", 0)
    if n_unverifiable == 0:
        print("\nلا بنود UNVERIFIABLE — لا حاجة للتدقيق.")
        return

    # ─── 3) UNVERIFIABLE — مرتّبة حسب التكرار ───
    print(f"\n📋 UNVERIFIABLE حسب canonical_key (الأعلى تكراراً أولاً)")
    print(f"   ({len(unverifiable_by_key)} مفتاح مختلف، إجماليّ {n_unverifiable} بند)")
    print("─" * 70)
    print(f"{'#':<3} {'canonical_key':<40} {'#تكرار':<8} {'%':<6} مثال مادة")
    print("─" * 70)
    for i, (key, count) in enumerate(unverifiable_by_key.most_common(), 1):
        pct = (count / n_unverifiable * 100) if n_unverifiable else 0
        sample = unverifiable_samples[key][0] if unverifiable_samples[key] else {}
        article = sample.get("article", "—")
        print(f"{i:<3} {key:<40} {count:<8} {pct:<6.1f} {article}")

    # ─── 4) UNVERIFIABLE حسب العقد ───
    print(f"\n📋 UNVERIFIABLE حسب العقد")
    print("─" * 70)
    for contract, count in sorted(unverifiable_by_contract.items()):
        print(f"  {contract}: {count} بند")

    # ─── 5) أكثر المواد التي تُسبّب UNVERIFIABLE ───
    if unverifiable_articles:
        print(f"\n📋 المواد المُتكرّرة في UNVERIFIABLE")
        print("─" * 70)
        for article, count in unverifiable_articles.most_common(10):
            print(f"  {article}: {count} مرّة")

    # ─── 6) حفظ ملخّص JSON ───
    summary = {
        "total_clauses": total_clauses,
        "status_breakdown": dict(status_counter),
        "unverifiable_total": n_unverifiable,
        "unverifiable_by_key": dict(unverifiable_by_key),
        "unverifiable_by_contract": dict(unverifiable_by_contract),
        "unverifiable_by_article": dict(unverifiable_articles),
        "unique_keys_count": len(unverifiable_by_key),
    }
    output_file = "audit_unverifiable_summary.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"\n💾 ملخّص محفوظ في: {output_file}")
    print("=" * 70)
    print(f"\n🎯 الخطوة التالية: راجعي القائمة أعلاه")
    print(f"   - المفاتيح ذات التكرار العالي = مرشّحات Wave-2 (تحتاج عتبات)")
    print(f"   - المفاتيح الإداريّة (مثل أسماء، تواريخ تعسّفيّة) = inherently UNVERIFIABLE")


if __name__ == "__main__":
    main()
