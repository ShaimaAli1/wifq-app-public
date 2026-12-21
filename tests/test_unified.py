"""
اختبار موحد — نفس الأسئلة للنماذج الثلاثة
"""

from src.rag.pipeline import ask_legal_question
from src.rag.pipeline_gpt import ask_legal_question_gpt
from src.rag.pipeline_gemini import ask_legal_question_gemini

user_info = {
    "gender": "ذكر",
    "role": "موظف",
    "nationality": "سعودي",
    "sector": "خاص",
    "contract_type": "محدد المدة",
    "service_duration": "3 سنوات",
}

questions = [
    "ما هي ساعات العمل المسموح بها في النظام؟",
    "كم مدة الإجازة السنوية؟",
    "متى يستحق العامل مكافأة نهاية الخدمة؟",
    "كيف يتم حساب الإجازات المرضية فوق 42 يوم؟",
]

models = [
    ("Claude", ask_legal_question),
    ("GPT", ask_legal_question_gpt),
    ("Gemini", ask_legal_question_gemini),
]

def run():
    for qi, q in enumerate(questions, 1):
        print(f"\n{'#' * 70}")
        print(f"السؤال {qi}: {q}")
        print(f"{'#' * 70}")

        for name, func in models:
            print(f"\n{'─' * 50}")
            print(f"[{name}]")
            print(f"{'─' * 50}")

            result = func(question=q, user_info=user_info)

            print(f"عدد المصادر: {result['num_sources']}")
            print(f"\nالإجابة:\n{result['answer']}")

            if result["sources"]:
                print(f"\nالمصادر:")
                for s in result["sources"][:3]:
                    print(f"  - {s.get('article_number_display', 'N/A')} | "
                          f"{s.get('doc_type', 'N/A')} | "
                          f"تطابق: {s.get('similarity', 0):.2f}")

    print(f"\n{'=' * 70}")
    print("انتهى الاختبار")
    print(f"{'=' * 70}")


if __name__ == "__main__":
    run()
