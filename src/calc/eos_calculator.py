# -*- coding: utf-8 -*-
"""
eos_calculator.py
محرّك حساب مكافأة نهاية الخدمة الحتمي (LL_84 + LL_85).

لماذا هذا الملفّ موجود:
    LLMs تنتج أرقاماً خاطئة عند سؤال "احسب X" لأنّها تولّد الجواب قبل
    إجراء العملية. هذا المحرّك:
      1. يكتشف أسئلة EOS
      2. يستخرج (الأجر، سنوات الخدمة، نوع الإنهاء) من السؤال + user_info
      3. يحسب الجواب حتمياً وفق LL_84 + LL_85
      4. يُرجع كتلة نصّية تُحقَن في {context} للـ LLM

عقد الإخراج:
    {"computed": True,  "block_text": "...", "debug": {...}}
    {"computed": False, "block_text": "",    "debug": {...}}

قواعد الحدود (LL_85):
    - years < 2:        لا مكافأة عند الاستقالة
    - 2 <= years <= 5:  ثلث المكافأة
    - 5 < years < 10:   ثلثا المكافأة     (شرط صارم: > 5، لا >=)
    - years >= 10:      المكافأة كاملة

معادلة LL_84:
    - السنوات الخمس الأولى:  0.5 × الأجر × min(years, 5)
    - السنوات بعد الخمس:      1.0 × الأجر × max(0, years - 5)
"""

import re


# ============================================================
# الكلمات المفتاحيّة
# ============================================================
# كلمات تدلّ على سؤال EOS
EOS_KEYWORDS = (
    "مكافأة نهاية الخدمة",
    "مكافأة نهاية خدمتي",
    "مكافأة نهاية خدمة",
    "مكافاة نهاية الخدمة",   # خطأ إملائي شائع
    "ثلث المكافأة",           # سؤال عن الشريحة
    "ثلثا المكافأة",
    "ثلثي المكافأة",
    "المكافأة كاملة",
    "كامل المكافأة",
)

# كلمات تدلّ على LL_87 (الزواج/الولادة) — استثناءات للعاملة
# عند ظهور أيّ منها، يتنحّى المحرّك (LL_87 يتجاوز LL_85)
LL87_KEYWORDS = (
    "زواج", "تزوج", "تزوجت", "متزوجة", "متزوّجة",
    "ولادة", "ولادتها", "وضعها", "أنجبت",
)

# كلمات نوع الإنهاء
RESIGNATION_KEYWORDS = ("استقال", "استقلت", "استقالت", "استقالة")
DISMISSAL_KEYWORDS = (
    "فُصل", "فصلت", "فصلوا", "تم فصلي", "تم إنهاء العقد",
    "أنهى صاحب العمل", "أنهت الشركة",
)
END_OF_TERM_KEYWORDS = ("انتهى العقد", "انتهاء العقد", "انتهت مدة العقد")


# ============================================================
# الاستخراج
# ============================================================
def _extract_wage(text: str):
    """
    استخراج الأجر الفعلي (LL_2) = الأجر الأساسي + البدلات الثابتة المُسمّاة برقم.

    المنطق:
        1. استخرج الأجر الأساسي
        2. إن وُجدت كلمة "بدل" + رقم → اجمعها
        3. إن وُجدت "بدل" لكن بلا أرقام (وصف لفظي فقط) → None (للحماية)
    """
    # 1. استخراج الأجر الأساسي
    base = None
    base_patterns = [
        r"(?:راتب[ه]?[ي]?[ك]?|أجر[ه]?[ي]?[ك]?)\s*(?:الأساسي|أساسي)\s*(?:هو)?\s*([0-9,]+)",
        r"(?:راتب[ه]?[ي]?[ك]?|أجر[ه]?[ي]?[ك]?)\s*(?:هو)?\s*([0-9,]+)",
        r"دخل[يهك]?\s*([0-9,]+)",
    ]
    for pat in base_patterns:
        m = re.search(pat, text)
        if m:
            num_str = m.group(1).replace(",", "")
            try:
                val = float(num_str)
                if val >= 500:
                    base = val
                    break
            except ValueError:
                continue

    if base is None:
        # محاولة fallback: "NNNN ريال" مباشرة
        m = re.search(r"([0-9,]+)\s*ريال", text)
        if m:
            num_str = m.group(1).replace(",", "")
            try:
                val = float(num_str)
                if val >= 500:
                    base = val
            except ValueError:
                pass

    if base is None:
        return None

    # 2. التعامل مع البدلات
    has_badal = "بدل" in text or "علاوة" in text or "حوافز" in text or "عمولة" in text

    if not has_badal:
        return base

    # نمط: "بدل XXX NNNN" (XXX = 0-3 كلمات بين بدل والرقم)
    allowances = []
    # ابحث عن كلّ "بدل" + كلمات قصيرة + رقم
    for m in re.finditer(r"بدل\s+(?:\S+\s+){0,3}?([0-9,]+)", text):
        try:
            val = float(m.group(1).replace(",", ""))
            if val >= 50:  # تصفية الأرقام الصغيرة جداً
                allowances.append(val)
        except ValueError:
            continue

    # نمط: "علاوة NNNN"
    for m in re.finditer(r"علاوة\s+(?:\S+\s+){0,2}?([0-9,]+)", text):
        try:
            val = float(m.group(1).replace(",", ""))
            if val >= 50:
                allowances.append(val)
        except ValueError:
            continue

    if allowances:
        # وجدنا بدلات رقمية → نجمعها (LL_2)
        return base + sum(allowances)

    # ذُكِرت "بدل" لكن بلا أرقام (وصف لفظي مثل "عمولات متغيرة")
    # → غير قادرين على تحديد الأجر الفعلي → None للحماية
    return None


def _extract_years(text: str, user_info: dict):
    """
    استخراج سنوات الخدمة. يفضّل النصّ، ثمّ user_info.service_duration.
    يتعامل مع "7 سنوات و11 شهر" → 7.917.
    """
    # نمط: "7 سنوات و11 شهر" أو "5 سنوات" أو "خدمت 10 سنوات"
    m = re.search(
        r"(\d+)\s*(?:سن(?:وات|ة|تين|تان))\s*(?:و\s*(\d+)\s*(?:شهر|أشهر))?",
        text,
    )
    if m:
        years = int(m.group(1))
        months = int(m.group(2)) if m.group(2) else 0
        return years + months / 12.0

    # احتياط: user_info
    sd = (user_info or {}).get("service_duration", "")
    if not sd or sd == "غير محدد":
        return None
    nums = re.findall(r"\d+", str(sd))
    if nums:
        try:
            return float(nums[0])
        except ValueError:
            return None
    return None


def _detect_termination_type(text: str) -> str:
    """يُرجع: 'resignation' | 'dismissal' | 'end_of_term' | 'unknown'."""
    if any(kw in text for kw in RESIGNATION_KEYWORDS):
        return "resignation"
    if any(kw in text for kw in DISMISSAL_KEYWORDS):
        return "dismissal"
    if any(kw in text for kw in END_OF_TERM_KEYWORDS):
        return "end_of_term"
    return "unknown"


# ============================================================
# الحساب
# ============================================================
def _compute_full_reward(wage: float, years: float):
    """LL_84. يُرجع (first_5_part, above_5_part, total)."""
    first_5 = 0.5 * wage * min(years, 5.0)
    above_5 = 1.0 * wage * max(0.0, years - 5.0)
    return first_5, above_5, first_5 + above_5


def _resignation_tier(years: float):
    """LL_85. يُرجع (ratio, tier_description)."""
    if years < 2:
        return 0.0, "أقلّ من سنتين متتاليتين — لا مكافأة عند الاستقالة (LL_85)"
    if 2 <= years <= 5:
        return 1.0 / 3.0, "خدمة سنتين إلى 5 سنوات → ثلث المكافأة (LL_85)"
    if 5 < years < 10:
        return 2.0 / 3.0, "خدمة أكثر من 5 سنوات وأقلّ من 10 → ثلثا المكافأة (LL_85)"
    return 1.0, "خدمة 10 سنوات فأكثر → المكافأة كاملة (LL_85)"


def _format_years(y: float) -> str:
    """عرض السنوات بشكل مقروء."""
    if y == int(y):
        return f"{int(y)} سنة"
    full = int(y)
    months = round((y - full) * 12)
    return f"{full} سنة و{months} شهر ({y:.2f} سنة)"


# ============================================================
# نقطة الدخول
# ============================================================
def try_compute_eos(question: str, user_info: dict) -> dict:
    """
    يحاول حساب EOS. يُرجع dict دائماً:
        {"computed": bool, "block_text": str, "debug": dict}
    """
    debug = {"detected": False, "wage": None, "years": None, "term_type": None}

    # 1. اكتشاف الموضوع
    if not any(kw in question for kw in EOS_KEYWORDS):
        return {"computed": False, "block_text": "", "debug": debug}
    debug["detected"] = True

    # 1.5 حماية LL_87: عند وجود "زواج" أو "ولادة" يتنحّى المحرّك
    # السبب: LL_87 يمنح "كامل الحقوق" للعاملة عند الاستقالة خلال 6 أشهر
    # من الزواج / 3 أشهر من الولادة — يتجاوز قيود LL_85
    if any(kw in question for kw in LL87_KEYWORDS):
        debug["reason"] = "ll87_territory"
        return {"computed": False, "block_text": "", "debug": debug}

    # 2. استخراج السنوات (إلزامي)
    years = _extract_years(question, user_info or {})
    if years is None or years <= 0:
        debug["reason"] = "years_not_extractable"
        return {"computed": False, "block_text": "", "debug": debug}
    debug["years"] = years

    # 3. استخراج اختياري
    wage = _extract_wage(question)
    term_type = _detect_termination_type(question)
    debug["wage"] = wage
    debug["term_type"] = term_type

    # 4. بناء الكتلة
    block = _build_block(wage, years, term_type)
    if block is None:
        # لا فائدة من الحقن → اترك النموذج يعمل بمعرفته
        debug["reason"] = "no_useful_block"
        return {"computed": False, "block_text": "", "debug": debug}
    debug["computed_block"] = True
    return {"computed": True, "block_text": block, "debug": debug}


def _build_block(wage, years: float, term_type: str) -> str:
    """يبني كتلة الإخراج حسب توفّر الأجر ونوع الإنهاء."""
    yrs_str = _format_years(years)

    # ━━ حالة: لا أجر — نعطي معلومات الشريحة فقط (مفيد فقط للاستقالة) ━━
    if wage is None:
        if term_type == "resignation":
            ratio, tier = _resignation_tier(years)
            return (
                "\n\n📐 ═══ تحقّق حتمي من شريحة LL_85 ═══\n"
                f"   مدّة الخدمة المُستخرَجة: {yrs_str}\n"
                f"   تطبيق LL_85: {tier}\n"
                f"   ⚠️ ملاحظة رياضيّة: {years:.2f} {'<' if years < 5 else '≥' if years >= 5 else '<'} 5 سنوات\n"
                "═══════════════════════════════════\n"
            )
        # لا أجر + لا استقالة → لا فائدة من حقن كتلة. ندَع النموذج يعمل بمعرفته
        # (تجنّباً للتشويش — Q15 regression fix 2026-05-24)
        return None

    # ━━ حالة: أجر + استقالة ━━
    first_5, above_5, full = _compute_full_reward(wage, years)
    if term_type == "resignation":
        ratio, tier = _resignation_tier(years)
        final = full * ratio
        return _format_full_block(wage, yrs_str, first_5, above_5, full,
                                  tier, final, with_ratio=True, years=years)

    # ━━ حالة: أجر + فصل/انتهاء عقد → كامل ━━
    if term_type in ("dismissal", "end_of_term"):
        tier = "إنهاء من صاحب العمل أو انتهاء العقد → المكافأة كاملة"
        return _format_full_block(wage, yrs_str, first_5, above_5, full,
                                  tier, full, with_ratio=False, years=years)

    # ━━ حالة: أجر + نوع إنهاء غير محدّد → السيناريوهان ━━
    res_ratio, res_tier = _resignation_tier(years)
    return (
        "\n\n📐 ═══ حساب حتمي لمكافأة نهاية الخدمة (مُلزم — استخدم هذه الأرقام بالضبط) ═══\n"
        f"   الأجر الأخير: {wage:,.0f} ريال\n"
        f"   مدّة الخدمة: {yrs_str}\n"
        "   حساب LL_84:\n"
        f"     • السنوات الخمس الأولى (نصف شهر × {min(years,5):g}): {first_5:,.0f} ريال\n"
        f"     • السنوات بعد الخمس (شهر كامل × {max(0,years-5):g}): {above_5:,.0f} ريال\n"
        f"     • المكافأة الكاملة (قبل تطبيق LL_85): {full:,.0f} ريال\n"
        "   ⚠️ نوع الإنهاء غير محدّد في السؤال — السيناريوهان:\n"
        f"     • عند الاستقالة ({res_tier}): {full * res_ratio:,.0f} ريال\n"
        f"     • عند الفصل/انتهاء العقد (كاملة): {full:,.0f} ريال\n"
        "═══ نهاية الحساب الحتمي ═══\n"
    )


def _format_full_block(wage, yrs_str, first_5, above_5, full,
                       tier, final, with_ratio, years):
    """تنسيق كتلة الحساب الكامل."""
    lines = [
        "\n\n📐 ═══ حساب حتمي لمكافأة نهاية الخدمة (مُلزم — استخدم هذه الأرقام بالضبط) ═══",
        f"   الأجر الأخير: {wage:,.0f} ريال",
        f"   مدّة الخدمة: {yrs_str}",
        "   حساب LL_84:",
        f"     • السنوات الخمس الأولى (نصف شهر × {min(years,5):g}): {first_5:,.0f} ريال",
        f"     • السنوات بعد الخمس (شهر كامل × {max(0,years-5):g}): {above_5:,.0f} ريال",
        f"     • المكافأة الكاملة: {full:,.0f} ريال",
    ]
    if with_ratio:
        lines.append(f"   تطبيق LL_85: {tier}")
    else:
        lines.append(f"   الحالة: {tier}")
    lines.append(f"   ✅ المبلغ النهائي المستحقّ: {final:,.0f} ريال")
    lines.append("═══ نهاية الحساب الحتمي ═══\n")
    return "\n".join(lines)


# ============================================================
# اختبار ذاتي
# ============================================================
if __name__ == "__main__":
    tests = [
        ("Q9", "راتبي 8000 ريال وخدمت 7 سنوات واستقلت، كم مكافأة نهاية الخدمة؟",
         {"service_duration": "7"}, 24000),
        ("Q16", "استقلت بعد 4 سنوات و11 شهر، هل آخذ ثلث المكافأة أم لا شيء؟",
         {"service_duration": "4"}, None),
        ("Q15", "راتبي الأساسي 5000 وبدل سكن 2000 وبدل نقل 500، كيف تُحسب مكافأة نهاية الخدمة؟",
         {"service_duration": "6"}, 26250),
        ("Q1-A1", "موظف راتبه الأساسي 7000 وبدل سكن 2500 وبدل نقل 500 وخدم 9 سنوات و8 أشهر ثم استقال فكم مكافأة نهاية الخدمة المستحقة بالتفصيل؟",
         {"service_duration": "9"}, 47778),
        ("Q4-no-numbers", "موظف راتبه الأساسي 8000 وعمولاته متغيرة وبدل السكن ثابت وخدم 12 سنة ثم أُنهي عقده فكيف يتم تحديد الأجر؟",
         {"service_duration": "12"}, None),  # should NOT compute (no numeric allowance)
    ]
    for label, q, ui, expect in tests:
        print(f"\n=== {label} ===")
        print(f"Q: {q}")
        r = try_compute_eos(q, ui)
        print(f"computed={r['computed']}  debug={r['debug']}")
        if r["computed"]:
            print(r["block_text"])