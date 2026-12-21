"""
insert_thresholds_batch.py
سكريبت إدراج دفعات إضافية من العتبات المُراجَعة (Batch 2+).

الفرق عن insert_thresholds.py:
  - يقبل اسم ملف الدفعة كمُعامل (آخر مُعامل أو الافتراضي).
  - يفحص التكرار: إذا كانت عتبة بنفس (chunk_id + canonical_field) موجودة،
    يتخطّاها دون خطأ — بدلاً من رفض الإدراج كاملاً.
  - يطبع ملخّصاً بالصفوف المُضافة والمُتخطّاة.

الاستخدام:
  python insert_thresholds_batch.py                          # يستخدم الافتراضي
  python insert_thresholds_batch.py <filename.json>          # ملف محدّد
"""

import json
import sys
from supabase import create_client, Client

from src.config import SUPABASE_URL, SUPABASE_KEY

# ============================================================
# فحص أولي
# ============================================================
if not SUPABASE_URL or not SUPABASE_KEY:
    print("❌ خطأ: SUPABASE_URL أو SUPABASE_KEY غير محمّلة من .env")
    sys.exit(1)

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# ============================================================
# الثوابت
# ============================================================
DEFAULT_INPUT_FILE = "extracted_thresholds_batch2_reviewed.json"
TABLE_NAME = "article_thresholds"


# ============================================================
# قراءة ملف الدفعة
# ============================================================
def load_batch_file(filepath):
    """
    تقرأ ملف الدفعة المُراجَع وتتحقق من سلامته.
    """
    print(f"\n📂 قراءة {filepath}...")

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"❌ الملف غير موجود: {filepath}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"❌ خطأ في صياغة JSON: {e}")
        sys.exit(1)

    metadata = data.get("metadata", {})
    if not metadata:
        print("❌ الملف لا يحتوي على metadata.")
        sys.exit(1)

    # الفحص الأمني الأهم — أن الملف مُراجَع بشرياً
    if not metadata.get("reviewed_by_human", False):
        print("❌ الملف غير مُراجَع بشرياً (reviewed_by_human != true)")
        print("   الإدراج مرفوض لحماية سلامة البيانات.")
        sys.exit(1)

    print(f"✅ الملف مُراجَع بشرياً")

    results = data.get("results", [])
    total_thresholds = sum(len(r.get("thresholds", [])) for r in results)

    if total_thresholds == 0:
        print("❌ الملف لا يحتوي على أي عتبات.")
        sys.exit(1)

    batch_num = metadata.get("batch", "غير محدّد")
    print(f"✅ الدفعة رقم: {batch_num}")
    print(f"✅ عدد العتبات: {total_thresholds}")

    return data


# ============================================================
# فحص التكرار
# ============================================================
def check_existing_thresholds():
    """
    تجلب كل (chunk_id, canonical_field) الموجودة حالياً في الجدول.
    تُستخدم لاكتشاف التكرار قبل الإدراج.
    """
    print(f"\n🔍 فحص الصفوف الموجودة في {TABLE_NAME}...")

    try:
        response = (
            supabase.table(TABLE_NAME)
            .select("chunk_id, canonical_field")
            .execute()
        )
    except Exception as e:
        print(f"❌ فشل الاتصال بـ Supabase: {e}")
        sys.exit(1)

    existing = {(r["chunk_id"], r["canonical_field"]) for r in response.data}
    print(f"✅ الصفوف الحالية في الجدول: {len(existing)}")

    return existing


# ============================================================
# إدراج مع فحص التكرار
# ============================================================
def insert_batch(data, existing_keys):
    """
    تُدرج عتبات الدفعة، متجاهلةً المكرّرات.
    """
    print(f"\n📝 بدء الإدراج صفاً صفاً...")

    # جمع كل العتبات من الدفعة
    rows_to_insert = []
    for article in data["results"]:
        chunk_id = article["chunk_id"]
        for threshold in article.get("thresholds", []):
            row = {
                "chunk_id": chunk_id,
                "canonical_field": threshold["canonical_field"],
                "operator": threshold["operator"],
                "value": threshold["value"],
                "unit": threshold["unit"],
                "source_quote": threshold["source_quote"],
                "applies_when": threshold.get("applies_when"),
                "verified_by_human": True,
            }
            rows_to_insert.append(row)

    total_rows = len(rows_to_insert)
    print(f"   إجمالي العتبات في الدفعة: {total_rows}\n")

    inserted = []
    skipped = []
    failed = []

    for i, row in enumerate(rows_to_insert, start=1):
        key = (row["chunk_id"], row["canonical_field"])

        # فحص التكرار
        if key in existing_keys:
            print(
                f"  [{i:2}/{total_rows}]  ⏭️  تُخطّى (موجودة): "
                f"{row['chunk_id']} / {row['canonical_field']}"
            )
            skipped.append(row)
            continue

        # محاولة الإدراج
        try:
            response = (
                supabase.table(TABLE_NAME)
                .insert(row)
                .execute()
            )

            if response.data:
                inserted_id = response.data[0]["id"]
                print(
                    f"  [{i:2}/{total_rows}]  ✅ "
                    f"id={inserted_id:<3}  {row['chunk_id']:<7}  {row['canonical_field']}"
                )
                inserted.append(response.data[0])
            else:
                print(
                    f"  [{i:2}/{total_rows}]  ⚠️  لم يرجع response.data لـ "
                    f"{row['chunk_id']} / {row['canonical_field']}"
                )
                failed.append(row)

        except Exception as e:
            print(
                f"  [{i:2}/{total_rows}]  ❌ فشل: "
                f"{row['chunk_id']} / {row['canonical_field']}"
            )
            print(f"         السبب: {e}")
            failed.append(row)

    # تقرير نهائي
    print(f"\n{'=' * 60}")
    print(f"  تقرير إدراج الدفعة")
    print(f"{'=' * 60}")
    print(f"  ✅ مُدرَجة:  {len(inserted)}/{total_rows}")
    print(f"  ⏭️  مُتخطّاة: {len(skipped)}/{total_rows}  (موجودة مسبقاً)")
    print(f"  ❌ فاشلة:   {len(failed)}/{total_rows}")

    return {
        "total": total_rows,
        "inserted": len(inserted),
        "skipped": len(skipped),
        "failed": len(failed),
    }


# ============================================================
# الدالة الرئيسية
# ============================================================
def main():
    print("=" * 60)
    print("  سكريبت إدراج دفعة إضافية من العتبات")
    print("  Insert Additional Threshold Batch")
    print("=" * 60)

    # معالجة المُعاملات
    if len(sys.argv) > 1:
        filepath = sys.argv[1]
    else:
        filepath = DEFAULT_INPUT_FILE
        print(f"ℹ️ لم يُحدَّد ملف — يستخدم الافتراضي: {filepath}")

    # المرحلة 1: قراءة الدفعة
    data = load_batch_file(filepath)

    # المرحلة 2: فحص الصفوف الموجودة
    existing_keys = check_existing_thresholds()

    # المرحلة 3: الإدراج
    stats = insert_batch(data, existing_keys)

    # المرحلة 4: التقرير النهائي
    print(f"\n{'=' * 60}")
    if stats["failed"] == 0:
        print("  ✅ اكتمل إدراج الدفعة بنجاح")
    else:
        print("  ⚠️ اكتمل إدراج الدفعة مع أخطاء")
    print(f"{'=' * 60}")
    print(f"\n  للتحقق من Supabase، نفّذي:")
    print(f"  SELECT COUNT(*) FROM {TABLE_NAME};")
    print(f"  (يجب أن تظهر 12 صفاً بعد هذه الدفعة)")
    print(f"{'=' * 60}")

    if stats["failed"] > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()