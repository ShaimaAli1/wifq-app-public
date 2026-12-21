"""
insert_thresholds.py
سكريبت إدراج العتبات المُراجَعة في جدول article_thresholds.

يقرأ extracted_thresholds_reviewed.json ويُدرج العتبات في Supabase
بعد فحوصات أمان صارمة:
  1. التأكد أن الملف مُراجَع بشرياً.
  2. التأكد أن الجدول فارغ (لتجنّب التكرار).
  3. الإدراج صفاً صفاً مع تقرير مفصّل.
"""

import json
import sys
from supabase import create_client, Client

# استيراد المفاتيح من config.py الموجود مسبقاً في المشروع
from src.config import SUPABASE_URL, SUPABASE_KEY

# ============================================================
# فحص أولي — التأكد أن المفاتيح محمّلة
# ============================================================
if not SUPABASE_URL or not SUPABASE_KEY:
    print("❌ خطأ: SUPABASE_URL أو SUPABASE_KEY غير محمّلة من .env")
    print("   تأكّدي أن ملف .env موجود في C:\\labor-chatbot\\ ويحتوي على المتغيّرين.")
    sys.exit(1)

# ============================================================
# إنشاء عميل Supabase
# ============================================================
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# ============================================================
# الثوابت
# ============================================================
INPUT_FILE = "extracted_thresholds_reviewed.json"
TABLE_NAME = "article_thresholds"

# ============================================================
# دالة تحميل الملف المُراجَع
# ============================================================
def load_reviewed_file():
    """
    تقرأ extracted_thresholds_reviewed.json وتتحقق من صحته.

    Returns:
        dict: محتوى الملف كـ dict.

    Raises:
        SystemExit: إذا فشل أي فحص من فحوصات السلامة.
    """
    print(f"\n📂 قراءة {INPUT_FILE}...")

    # الفحص 1: وجود الملف
    try:
        with open(INPUT_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"❌ الملف غير موجود: {INPUT_FILE}")
        print("   شغّلي threshold_extractor.py أولاً ثم أجري المراجعة البشرية.")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"❌ الملف فيه خطأ في صياغة JSON: {e}")
        sys.exit(1)

    # الفحص 2: وجود metadata
    metadata = data.get("metadata", {})
    if not metadata:
        print("❌ الملف لا يحتوي على metadata.")
        sys.exit(1)

    # الفحص 3: الأهم — أن الملف مُراجَع بشرياً
    if not metadata.get("reviewed_by_human", False):
        print("❌ الملف غير مُراجَع بشرياً (reviewed_by_human != true)")
        print("   الإدراج مرفوض لحماية سلامة البيانات.")
        print("   أجري المراجعة البشرية أولاً، ثم أضيفي reviewed_by_human: true في metadata.")
        sys.exit(1)

    print(f"✅ الملف مُراجَع بشرياً (reviewed_by_human = true)")

    # الفحص 4: عدّ العتبات
    results = data.get("results", [])
    total_thresholds = sum(len(r.get("thresholds", [])) for r in results)

    if total_thresholds == 0:
        print("❌ الملف لا يحتوي على أي عتبات للإدراج.")
        sys.exit(1)

    print(f"✅ عدد العتبات في الملف: {total_thresholds}")

    return data

# ============================================================
# دالة فحص فراغ الجدول
# ============================================================
def check_table_empty():
    """
    تتحقق من أن جدول article_thresholds فارغ.

    Returns:
        int: عدد الصفوف الحالية في الجدول.

    Raises:
        SystemExit: إذا الجدول ليس فارغاً (حماية من التكرار).
    """
    print(f"\n🔍 فحص جدول {TABLE_NAME}...")

    try:
        response = (
            supabase.table(TABLE_NAME)
            .select("id", count="exact")
            .execute()
        )
    except Exception as e:
        print(f"❌ فشل الاتصال بـ Supabase: {e}")
        sys.exit(1)

    row_count = response.count if response.count is not None else 0

    if row_count > 0:
        print(f"⚠️ الجدول يحتوي على {row_count} صف.")
        print("   لمنع التكرار، الإدراج مرفوض.")
        print("   إذا أردتِ إعادة الإدراج، امسحي الصفوف يدوياً أولاً:")
        print(f"   SQL: TRUNCATE TABLE {TABLE_NAME} RESTART IDENTITY;")
        sys.exit(1)

    print(f"✅ الجدول فارغ (0 صفوف) — جاهز للإدراج")
    return row_count


# ============================================================
# دالة الإدراج الفعلي
# ============================================================
def insert_thresholds(data):
    """
    تُدرج كل العتبات المُراجَعة في جدول article_thresholds.

    Args:
        data (dict): محتوى extracted_thresholds_reviewed.json.

    Returns:
        dict: إحصاءات الإدراج.
    """
    print(f"\n📝 بدء الإدراج صفاً صفاً...")

    # جمع كل العتبات من كل المواد في قائمة مسطّحة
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
    print(f"   إجمالي العتبات التي ستُدرَج: {total_rows}\n")

    success_count = 0
    failed_rows = []

    # الإدراج صفاً صفاً
    for i, row in enumerate(rows_to_insert, start=1):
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
                success_count += 1
            else:
                print(
                    f"  [{i:2}/{total_rows}]  ⚠️  لم يرجع response.data لـ "
                    f"{row['chunk_id']} / {row['canonical_field']}"
                )
                failed_rows.append(row)

        except Exception as e:
            print(
                f"  [{i:2}/{total_rows}]  ❌ فشل: "
                f"{row['chunk_id']} / {row['canonical_field']}"
            )
            print(f"         السبب: {e}")
            failed_rows.append(row)

    # تقرير نهائي
    print(f"\n{'='*60}")
    print(f"  تقرير الإدراج")
    print(f"{'='*60}")
    print(f"  ✅ نجحت:  {success_count}/{total_rows}")
    print(f"  ❌ فشلت:  {len(failed_rows)}/{total_rows}")

    return {
        "total": total_rows,
        "success": success_count,
        "failed": len(failed_rows),
        "failed_rows": failed_rows,
    }


# ============================================================
# الدالة الرئيسية — ربط كل شيء
# ============================================================
def main():
    """
    الدالة الرئيسية: تُنفّذ الإدراج بالترتيب الآمن:
    1. قراءة الملف المُراجَع والتحقق من سلامته.
    2. فحص فراغ الجدول.
    3. الإدراج الفعلي صفاً صفاً.
    4. طباعة تقرير نهائي.
    """
    print("=" * 60)
    print("  سكريبت إدراج العتبات المُراجَعة في Supabase")
    print("  Insert Reviewed Thresholds into article_thresholds")
    print("=" * 60)

    # المرحلة 1: قراءة الملف
    data = load_reviewed_file()

    # المرحلة 2: فحص الجدول
    check_table_empty()

    # المرحلة 3: الإدراج
    stats = insert_thresholds(data)

    # المرحلة 4: التقرير النهائي
    print(f"\n{'=' * 60}")
    if stats["failed"] == 0:
        print("  ✅ اكتمل الإدراج بنجاح كامل")
    else:
        print("  ⚠️ اكتمل الإدراج مع أخطاء جزئية")
    print(f"{'=' * 60}")
    print(f"  عتبات مُدرَجة:  {stats['success']}/{stats['total']}")
    print(f"  عتبات فاشلة:   {stats['failed']}/{stats['total']}")
    print(f"\n  للتحقق من Supabase، نفّذي هذا الاستعلام في SQL Editor:")
    print(f"  SELECT COUNT(*) FROM {TABLE_NAME};")
    print(f"{'=' * 60}")

    # رمز الخروج
    if stats["failed"] > 0:
        sys.exit(1)


# ============================================================
# نقطة الدخول
# ============================================================
if __name__ == "__main__":
    main()