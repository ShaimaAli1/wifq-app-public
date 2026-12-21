"""
fetch_article_text.py
─────────────────────────────────────────────────────────────────
يجلب النصّ الكامل لمادة قانونية من جدول law_chunks لاستخدامه كـ
source_quote عند بناء عتبات article_thresholds.

الاستخدام (من جذر المشروع C:\\labor-chatbot):
    python fetch_article_text.py LL_92

ملاحظة: قراءة فقط — لا يكتب أيّ شيء في قاعدة البيانات.
"""

import sys
from supabase import create_client
from src.config import SUPABASE_URL, SUPABASE_KEY


def main():
    if len(sys.argv) < 2:
        print("الاستخدام: python fetch_article_text.py <chunk_id>")
        print("مثال:      python fetch_article_text.py LL_92")
        sys.exit(1)

    chunk_id = sys.argv[1].strip()

    if not SUPABASE_URL or not SUPABASE_KEY:
        print("❌ خطأ: SUPABASE_URL أو SUPABASE_KEY غير محمّلة من .env")
        sys.exit(1)

    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

    try:
        response = (
            supabase.table("law_chunks")
            .select("*")
            .eq("chunk_id", chunk_id)
            .execute()
        )
    except Exception as e:
        print(f"❌ فشل الاتصال: {e}")
        sys.exit(1)

    if not response.data:
        print(f"❌ لم يُعثر على {chunk_id} في law_chunks")
        sys.exit(1)

    row = response.data[0]

    # رأس التقرير
    print("=" * 72)
    print(f"  المحتوى الكامل لـ {chunk_id}")
    print("=" * 72)

    article_no = row.get("article_number_display") or row.get("article_number") or "?"
    print(f"\nالمادة:     {article_no}")
    print(f"المصدر:     {row.get('source', '?')}")
    print(f"النوع:      {row.get('source_type', '?')}")

    # الحقل الأهمّ — النصّ الكامل
    print("\n" + "─" * 72)
    print("  content (النصّ القانوني):")
    print("─" * 72)
    content = row.get("content")
    if content:
        print(content)
    else:
        print("(فارغ)")

    # نصّ التضمين — قد يكون نسخة منقّحة
    print("\n" + "─" * 72)
    print("  embedding_text:")
    print("─" * 72)
    emb = row.get("embedding_text")
    if emb:
        print(emb)
    else:
        print("(فارغ)")

    # حقول إضافية مفيدة لتصميم العتبة
    print("\n" + "─" * 72)
    print("  حقول السياق:")
    print("─" * 72)
    interesting_fields = [
        "internal_refs",
        "implements_ll",
        "parent_ll_id",
        "parent_reg_id",
        "amendment_history",
        "section",
        "chapter",
    ]
    for field in interesting_fields:
        val = row.get(field)
        if val:
            print(f"  {field}: {val}")


if __name__ == "__main__":
    main()
