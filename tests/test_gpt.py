from src.rag.pipeline_gpt import ask_legal_question_gpt

questions = [
    "ما هي ساعات العمل المسموح بها في النظام؟",
    "كم مدة الإجازة السنوية؟",
    "متى يستحق العامل مكافأة نهاية الخدمة؟",
    "كيف يتم حساب الإجازات المرضية فوق 42 يوم؟",
]

for q in questions:
    print(f"\n{'=' * 50}")
    print(f"السؤال: {q}")
    print(f"{'=' * 50}")
    result = ask_legal_question_gpt(q)
    print(f"{result['answer']}")