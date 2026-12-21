"""
اختبار دالة ask_about_contract
يحمّل عقد محلّل ويسأل الشات بوت عنه
"""
from src.rag.pipeline import ask_about_contract
import json

# ═══ اسم ملف العقد المحلّل ═══
CONTRACT_FILE = "contract1_linked.json"

# ═══ ملف حفظ النتائج ═══
OUTPUT_FILE = "contract1_chat_test.txt"

# تحميل بيانات العقد
with open(CONTRACT_FILE, "r", encoding="utf-8") as f:
    contract_data = json.load(f)

# بيانات المستخدم
user_info = {}

# الأسئلة التجريبية
questions = [
    "ما هو راتبي المتفق عليه في العقد؟",
    "هل ساعات العمل في عقدي مطابقة لنظام العمل؟",
    "كم مكافأة نهاية الخدمة التي أستحقها حسب عقدي ومدة خدمتي؟",
    "ماذا لو أردت الاستقالة الآن، ما هي حقوقي؟",
    "كم يوماً إجازة مرضية أستحق حسب عقدي؟",
]

# فتح ملف الحفظ
with open(OUTPUT_FILE, "w", encoding="utf-8") as out:

    for i, q in enumerate(questions, 1):
        header = f"\n{'=' * 60}\n  السؤال {i}: {q}\n{'=' * 60}\n"
        print(header)
        out.write(header)

        result = ask_about_contract(
            question=q,
            contract_data=contract_data,
            user_info=user_info
        )

        answer = result["answer"]
        footer = f"\n📊 عدد المصادر المسترجعة: {result['num_sources']}\n"

        print(answer)
        print(footer)

        out.write(answer + "\n")
        out.write(footer)

print(f"\n✅ تم حفظ النتائج في: {OUTPUT_FILE}")