"""
canonical_fields.py
القاموس الرابط بين مفاتيح العقود العربية ومعرّفات قاعدة البيانات.

الغرض:
  - ترجمة مفاتيح extracted_values العربية (من clause_segmentation_pdf.py)
    إلى chunk_id + canonical_field_prefix في جدول article_thresholds.
  - تمييز البنود القابلة للتحقق الحتمي من غير القابلة (verifiable flag).

النطاق:
  - يغطّي 7 مواد: LL_53, LL_75, LL_84, LL_98, LL_107, LL_109, LL_117.
  - المفاتيح المرتبطة بمواد خارج الـ PoC تُعامَل تلقائياً كـ UNVERIFIABLE.
"""


# ============================================================
# القاموس الرئيسي — الربط العربي → معلومات قاعدة البيانات
# ============================================================
CANONICAL_FIELDS_MAP = {
    # ─────────────────────────────────────────
    # المادة 53 — فترة التجربة
    # ─────────────────────────────────────────
    "مدة_فترة_التجربة": {
        "chunk_id": "LL_53",
        "canonical_field_prefix": "probation_period",
        "verifiable": True,
        "arabic_label": "فترة التجربة",
    },

    # ─────────────────────────────────────────
    # المادة 75 — إشعار الإنهاء
    # ─────────────────────────────────────────
    "مدة_الإشعار": {
        "chunk_id": "LL_75",
        "canonical_field_prefix": "notice_period_days",
        "verifiable": True,
        "arabic_label": "إشعار الإنهاء",
    },

    # ─────────────────────────────────────────
    # المادة 109 — الإجازة السنوية
    # ─────────────────────────────────────────
    "مدة_الإجازة_السنوية": {
        "chunk_id": "LL_109",
        "canonical_field_prefix": "annual_leave_days",
        "verifiable": True,
        "arabic_label": "الإجازة السنوية",
    },

    # ─────────────────────────────────────────
    # المادة 109 — إشعار العامل بميعاد الإجازة (مُضاف 27 أبريل 2026)
    # المرجع: "وعليه إشعار العامل بالميعاد المحدد لتمتعه بالإجازة
    #          بوقت كافٍ لا يقل عن ثلاثين يوماً"
    # ─────────────────────────────────────────
    "مدة_إشعار_بدء_الإجازة_السنوية": {
        "chunk_id": "LL_109",
        "canonical_field_prefix": "leave_notification_notice_period",
        "verifiable": True,
        "arabic_label": "إشعار العامل بميعاد الإجازة السنوية",
    },

    # ─────────────────────────────────────────
    # المادة 84 — مكافأة نهاية الخدمة (UNVERIFIABLE)
    # ملاحظة: معادلة متدرّجة — تحتاج محرّك حساب في المرحلة القادمة.
    # ─────────────────────────────────────────
    "مكافأة_السنوات_الخمس_الأولى": {
        "chunk_id": "LL_84",
        "canonical_field_prefix": None,
        "verifiable": False,
        "arabic_label": "مكافأة نهاية الخدمة — السنوات الأولى",
        "unverifiable_reason": "معادلة متدرّجة — يحتاج محرّك حساب (قيد التطوير)",
    },

    "مكافأة_السنوات_التالية": {
        "chunk_id": "LL_84",
        "canonical_field_prefix": None,
        "verifiable": False,
        "arabic_label": "مكافأة نهاية الخدمة — السنوات التالية",
        "unverifiable_reason": "معادلة متدرّجة — يحتاج محرّك حساب (قيد التطوير)",
    },

    # ─────────────────────────────────────────
    # المادة 117 — الإجازة المرضية (3 مراحل)
    # ─────────────────────────────────────────
    "مدة_الإجازة_المرضية_بأجر_كامل": {
        "chunk_id": "LL_117",
        "canonical_field_prefix": "sick_leave_full_pay_days",
        "verifiable": True,
        "arabic_label": "الإجازة المرضية — الثلاثون يوماً الأولى بأجر كامل",
    },

    "مدة_الإجازة_المرضية_بثلاثة_أرباع_الأجر": {
        "chunk_id": "LL_117",
        "canonical_field_prefix": "sick_leave_three_quarters_pay_days",
        "verifiable": True,
        "arabic_label": "الإجازة المرضية — الستون يوماً التالية بثلاثة أرباع الأجر",
    },

    "مدة_الإجازة_المرضية_بدون_أجر": {
        "chunk_id": "LL_117",
        "canonical_field_prefix": "sick_leave_unpaid_days",
        "verifiable": True,
        "arabic_label": "الإجازة المرضية — الثلاثون يوماً التالية بدون أجر",
    },

    "مدة_الإجازة_قبل_الوضع": {
        "chunk_id": "LL_151",
        "canonical_field_prefix": "maternity_leave_pre_delivery_max",
        "verifiable": True,
        "arabic_label": "الإجازة قبل التاريخ المرجح للوضع",
    },
    "أيام_العمل_الأسبوعية": {
        "chunk_id": "LL_104",
        "canonical_field_prefix": "max_weekly_working_days",
        "verifiable": True,
        "arabic_label": "أيام العمل الأسبوعية",
    },
    # ─────────────────────────────────────────
    # المادة 151 — إجازة الوضع (المرسوم M/44، نافذ 1446/8/20 هـ)
    # المرجع: "للمرأة العاملة الحق في إجازة وضع بأجر كامل لمدة
    #          (اثني عشر) أسبوعاً..."
    # ─────────────────────────────────────────
    "مدة_إجازة_الوضع": {
        "chunk_id": "LL_151",
        "canonical_field_prefix": "maternity_leave_total_weeks",
        "verifiable": True,
        "arabic_label": "إجازة الوضع",
    },

    # ─────────────────────────────────────────
    # المادة 160 — إجازة العدة (المرسوم M/46، 5/6/1436 هـ)
    # المرجع: "للمرأة العاملة المسلمة الحق في إجازة عدة بأجر كامل
    #          لمدة لا تقل عن أربعة أشهر وعشرة أيام"
    #         "للمرأة العاملة غير المسلمة... 15 يومًا"
    # ─────────────────────────────────────────
    "مدة_إجازة_العدة": {
        "chunk_id": "LL_160",
        "canonical_field_prefix": "iddah_minimum_days",
        "verifiable": True,
        "arabic_label": "إجازة العدة",
    },

    # ─────────────────────────────────────────
    # المادة 88 — تصفية الحقوق
    # ─────────────────────────────────────────
    "مدة_تصفية_الحقوق_إنهاء_صاحب_العمل": {
        "chunk_id": "LL_88",
        "canonical_field_prefix": "settlement_employer_initiated_max",
        "verifiable": True,
        "arabic_label": "مدة تصفية الحقوق — إنهاء صاحب العمل",
    },
    "مدة_تصفية_الحقوق_إنهاء_العامل": {
        "chunk_id": "LL_88",
        "canonical_field_prefix": "settlement_worker_initiated_max",
        "verifiable": True,
        "arabic_label": "مدة تصفية الحقوق — إنهاء العامل",
    },

    # ─────────────────────────────────────────
    # المادة 154 — استراحة الرضاعة
    # المفتاح القانوني: "استراحة_الرضاعة_اليومية"
    # Legacy aliases: "مدة_فترة_الرضاعة_اليومية" (C4), "مدة_فترات_الرضاعة" (C8)
    # ─────────────────────────────────────────

    # ✅ Canonical (للعقود المستقبلية بعد تحديث prompt)
    "استراحة_الرضاعة_اليومية": {
        "chunk_id": "LL_154",
        "canonical_field_prefix": "breastfeeding_break_maximum_hours",
        "verifiable": True,
        "arabic_label": "استراحة الرضاعة اليومية",
    },

    # ⚠️ Legacy alias — C4

    # ⚠️ Legacy alias — C8

    # ⚠️ Legacy alias — C8 (NEW key بعد إعادة الاستخراج 2026-05-15)

    # ─────────────────────────────────────────
    # المادة 83 — عدم المنافسة (فقط؛ إفشاء الأسرار خارج النطاق العددي)
    # المفتاح القانوني: "مدة_عدم_المنافسة" — مطابق لما تستخرجه العقود
    # ملاحظة: إفشاء الأسرار (الفقرة 2) — لا سقف نظامي عددي → لا عتبة
    # ─────────────────────────────────────────

    "مدة_عدم_المنافسة": {
        "chunk_id": "LL_83",
        "canonical_field_prefix": "non_compete_max_years",
        "verifiable": True,
        "arabic_label": "مدة عدم المنافسة",
    },

    # ─────────────────────────────────────────
    # المادة 85 — شرائح مكافأة نهاية الخدمة عند الاستقالة
    # القيم في العقود = ranges ("2-5 سنوات") — verifier v1 لا يدعمها
    # ─────────────────────────────────────────
    "مدة_الخدمة_للثلث": {
        "chunk_id": "LL_85",
        "canonical_field_prefix": None,
        "verifiable": False,
        "arabic_label": "شريحة الثلث من مكافأة نهاية الخدمة",
        "unverifiable_reason": "Range threshold (2-5 سنوات) — Verifier v1 single-value فقط",
    },
    "مدة_الخدمة_للثلثين": {
        "chunk_id": "LL_85",
        "canonical_field_prefix": None,
        "verifiable": False,
        "arabic_label": "شريحة الثلثين من مكافأة نهاية الخدمة",
        "unverifiable_reason": "Range threshold (5-10 سنوات) — Verifier v1 single-value فقط",
    },
    "مدة_الخدمة_للمكافأة_الكاملة": {
        "chunk_id": "LL_85",
        "canonical_field_prefix": None,
        "verifiable": False,
        "arabic_label": "شريحة المكافأة الكاملة من نهاية الخدمة",
        "unverifiable_reason": "Conditional threshold (>=10 سنوات) — Verifier v1 single-value فقط",
    },
    # ─────────────────────────────────────────
    # المادة 87 — المكافأة الكاملة للموظفة (استثناءات م/85)
    # المفاتيح مطابقة لما تستخرجه العقود — لا حاجة لـ aliases
    # applies_when: {"gender": "أنثى"} — حصري للعاملات
    # ─────────────────────────────────────────

    "مدة_المكافأة_بعد_الزواج": {
        "chunk_id": "LL_87",
        "canonical_field_prefix": "full_eosb_after_marriage_min_months",
        "verifiable": True,
        "arabic_label": "مدة المكافأة بعد الزواج",
    },
    "مدة_المكافأة_بعد_الوضع": {
        "chunk_id": "LL_87",
        "canonical_field_prefix": "full_eosb_after_birth_min_months",
        "verifiable": True,
        "arabic_label": "مدة المكافأة بعد الوضع",
    },

    # ─────────────────────────────────────────
    # المادة 113 — الإجازات الخاصة (زواج/وفاة/مولود)
    # ملاحظة: لا extracted_values في العقود الـ 9 → forward-looking
    # 4 عتبات + 11 مفتاحًا (canonical + aliases احتياطية)
    # ─────────────────────────────────────────

    # === إجازة الزواج (5 أيام، عام) ===
    "إجازة_الزواج": {
        "chunk_id": "LL_113",
        "canonical_field_prefix": "marriage_leave_min_days",
        "verifiable": True,
        "arabic_label": "إجازة الزواج",
    },

    # === إجازة وفاة الزوج/الأصول/الفروع (5 أيام، عام) ===
    "إجازة_وفاة_الزوج_أو_الأصول_أو_الفروع": {
        "chunk_id": "LL_113",
        "canonical_field_prefix": "family_death_leave_min_days",
        "verifiable": True,
        "arabic_label": "إجازة وفاة الزوج أو الأصول أو الفروع",
    },

    # === إجازة وفاة الأخ/الأخت (3 أيام، عام) ===
    "إجازة_وفاة_الأخ_أو_الأخت": {
        "chunk_id": "LL_113",
        "canonical_field_prefix": "sibling_death_leave_min_days",
        "verifiable": True,
        "arabic_label": "إجازة وفاة الأخ أو الأخت",
    },

    # === إجازة ولادة مولود (3 أيام، للأب — applies_when=ذكر في Supabase) ===
    "إجازة_ولادة_مولود": {
        "chunk_id": "LL_113",
        "canonical_field_prefix": "child_birth_leave_min_days",
        "verifiable": True,
        "arabic_label": "إجازة ولادة مولود",
    },

    # ─────────────────────────────────────────
    # المادة 98 — ساعات العمل اليومية (Batch 2)
    # ─────────────────────────────────────────
    "ساعات_العمل_اليومية": {
        "chunk_id": "LL_98",
        "canonical_field_prefix": "max_daily_working_hours",
        "verifiable": True,
        "arabic_label": "ساعات العمل اليومية",
    },

    # ─────────────────────────────────────────
    # المادة 107 — نسبة العمل الإضافي (Batch 2)
    # ─────────────────────────────────────────
    "نسبة_العمل_الإضافي": {
        "chunk_id": "LL_107",
        "canonical_field_prefix": "overtime_pay_premium_rate",
        "verifiable": True,
        "arabic_label": "نسبة العمل الإضافي",
    },
    "تعويض_الفسخ": {
        "chunk_id": "LL_77",
        "canonical_field_prefix": "termination_compensation_floor",
        "verifiable": True,
        "arabic_label": "تعويض الفسخ التعسّفي",
    },
}



# ============================================================
# الدالة الرئيسية — ترجمة مفتاح عربي
# ============================================================
def normalize_to_canonical(arabic_key):
    """
    تأخذ مفتاحاً عربياً من extracted_values في العقد،
    وتُرجع معلوماته من القاموس.

    Args:
        arabic_key (str): المفتاح العربي، مثلاً "مدة_فترة_التجربة".

    Returns:
        dict: معلومات المفتاح بصيغة موحّدة:
            - arabic_key: المفتاح الأصلي.
            - found_in_map: هل وُجد في القاموس؟
            - chunk_id: معرّف المادة (أو None).
            - canonical_field_prefix: بادئة اسم العتبة (أو None).
            - verifiable: هل قابل للتحقق الحتمي؟
            - arabic_label: وصف بشري.
            - unverifiable_reason: سبب عدم القابلية (إذا كانت False).
    """
    # تنظيف المدخل من المسافات الزائدة
    if arabic_key is None:
        arabic_key = ""
    arabic_key_clean = arabic_key.strip()

    # الحالة 1: المفتاح موجود في القاموس
    if arabic_key_clean in CANONICAL_FIELDS_MAP:
        entry = CANONICAL_FIELDS_MAP[arabic_key_clean]
        return {
            "arabic_key": arabic_key_clean,
            "found_in_map": True,
            "chunk_id": entry["chunk_id"],
            "canonical_field_prefix": entry.get("canonical_field_prefix"),
            "verifiable": entry["verifiable"],
            "arabic_label": entry.get("arabic_label", arabic_key_clean),
            "unverifiable_reason": entry.get("unverifiable_reason"),
        }

    # الحالة 2: المفتاح غير موجود (خارج نطاق الـ PoC)
    return {
        "arabic_key": arabic_key_clean,
        "found_in_map": False,
        "chunk_id": None,
        "canonical_field_prefix": None,
        "verifiable": False,
        "arabic_label": arabic_key_clean,
        "unverifiable_reason": "مفتاح غير معروف في القاموس — خارج نطاق الـ PoC الحالي",
    }


# ============================================================
# خريطة الوحدات العربية → الإنجليزية
# ============================================================
ARABIC_UNIT_MAP = {
    # الأيام
    "يوم": "days",
    "يوماً": "days",
    "يومًا": "days",
    "أيام": "days",
    "أيّام": "days",

    # الساعات
    "ساعة": "hours",
    "ساعات": "hours",
    "الساعة": "hours",
    "الساعات": "hours",

    # الشهور
    "شهر": "months",
    "شهراً": "months",
    "شهرًا": "months",
    "أشهر": "months",

    # الأسابيع
    "أسبوع": "weeks",
    "أسبوعاً": "weeks",
    "أسبوعًا": "weeks",
    "أسابيع": "weeks",

    # السنوات
    "سنة": "years",
    "سنوات": "years",
    "عام": "years",
    "أعوام": "years",

    # النسبة المئوية
    "%": "percent",
    "بالمئة": "percent",
    "بالمائة": "percent",
    "في المئة": "percent",

    # العملة
    "ريال": "sar",
    "ريالاً": "sar",
    "ر.س": "sar",
    "ر.س.": "sar",
    "SAR": "sar",
}


# ============================================================
# قاموس صيغ المثنى (Arabic dual form normalization)
# يوسّع "أسبوعين" إلى "2 أسبوع" قبل التحليل
# ============================================================
DUAL_TO_SINGULAR = {
    "أسبوعين": "2 أسبوع",
    "أسبوعان": "2 أسبوع",
    "شهرين": "2 شهر",
    "شهران": "2 شهر",
    "يومين": "2 يوم",
    "يومان": "2 يوم",
    "ساعتين": "2 ساعة",
    "ساعتان": "2 ساعة",
    "سنتين": "2 سنة",
    "سنتان": "2 سنة",
}


# ============================================================
# قاموس كلمات الأعداد العربية (Arabic cardinal number words)
# يوسّع "أسبوع واحد" → "أسبوع 1" قبل التحليل
# مرتّب: المركّبات أولًا (اثنا عشر) ثم الآحاد، لتجنّب التداخل
# ============================================================
ARABIC_NUMBER_WORDS = {
    # 11-12 (مركّبات — يجب أن تُطابق قبل "عشر"/"عشرة")
    "اثنا عشر": "12",
    "اثني عشر": "12",
    "اثنتا عشرة": "12",
    "اثنتي عشرة": "12",
    "أحد عشر": "11",
    "إحدى عشرة": "11",
    # 10
    "عشرة": "10",
    "عشر": "10",
    # 9
    "تسعة": "9",
    "تسع": "9",
    # 8
    "ثمانية": "8",
    "ثماني": "8",
    # 7
    "سبعة": "7",
    "سبع": "7",
    # 6
    "ستة": "6",
    "ست": "6",
    # 5
    "خمسة": "5",
    "خمس": "5",
    # 4
    "أربعة": "4",
    "أربع": "4",
    # 3
    "ثلاثة": "3",
    "ثلاث": "3",
    # 2 (نادر منفصلًا — المثنى يُغطّيها عادة)
    "اثنان": "2",
    "اثنين": "2",
    "اثنتان": "2",
    "اثنتين": "2",
    # 1
    "واحدة": "1",
    "واحد": "1",
}


# ============================================================
# دالة استخراج القيمة العددية من نص عربي
# ============================================================
def parse_arabic_value(value_text):
    """
    تأخذ نصاً عربياً من extracted_values وتُرجع الرقم والوحدة بصيغة موحّدة.

    تدعم:
        • القيم البسيطة: "90 يوم" → number=90, unit=days
        • القيم المركّبة: "4 أشهر و10 أيام" → number=130, unit=days
        • النسب: "50%" → number=50, unit=percent
        • العملات: "5,500.00 ريال" → number=5500.0, unit=sar
        • الحدود الكلمية: "1 ساعة يومياً" → number=1, unit=hours

    Args:
        value_text (str): النص العربي من العقد.

    Returns:
        dict: { parsed, raw_value, number, unit, notes }
    """
    import re

    result = {
        "parsed": False,
        "raw_value": value_text,
        "number": None,
        "unit": None,
        "notes": None,
    }

    # الحالة 1: المدخل فارغ
    if value_text is None or str(value_text).strip() == "":
        result["notes"] = "المدخل فارغ"
        return result

    text = str(value_text).strip()

    # ────────────────────────────────────────
    # تحقق: تخطّي preprocessing الكلمات إذا كانت الأرقام موجودة
    # السبب: قيم مثل "عشرة أسابيع (10)" تحوي الرقم بين الأقواس،
    # واستبدال "عشرة" → "10" يُنتج "10 أسابيع (10)" → تكرار يكسر التحليل
    # (يخدع compound parser فيحوّل إلى days).
    # ────────────────────────────────────────
    _has_digit = bool(re.search(r"\d", text))

    if not _has_digit:
        # ────────────────────────────────────────
        # معالجة مسبقة: توسيع صيغة المثنى
        # "أسبوعين" → "2 أسبوع" قبل تحليل الرقم/الوحدة
        # ────────────────────────────────────────
        for _dual, _expanded in DUAL_TO_SINGULAR.items():
            text = re.sub(
                r"(?<![\u0600-\u06FF])" + re.escape(_dual) + r"(?![\u0600-\u06FF])",
                _expanded,
                text,
            )

        # ────────────────────────────────────────
        # معالجة مسبقة: استبدال كلمات الأعداد بأرقام
        # "ثلاثة أشهر" → "3 أشهر"، "أسبوع واحد" → "أسبوع 1"
        # ────────────────────────────────────────
        for _word_num, _digit in ARABIC_NUMBER_WORDS.items():
            text = re.sub(
                r"(?<![\u0600-\u06FF])" + re.escape(_word_num) + r"(?![\u0600-\u06FF])",
                _digit,
                text,
            )

    # ────────────────────────────────────────
    # حالة خاصة: النسبة المئوية
    # ────────────────────────────────────────
    if "%" in text:
        m = re.search(r"(\d+(?:[.,]\d+)?)", text)
        if m:
            raw = m.group(1).replace(",", "")
            result["number"] = float(raw) if "." in raw else int(raw)
            result["unit"] = "percent"
            result["parsed"] = True
            return result

    # ────────────────────────────────────────
    # استخراج كل الأرقام (يدعم 5,500.00 و 5500 و 90.5)
    # ────────────────────────────────────────
    NUMBER_PATTERN = r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?"
    number_matches = list(re.finditer(NUMBER_PATTERN, text))

    if not number_matches:
        result["notes"] = "لا يوجد رقم عددي في النص (قد يكون مكتوباً بالحروف)"
        return result

    # ────────────────────────────────────────
    # لكل رقم: ابحث عن الوحدة التالية له داخل نافذة 30 حرفاً
    # مع حدود كلمية عربية (\u0600-\u06FF)
    # ────────────────────────────────────────
    arabic_letter = r"[\u0600-\u06FF]"
    WINDOW = 30
    pairs = []

    for nm in number_matches:
        raw = nm.group(0).replace(",", "")
        try:
            num_val = float(raw) if "." in raw else int(raw)
        except ValueError:
            continue

        # نافذة أمامية (forward): الوحدة تأتي بعد الرقم — مثل "10 أسابيع"
        forward_end = min(nm.end() + WINDOW, len(text))
        forward_text = text[nm.end():forward_end]

        # نافذة خلفية (backward): الوحدة تأتي قبل الرقم — مثل "عشرة أسابيع (10)"
        backward_start = max(0, nm.start() - WINDOW)
        backward_text = text[backward_start:nm.start()]

        # اجمع كل الوحدات الممكنة من الاتجاهين مع مسافتها من الرقم
        candidates = []
        for arabic_unit, english_unit in ARABIC_UNIT_MAP.items():
            if arabic_unit == "%":
                continue  # عُولِجت أعلاه
            pattern = rf"(?<!{arabic_letter}){re.escape(arabic_unit)}(?!{arabic_letter})"

            # الاتجاه الأمامي: المسافة = موقع البداية في forward_text
            m_forward = re.search(pattern, forward_text)
            if m_forward:
                candidates.append((m_forward.start(), -len(arabic_unit), english_unit))

            # الاتجاه الخلفي: المسافة = طول backward_text - موقع النهاية
            # (الوحدة الأقرب للرقم تُعطي مسافة أصغر)
            for m_backward in re.finditer(pattern, backward_text):
                distance = len(backward_text) - m_backward.end()
                candidates.append((distance, -len(arabic_unit), english_unit))

        # اختر: أقرب موقع، ثم أطول وحدة (الأكثر تخصيصاً)
        if candidates:
            candidates.sort()
            pairs.append((num_val, candidates[0][2]))

    # ────────────────────────────────────────
    # تحليل النتائج
    # ────────────────────────────────────────

    # لم نجد أي زوج (رقم بدون وحدة معروفة)
    if not pairs:
        raw = number_matches[0].group(0).replace(",", "")
        result["number"] = float(raw) if "." in raw else int(raw)
        result["notes"] = f"الرقم {result['number']} مستخرَج، لكن الوحدة غير معروفة"
        return result

    # قيمة بسيطة (زوج واحد)
    if len(pairs) == 1:
        result["number"] = pairs[0][0]
        result["unit"] = pairs[0][1]
        result["parsed"] = True
        return result

    # قيمة مركّبة — حوّل لأيام واجمع
    UNIT_TO_DAYS = {
        "days": 1,
        "weeks": 7,
        "months": 30,    # التقليد المعتمد في نظام العمل
        "years": 365,
        "hours": 1 / 24,
    }

    convertible = all(unit in UNIT_TO_DAYS for _, unit in pairs)

    if not convertible:
        # وحدات غير قابلة للتحويل لأيام (sar/percent) — استخدم أول زوج
        result["number"] = pairs[0][0]
        result["unit"] = pairs[0][1]
        result["parsed"] = True
        result["notes"] = (
            f"وُجدت {len(pairs)} وحدات، بعضها غير قابل للتحويل لأيام — "
            f"استُخدم أول زوج: {pairs[0]}"
        )
        return result

    total_days = sum(num * UNIT_TO_DAYS[unit] for num, unit in pairs)

    if total_days == int(total_days):
        result["number"] = int(total_days)
    else:
        result["number"] = round(total_days, 2)

    result["unit"] = "days"
    result["parsed"] = True
    result["notes"] = (
        f"مدة مركّبة: {pairs} → {result['number']} يومًا "
        f"(تحويل: شهر=30، سنة=365، أسبوع=7)"
    )
    return result


# ============================================================
# الدالة المُدمِجة — تحليل بند عقد كامل
# ============================================================
def analyze_contract_field(arabic_key, arabic_value):
    """
    تدمج normalize_to_canonical + parse_arabic_value في استدعاء واحد.
    هذه هي الدالة الرئيسية التي يستخدمها compliance_verifier.py.

    Args:
        arabic_key (str): المفتاح العربي من extracted_values.
        arabic_value (str): القيمة النصّية المقابلة.

    Returns:
        dict: تحليل شامل للبند:
            - arabic_key, arabic_value: المدخلات الأصلية.
            - verifiable: هل البند قابل للتحقق الحتمي؟
            - chunk_id: معرّف المادة في law_chunks (إذا عُرف).
            - canonical_field_prefix: بادئة العتبة في article_thresholds.
            - parsed_number: الرقم المُستخرَج من القيمة.
            - parsed_unit: الوحدة المُستخرَجة.
            - reason: سبب عدم القابلية للتحقق (إذا كانت False).
            - ready_for_verification: هل كل شيء جاهز للمقارنة؟
    """
    # الخطوة 1: ترجمة المفتاح
    key_info = normalize_to_canonical(arabic_key)

    # الخطوة 2: استخراج القيمة العددية
    value_info = parse_arabic_value(arabic_value)

    # الخطوة 3: دمج النتائج
    result = {
        "arabic_key": arabic_key,
        "arabic_value": arabic_value,
        "arabic_label": key_info["arabic_label"],
        "chunk_id": key_info["chunk_id"],
        "canonical_field_prefix": key_info["canonical_field_prefix"],
        "parsed_number": value_info["number"],
        "parsed_unit": value_info["unit"],
        "verifiable": False,
        "ready_for_verification": False,
        "reason": None,
    }

    # الحالة 1: المفتاح غير موجود في القاموس
    if not key_info["found_in_map"]:
        result["reason"] = key_info["unverifiable_reason"]
        return result

    # الحالة 2: المفتاح موجود لكنه UNVERIFIABLE (مثل مكافأة نهاية الخدمة)
    if not key_info["verifiable"]:
        result["reason"] = key_info["unverifiable_reason"]
        return result

    # الحالة 3: فشل استخراج الرقم
    if not value_info["parsed"]:
        result["reason"] = f"فشل تحليل القيمة: {value_info['notes']}"
        return result

    # الحالة 4: كل شيء جاهز للمقارنة ✅
    result["verifiable"] = True
    result["ready_for_verification"] = True
    return result


# ============================================================
# الاختبار النهائي الشامل
# ============================================================
if __name__ == "__main__":
    import json

    # حالات اختبار من العقود الفعلية + حالات حدّية
    test_pairs = [
        # ─── حالات قابلة للتحقق ───
        ("مدة_فترة_التجربة", "90 يوم"),
        ("مدة_الإشعار", "60 يوماً"),
        ("مدة_الإجازة_السنوية", "21 يوم"),
        ("مدة_الإجازة_السنوية", "30 يوماً"),

        # ─── المفتاح الجديد (مُضاف 27 أبريل 2026) ───
        ("مدة_إشعار_بدء_الإجازة_السنوية", "30 يوماً"),

        # ─── حالات UNVERIFIABLE (LL_84) ───
        ("مكافأة_السنوات_الخمس_الأولى", "15 يوماً لكل سنة"),
        ("مكافأة_السنوات_التالية", "شهر لكل سنة"),

        # ─── حالات خارج الـ PoC ───
        ("الراتب_الأساسي", "5000 ريال"),
        ("ساعات_العمل_اليومية", "8 ساعات"),

        # ─── حالات حدّية ───
        ("مدة_فترة_التجربة", "ثلاثين يوماً"),  # رقم بالحروف
        ("مدة_فترة_التجربة", ""),                # قيمة فارغة
    ]

    print("=" * 70)
    print("  الاختبار النهائي الشامل لـ canonical_fields.py")
    print("=" * 70)

    verifiable_count = 0
    unverifiable_count = 0

    for i, (key, value) in enumerate(test_pairs, 1):
        result = analyze_contract_field(key, value)

        if result["ready_for_verification"]:
            status = "✅ جاهز للتحقق"
            verifiable_count += 1
        else:
            status = "⚠️ غير قابل للتحقق"
            unverifiable_count += 1

        print(f"\n[{i:2}] {status}")
        print(f"     المفتاح:    {key}")
        print(f"     القيمة:     {repr(value)}")
        print(f"     chunk_id:   {result['chunk_id']}")
        print(f"     رقم:        {result['parsed_number']}")
        print(f"     وحدة:       {result['parsed_unit']}")
        if result["reason"]:
            print(f"     السبب:      {result['reason']}")

    print(f"\n{'='*70}")
    print(f"  ملخّص: {verifiable_count} قابلة للتحقق | {unverifiable_count} غير قابلة")
    print(f"{'='*70}")

