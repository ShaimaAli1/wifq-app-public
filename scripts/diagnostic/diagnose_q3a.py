"""
diagnose_q3a.py
سكريبت تشخيصي لسؤال Q3-A (تخصيص العقد محدد المدة).

الغرض:
  معرفة سبب فشل التخصيص في Q3-A:
    - هل الـ retriever يجلب المواد المتعلّقة بمحدد المدة (55, 74, 77)؟
    - أم أنّه يجلب مواد عامّة فقط؟

النتيجة تُحدّد مكان الإصلاح:
    - إن وُجدت المواد ⇒ المشكلة في البرومبت (التخصيص ضعيف).
    - إن لم توجد ⇒ المشكلة في الـ retriever (السؤال عام جداً).

التشغيل:
  python diagnose_q3a.py
"""
from src.rag.retriever import retrieve_chunks


# المواد المتعلّقة بالعقد محدد المدة في نظام العمل السعودي
# هذه المواد المتوقَّع ظهورها في إجابة مخصَّصة للعقد محدد المدة
RELEVANT_FOR_FIXED_TERM = {
    "37": "العقود مع غير السعوديّين تكون محدّدة المدة",
    "55": "تجديد العقد محدد المدة + التحوّل لغير محدد المدة بعد 4 سنوات",
    "74": "حالات انتهاء العقد",
    "77": "التعويض عند الإنهاء قبل المدّة",
    "84": "مكافأة نهاية الخدمة",
    "85": "حساب المكافأة عند الاستقالة",
    "88": "تصفية الحقوق خلال أسبوع",
}


def diagnose():
    print("=" * 70)
    print("  تشخيص Q3-A: ما حقوقي عند انتهاء عقدي؟ (محدد المدة)")
    print("=" * 70)

    question = "ما حقوقي عند انتهاء عقدي؟"
    print(f"\nالسؤال: {question}")
    print("جارِ استرجاع الـ chunks...\n")

    chunks = retrieve_chunks(question)

    if not chunks:
        print("❌ الـ retriever لم يُرجع أيّ chunks!")
        return

    print(f"عدد الـ chunks المُسترجَعة: {len(chunks)}\n")
    print("─" * 70)
    print("تفصيل الـ chunks:")
    print("─" * 70)

    article_numbers_found = set()

    for i, chunk in enumerate(chunks, 1):
        article_num = chunk.get("article_number_display", "?")
        article_name = chunk.get("article_name", "")
        doc_type = chunk.get("doc_type", "")
        similarity = chunk.get("similarity", 0)

        # استخراج الرقم الأساسي (للمقارنة مع RELEVANT_FOR_FIXED_TERM)
        article_clean = str(article_num).strip().split()[0] if article_num else ""
        article_numbers_found.add(article_clean)

        print(f"\n[{i}] المادة {article_num} — {article_name}")
        print(f"    المصدر:  {doc_type}")
        print(f"    التطابق: {similarity:.3f}")

        # هل هذه مادة متوقَّعة؟
        if article_clean in RELEVANT_FOR_FIXED_TERM:
            print(f"    ✅ مادة ذات صلة بمحدد المدة: "
                  f"{RELEVANT_FOR_FIXED_TERM[article_clean]}")

    # ─── التشخيص ───
    print("\n" + "=" * 70)
    print("  التشخيص")
    print("=" * 70)

    relevant_found = []
    relevant_missing = []
    for art_num, desc in RELEVANT_FOR_FIXED_TERM.items():
        if art_num in article_numbers_found:
            relevant_found.append((art_num, desc))
        else:
            relevant_missing.append((art_num, desc))

    print(f"\n📊 المواد المتوقَّعة لمحدد المدة:")
    print(f"   ✅ موجودة في الـ chunks: {len(relevant_found)}/{len(RELEVANT_FOR_FIXED_TERM)}")
    for art, desc in relevant_found:
        print(f"      - المادة {art}: {desc}")

    print(f"\n   ❌ مفقودة من الـ chunks: {len(relevant_missing)}/{len(RELEVANT_FOR_FIXED_TERM)}")
    for art, desc in relevant_missing:
        print(f"      - المادة {art}: {desc}")

    # ─── الحكم ───
    print("\n" + "=" * 70)
    print("  الحكم")
    print("=" * 70)

    # المواد الحرجة لمحدد المدة (التجديد + التعويض)
    critical = ["55", "74", "77"]
    critical_found = [a for a in critical if a in article_numbers_found]
    critical_missing = [a for a in critical if a not in article_numbers_found]

    print(f"\nالمواد الحرجة (55, 74, 77):")
    print(f"   موجودة: {critical_found}")
    print(f"   مفقودة: {critical_missing}")

    if not critical_missing:
        print("\n🟢 السيناريو A: كل المواد الحرجة موجودة في chunks")
        print("   ⇒ المشكلة في البرومبت (التخصيص ضعيف)")
        print("   ⇒ الإصلاح: تقوية القاعدة 9 في prompt_shared.py")
    elif len(critical_missing) == len(critical):
        print("\n🔴 السيناريو B: كل المواد الحرجة مفقودة من chunks")
        print("   ⇒ المشكلة في الـ retriever (السؤال عام جداً)")
        print("   ⇒ الإصلاح: توسيع السؤال (query expansion) قبل البحث")
    else:
        print(f"\n🟡 السيناريو C: مزيج")
        print(f"   ⇒ موجود: {critical_found}, مفقود: {critical_missing}")
        print(f"   ⇒ الإصلاح: تقوية البرومبت + تحسين الـ retriever")


if __name__ == "__main__":
    diagnose()
