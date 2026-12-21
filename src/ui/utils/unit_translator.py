# -*- coding: utf-8 -*-
"""
unit_translator.py
ترجمة وحدات القياس EN → AR للعرض المتّسق عبر الـ UI والـ LLM context.

المبدأ:
    - وحدات DB في `article_thresholds` بالإنجليزية (days, hours, weeks, ...)
    - الـ UI يعرضها للمستخدم بالعربية
    - وحدة غير معروفة → تُعاد كما هي (تدهور رشيق)

الاستخدام:
    from src.utils.unit_translator import translate_unit
    arabic = translate_unit("days")   # → "يوم"
    arabic = translate_unit("hours")  # → "ساعة"
    arabic = translate_unit(None)     # → ""
    arabic = translate_unit("xyz")    # → "xyz"
"""

UNIT_AR = {
    "days":    "يوم",
    "day":     "يوم",
    "hours":   "ساعة",
    "hour":    "ساعة",
    "weeks":   "أسبوع",
    "week":    "أسبوع",
    "months":  "شهر",
    "month":   "شهر",
    "years":   "سنة",
    "year":    "سنة",
    "SAR":     "ر.س",
    "sar":     "ر.س",
    "riyal":   "ر.س",
    "riyals":  "ر.س",
    "%":       "%",
    "percent": "%",
}


def translate_unit(unit: str) -> str:
    """ترجمة وحدة EN → AR. غير معروف → كما هو. None/فارغ → ''."""
    if not unit:
        return ""
    return UNIT_AR.get(str(unit).strip().lower(), unit)
