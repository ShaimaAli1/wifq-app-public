"""
Clause Classification — منطق موحَّد لتصنيف بنود العقد.

يُستخدم من قِبَل:
- src/ui/pages/dashboard.py: عرض البطاقات والتبويبات
- src/ui/pages/contract_chat.py: عرض شريط النتائج

الهدف: ضمان تطابق الأرقام عبر كلّ شاشات النظام
        (Single Source of Truth — مصدر حقيقة واحد).

═══════════════════════════════════════════════════════════════
المنطق القانوني (مُراجَع 2026-05-23):
═══════════════════════════════════════════════════════════════

1) INFORMATIONAL_FIELDS:
   حقول لا تخضع لفحص قانوني (معلومات تعريفيّة).
   المرجع: لا توجد مادّة في نظام العمل تضع حدّاً على هذه الحقول.

2) CONTRACTUAL_FIELDS_NON_SAUDI:
   حقول لا حدّ قانوني لها للوافدين → تُصنَّف "متوافقة تعاقدياً".
   المرجع: المادّة 90 لم تحدّد حدّاً أدنى للأجور؛
            قرار الـ 4,000 ر.س يخصّ السعوديّين فقط (لحساب نسبة السعودة).

3) للموظَّف السعوديّ:
   الأجر يبقى UNVERIFIABLE حالياً (LL_85 غير verifiable في الـ DB).
   يُحوَّل لـ NON_COMPLIANT تلقائياً عند تنفيذ Future Work
   (إضافة threshold مع applies_when على nationality).
"""

# ════════════════════════════════════════════════════════════
# الحقول التعريفيّة — لا تخضع لفحص قانوني
# ════════════════════════════════════════════════════════════
INFORMATIONAL_FIELDS = {
    # معرّفات
    "الرقم_الوطني_الموحد",
    "رقم_المنشأة",
    "السجل_التجاري",
    "الرقم_الوظيفي",
    "رقم_الهوية",
    "رقم_الجوال",
    # تواريخ (بأسماء متعدّدة لاختلاف الـ extraction)
    "تاريخ_بداية_العقد",
    "تاريخ_البداية",
    "تاريخ_نهاية_العقد",
    "تاريخ_النهاية",
    "تاريخ_المباشرة",
    # مدد
    "مدة_العقد",  # المادّة 55 لا تحدّد حدّاً أقصى صريحاً
}

# ════════════════════════════════════════════════════════════
# الحقول التعاقديّة المشروطة بالجنسيّة
# ════════════════════════════════════════════════════════════
CONTRACTUAL_FIELDS_NON_SAUDI = {
    "الأجر_الأساسي",  # لا حدّ أدنى رسميّ للأجور للوافدين
}


def _get_label(clause: dict) -> str:
    """استخراج اسم الحقل بأمان (يدعم arabic_label و arabic_key)."""
    return clause.get("arabic_label") or clause.get("arabic_key", "")


def is_informational(clause: dict) -> bool:
    """هل البند معلومة تعريفيّة (لا فحص قانوني)؟"""
    return _get_label(clause) in INFORMATIONAL_FIELDS


def is_contractual_for_non_saudi(clause: dict, metadata: dict) -> bool:
    """
    هل البند تعاقديّ لموظَّف غير سعوديّ؟

    شرطان معاً:
    1. الحقل ضمن CONTRACTUAL_FIELDS_NON_SAUDI
    2. جنسيّة الموظَّف "غير سعودي" صراحةً
    """
    if _get_label(clause) not in CONTRACTUAL_FIELDS_NON_SAUDI:
        return False
    nationality = (metadata.get("nationality") or "").strip()
    return "غير سعودي" in nationality


def classify_clauses(clauses: list, metadata: dict) -> dict:
    """
    تصنيف موحَّد لجميع بنود العقد.

    Args:
        clauses: قائمة بنود من contract_verified["clauses"]
        metadata: contract_metadata من session_state

    Returns:
        dict {
            "informational": List[dict],   # معلومات تعريفية
            "compliant":     List[dict],   # متوافق (شامل التعاقديّة)
            "non_compliant": List[dict],   # مخالف
            "unverifiable":  List[dict],   # بحاجة لتفصيل (بدون التعاقديّة)
            "contractual":   List[dict],   # subset من compliant (للعرض الخاص)
        }
    """
    metadata = metadata or {}
    informational: list = []
    compliant: list = []
    non_compliant: list = []
    unverifiable: list = []
    contractual: list = []

    for c in clauses:
        # (1) معلومة تعريفية
        if is_informational(c):
            informational.append(c)
            continue

        verdict = c.get("verdict")

        # (2) متوافق صراحةً
        if verdict == "COMPLIANT":
            compliant.append(c)
        # (3) مخالف
        elif verdict == "NON_COMPLIANT":
            non_compliant.append(c)
        # (4) UNVERIFIABLE → فحص هل هو تعاقدي
        elif verdict == "UNVERIFIABLE":
            if is_contractual_for_non_saudi(c, metadata):
                compliant.append(c)
                contractual.append(c)
            else:
                unverifiable.append(c)
        # (5) أيّ قيمة غير متوقَّعة → unverifiable (defensive)
        else:
            unverifiable.append(c)

    return {
        "informational": informational,
        "compliant": compliant,
        "non_compliant": non_compliant,
        "unverifiable": unverifiable,
        "contractual": contractual,
    }