"""
verify_target_articles.py
─────────────────────────────────────────────────────────────────
تحقّق من وجود المواد المُستهدَفة في جدول law_chunks قبل إضافة
عتبات جديدة إلى article_thresholds.

الاستخدام (من جذر المشروع C:\\labor-chatbot):
    python verify_target_articles.py

المخرجات:
    - قائمة المواد الموجودة بمطابقة تامّة لـ chunk_id.
    - قائمة المفقودة (مع بحث بادئة احتياطي للقبض على variants).
    - ملخّص يُحدّد المواد التي يمكن المتابعة بها مباشرةً.

ملاحظة: لا يكتب أيّ شيء في قاعدة البيانات — قراءة فقط.
"""

import sys
from supabase import create_client
from src.config import SUPABASE_URL, SUPABASE_KEY


# المواد المُستهدَفة لإضافة عتبات جديدة
# (chunk_id → الموضوع المُختصر للعرض)
TARGET_CHUNKS = {
    "LL_84":  "مكافأة نهاية الخدمة",
    "LL_55":  "تحوّل العقد محدّد المدة إلى غير محدّد",
    "LL_92":  "حدّ الحسم من الأجر",
    "LL_151": "إجازة الوضع",
    "LL_113": "إجازة الحج",
    "LL_114": "إجازات اجتماعية (زواج/وفاة/أبوّة)",
    "LL_152": "ساعة الرضاعة",
}


def check_exact(supabase, chunk_id):
    """فحص بمطابقة تامّة لـ chunk_id. يُرجع dict أو None."""
    response = (
        supabase.table("law_chunks")
        .select("*")
        .eq("chunk_id", chunk_id)
        .execute()
    )
    return response.data[0] if response.data else None


def check_fuzzy(supabase, chunk_id):
    """
    فحص بادئة للقبض على variants محتملة.
    يُرجع قائمة chunk_ids المطابقة للنمط '{chunk_id}%'.
    """
    response = (
        supabase.table("law_chunks")
        .select("chunk_id")
        .like("chunk_id", f"{chunk_id}%")
        .execute()
    )
    return [r["chunk_id"] for r in response.data] if response.data else []


def main():
    # تحقّق من المفاتيح
    if not SUPABASE_URL or not SUPABASE_KEY:
        print("❌ خطأ: SUPABASE_URL أو SUPABASE_KEY غير محمّلة من .env")
        sys.exit(1)

    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

    print("=" * 72)
    print("  تحقّق من وجود المواد المُستهدَفة في جدول law_chunks")
    print("=" * 72)

    found = []
    missing = []
    variants_detected = {}

    for chunk_id, topic in TARGET_CHUNKS.items():
        try:
            row = check_exact(supabase, chunk_id)
        except Exception as e:
            print(f"❌ فشل الاستعلام عن {chunk_id}: {e}")
            sys.exit(1)

        if row:
            display = (
                row.get("article_number_display")
                or row.get("article_number")
                or "?"
            )
            source = row.get("source", "?")
            print(f"  ✅ {chunk_id:8s} → المادة {display}  |  {topic}")
            found.append(chunk_id)
        else:
            # بحث بادئة احتياطي
            try:
                variants = check_fuzzy(supabase, chunk_id)
            except Exception:
                variants = []

            if variants:
                print(f"  ⚠️  {chunk_id:8s} → غير موجود حرفياً، لكن وُجدت variants:")
                for v in variants:
                    print(f"        ↳ {v}")
                variants_detected[chunk_id] = variants
            else:
                print(f"  ❌ {chunk_id:8s} → غير موجود          |  {topic}")
            missing.append(chunk_id)

    # الملخّص النهائي
    print("\n" + "=" * 72)
    print(f"  النتيجة: {len(found)}/{len(TARGET_CHUNKS)} مادة موجودة بمطابقة تامّة")
    print("=" * 72)

    if found:
        print(f"\n✅ جاهزة للمتابعة:")
        for cid in found:
            print(f"     • {cid} — {TARGET_CHUNKS[cid]}")

    if missing:
        print(f"\n⚠️  تحتاج فحصاً يدوياً:")
        for cid in missing:
            note = ""
            if cid in variants_detected:
                note = f"  (variants موجودة: {variants_detected[cid]})"
            print(f"     • {cid} — {TARGET_CHUNKS[cid]}{note}")


if __name__ == "__main__":
    main()
