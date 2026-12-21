# -*- coding: utf-8 -*-
"""
test_screenshot_question.py
اختبار يدويّ لإصلاح 2026-05-28 (nationality filter + قواعد الغموض القانونيّ).

يستدعي ask_legal_question مباشرةً بنفس السؤال من الصورة، ثمّ يُحلّل
الإجابة آلياً ويُبلّغ عن نجاح/فشل كلّ بند من قائمة الفحص الستّ.

التشغيل:
    cd C:\\labor-chatbot
    python test_screenshot_question.py
"""

import sys
import io

# إصلاح ترميز Console على Windows
if sys.stdout.encoding != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from src.rag.pipeline import ask_legal_question


# ============================================================
# المُدخلات — مطابقة للسيناريو في الصورة
# ============================================================
QUESTION = (
    "عند توقيع العقد لم يتم تحديد المده ولكن تم تضمين شرط المدة في "
    "عقد الحاقي. هل يحق لي التقدم بفسخ العقد دون الرجوع لصاحب العمل"
)

USER_INFO = {
    "gender": "ذكر",
    "user_role": "عامل",
    "role": "عامل",
    "nationality": "سعودي",
    "sector": "خاص",
    "contract_type": "غير محدد المدة",
    "service_duration": "3 سنوات",
}


def main():
    print("=" * 70)
    print("اختبار سؤال الصورة — إصلاح 2026-05-28")
    print("=" * 70)
    print(f"\nالسؤال:\n  {QUESTION}\n")
    print(f"بيانات المستخدم:\n  {USER_INFO}\n")
    print("-" * 70)
    print("جاري الاستدعاء... (يستغرق 5-15 ثانية)")
    print("-" * 70)

    result = ask_legal_question(QUESTION, user_info=USER_INFO)

    answer = result.get("answer", "")
    sources = result.get("sources", [])
    error = result.get("error")

    if error:
        print(f"\n❌ خطأ: {error}\n")
        sys.exit(1)

    # ============================================================
    # 1. فحص الـ chunks المُسترجَعة (Fix #1 — nationality filter)
    # ============================================================
    print("\n" + "=" * 70)
    print("[1] الـ chunks المُسترجَعة بعد الفلترة")
    print("=" * 70)
    chunk_ids = [c.get("chunk_id", "?") for c in sources]
    print(f"عدد المصادر: {len(sources)}")
    print(f"الـ chunk IDs: {chunk_ids}")

    # فحص: LL_37 و أيّ مادة من الباب الثالث يجب أن تكون مفلترة
    non_saudi_articles = {f"LL_{n}" for n in range(32, 42)}
    leaked = [cid for cid in chunk_ids if cid in non_saudi_articles]

    if leaked:
        print(f"\n❌ FAIL — الفلترة لم تعمل! المواد المُسرَّبة: {leaked}")
    else:
        print(f"\n✅ PASS — لا توجد مواد من الباب الثالث (الفلترة شغّالة)")

    # ============================================================
    # 2. فحص محتوى الإجابة (Fixes #2, #3, #4)
    # ============================================================
    print("\n" + "=" * 70)
    print("[2] فحص قواعد الـ prompt الجديدة في الإجابة")
    print("=" * 70)

    checks = [
        # (label, condition, hint)
        (
            "المادة 37 لا تظهر في النصّ",
            "المادة 37" not in answer and "المادة ٣٧" not in answer,
            "Fix #1 + قاعدة 9.ب",
        ),
        (
            "المادة 51 مذكورة (تعديل العقد)",
            "المادة 51" in answer or "المادة ٥١" in answer,
            "قاعدة 13",
        ),
        (
            "المادة 77 مذكورة (تحذير الإنهاء)",
            "المادة 77" in answer or "المادة ٧٧" in answer,
            "قاعدة 14",
        ),
        (
            "لا يبدأ الجواب بـ 'نعم،' قاطعة",
            not answer.lstrip().startswith(("نعم،", "نعم،", "نعم ،")),
            "قاعدة 15",
        ),
        (
            "يحتوي على عرض تفسيرَين",
            any(
                kw in answer
                for kw in [
                    "تحتمل تفسيرَين",
                    "تحتمل تفسيرين",
                    "تفسيرَين قانونيَّين",
                    "تفسيرين قانونيين",
                    "حسب التكييف",
                    "يحتمل تفسيرَين",
                ]
            ),
            "قاعدة 15",
        ),
        (
            "يقترح مراجعة محامٍ",
            any(kw in answer for kw in ["محامٍ", "محامي", "مراجعة قانونيّة", "مراجعة قانونية"]),
            "قاعدة 13/15",
        ),
        (
            "تحذير صريح للمادة 77",
            ("⚠️" in answer or "تحذير" in answer)
            and ("77" in answer or "٧٧" in answer),
            "قاعدة 14",
        ),
    ]

    passed = 0
    for label, ok, hint in checks:
        status = "✅" if ok else "❌"
        print(f"  {status} {label}  ({hint})")
        if ok:
            passed += 1

    print(f"\nالنتيجة: {passed}/{len(checks)} اختبار ناجح")

    # ============================================================
    # 3. الإجابة الكاملة
    # ============================================================
    print("\n" + "=" * 70)
    print("[3] الإجابة الكاملة من النظام")
    print("=" * 70)
    print(answer)
    print("\n" + "=" * 70)

    # ============================================================
    # ملخّص نهائيّ
    # ============================================================
    total_ok = (not leaked) and passed == len(checks)
    if total_ok:
        print("\n🎉 جميع الاختبارات نجحت — الإصلاح يعمل كما هو مطلوب.")
    else:
        print(f"\n⚠️ بعض الاختبارات فشلت ({passed}/{len(checks)} + filter)")
        print("   انسخ الإخراج كاملاً وأرسله لـ Claude لتحليله.")


if __name__ == "__main__":
    main()
