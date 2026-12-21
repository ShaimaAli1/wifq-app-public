# -*- coding: utf-8 -*-
"""
export_thresholds.py
تصدير جدول article_thresholds كاملاً من Supabase إلى ملف JSON خام،
بنفس شكل extracted_thresholds_reviewed.json (الملف الذي يقرأه insert_thresholds.py).

الهدف:
  توفير "العتبات الـ27 كبيانات خام" المطلوبة في القسم 6.1 من تقرير تدقيق
  المرحلة الأولى — بدل الاكتفاء بسكربتات الإدراج فقط.

⚠️ لازم تشغّليه من جذر المشروع الحقيقي (مو من نسخة التسليم النظيفة)،
لأنه يحتاج .env فعّال فيه SUPABASE_URL و SUPABASE_KEY.

الاستخدام (من جذر المشروع C:\\labor-chatbot):
    python db/export_thresholds.py

الناتج:
    thresholds_export.json  (بجذر المشروع)
    — يحتوي كل صفوف article_thresholds مرتّبة حسب chunk_id، بصيغة قابلة
      للمراجعة والإرفاق مباشرة مع حزمة الكود.
"""

import sys
import json
from pathlib import Path
from datetime import datetime, timezone

# bootstrap: اجعلي جذر المشروع قابلاً للاستيراد بغضّ النظر عن مكان التشغيل
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from src.config import SUPABASE_URL, SUPABASE_KEY  # noqa: E402

try:
    from supabase import create_client
except ImportError:
    print("❌ مكتبة supabase غير مثبّتة. شغّلي: pip install -r requirements.txt")
    sys.exit(1)

TABLE_NAME = "article_thresholds"
OUTPUT_PATH = _PROJECT_ROOT / "thresholds_export.json"


def main():
    if not SUPABASE_URL or not SUPABASE_KEY:
        print("❌ خطأ: SUPABASE_URL أو SUPABASE_KEY غير محمّلة من .env")
        print("   تأكّدي أن ملف .env موجود بجذر المشروع ويحتوي المتغيّرين.")
        sys.exit(1)

    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

    print("=" * 70)
    print(f"  تصدير جدول {TABLE_NAME} من Supabase")
    print("=" * 70)

    try:
        response = (
            supabase.table(TABLE_NAME)
            .select("*")
            .order("chunk_id")
            .execute()
        )
    except Exception as e:
        print(f"❌ فشل الاتصال أو الاستعلام: {e}")
        sys.exit(1)

    rows = response.data or []
    if not rows:
        print(f"❌ الجدول {TABLE_NAME} فارغ أو تعذّر قراءته.")
        sys.exit(1)

    print(f"✅ تمّ جلب {len(rows)} عتبة.")

    # فحص سريع: كلها لازم تكون verified_by_human = true قبل الاعتماد عليها
    unverified = [r for r in rows if not r.get("verified_by_human")]
    if unverified:
        print(f"⚠️  تنبيه: {len(unverified)} عتبة بدون verified_by_human=true:")
        for r in unverified:
            print(f"     - id={r.get('id')} chunk_id={r.get('chunk_id')} field={r.get('canonical_field')}")

    # عدّ المواد الفريدة المغطاة
    unique_articles = sorted({r.get("chunk_id") for r in rows if r.get("chunk_id")})
    print(f"✅ عدد المواد الفريدة المغطاة: {len(unique_articles)}")

    payload = {
        "exported_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_table": TABLE_NAME,
        "total_thresholds": len(rows),
        "unique_articles_covered": len(unique_articles),
        "all_verified_by_human": len(unverified) == 0,
        "thresholds": rows,
    }

    OUTPUT_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )

    print(f"\n💾 محفوظ في: {OUTPUT_PATH}")
    print("   أرفقي هذا الملف مع حزمة الكود (db/) بدل ملف schema_reconstructed.sql وحده.")
    print("=" * 70)


if __name__ == "__main__":
    main()
