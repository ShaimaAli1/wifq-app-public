from src.rag.pipeline_gemini import ask_legal_question_gemini


def test_gemini():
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

    print("=" * 70)
    print("اختبار Gemini RAG Pipeline")
    print("النموذج: gemini-2.5-flash")
    print("=" * 70)

    for i, q in enumerate(questions, 1):
        print(f"\n{'─' * 60}")
        print(f"السؤال {i}: {q}")
        print(f"{'─' * 60}")

        result = ask_legal_question_gemini(question=q, user_info=user_info)

        print(f"\nعدد المصادر: {result['num_sources']}")
        print(f"\nالإجابة:\n{result['answer'][:500]}")

        if result["sources"]:
            print(f"\nالمصادر المستخدمة:")
            for s in result["sources"][:3]:
                print(f"  - {s.get('article_number_display', '')} | "
                      f"{s.get('doc_type', '')} | "
                      f"تطابق: {s.get('similarity', 0):.2f}")

    print(f"\n{'=' * 70}")
    print("انتهى الاختبار")
    print(f"{'=' * 70}")


if __name__ == "__main__":
    test_gemini()
