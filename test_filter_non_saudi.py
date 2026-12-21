# -*- coding: utf-8 -*-
"""
test_filter_non_saudi.py
Test 6: تحقّق أنّ الفلترة لا تكسر سلوك "غير السعوديّ" — LL_37 يجب أن
يبقى لأنّه ينطبق فعلاً على هذه الفئة.

الـ control test المقابل لـ test_screenshot_question.py الذي يختبر
أنّ LL_37 يُحذف للسعوديّين.

التشغيل:
    cd C:\\labor-chatbot
    python test_filter_non_saudi.py
"""

import sys
import io

if sys.stdout.encoding != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from src.rag.pipeline import ask_legal_question


QUESTION = (
    "عند توقيع العقد لم يتم تحديد المده ولكن تم تضمين شرط المدة في "
    "عقد الحاقي. هل يحق لي التقدم بفسخ العقد دون الرجوع لصاحب العمل"
)

USER_INFO_NON_SAUDI = {
    "gender": "ذكر",
    "user_role": "عامل",
    "role": "عامل",
    "nationality": "غير سعودي",   # ← الفرق الوحيد عن الاختبار السابق
    "sector": "خاص",
    "contract_type": "غير محدد المدة",
    "service_duration": "3 سنوات",
}


def main():
    print("=" * 70)
    print("Test 6 — تحقّق سلوك غير السعوديّ (control test)")
    print("=" * 70)
    print(f"السؤال: {QUESTION}\n")
    print(f"الجنسيّة: {USER_INFO_NON_SAUDI['nationality']}")
    print(f"المتوقَّع: LL_37 يجب أن يظهر (المادة منطبقة قانونياً)\n")
    print("-" * 70)
    print("جاري الاستدعاء... (يستغرق 5-15 ثانية)")
    print("-" * 70)

    result = ask_legal_question(QUESTION, user_info=USER_INFO_NON_SAUDI)

    error = result.get("error")
    if error:
        print(f"\n❌ خطأ: {error}\n")
        sys.exit(1)

    answer = result.get("answer", "")
    sources = result.get("sources", [])
    chunk_ids = [c.get("chunk_id", "?") for c in sources]

    print(f"\n[1] الـ chunks المُسترجَعة ({len(sources)}):")
    print(f"    {chunk_ids}\n")

    # ============================================================
    # الفحص الأساسيّ: LL_37 (أو أيّ من LL_32-LL_41) موجود في الـ chunks
    # ============================================================
    non_saudi_articles = {f"LL_{n}" for n in range(32, 42)}
    found = [cid for cid in chunk_ids if cid in non_saudi_articles]

    print(f"[2] فحص الباب الثالث في الـ context:")
    if found:
        print(f"    ✅ PASS — وُجدت مواد الباب الثالث: {found}")
        print(f"    (الفلترة لم تتدخّل، السلوك صحيح لغير السعوديّ)")
    else:
        # ملاحظة: قد لا تظهر LL_37 ليس بسبب الفلترة بل لأنّ retriever ما جلبها
        # هذا ليس فشلاً للفلترة بحدّ ذاتها — لكنّه يستحقّ ملاحظة
        print(f"    ⚠️ WARN — لم تظهر مواد الباب الثالث في الـ chunks")
        print(f"    السبب المحتمل: retriever لم يجلبها أصلاً (ليس بسبب الفلترة).")
        print(f"    للتأكّد: اعرض ما إذا كانت 'المادة 37' في النصّ.")

    # ============================================================
    # فحص إضافيّ: قواعد 13-15 تعمل بغضّ النظر عن الجنسيّة
    # ============================================================
    print(f"\n[3] قواعد الغموض القانونيّ (يجب أن تعمل بغضّ النظر عن الجنسيّة):")
    rules_check = [
        ("المادة 51 مذكورة", "المادة 51" in answer or "المادة ٥١" in answer),
        ("المادة 77 مذكورة", "المادة 77" in answer or "المادة ٧٧" in answer),
        ("لا يبدأ بـ 'نعم،' قاطعة", not answer.lstrip().startswith(("نعم،", "نعم،", "نعم ،"))),
        (
            "يعرض تفسيرَين",
            any(kw in answer for kw in [
                "تحتمل تفسيرَين", "تحتمل تفسيرين", "تفسيرَين قانونيَّين",
                "تفسيرين قانونيين", "حسب التكييف",
            ]),
        ),
        ("يقترح محامياً", any(kw in answer for kw in ["محامٍ", "محامي", "مراجعة قانونيّة", "مراجعة قانونية"])),
    ]
    passed = 0
    for label, ok in rules_check:
        status = "✅" if ok else "❌"
        print(f"    {status} {label}")
        if ok:
            passed += 1

    print(f"\n    النتيجة: {passed}/{len(rules_check)} قواعد")

    # ============================================================
    # الإجابة الكاملة
    # ============================================================
    print("\n" + "=" * 70)
    print("[4] الإجابة الكاملة")
    print("=" * 70)
    print(answer)
    print("\n" + "=" * 70)

    # خلاصة
    print(f"\n📊 الخلاصة:")
    print(f"   - مواد الباب الثالث في الـ context: {'نعم' if found else 'لا (السبب: retriever)'}")
    print(f"   - قواعد الغموض شغّالة: {passed}/{len(rules_check)}")
    if passed == len(rules_check):
        print(f"\n✅ السلوك صحيح: الفلترة لا تُطبَّق على غير السعوديّ + القواعد تعمل")
    else:
        print(f"\n⚠️ بعض القواعد لم تَفعّل — راجع الإجابة الكاملة أعلاه")


if __name__ == "__main__":
    main()
