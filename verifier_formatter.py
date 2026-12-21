"""
verifier_formatter.py
الجسر بين compliance_verifier.verify_contract() وبرومبت تحليل العقود.

الدور:
  تحويل التقرير المُهيكَل (dict) إلى نصّ منسَّق بالعربيّة جاهز للحقن
  في {context} الذي يقرؤه LLM.

المبدأ التصميمي:
  - تدهور رشيق: تُرجع "" عند الفشل أو الفراغ → القاعدة 20 من البرومبت
    تتفعّل تلقائيّاً (تطبّق القاعدة 13 — لغة حذرة).
  - حماية ضدّ مفاتيح ناقصة: كل وصول عبر .get() مع قيم افتراضيّة.
  - تمييز واضح بين "لا توجد بنود قابلة للتحقّق" و"المحرّك فشل":
      • تقرير صحيح بصفر بنود → نصّ خاصّ يوضح ذلك.
      • تقرير غير موجود (None / dict فارغ) → "" → القاعدة 20.

الاعتماديّات:
  لا اعتماديّات خارجيّة. ملف مستقلّ يستورده pipeline فقط.

الاستخدام:
  from verifier_formatter import format_verifier_report

  verifier_report = compliance_verifier.verify_contract(extracted_values)
  formatted_text = format_verifier_report(verifier_report)
  if formatted_text:
      context += f"\n\n{formatted_text}"
"""
from src.ui.utils.unit_translator import translate_unit

# ============================================================
# الدالّة الرئيسيّة
# ============================================================
def format_verifier_report(verifier_report: dict) -> str:
    """
    تحويل ناتج compliance_verifier.verify_contract() إلى نصّ سياق
    منسَّق بالعربيّة لحقنه في {context} ضمن system_prompt_contract.

    Args:
        verifier_report: ناتج verify_contract().
            البنية المتوقّعة:
                {
                    "total_clauses": int,
                    "summary": {
                        "compliant": int,
                        "non_compliant": int,
                        "unverifiable": int
                    },
                    "clauses": [ {clause_report}, ... ],
                    "non_compliant_clauses": [ ... ]
                }

    Returns:
        str: النصّ المنسَّق. حالات الإرجاع الثلاث:
            - "" إذا كان التقرير None أو فارغاً تماماً → القاعدة 20.
            - نصّ خاصّ "لا بنود قابلة للتحقّق" إذا كانت total_clauses=0
              لكنّ التقرير صحيح بنيوياً.
            - النصّ الكامل في الحالة العاديّة.
    """
    # الحالة 1: تقرير غير موجود → تدهور رشيق
    if not verifier_report:
        return ""

    if not isinstance(verifier_report, dict):
        return ""

    clauses = verifier_report.get("clauses")

    # الحالة 2: تقرير بدون قائمة clauses → تدهور رشيق
    if clauses is None:
        return ""

    summary = verifier_report.get("summary", {})
    total = verifier_report.get("total_clauses", 0)

    # الحالة 3: تقرير صحيح بصفر بنود
    if total == 0 or len(clauses) == 0:
        return (
            "═══ VERIFIER_REPORT ═══\n"
            "(تقرير التحقّق العددي الحتمي)\n\n"
            "لا توجد بنود قابلة للتحقّق العددي في هذا العقد.\n"
            "كل البنود ستُعالَج بالتفسير القانوني (القاعدة 13 — لغة حذرة).\n"
            "═══ نهاية VERIFIER_REPORT ═══"
        )

    # ─── الحالة 4: التقرير الكامل ───
    lines = []
    lines.append("═══ VERIFIER_REPORT ═══")
    lines.append("(تقرير التحقّق العددي الحتمي — أحكام ملزمة لا تُعدَّل)")
    lines.append("")
    lines.append(f"إجمالي البنود المُحقَّقة: {total}")
    lines.append(
        f"الملخّص: ✅ متوافق={summary.get('compliant', 0)} | "
        f"❌ مخالف={summary.get('non_compliant', 0)} | "
        f"🔍 غير حتمي={summary.get('unverifiable', 0)}"
    )
    lines.append("")
    lines.append("─── تفصيل البنود ───")

    for i, clause in enumerate(clauses, 1):
        lines.append("")
        lines.append(f"[البند {i}]")
        lines.extend(_format_single_clause(clause))

    lines.append("")
    lines.append("═══ نهاية VERIFIER_REPORT ═══")

    return "\n".join(lines)


# ============================================================
# دالّة مساعدة — تنسيق بند واحد
# ============================================================
def _format_single_clause(clause: dict) -> list:
    """
    تنسيق بند واحد من تقرير المحرّك إلى قائمة أسطر.

    Args:
        clause: قاموس بند واحد من verify_single_clause().

    Returns:
        list[str]: قائمة الأسطر المنسَّقة.
    """
    lines = []
    verdict = clause.get("verdict", "UNVERIFIABLE")

 # قراءة مستوى الثقة من المحرّك (يحفظ المعنى الأصلي)
    confidence = clause.get("confidence", "deterministic")

    # الحقول الأساسيّة (لكل البنود)
    arabic_key = clause.get("arabic_key", "")
    arabic_label = clause.get("arabic_label", "")

    lines.append(f"  المفتاح:           {arabic_key}")
    lines.append(f"  العنوان:           {arabic_label}")

    # عرض القيمة (مع إصلاح float.0 → int)
    cv = clause.get("contract_value")
    cu = clause.get("contract_unit") or ""
    if cv is not None:
        if isinstance(cv, float) and cv.is_integer():
            cv = int(cv)
        value_line = f"  القيمة من العقد:   {cv} {translate_unit(cu)}".rstrip()
        lines.append(value_line)
    else:
        lines.append("  القيمة من العقد:   (غير مستخرجة)")

    lines.append(f"  الحكم:             {verdict}")
    lines.append(f"  مستوى الثقة:       {confidence}")

    # حقول إضافيّة للحالات الحتميّة (COMPLIANT / NON_COMPLIANT)
    if verdict in ("COMPLIANT", "NON_COMPLIANT"):
        comparison = clause.get("comparison") or "—"
        lines.append(f"  المقارنة:          {comparison}")

        threshold = clause.get("threshold_applied") or {}
        if threshold:
            chunk_id = threshold.get("chunk_id", "")
            if chunk_id:
                lines.append(f"  المادة المرجعيّة:  {chunk_id}")

            quote = (threshold.get("source_quote") or "").strip()
            if quote:
                lines.append(f'  الاقتباس الحرفي:   "{quote}"')

            applies_when = threshold.get("applies_when")
            if applies_when:
                lines.append(f"  شرط الانطباق:      {applies_when}")

    # حقل السبب للحالة UNVERIFIABLE
    if verdict == "UNVERIFIABLE":
        reason = clause.get("reason") or "غير محدَّد"
        lines.append(f"  السبب:             {reason}")

    return lines


# ============================================================
# اختبار ذاتي — يُشغَّل عند تنفيذ الملف مباشرة
# ============================================================
def _run_self_test():
    """
    اختبار ذاتي يُغطّي الحالات الأربع للدالّة:
        1. تقرير None → ""
        2. تقرير {} → ""
        3. تقرير صحيح بصفر بنود → نصّ خاصّ
        4. تقرير كامل بمزيج من الأحكام → النصّ المنسَّق

    التشغيل:
        python verifier_formatter.py
    """
    print("=" * 70)
    print("  verifier_formatter.py — اختبار ذاتي")
    print("=" * 70)

    # ─── اختبار 1: تقرير None ───
    print("\n[اختبار 1] تقرير None")
    result = format_verifier_report(None)
    if result == "":
        print("  ✅ يُرجع \"\" (يُفعّل القاعدة 20 للتدهور الرشيق)")
    else:
        print(f"  ❌ متوقَّع \"\" لكنّ الناتج: {result[:50]}...")

    # ─── اختبار 2: تقرير {} فارغ ───
    print("\n[اختبار 2] تقرير {} فارغ")
    result = format_verifier_report({})
    if result == "":
        print("  ✅ يُرجع \"\" (يُفعّل القاعدة 20)")
    else:
        print(f"  ❌ متوقَّع \"\" لكنّ الناتج: {result[:50]}...")

    # ─── اختبار 3: تقرير صحيح بصفر بنود ───
    print("\n[اختبار 3] تقرير صحيح بصفر بنود")
    empty_report = {
        "total_clauses": 0,
        "summary": {"compliant": 0, "non_compliant": 0, "unverifiable": 0},
        "clauses": [],
        "non_compliant_clauses": [],
    }
    result = format_verifier_report(empty_report)
    if "لا توجد بنود قابلة للتحقّق" in result:
        print("  ✅ يُرجع نصّاً خاصّاً")
    else:
        print(f"  ❌ النصّ الخاصّ مفقود")
    print(f"  الناتج:\n{result}")

    # ─── اختبار 4: تقرير كامل بمزيج من الأحكام ───
    print("\n[اختبار 4] تقرير كامل بمزيج من الأحكام")
    full_report = {
        "total_clauses": 3,
        "summary": {"compliant": 1, "non_compliant": 1, "unverifiable": 1},
        "clauses": [
            {
                "arabic_key": "مدة_فترة_التجربة",
                "arabic_value": "90 يوم",
                "arabic_label": "مدّة فترة التجربة",
                "contract_value": 90.0,
                "contract_unit": "days",
                "verdict": "COMPLIANT",
                "confidence": "deterministic",
                "threshold_applied": {
                    "chunk_id": "LL_53",
                    "canonical_field": "probation_period_max",
                    "operator": "max_extended",
                    "value": "180",
                    "unit": "days",
                    "source_quote": "لا تزيد فترة التجربة على مئة وثمانين يوماً",
                    "applies_when": None,
                },
                "comparison": "90 ≤ 180 → COMPLIANT",
                "reason": "مقارنة حتمية ناجحة (max_extended).",
            },
            {
                "arabic_key": "مدة_الإجازة_السنوية",
                "arabic_value": "18 يوم",
                "arabic_label": "مدّة الإجازة السنويّة",
                "contract_value": 18.0,
                "contract_unit": "days",
                "verdict": "NON_COMPLIANT",
                "confidence": "deterministic",
                "threshold_applied": {
                    "chunk_id": "LL_109",
                    "canonical_field": "annual_leave_min",
                    "operator": "min",
                    "value": "21",
                    "unit": "days",
                    "source_quote": "لا تقل عن واحد وعشرين يوماً",
                    "applies_when": {"service_years_lt": 5},
                },
                "comparison": "18 ≥ 21 → NON_COMPLIANT",
                "reason": "مقارنة حتمية ناجحة (min).",
            },
            {
                "arabic_key": "مكافأة_السنوات_الخمس_الأولى",
                "arabic_value": "15 يوم",
                "arabic_label": "مكافأة السنوات الخمس الأولى",
                "contract_value": 15.0,
                "contract_unit": "days",
                "verdict": "UNVERIFIABLE",
                "confidence": "deterministic",
                "threshold_applied": None,
                "comparison": None,
                "reason": "المادة LL_84 تتطلّب محرّك حساب EOS متدرّج.",
            },
        ],
        "non_compliant_clauses": [],
    }

    result = format_verifier_report(full_report)
    print(result)

    # تحقّقات أساسيّة
    print("\n  تحقّقات بنيويّة:")
    checks = [
        ("VERIFIER_REPORT", "═══ VERIFIER_REPORT ═══"),
        ("الملخّص", "✅ متوافق=1"),
        ("COMPLIANT صحيح", "90 ≤ 180 → COMPLIANT"),
        ("NON_COMPLIANT صحيح", "18 ≥ 21 → NON_COMPLIANT"),
        ("UNVERIFIABLE صحيح", "UNVERIFIABLE"),
        ("اقتباس حرفي COMPLIANT", "لا تزيد فترة التجربة"),
        ("اقتباس حرفي NON_COMPLIANT", "لا تقل عن واحد وعشرين"),
        ("سبب UNVERIFIABLE", "محرّك حساب EOS"),
        ("شرط انطباق", "service_years_lt"),
        ("إصلاح float→int", "90 days"),
    ]

    all_pass = True
    for name, marker in checks:
        if marker in result:
            print(f"    ✅ {name}")
        else:
            print(f"    ❌ {name} — مفقود: '{marker}'")
            all_pass = False

    print("\n" + "=" * 70)
    if all_pass:
        print("  ✅ كل اختبارات verifier_formatter نجحت")
    else:
        print("  ❌ بعض الاختبارات فشلت — راجع التفاصيل أعلاه")
    print("=" * 70)


# ============================================================
# نقطة الدخول
# ============================================================
if __name__ == "__main__":
    _run_self_test()
