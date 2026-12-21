"""
test_canonical_addition.py
─────────────────────────────────────────────────────────────────
اختبار سريع للتحقّق من نجاح إضافة المفتاح الكانوني الجديد:
    مدة_إشعار_بدء_الإجازة_السنوية → LL_109 / leave_notification_notice_period

الاستخدام:
    python test_canonical_addition.py
"""

from canonical_fields import analyze_contract_field

print("=" * 70)
print("  اختبار إضافة المفتاح الكانوني الجديد")
print("=" * 70)

# الحالة 1: قيمة سليمة بصيغة عربية
result = analyze_contract_field(
    "مدة_إشعار_بدء_الإجازة_السنوية",
    "30 يوماً"
)

# التحقّقات الأساسية
checks = [
    ("chunk_id == 'LL_109'", result["chunk_id"] == "LL_109"),
    ("canonical_field_prefix == 'leave_notification_notice_period'",
     result["canonical_field_prefix"] == "leave_notification_notice_period"),
    ("verifiable == True", result["verifiable"] is True),
    ("parsed_number == 30", result["parsed_number"] == 30),
    ("parsed_unit == 'days'", result["parsed_unit"] == "days"),
    ("ready_for_verification == True", result["ready_for_verification"] is True),
]

all_passed = True
for check_name, passed in checks:
    icon = "✅" if passed else "❌"
    print(f"  {icon}  {check_name}")
    if not passed:
        all_passed = False

print("\n" + "─" * 70)
print(f"  ناتج analyze_contract_field:")
print("─" * 70)
for k, v in result.items():
    print(f"    {k}: {v}")

print("\n" + "=" * 70)
if all_passed:
    print("  ✅ كل التحقّقات نجحت — المفتاح أُضيف بشكل صحيح")
else:
    print("  ❌ بعض التحقّقات فشلت — راجعي canonical_fields.py")
print("=" * 70)
