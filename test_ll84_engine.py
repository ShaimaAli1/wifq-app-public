# -*- coding: utf-8 -*-
"""
test_ll84_engine.py — Unit Tests لمحرّك LL_84 (مكافأة نهاية الخدمة).

تاريخ الإنشاء: 2026-05-17
المعتمَد على: compliance_verifier.py v1 (post LL_84 patch).
عدد الحالات: 10.

التغطية:
  - 5 أنواع مسارات: NON_COMPLIANT صريح، LEGAL_REFS، COMPLIANT صريح،
    NUMERIC (يوم/شهر/%)، Fallback (UNVERIFIABLE).
  - كلا المفتاحَين: السنوات_الخمس_الأولى + السنوات_التالية.
  - حالة حرجة: "نصف شهر" يُعتبر صحيحاً للأولى، خاطئاً للتالية.

التشغيل:
    python -m unittest test_ll84_engine.py -v
    أو:
    python test_ll84_engine.py
"""

import unittest
import sys
import os

# ضمان أنّ الملفّ يجد compliance_verifier.py في نفس المجلّد
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from compliance_verifier import (
    verify_ll84_rate,
    LL84_RATE_KEYS,
    LL84_EXPECTED_RATES,
    VERDICT_COMPLIANT,
    VERDICT_NON_COMPLIANT,
    VERDICT_UNVERIFIABLE,
)


KEY_FIRST_5 = "مكافأة_السنوات_الخمس_الأولى"
KEY_AFTER_5 = "مكافأة_السنوات_التالية"
CTX_8K = {"monthly_wage": 8000.0}


class TestLL84Engine(unittest.TestCase):
    """10 حالات تغطّي شجرة قرار verify_ll84_rate."""

    # ─────────────────────────────────────────────────────
    # COMPLIANT — نصّيّ صريح
    # ─────────────────────────────────────────────────────

    def test_T01_first5_textual_compliant(self):
        """T01: 'نصف أجر شهر' للسنوات الخمس الأولى → COMPLIANT."""
        result = verify_ll84_rate(KEY_FIRST_5, "نصف أجر شهر", CTX_8K)
        self.assertEqual(result["verdict"], VERDICT_COMPLIANT)
        self.assertIn("تطابق نصّيّ", result["reason"])
        self.assertEqual(result["threshold_applied"]["value"], 0.5)

    def test_T02_first5_legal_reference(self):
        """T02: 'حسب نظام العمل' → COMPLIANT ضمنيّ (إحالة)."""
        result = verify_ll84_rate(KEY_FIRST_5, "حسب نظام العمل", None)
        self.assertEqual(result["verdict"], VERDICT_COMPLIANT)
        self.assertIn("إحالة", result["reason"])

    def test_T03_after5_textual_compliant(self):
        """T03: 'أجر شهر كامل' للسنوات التالية → COMPLIANT."""
        result = verify_ll84_rate(KEY_AFTER_5, "أجر شهر كامل", CTX_8K)
        self.assertEqual(result["verdict"], VERDICT_COMPLIANT)
        self.assertEqual(result["threshold_applied"]["value"], 1.0)

    # ─────────────────────────────────────────────────────
    # NON_COMPLIANT — نصّيّ صريح
    # ─────────────────────────────────────────────────────

    def test_T04_first5_textual_non_compliant(self):
        """T04: 'ربع شهر' للسنوات الأولى → NON_COMPLIANT."""
        result = verify_ll84_rate(KEY_FIRST_5, "ربع شهر", CTX_8K)
        self.assertEqual(result["verdict"], VERDICT_NON_COMPLIANT)
        self.assertIn("تقلّ", result["reason"])

    def test_T05_after5_half_month_is_non_compliant(self):
        """T05 (حرجة): 'نصف شهر' للسنوات التالية → NON_COMPLIANT.

        الحرجيّة: نفس النصّ يكون صحيحاً للأولى وخاطئاً للتالية،
        مما يُثبت أنّ المنطق per-key يعمل."""
        result = verify_ll84_rate(KEY_AFTER_5, "نصف شهر", CTX_8K)
        self.assertEqual(result["verdict"], VERDICT_NON_COMPLIANT)
        # تأكيد المعاكِس: نفس النصّ للأولى = COMPLIANT
        opposite = verify_ll84_rate(KEY_FIRST_5, "نصف شهر", CTX_8K)
        self.assertEqual(opposite["verdict"], VERDICT_COMPLIANT)

    # ─────────────────────────────────────────────────────
    # NUMERIC — مسار رقميّ
    # ─────────────────────────────────────────────────────

    def test_T06_first5_numeric_15_days_compliant(self):
        """T06: '15 يوماً' للسنوات الأولى → COMPLIANT.

        ملاحظة: قد يُصنَّف كنصّيّ (لأنّ "15 يوم" في _LL84_OK_FIRST_5)
        أو رقميّ — كلاهما مقبول. النتيجة COMPLIANT هي المعيار."""
        result = verify_ll84_rate(KEY_FIRST_5, "15 يوماً", CTX_8K)
        self.assertEqual(result["verdict"], VERDICT_COMPLIANT)

    def test_T07_after5_numeric_30_days_compliant(self):
        """T07: '30 يوم' للسنوات التالية → COMPLIANT (رقميّ)."""
        result = verify_ll84_rate(KEY_AFTER_5, "30 يوم", CTX_8K)
        self.assertEqual(result["verdict"], VERDICT_COMPLIANT)

    def test_T08_first5_numeric_10_days_non_compliant(self):
        """T08: '10 أيام' للسنوات الأولى → NON_COMPLIANT (رقميّ).

        المتوقَّع: 15 يوماً. العقد: 10 → انحراف 33% > tolerance 2%."""
        result = verify_ll84_rate(KEY_FIRST_5, "10 أيام", CTX_8K)
        self.assertEqual(result["verdict"], VERDICT_NON_COMPLIANT)

    # ─────────────────────────────────────────────────────
    # UNVERIFIABLE — حالات حدّيّة
    # ─────────────────────────────────────────────────────

    def test_T09_empty_value_unverifiable(self):
        """T09: قيمة فارغة → UNVERIFIABLE."""
        result = verify_ll84_rate(KEY_FIRST_5, "", CTX_8K)
        self.assertEqual(result["verdict"], VERDICT_UNVERIFIABLE)
        self.assertIn("فارغة", result["reason"])

    def test_T10_unknown_phrasing_unverifiable(self):
        """T10: صياغة غير معيارية → UNVERIFIABLE (fallback)."""
        result = verify_ll84_rate(KEY_FIRST_5, "يُحتسب لاحقاً", CTX_8K)
        self.assertEqual(result["verdict"], VERDICT_UNVERIFIABLE)
        self.assertIn("غير معيارية", result["reason"])

    # ─────────────────────────────────────────────────────
    # تأكيدات هيكليّة (sanity)
    # ─────────────────────────────────────────────────────

    def test_structural_threshold_shape(self):
        """تأكيد أنّ threshold_applied يحوي الحقول المطلوبة دائماً."""
        result = verify_ll84_rate(KEY_FIRST_5, "نصف شهر", CTX_8K)
        required_keys = {
            "chunk_id", "canonical_field", "operator",
            "value", "unit", "source_quote", "applies_when",
        }
        self.assertTrue(required_keys.issubset(result["threshold_applied"].keys()))
        self.assertEqual(result["threshold_applied"]["chunk_id"], "LL_84")
        self.assertEqual(result["threshold_applied"]["operator"], "ll84_rate_check")

    def test_structural_keys_constants(self):
        """تأكيد سلامة الثوابت الأساسيّة."""
        self.assertEqual(len(LL84_RATE_KEYS), 2)
        self.assertEqual(LL84_EXPECTED_RATES[KEY_FIRST_5], 0.5)
        self.assertEqual(LL84_EXPECTED_RATES[KEY_AFTER_5], 1.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
