"""
test_scenario_supervisor.py
اختبار السيناريو المعقّد الذي طلبه المشرف.

يُشغّل السيناريو على النظام الحاليّ ويحفظ الإجابة للمقارنة
بالإجابة الأصليّة التي سُجّلت في الـ PDF.

التشغيل:
  python test_scenario_supervisor.py
"""
import json
from datetime import datetime
from src.rag.pipeline import ask_legal_question


# ============================================================
# السيناريو الأصليّ من PDF المشرف (2026-05-16)
# ============================================================
SCENARIO = {
    "id": "Q-COMPLEX-1",
    "description": "موظف مصريّ في عقد محدد المدة، أُنهي عقده فجأة دون إشعار",
    "source": "scenario.pdf — supervisor request",
    "question": (
        "أنا موظف في شركة خاصة، جنسيتي مصرية، "
        "وأعمل في المملكة العربية السعودية منذ 3 سنوات "
        "بعقد عمل محدد المدة. مؤخراً قامت الشركة بإنهاء عقدي "
        "بشكل مفاجئ قبل انتهاء مدته بدون توضيح سبب مشروع، "
        "ولم يتم منحي إشعار مسبق كافٍ، "
        "كما لم يتم صرف جميع مستحقاتي. "
        "هل يحق للشركة إنهاء العقد بهذه الطريقة؟ "
        "وما هو التعويض المستحق لي؟"
    ),
    "user_info": {
        "gender": "ذكر",
        "role": "موظف",
        "nationality": "مصري",
        "sector": "خاص",
        "contract_type": "محدد المدة",
        "service_duration": "3 سنوات",
    },
    # للمقارنة فقط — الإجابة الأصليّة من PDF (تقييم سابق: 79.5%)
    "baseline_pdf_summary": {
        "articles_cited": ["77", "80", "74", "81"],
        "rubric_score": 79.5,
        "weak_dimensions": ["personalization", "completeness", "practical_utility"],
    }
}


def main():
    print("=" * 70)
    print(f"  السيناريو المعقّد — {SCENARIO['id']}")
    print(f"  المصدر: {SCENARIO['source']}")
    print(f"  التاريخ: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)
    print(f"\nالوصف: {SCENARIO['description']}")
    print(f"\nالسؤال:")
    print(f"  {SCENARIO['question']}")
    print(f"\nبيانات المستخدِم (user_info):")
    for k, v in SCENARIO['user_info'].items():
        print(f"  - {k}: {v}")
    print(f"\nالأساس المرجعيّ (PDF السابق):")
    print(f"  - المواد المُستشهَد بها: {SCENARIO['baseline_pdf_summary']['articles_cited']}")
    print(f"  - درجة Rubric السابقة: {SCENARIO['baseline_pdf_summary']['rubric_score']}%")
    print(f"  - النقاط الضعيفة: {SCENARIO['baseline_pdf_summary']['weak_dimensions']}")
    print("\nجارِ الاستدعاء على النظام الحاليّ...\n")

    try:
        response = ask_legal_question(
            question=SCENARIO["question"],
            user_info=SCENARIO["user_info"]
        )
    except Exception as e:
        print(f"❌ خطأ في الاستدعاء: {e}")
        return

    answer = response.get("answer", "")
    mode = response.get("mode", "")
    num_sources = response.get("num_sources", 0)
    error = response.get("error")

    print("─" * 70)
    print("الإجابة الكاملة من النظام:")
    print("─" * 70)
    print(answer)
    print("─" * 70)
    print(f"\nمصادر RAG المُسترجَعة: {num_sources}")
    print(f"المودِ: {mode}")
    if error:
        print(f"⚠️  خطأ: {error}")

    # حفظ النتيجة
    today_filename = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    output_file = f"scenario_complex_1_{today_filename}.json"
    output_data = {
        "id": SCENARIO["id"],
        "timestamp": datetime.now().isoformat(),
        "scenario": SCENARIO,
        "response": {
            "answer": answer,
            "mode": mode,
            "num_sources": num_sources,
            "error": error,
            "answer_length_chars": len(answer),
            "answer_length_words": len(answer.split()),
        }
    }
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)

    print(f"\n💾 الإجابة محفوظة في: {output_file}")
    print(f"   عدد الكلمات: {output_data['response']['answer_length_words']}")
    print(f"   عدد الأحرف: {output_data['response']['answer_length_chars']}")
    print("=" * 70)


if __name__ == "__main__":
    main()
