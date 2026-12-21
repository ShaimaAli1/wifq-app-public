# """
# compliance_verifier.py
# محرّك التحقق الحتمي من توافق بنود العقد مع نظام العمل السعودي.

# الدور:
#   يأخذ بنود العقد (extracted_values) ويُصدر حكماً حتمياً على كل بند:
#     - COMPLIANT:     البند متوافق مع القانون.
#     - NON_COMPLIANT: البند مخالف للقانون.
#     - UNVERIFIABLE:  البند غير قابل للتحقق الحتمي (يُحال للـ LLM).

# المبدأ التصميمي:
#   صفر هلوسة. كل حكم مدعوم بـ:
#     - عتبة محدّدة من جدول article_thresholds.
#     - اقتباس حرفي من نصّ المادة القانونية.
#     - سلسلة المقارنة الواضحة (مثل "90 <= 180 → COMPLIANT").

# الاعتماديّات:
#   - canonical_fields.py  → لتحليل المفاتيح والقيم العربية.
#   - src/config.py        → لمفاتيح Supabase.
#   - article_thresholds   → لجلب العتبات المُراجَعة بشرياً.
# """

# import sys
# from supabase import create_client, Client

# # استيرادات المشروع
# from src.config import SUPABASE_URL, SUPABASE_KEY
# from canonical_fields import analyze_contract_field


# # ============================================================
# # فحص أولي — التأكد أن المفاتيح محمّلة
# # ============================================================
# if not SUPABASE_URL or not SUPABASE_KEY:
#     print("❌ خطأ: SUPABASE_URL أو SUPABASE_KEY غير محمّلة من .env")
#     sys.exit(1)

# # ============================================================
# # إنشاء عميل Supabase
# # ============================================================
# supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# # ============================================================
# # الثوابت
# # ============================================================
# TABLE_NAME = "article_thresholds"

# # الأحكام الثلاثة الممكنة
# VERDICT_COMPLIANT = "COMPLIANT"
# VERDICT_NON_COMPLIANT = "NON_COMPLIANT"
# VERDICT_UNVERIFIABLE = "UNVERIFIABLE"


# # ============================================================
# # Smart Filter للـ Layer 2/3 — التصفية الذكيّة
# # (مُستخرَجة من contract4 — قد تتوسّع في الـ batch test)
# # ============================================================

# SKIP_ADMIN_KEYS = frozenset({
#     "الرقم_الوطني_الموحد",
#     "رقم_المنشأة",
#     "السجل_التجاري",
#     "الرقم_الوظيفي",
#     "رقم_الهوية",
#     "رقم_الجوال",
#     "تاريخ_بداية_العقد",
#     "تاريخ_مباشرة_العمل",
#     "المادة_المرجعية",
# })

# SKIP_EOS_KEYS = frozenset({
#     "مكافأة_السنوات_الخمس_الأولى",
#     "مكافأة_السنوات_التالية",
#     "مكافأة_الثلث",
#     "مكافأة_الثلثين",
#     "المكافأة_كاملة",
#     "مدة_بعد_الزواج",
#     "مدة_بعد_الوضع",
# })


# # ============================================================
# # LL_84 — مكافأة نهاية الخدمة (المعدّلات السنويّة) — v1 (2026-05-17)
# # ============================================================
# # المادة 84 من نظام العمل السعوديّ:
# #   - نصف أجر شهر × كلّ سنة من السنوات الخمس الأولى
# #   - أجر شهر كامل × كلّ سنة من السنوات التالية
# #   - يُحسب على آخر أجر (basic + بدلات ثابتة، المادة 2)
# #
# # نطاق هذه الطبقة:
# #   - التحقّق من المعدّل السنويّ (rate)، لا الإجماليّ.
# #   - LL_85 (تخفيض الاستقالة) لا ينطبق هنا — يُؤجَّل لطبقة post-verification.
# #   - LL_87 (استثناءات المرأة) مُغطّى مستقلّاً عبر مفاتيح verifiable=True.

# LL84_RATE_KEYS = frozenset({
#     "مكافأة_السنوات_الخمس_الأولى",
#     "مكافأة_السنوات_التالية",
# })

# LL84_EXPECTED_RATES = {
#     "مكافأة_السنوات_الخمس_الأولى": 0.5,  # نصف شهر
#     "مكافأة_السنوات_التالية": 1.0,        # شهر كامل
# }

# LL84_TOLERANCE_RATIO = 0.02   # 2% انحراف نسبيّ في المسار الرقميّ

# _LL84_SOURCE_QUOTE = (
#     "للعامل عن خدمته مكافأة نهاية الخدمة تحسب على أساس "
#     "أجر نصف شهر عن كل سنة من السنوات الخمس الأولى، "
#     "وأجر شهر عن كل من السنوات التالية (المادة 84)"
# )

# # أنماط COMPLIANT صريحة (per-key)
# _LL84_OK_FIRST_5 = (
#     "نصف أجر", "نصف شهر", "نصف الأجر",
#     "خمسة عشر يوم", "15 يوم", "١٥ يوم",
#     "شهر (",  # 2026-05-17 fix: صياغة Qiwa "شهر (30)" — 1 شهر ≥ 0.5 (الحدّ القانونيّ)
# )
# _LL84_OK_AFTER_5 = (
#     "أجر شهر", "شهر كامل", "شهر واحد",
#     "ثلاثون يوم", "30 يوم", "٣٠ يوم",
#     "شهر (",  # 2026-05-17 fix: صياغة Qiwa "شهر (30)" — يطابق الحدّ القانونيّ تماماً
# )

# # إحالات عامّة للنظام → COMPLIANT ضمنيّ (المادة 84)
# _LL84_LEGAL_REFS = (
#     "حسب نظام العمل", "وفق نظام العمل", "وفقاً للنظام",
#     "حسب النظام", "المادة 84", "المادة ٨٤",
#     "نظام العمل السعودي",
# )

# # أنماط NON_COMPLIANT صريحة (per-key)
# _LL84_BAD_FIRST_5 = (
#     "ربع شهر", "ربع أجر", "عشرة أيام", "أسبوع",
# )
# _LL84_BAD_AFTER_5 = (
#     # ⚠️ "نصف شهر" صحيح للأولى لكنّه ناقص للتالية
#     "نصف شهر", "نصف أجر", "أسبوعين",
#     "خمسة عشر يوم", "15 يوم",
# )

# _LL84_OK_BY_KEY = {
#     "مكافأة_السنوات_الخمس_الأولى": _LL84_OK_FIRST_5,
#     "مكافأة_السنوات_التالية": _LL84_OK_AFTER_5,
# }
# _LL84_BAD_BY_KEY = {
#     "مكافأة_السنوات_الخمس_الأولى": _LL84_BAD_FIRST_5,
#     "مكافأة_السنوات_التالية": _LL84_BAD_AFTER_5,
# }


# def _normalize_ll84_text(text):
#     """تطبيع نصّيّ لأنماط LL_84.

#     العمليّات:
#       - lower-case
#       - إزالة الـ tatweel (ـ)
#       - توحيد الهمزات (أ/إ/آ → ا)
#       - توحيد الياء (ى → ي)
#       - توحيد التاء المربوطة (ة → ه)
#       - تحويل الأرقام العربيّة-الهنديّة (٠-٩) → لاتينيّة (0-9)
#       - تطبيع المسافات
#     """
#     import re as _re
#     if text is None:
#         return ""
#     s = str(text).strip()
#     if not s:
#         return ""
#     s = s.replace("ـ", "")
#     s = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
#     s = s.replace("ى", "ي")
#     s = s.replace("ة", "ه")
#     arabic_digits = "٠١٢٣٤٥٦٧٨٩"
#     latin_digits = "0123456789"
#     s = s.translate(str.maketrans(arabic_digits, latin_digits))
#     s = _re.sub(r"\s+", " ", s)
#     return s.lower()


# def _ll84_synthetic_threshold(arabic_key):
#     """يبني سجلّ threshold_applied اصطناعيّاً للتوثيق."""
#     rate = LL84_EXPECTED_RATES[arabic_key]
#     canonical_field = (
#         "ll84_eos_rate_first_5_years"
#         if arabic_key == "مكافأة_السنوات_الخمس_الأولى"
#         else "ll84_eos_rate_after_5_years"
#     )
#     return {
#         "chunk_id": "LL_84",
#         "canonical_field": canonical_field,
#         "operator": "ll84_rate_check",
#         "value": rate,
#         "unit": "monthly_wage_multiplier",
#         "source_quote": _LL84_SOURCE_QUOTE,
#         "applies_when": None,
#     }


# def verify_ll84_rate(arabic_key, arabic_value, contract_context=None):
#     """
#     تحقّق متخصّص لمعدّلات مكافأة نهاية الخدمة (المادة 84) — Layer 1.

#     الاستراتيجيّة:
#       1. حارس مدخل (قيمة فارغة → UNVERIFIABLE).
#       2. تطبيع نصّيّ.
#       3. فحص أنماط المخالفة الصريحة (per-key).
#       4. فحص الإحالات العامّة للنظام (تطابق ضمنيّ).
#       5. فحص أنماط المطابقة الصريحة (per-key).
#       6. مسار رقميّ محافِظ: (\\d+)\\s*(يوم|شهر|%) فقط.
#       7. fallback → UNVERIFIABLE.

#     Args:
#         arabic_key (str): واحد من LL84_RATE_KEYS.
#         arabic_value (str): نصّ المعدّل من العقد (textual أو numeric).
#         contract_context (dict): اختياريّ — يستخدم monthly_wage للمسار الرقميّ.

#     Returns:
#         dict: {verdict, comparison_string, reason, threshold_applied}.
#     """
#     import re as _re

#     # ─── حارس مدخل ───
#     assert arabic_key in LL84_RATE_KEYS, (
#         f"verify_ll84_rate استُدعيت بمفتاح خارج النطاق: '{arabic_key}'"
#     )
#     threshold_applied = _ll84_synthetic_threshold(arabic_key)
#     expected_rate = LL84_EXPECTED_RATES[arabic_key]

#     if arabic_value is None or not str(arabic_value).strip():
#         return {
#             "verdict": VERDICT_UNVERIFIABLE,
#             "comparison_string": "—",
#             "reason": "قيمة العقد فارغة أو None.",
#             "threshold_applied": threshold_applied,
#         }

#     raw_value = str(arabic_value).strip()
#     norm = _normalize_ll84_text(raw_value)
#     bad_patterns = _LL84_BAD_BY_KEY[arabic_key]
#     ok_patterns = _LL84_OK_BY_KEY[arabic_key]

#     # ─── الخطوة 3: NON_COMPLIANT أوّلاً (الأولوية: كشف المخالفة) ───
#     for pattern in bad_patterns:
#         if _normalize_ll84_text(pattern) in norm:
#             return {
#                 "verdict": VERDICT_NON_COMPLIANT,
#                 "comparison_string": (
#                     f"'{raw_value}' ✗ صياغة منخفضة "
#                     f"(المطلوب: {expected_rate} × الأجر) → NON_COMPLIANT"
#                 ),
#                 "reason": (
#                     f"صياغة تقلّ عن الحدّ القانونيّ: '{pattern}' "
#                     f"(المتوقَّع: {expected_rate} × الأجر الشهريّ — المادة 84)."
#                 ),
#                 "threshold_applied": threshold_applied,
#             }

#     # ─── الخطوة 4: الإحالات العامّة للنظام ───
#     for pattern in _LL84_LEGAL_REFS:
#         if _normalize_ll84_text(pattern) in norm:
#             return {
#                 "verdict": VERDICT_COMPLIANT,
#                 "comparison_string": (
#                     f"'{raw_value}' ↪ إحالة لنظام العمل → COMPLIANT"
#                 ),
#                 "reason": (
#                     "إحالة عامّة لنظام العمل (تطابق ضمنيّ — المادة 84)."
#                 ),
#                 "threshold_applied": threshold_applied,
#             }

#     # ─── الخطوة 5: COMPLIANT الصريح ───
#     for pattern in ok_patterns:
#         if _normalize_ll84_text(pattern) in norm:
#             return {
#                 "verdict": VERDICT_COMPLIANT,
#                 "comparison_string": (
#                     f"'{raw_value}' ✓ يطابق المعدّل القانونيّ "
#                     f"({expected_rate} × الأجر) → COMPLIANT"
#                 ),
#                 "reason": (
#                     f"تطابق نصّيّ مع المعدّل القانونيّ "
#                     f"({expected_rate} × الأجر — المادة 84)."
#                 ),
#                 "threshold_applied": threshold_applied,
#             }

#     # ─── الخطوة 6: المسار الرقميّ المحافِظ ───
#     # ملاحظة: بعد التطبيع، الهمزات تُوحَّد (أ→ا)، لذا "أيام"→"ايام" و"أشهر"→"اشهر".
#     numeric_match = _re.search(
#         r"(\d+(?:\.\d+)?)\s*(يوم|ايام|شهر|اشهر|%)", norm
#     )
#     if numeric_match:
#         n = float(numeric_match.group(1))
#         unit = numeric_match.group(2)

#         monthly_wage = (contract_context or {}).get("monthly_wage")
#         # ملاحظة: المقارنة الرقميّة (يوم/شهر/%) لا تتطلب monthly_wage
#         # لأنّ المقارنة بالوحدة المتوقَّعة. نُبقي الحقل للتوثيق المستقبليّ.

#         if unit in ("يوم", "ايام"):
#             expected_value = expected_rate * 30.0
#             symbol_unit = "يوم"
#         elif unit in ("شهر", "اشهر"):
#             expected_value = expected_rate
#             symbol_unit = "شهر"
#         else:  # "%"
#             n = n / 100.0  # نحوّل % إلى نسبة
#             expected_value = expected_rate
#             symbol_unit = "× الأجر"

#         dev_ratio = abs(n - expected_value) / expected_value if expected_value else 1.0
#         compliant_num = dev_ratio <= LL84_TOLERANCE_RATIO
#         verdict_num = (
#             VERDICT_COMPLIANT if compliant_num else VERDICT_NON_COMPLIANT
#         )
#         symbol = "≈" if compliant_num else "≠"
#         return {
#             "verdict": verdict_num,
#             "comparison_string": (
#                 f"{n:g} {symbol_unit} {symbol} {expected_value:g} {symbol_unit} "
#                 f"(انحراف {dev_ratio:.2%}، tolerance "
#                 f"{LL84_TOLERANCE_RATIO:.0%}) → {verdict_num}"
#             ),
#             "reason": (
#                 f"مقارنة رقميّة ({symbol_unit}): n={n:g}، "
#                 f"expected={expected_value:g}، tolerance={LL84_TOLERANCE_RATIO:.0%}."
#             ),
#             "threshold_applied": threshold_applied,
#         }

#     # ─── الخطوة 7: fallback ───
#     return {
#         "verdict": VERDICT_UNVERIFIABLE,
#         "comparison_string": "—",
#         "reason": (
#             "صياغة غير معيارية — لم تطابق أيّ نمط معروف "
#             "(لا COMPLIANT صريح، لا إحالة، لا قيمة رقميّة بوحدة واضحة)."
#         ),
#         "threshold_applied": threshold_applied,
#     }


# def _apply_smart_filter(arabic_key):
#     """
#     يُحدّد ما إذا كان البند يستحقّ معالجة Layer 2/3.

#     Args:
#         arabic_key: مفتاح البند المُستخرَج من العقد

#     Returns:
#         None              → البند مرشّح (يُعالَج بـ Layer 2/3)
#         "admin_field"     → بند إداري (يُتخطّى)
#         "eos_deferred"    → بند EOS (يُؤجَّل لـ EOS engine)
#     """
#     if arabic_key in SKIP_ADMIN_KEYS:
#         return "admin_field"
#     if arabic_key in SKIP_EOS_KEYS:
#         return "eos_deferred"
#     return None


# def _invoke_layer2(arabic_key, arabic_label=None, max_results=5):
#     """
#     Layer 2 — Article Retrieval per clause.

#     يستدعي retrieve_chunks() من src.rag.retriever باستعلام مُستخرَج
#     من arabic_key. يُستخدَم في الـ cascade عند UNVERIFIABLE من Layer 1
#     للبنود التي تجتاز الـ smart filter.

#     Args:
#         arabic_key: المفتاح الـ canonical للبند (مثل "مدة_إجازة_الوضع")
#         arabic_label: التسمية البشريّة (اختياري، حالياً غير مستخدم)
#         max_results: عدد المواد المُسترجَعة (default 5)

#     Returns:
#         dict مطابق لـ layer_2_retrieval schema:
#             - status:                 "executed" أو "error"
#             - skip_reason:            None أو "retrieval_failed"
#             - query_used:             الـ query الفعلي المُرسَل
#             - retrieved_article_ids:  list من chunk_ids
#             - retrieved_chunks:       list من dicts كاملة (لـ Layer 3)
#             - primary_article:        أعلى chunk_id similarity
#             - top_similarity:         float (0-1)
#             - error:                  str (فقط عند status == "error")
#     """
#     # Import محلّي لتفادي circular dependency محتمل
#     from src.rag.retriever import retrieve_chunks

#     # بناء الـ query من المفتاح (مع استبدال _ بمسافة)
#     query = arabic_key.replace("_", " ")

#     try:
#         chunks = retrieve_chunks(query=query, max_results=max_results)
#     except Exception as e:
#         return {
#             "status": "error",
#             "skip_reason": "retrieval_failed",
#             "query_used": query,
#             "error": str(e)[:200],
#             "retrieved_article_ids": [],
#             "retrieved_chunks": [],
#             "primary_article": None,
#             "top_similarity": 0.0,
#         }

#     if not chunks:
#         return {
#             "status": "executed",
#             "skip_reason": None,
#             "query_used": query,
#             "retrieved_article_ids": [],
#             "retrieved_chunks": [],
#             "primary_article": None,
#             "top_similarity": 0.0,
#         }

#     article_ids = [c.get("chunk_id", "") for c in chunks if c.get("chunk_id")]
#     top_sim = max((c.get("similarity", 0) for c in chunks), default=0.0)
#     primary = chunks[0].get("chunk_id") if chunks else None

#     return {
#         "status": "executed",
#         "skip_reason": None,
#         "query_used": query,
#         "retrieved_article_ids": article_ids,
#         "retrieved_chunks": chunks,
#         "primary_article": primary,
#         "top_similarity": top_sim,
#     }


# def _invoke_layer3(
#     clause,
#     mode,
#     threshold=None,
#     retrieved_articles=None,
#     contract_context=None,
# ):
#     """
#     Layer 3 — Explanation Generator (Advisory).

#     يُنتج شرحاً بشريّاً بالعربيّة لإحدى الحالتين:
#         - layer1_verdict:     شرح verdict COMPLIANT/NON_COMPLIANT من Layer 1
#         - layer2_retrieval:   شرح المواد المُسترجَعة من Layer 2 (UNVERIFIABLE)

#     لا يُصدر أحكاماً قضائيّة — تحليل استشاري فقط.

#     Args:
#         clause:              dict من verify_single_clause output
#         mode:                "layer1_verdict" أو "layer2_retrieval"
#         threshold:           dict العتبة (إلزامي لـ layer1_verdict)
#         retrieved_articles:  list of chunks (إلزامي لـ layer2_retrieval)
#         contract_context:    dict اختياري (gender, contract_type, ...)

#     Returns:
#         dict مطابق لـ layer_3_explanation schema:
#             - status:        "executed" | "error" | "validation_failed"
#             - skip_reason:   None أو سبب الفشل
#             - narrative:     str (في حال executed)
#             - cited_quotes:  list (في حال executed)
#             - error:         str (في حال error)
#     """
#     import json
#     import re

#     # Imports محليّة لتأخير التحميل
#     from anthropic import Anthropic
#     from src.config import ANTHROPIC_API_KEY
#     from src.prompts.system_prompt_layer3 import (
#         SYSTEM_PROMPT_LAYER3,
#         build_user_prompt_for_layer1_verdict,
#         build_user_prompt_for_layer2_retrieval,
#         validate_layer3_output,
#     )

#     # ========================================================
#     # 1. بناء الـ user_prompt وقائمة الـ article_ids المسموحة
#     # ========================================================
#     if mode == "layer1_verdict":
#         if not threshold:
#             return {
#                 "status": "error",
#                 "skip_reason": "missing_threshold",
#                 "error": "Layer 1 verdict mode requires threshold",
#             }
#         user_prompt = build_user_prompt_for_layer1_verdict(
#             clause, threshold, contract_context
#         )
#         retrieved_ids = [threshold.get("chunk_id", "")]
#         retrieved_ids = [x for x in retrieved_ids if x]

#     elif mode == "layer2_retrieval":
#         if not retrieved_articles:
#             return {
#                 "status": "error",
#                 "skip_reason": "no_retrieved_articles",
#                 "error": "Layer 2 retrieval mode requires retrieved_articles",
#             }
#         user_prompt = build_user_prompt_for_layer2_retrieval(
#             clause, retrieved_articles, contract_context
#         )
#         retrieved_ids = [
#             c.get("chunk_id", "")
#             for c in retrieved_articles
#             if c.get("chunk_id")
#         ]

#     else:
#         return {
#             "status": "error",
#             "skip_reason": "invalid_mode",
#             "error": f"Unknown mode: {mode}",
#         }

#     # ========================================================
#     # 2. استدعاء Claude Sonnet
#     # ========================================================
#     try:
#         client = Anthropic(api_key=ANTHROPIC_API_KEY)
#         response = client.messages.create(
#             model="claude-sonnet-4-5-20250929",  # قابل للتعديل
#             max_tokens=1024,
#             temperature=0.2,
#             system=SYSTEM_PROMPT_LAYER3,
#             messages=[{"role": "user", "content": user_prompt}],
#         )
#         raw_text = response.content[0].text.strip()
#     except Exception as e:
#         return {
#             "status": "error",
#             "skip_reason": "llm_call_failed",
#             "error": str(e)[:200],
#         }

#     # ========================================================
#     # 3. تحليل JSON (مع دعم markdown code blocks)
#     # ========================================================
#     output = None
#     try:
#         output = json.loads(raw_text)
#     except json.JSONDecodeError:
#         # أولاً: ابحثي في markdown code block
#         match = re.search(
#             r"```(?:json)?\s*(\{.*?\})\s*```", raw_text, re.DOTALL
#         )
#         if not match:
#             # ثانياً: أيّ JSON object في النصّ
#             match = re.search(r"(\{.*\})", raw_text, re.DOTALL)
#         if match:
#             try:
#                 output = json.loads(match.group(1))
#             except json.JSONDecodeError as e:
#                 return {
#                     "status": "error",
#                     "skip_reason": "json_parse_failed",
#                     "error": f"{str(e)[:100]} | raw: {raw_text[:150]}",
#                 }
#         else:
#             return {
#                 "status": "error",
#                 "skip_reason": "json_parse_failed",
#                 "error": f"No JSON found in: {raw_text[:200]}",
#             }

#  # ========================================================
#     # 4. Validation (مع فحص verbatim_quote ضدّ نصوص الـ chunks)
#     # ========================================================
#     if mode == "layer2_retrieval":
#         chunks_text_for_validation = [
#             c.get("embedding_text")
#             or c.get("text")
#             or c.get("content")
#             or ""
#             for c in retrieved_articles
#         ]
#     elif mode == "layer1_verdict":
#         chunks_text_for_validation = (
#             [threshold.get("source_quote", "")] if threshold else []
#         )
#     else:
#         chunks_text_for_validation = []

#     validation = validate_layer3_output(
#         output, retrieved_ids, chunks_text_for_validation
#     )
#     if not validation["valid"]:
#         return {
#             "status": "validation_failed",
#             "skip_reason": validation["reason"],
#             "narrative": output.get("narrative", "")[:200],  # للتشخيص
#             "cited_quotes": output.get("cited_quotes", []),
#         }

#     # ========================================================
#     # 5. نجاح
#     # ========================================================
#     return {
#         "status": "executed",
#         "skip_reason": None,
#         "narrative": output["narrative"],
#         "cited_quotes": output["cited_quotes"],
#     }




# # ============================================================
# # دالة جلب العتبات من Supabase
# # ============================================================
# def fetch_thresholds_for_chunk(chunk_id):
#     """
#     تجلب كل العتبات المُراجَعة بشرياً المرتبطة بمادة معيّنة.

#     Args:
#         chunk_id (str): معرّف المادة، مثلاً "LL_53".

#     Returns:
#         list[dict]: قائمة العتبات. قد تكون فارغة إذا:
#                     - لم توجد عتبات لهذه المادة.
#                     - المادة كلها UNVERIFIABLE (لا صفوف في الجدول).

#     Raises:
#         SystemExit: إذا فشل الاتصال بـ Supabase.
#     """
#     if not chunk_id:
#         return []

#     try:
#         response = (
#             supabase.table(TABLE_NAME)
#             .select("*")
#             .eq("chunk_id", chunk_id)
#             .eq("verified_by_human", True)
#             .execute()
#         )
#     except Exception as e:
#         print(f"❌ فشل الاتصال بـ Supabase عند جلب عتبات {chunk_id}: {e}")
#         sys.exit(1)

#     return response.data if response.data else []



# # ============================================================
# # دالة تصفية العتبات حسب سياق العقد
# # ============================================================
# def _check_single_condition(condition_key, condition_value, contract_context):
#     """
#     تفحص شرطاً واحداً (مفتاح/قيمة) مقابل سياق العقد.
#     تدعم الشروط الرقمية (_lt, _lte, _gt, _gte) والمساواة التامّة.

#     Returns:
#         bool: True إذا الشرط محقّق في السياق.
#     """
#     # الحالات الرقمية — فحص اللاحقة
#     if condition_key.endswith("_lt"):
#         base_key = condition_key[:-3]  # إزالة "_lt"
#         actual = contract_context.get(base_key)
#         return actual is not None and actual < condition_value

#     if condition_key.endswith("_lte"):
#         base_key = condition_key[:-4]
#         actual = contract_context.get(base_key)
#         return actual is not None and actual <= condition_value

#     if condition_key.endswith("_gt"):
#         base_key = condition_key[:-3]
#         actual = contract_context.get(base_key)
#         return actual is not None and actual > condition_value

#     if condition_key.endswith("_gte"):
#         base_key = condition_key[:-4]
#         actual = contract_context.get(base_key)
#         return actual is not None and actual >= condition_value

#     # الحالة الافتراضية — مساواة تامّة
#     actual = contract_context.get(condition_key)
#     return actual == condition_value


# def filter_by_context(thresholds, contract_context):
#     """
#     تُصفّي العتبات بناءً على سياق العقد.

#     Args:
#         thresholds (list[dict]): قائمة العتبات من fetch_thresholds_for_chunk.
#         contract_context (dict): سياق العقد، مثلاً:
#             {"contract_type": "غير_محدد_المدة", "wage_frequency": "monthly",
#              "terminator": "employee", "service_years": 3}

#     Returns:
#         list[dict]: العتبات المُنطبقة فقط.
#     """
#     if not thresholds:
#         return []

#     if contract_context is None:
#         contract_context = {}

#     matching = []

#     for threshold in thresholds:
#         applies_when = threshold.get("applies_when")

#         # الحالة 1: لا شروط — العتبة تنطبق دائماً
#         if applies_when is None or applies_when == {}:
#             matching.append(threshold)
#             continue

#         # الحالة 2: كل الشروط يجب أن تتحقّق
#         all_conditions_met = all(
#             _check_single_condition(key, value, contract_context)
#             for key, value in applies_when.items()
#         )

#         if all_conditions_met:
#             matching.append(threshold)

#     return matching



# # ============================================================
# # دالة المقارنة الحتمية — قلب المُحقّق
# # ============================================================

# # ============================================================
# # LL_77 helper — حساب الأجر الشهري من مكوّنات الأجر
# # ============================================================
# _WAGE_COMPONENT_KEYS = (
#     "الأجر_الأساسي",
#     "الأجر_الاساسي",
#     "بدل_السكن",
#     "بدل_السكن_الشهري",
#     "بدل_النقل",
#     "بدل_المواصلات",
# )


# def compute_monthly_wage(extracted_values):
#     """يحسب الأجر الشهري (أساسي + بدلات) — float أو None."""
#     import re as _re
#     if not isinstance(extracted_values, dict):
#         return None
#     total = 0.0
#     found = False
#     for key in _WAGE_COMPONENT_KEYS:
#         raw = extracted_values.get(key)
#         if not raw:
#             continue
#         match = _re.search(
#             r"(\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?)",
#             str(raw)
#         )
#         if match:
#             try:
#                 total += float(match.group(1).replace(",", ""))
#                 found = True
#             except ValueError:
#                 pass
#     return total if found else None


# # ============================================================
# # LL_77 — الحساب الشرطيّ (2026-05-16)
# # ============================================================
# # المادة 77 تحدّد التعويض كالآتي:
# #   - عقد غير محدد المدة: أجر 15 يوم × سنوات الخدمة (حدّ أدنى شهرَين)
# #   - عقد محدد المدة:     أجر المدّة الباقية (حدّ أدنى شهرَين)
# #   - يؤخذ MAX(الحدّ الأدنى، الصيغة الشرطيّة)
# def compute_expected_ll77_compensation(contract_context, monthly_wage):
#     """
#     حساب التعويض المتوقَّع وفق المادة 77 (الحساب الشرطيّ).

#     Args:
#         contract_context (dict): يحوي contract_type + service_years (+ remaining_months اختياريّاً)
#         monthly_wage (float): الأجر الشهريّ المحسوب

#     Returns:
#         tuple: (expected_sar: float, case_description: str)
#                أو (None, reason: str) إذا metadata ناقصة → fallback للحدّ الأدنى
#     """
#     if not contract_context or monthly_wage is None:
#         return (None, "contract_context أو monthly_wage مفقودان")

#     contract_type = contract_context.get("contract_type", "")
#     # تطبيع: قد تأتي "غير محدد المدة" أو "غير_محدد_المدة"
#     ct_normalized = str(contract_type).replace("_", " ").strip()

#     try:
#         monthly_wage = float(monthly_wage)
#     except (ValueError, TypeError):
#         return (None, f"monthly_wage غير رقميّ: {monthly_wage}")

#     # ─── الحالة 1: غير محدد المدة → 15 يوم × سنوات الخدمة ───
#     # ملاحظة: نختبر "غير محدد" أوّلاً لأنّ "محدد" substring منها
#     if "غير محدد" in ct_normalized:
#         service_years = contract_context.get("service_years")
#         if service_years is None:
#             return (None, "service_years مفقود لعقد غير محدد المدة")
#         try:
#             sy = float(service_years)
#         except (ValueError, TypeError):
#             return (None, f"service_years غير رقميّ: {service_years}")
#         # 15 يوم = 0.5 شهر
#         expected = 0.5 * sy * monthly_wage
#         case_desc = (
#             f"غير محدد المدة: (15/30) × {sy} سنة × "
#             f"{monthly_wage:.2f} = {expected:.2f} ريال"
#         )
#         return (expected, case_desc)

#     # ─── الحالة 2: محدد المدة → أجر المدّة الباقية ───
#     if "محدد" in ct_normalized:
#         remaining_months = contract_context.get("remaining_months")
#         if remaining_months is None:
#             return (None, "remaining_months مفقود لعقد محدد المدة")
#         try:
#             rm = float(remaining_months)
#         except (ValueError, TypeError):
#             return (None, f"remaining_months غير رقميّ: {remaining_months}")
#         expected = rm * monthly_wage
#         case_desc = (
#             f"محدد المدة: {rm} شهر متبقّي × "
#             f"{monthly_wage:.2f} = {expected:.2f} ريال"
#         )
#         return (expected, case_desc)

#     return (None, f"contract_type غير معروف: '{contract_type}'")


# def compare_value(contract_value, contract_unit, threshold, contract_context=None):
#     """
#     تُقارن قيمة من العقد مع عتبة قانونية، وتُرجع حكماً حتمياً.

#     Args:
#         contract_value (int|float): القيمة العددية المُستخرَجة من العقد.
#         contract_unit (str): وحدة قيمة العقد (days, hours, ...).
#         threshold (dict): صف من article_thresholds يحتوي على:
#                          canonical_field, operator, value, unit, ...

#     Returns:
#         dict: نتيجة المقارنة:
#             - verdict: COMPLIANT / NON_COMPLIANT / UNVERIFIABLE.
#             - comparison_string: سلسلة واضحة للمنطق (للتوثيق).
#             - reason: سبب الحكم.
#     """
#     from decimal import Decimal

#     # تحويل قيمة العتبة من Decimal string (Supabase) إلى رقم
#     # يدعم "180" و "180.0" و "180.50"
#     threshold_value_raw = threshold["value"]
#     try:
#         threshold_value = float(Decimal(str(threshold_value_raw)))
#     except Exception:
#         return {
#             "verdict": VERDICT_UNVERIFIABLE,
#             "comparison_string": "—",
#             "reason": f"قيمة العتبة غير قابلة للتحويل: {threshold_value_raw}",
#         }

#     threshold_unit = threshold["unit"]
#     operator = threshold["operator"]

#     # ─── حالة خاصة: min_x_monthly_wage (LL_77) ───
#     # تتجاوز فحص الوحدات لأنها تخلط SAR مع months منطقياً
#     # v2 (2026-05-16): تدعم الحساب الشرطيّ الكامل (نوع العقد + سنوات الخدمة)
#     if operator == "min_x_monthly_wage":
#         if contract_context is None:
#             contract_context = {}
#         monthly_wage = contract_context.get("monthly_wage")
#         if monthly_wage is None:
#             return {
#                 "verdict": VERDICT_UNVERIFIABLE,
#                 "comparison_string": "—",
#                 "reason": "monthly_wage غير متوفر — مكوّنات الأجر مفقودة.",
#             }
#         if contract_unit != "sar":
#             return {
#                 "verdict": VERDICT_UNVERIFIABLE,
#                 "comparison_string": "—",
#                 "reason": f"min_x_monthly_wage يتطلب unit='sar' (وجد '{contract_unit}').",
#             }
#         if contract_value is None:
#             return {
#                 "verdict": VERDICT_UNVERIFIABLE,
#                 "comparison_string": "—",
#                 "reason": "قيمة العقد مفقودة.",
#             }

#         # ─── الحدّ الأدنى (floor) من العتبة ───
#         floor_required = threshold_value * float(monthly_wage)

#         # ─── الحساب الشرطيّ ───
#         expected_case, case_info = compute_expected_ll77_compensation(
#             contract_context, monthly_wage
#         )

#         if expected_case is not None:
#             # MAX(الحدّ الأدنى، الصيغة الشرطيّة)
#             required_sar = max(floor_required, expected_case)
#             which = "الصيغة الشرطيّة" if expected_case > floor_required else "الحدّ الأدنى"
#             rationale = (
#                 f"max(الحدّ الأدنى = {threshold_value} × {monthly_wage:.2f} = {floor_required:.2f}, "
#                 f"{case_info}) = {required_sar:.2f} → الفعّال: {which}"
#             )
#             reason_text = "مقارنة حتمية (min_x_monthly_wage مع الحساب الشرطيّ — v2)."
#         else:
#             # fallback: الحدّ الأدنى فقط (السلوك السابق متوافق عكسيّاً)
#             required_sar = floor_required
#             rationale = (
#                 f"الحدّ الأدنى فقط: {threshold_value} × {monthly_wage:.2f} = "
#                 f"{required_sar:.2f} ريال (الحساب الشرطيّ مُتعذَّر: {case_info})"
#             )
#             reason_text = "مقارنة حتمية (min_x_monthly_wage — الحدّ الأدنى فقط، metadata ناقصة)."

#         compliant_ll77 = contract_value >= required_sar
#         verdict_ll77 = (
#             VERDICT_COMPLIANT if compliant_ll77 else VERDICT_NON_COMPLIANT
#         )
#         return {
#             "verdict": verdict_ll77,
#             "comparison_string": (
#                 f"{contract_value} ريال vs مطلوب {required_sar:.2f} ريال → {verdict_ll77}\n"
#                 f"   {rationale}"
#             ),
#             "reason": reason_text,
#         }


#     # الفحص 1: تطابق الوحدات
#     if contract_unit != threshold_unit:
#         return {
#             "verdict": VERDICT_UNVERIFIABLE,
#             "comparison_string": "—",
#             "reason": (
#                 f"اختلاف وحدات: العقد بـ '{contract_unit}' "
#                 f"والعتبة بـ '{threshold_unit}'. المقارنة مرفوضة."
#             ),
#         }

#     # الفحص 2: قيمة العقد موجودة ورقمية
#     if contract_value is None:
#         return {
#             "verdict": VERDICT_UNVERIFIABLE,
#             "comparison_string": "—",
#             "reason": "قيمة العقد مفقودة (None).",
#         }

#     # الفحص 3: تطبيق المنطق حسب operator
#     # نستخدم رموزاً ≤ و ≥ للوضوح في سلسلة المقارنة
#     if operator == "min":
#         compliant = contract_value >= threshold_value
#         symbol = "≥"
#     elif operator in ("max", "max_extended"):
#         compliant = contract_value <= threshold_value
#         symbol = "≤"
#     elif operator == "exact":
#         compliant = contract_value == threshold_value
#         symbol = "=="
#     else:
#         return {
#             "verdict": VERDICT_UNVERIFIABLE,
#             "comparison_string": "—",
#             "reason": f"operator غير مدعوم: '{operator}'",
#         }

#     verdict = VERDICT_COMPLIANT if compliant else VERDICT_NON_COMPLIANT
#     comparison_string = (
#         f"{contract_value} {symbol} {threshold_value} → {verdict}"
#     )

#     return {
#         "verdict": verdict,
#         "comparison_string": comparison_string,
#         "reason": f"مقارنة حتمية ناجحة ({operator}).",
#     }



# # ============================================================
# # الدالة الموحّدة — التحقق من بند واحد
# # ============================================================
# def verify_single_clause(arabic_key, arabic_value, contract_context=None):
#     """
#     الدالة الرئيسية: تتحقق من توافق بند عقد مع القانون.
#     تدمج كل الأقسام السابقة في استدعاء واحد.

#     Args:
#         arabic_key (str): المفتاح العربي من extracted_values.
#         arabic_value (str): القيمة النصّية من العقد.
#         contract_context (dict, optional): سياق العقد، مثلاً:
#             {"contract_type": "غير_محدد_المدة",
#              "wage_frequency": "monthly",
#              "terminator": "employee",
#              "service_years": 3}

#     Returns:
#         dict: تقرير شامل عن البند.
#     """
#     if contract_context is None:
#         contract_context = {}

#     # ─── الخطوة 1: تحليل المفتاح العربي ───
#     field_analysis = analyze_contract_field(arabic_key, arabic_value)

#     # القالب الأساسي للتقرير
#     report = {
#         "arabic_key": arabic_key,
#         "arabic_value": arabic_value,
#         "arabic_label": field_analysis["arabic_label"],
#         "contract_value": field_analysis["parsed_number"],
#         "contract_unit": field_analysis["parsed_unit"],
#         "verdict": VERDICT_UNVERIFIABLE,
#         "confidence": "deterministic",
#         "threshold_applied": None,
#         "comparison": None,
#         "reason": None,
#     }

#     # ═══ NEW 2026-05-17: تدخّل LL_84 (يتجاوز verifiable=False) ═══
#     # المفتاحان "مكافأة_السنوات_الخمس_الأولى" و "مكافأة_السنوات_التالية"
#     # لهما verifiable=False في canonical_fields، لكنّنا نُحوّلهما لمحرّك
#     # متخصّص بدلاً من إرجاع UNVERIFIABLE.
#     if arabic_key in LL84_RATE_KEYS:
#         ll84_result = verify_ll84_rate(arabic_key, arabic_value, contract_context)
#         report["verdict"] = ll84_result["verdict"]
#         report["comparison"] = ll84_result["comparison_string"]
#         report["reason"] = ll84_result["reason"]
#         report["threshold_applied"] = ll84_result["threshold_applied"]
#         return report

#     # الحالة 1: البند غير قابل للتحقق (من canonical_fields)
#     if not field_analysis["ready_for_verification"]:
#         report["reason"] = field_analysis["reason"]
#         return report

#     # ─── الخطوة 2: جلب العتبات من Supabase ───
#     chunk_id = field_analysis["chunk_id"]
#     all_thresholds = fetch_thresholds_for_chunk(chunk_id)

#     if not all_thresholds:
#         report["reason"] = f"لا توجد عتبات مُراجَعة للمادة {chunk_id}"
#         return report

#     # ─── الخطوة 3: تصفية العتبات حسب سياق العقد ───
#     field_prefix = field_analysis["canonical_field_prefix"]
#     # تصفية إضافية: فقط العتبات التي تبدأ بالبادئة المطابقة
#     relevant_thresholds = [
#         t for t in all_thresholds
#         if t["canonical_field"].startswith(field_prefix)
#     ]

#     if not relevant_thresholds:
#         report["reason"] = (
#             f"العتبات الموجودة للمادة {chunk_id} لا تطابق البادئة '{field_prefix}'"
#         )
#         return report

#     # تطبيق فلترة applies_when
#     matching_thresholds = filter_by_context(relevant_thresholds, contract_context)

#     # الحالة 2: لا تُوجد عتبة مطابقة للسياق
#     if not matching_thresholds:
#         report["reason"] = (
#             f"لم تُطابق عتبة السياق المُعطى (chunk_id={chunk_id}). "
#             f"السياق قد يكون ناقصاً."
#         )
#         return report

#     # الحالة 3: أكثر من عتبة مطابقة (سياق غامض) — حسب قرار التصميم
#     if len(matching_thresholds) > 1:
#         report["reason"] = (
#             f"تطابقت أكثر من عتبة ({len(matching_thresholds)}) مع السياق — "
#             f"سياق العقد غير كافٍ لتحديد العتبة الصحيحة."
#         )
#         return report

#     # ─── الخطوة 4: المقارنة الحتمية ───
#     threshold = matching_thresholds[0]
#     comparison_result = compare_value(
#         contract_value=field_analysis["parsed_number"],
#         contract_unit=field_analysis["parsed_unit"],
#         threshold=threshold,
#         contract_context=contract_context,
#     )

#     # ─── الخطوة 5: بناء التقرير النهائي ───
#     report["verdict"] = comparison_result["verdict"]
#     report["comparison"] = comparison_result["comparison_string"]
#     report["reason"] = comparison_result["reason"]
#     report["threshold_applied"] = {
#         "chunk_id": threshold["chunk_id"],
#         "canonical_field": threshold["canonical_field"],
#         "operator": threshold["operator"],
#         "value": threshold["value"],
#         "unit": threshold["unit"],
#         "source_quote": threshold["source_quote"],
#         "applies_when": threshold.get("applies_when"),
#     }

#     return report


# # ============================================================
# # التحقق من عقد كامل — تطبيق verify_single_clause على كل البنود
# # ============================================================
# def verify_contract(extracted_values, contract_context=None):
#     """
#     تُطبّق verify_single_clause على كل بند في extracted_values،
#     وتُنتج تقريراً شاملاً بإحصاءات.

#     Args:
#         extracted_values (dict): القاموس المُستخرَج من العقد، مثلاً:
#             {"مدة_فترة_التجربة": "90 يوم",
#              "مدة_الإشعار": "30 يوم",
#              ...}
#         contract_context (dict, optional): سياق العقد المشترك،
#             مثل contract_type و wage_frequency.

#     Returns:
#         dict: تقرير شامل:
#             - total_clauses: عدد البنود الكلّي.
#             - summary: إحصاءات الأحكام.
#             - clauses: قائمة تقارير البنود (نفس صيغة verify_single_clause).
#             - non_compliant_clauses: البنود المخالفة فقط (للوصول السريع).
#     """
#     if not extracted_values:
#         return {
#             "total_clauses": 0,
#             "summary": {"compliant": 0, "non_compliant": 0, "unverifiable": 0},
#             "clauses": [],
#             "non_compliant_clauses": [],
#         }

#     if contract_context is None:
#         contract_context = {}

#     # ─── حقن monthly_wage لـ LL_77 ───
#     if "monthly_wage" not in contract_context:
#         _mw = compute_monthly_wage(extracted_values)
#         if _mw is not None:
#             contract_context["monthly_wage"] = _mw

#     # تطبيق verify_single_clause على كل بند
#     clauses_reports = []
#     summary = {
#         VERDICT_COMPLIANT.lower(): 0,
#         VERDICT_NON_COMPLIANT.lower(): 0,
#         VERDICT_UNVERIFIABLE.lower(): 0,
#     }

#     for arabic_key, arabic_value in extracted_values.items():
#         report = verify_single_clause(arabic_key, arabic_value, contract_context)
#         clauses_reports.append(report)

#         verdict = report["verdict"].lower()
#         if verdict in summary:
#             summary[verdict] += 1

#     # تجميع البنود المخالفة للوصول السريع
#     non_compliant = [
#         r for r in clauses_reports
#         if r["verdict"] == VERDICT_NON_COMPLIANT
#     ]

#     return {
#         "total_clauses": len(clauses_reports),
#         "summary": summary,
#         "clauses": clauses_reports,
#         "non_compliant_clauses": non_compliant,
#     }


# def print_contract_report(contract_report):
#     """
#     تطبع تقرير العقد بصيغة قابلة للقراءة البشرية.

#     Args:
#         contract_report (dict): ناتج verify_contract().
#     """
#     print("\n" + "=" * 70)
#     print("  تقرير فحص العقد")
#     print("=" * 70)

#     summary = contract_report["summary"]
#     total = contract_report["total_clauses"]

#     print(f"\n📊 الملخّص:")
#     print(f"   إجمالي البنود:        {total}")
#     print(f"   ✅ متوافقة:           {summary['compliant']}")
#     print(f"   ❌ مخالفة:            {summary['non_compliant']}")
#     print(f"   ⚠️  غير قابلة للتحقق: {summary['unverifiable']}")

#     # عرض كل بند
#     print(f"\n📋 تفصيل البنود:")
#     for i, clause in enumerate(contract_report["clauses"], 1):
#         icon = {
#             "COMPLIANT": "✅",
#             "NON_COMPLIANT": "❌",
#             "UNVERIFIABLE": "⚠️",
#         }.get(clause["verdict"], "❓")

#         print(f"\n   [{i}] {icon} {clause['arabic_label']}")
#         print(f"       القيمة:  {clause['arabic_value']}")
#         print(f"       الحكم:    {clause['verdict']}")

#         if clause["comparison"]:
#             print(f"       المقارنة: {clause['comparison']}")

#         if clause["verdict"] == VERDICT_NON_COMPLIANT and clause["threshold_applied"]:
#             t = clause["threshold_applied"]
#             print(f"       🔴 المادة: {t['chunk_id']}")
#             print(f"       🔴 الاقتباس: \"{t['source_quote']}\"")

#         if clause["verdict"] == VERDICT_UNVERIFIABLE:
#             print(f"       السبب:   {clause['reason']}")

#     # تنبيه خاص للمخالفات
#     if contract_report["non_compliant_clauses"]:
#         print(f"\n{'=' * 70}")
#         print(f"  🚨 تنبيه: {len(contract_report['non_compliant_clauses'])} بند مخالف للقانون")
#         print(f"{'=' * 70}")

      

#       # ============================================================
# # نقطة الدخول — اختبار ذاتي عند تشغيل الملف مباشرة
# # ============================================================
# def _run_self_test():
#     """
#     اختبار ذاتي دائم يتم تشغيله عند تنفيذ الملف مباشرة:
#         python compliance_verifier.py

#     يُقدّم عرضاً سريعاً لقدرات المُحقّق على عقد محاكاة يحتوي
#     على مزيج من البنود (متوافقة، مخالفة، غير قابلة للتحقق).

#     لا يُستدعى عند استيراد الملف من سكريبت آخر.
#     """
#     print("=" * 70)
#     print("  compliance_verifier.py — اختبار ذاتي")
#     print("  Deterministic Compliance Verification Engine — Self-Test")
#     print("=" * 70)

#     # عقد محاكاة — مزيج متعمّد من الحالات
#     mock_contract = {
#         "مدة_فترة_التجربة": "90 يوم",         # متوافق
#         "مدة_الإشعار": "30 يوم",               # يعتمد على السياق
#         "مدة_الإجازة_السنوية": "18 يوم",      # مخالف (< 21)
#         "مكافأة_السنوات_الخمس_الأولى": "15 يوم", # UNVERIFIABLE
#         "الراتب_الأساسي": "5000 ريال",         # خارج PoC
#     }

#     # سياق العقد
#     contract_context = {
#         "contract_type": "غير_محدد_المدة",
#         "wage_frequency": "monthly",
#         "terminator": "employer",
#         "service_years": 3,
#     }

#     print(f"\n🧪 عقد المحاكاة:")
#     print(f"   عدد البنود: {len(mock_contract)}")
#     print(f"   السياق:     {contract_context}")

#     # تنفيذ التحقق
#     contract_report = verify_contract(mock_contract, contract_context)

#     # طباعة التقرير
#     print_contract_report(contract_report)

#     # تقرير ختامي للاختبار الذاتي
#     s = contract_report["summary"]
#     print(f"\n✅ الاختبار الذاتي اكتمل بنجاح.")
#     print(
#         f"   التوزيع: "
#         f"{s['compliant']} متوافق | "
#         f"{s['non_compliant']} مخالف | "
#         f"{s['unverifiable']} غير قابل للتحقق"
#     )


# # ============================================================
# # الاستخدام العام:
# #   from compliance_verifier import verify_single_clause, verify_contract
# #
# # التشغيل المباشر لاختبار ذاتي:
# #   python compliance_verifier.py
# # ============================================================
# if __name__ == "__main__":
#     _run_self_test()

#     # ============================================================
# # Cascade Integration — Layer 1 + Layer 2 + Layer 3
# # ============================================================

# def _apply_cascade_to_clause(clause, contract_context):
#     """
#     يُثري بنداً واحداً بنتائج Layer 2 + Layer 3 (إن لزم).
#     يُعدّل clause in-place.
#     """
#     verdict = clause.get("verdict")

#     if verdict in ("COMPLIANT", "NON_COMPLIANT"):
#         # Layer 1 أعطى verdict — Layer 3 يشرحه (لا Layer 2)
#         threshold = clause.get("threshold_applied")
#         if threshold:
#             l3 = _invoke_layer3(
#                 clause=clause,
#                 mode="layer1_verdict",
#                 threshold=threshold,
#                 contract_context=contract_context,
#             )
#         else:
#             l3 = {"status": "skipped", "skip_reason": "no_threshold"}

#         clause["layer_2_retrieval"] = {
#             "status": "skipped",
#             "skip_reason": "deterministic_verdict",
#         }
#         clause["layer_3_explanation"] = l3

#     elif verdict == "UNVERIFIABLE":
#         # Smart filter
#         skip = _apply_smart_filter(clause.get("arabic_key"))

#         if skip:
#             # بند إداري أو EOS → يُتخطّى كلّياً
#             clause["layer_2_retrieval"] = {
#                 "status": "skipped",
#                 "skip_reason": skip,
#             }
#             clause["layer_3_explanation"] = {
#                 "status": "skipped",
#                 "skip_reason": skip,
#             }
#         else:
#             # مرشّح فعلي → Layer 2 ثمّ Layer 3
#             l2 = _invoke_layer2(
#                 clause.get("arabic_key"),
#                 clause.get("arabic_label"),
#             )
#             clause["layer_2_retrieval"] = l2

#             if l2.get("status") == "executed" and l2.get("retrieved_chunks"):
#                 l3 = _invoke_layer3(
#                     clause=clause,
#                     mode="layer2_retrieval",
#                     retrieved_articles=l2["retrieved_chunks"],
#                     contract_context=contract_context,
#                 )
#                 clause["layer_3_explanation"] = l3
#             else:
#                 clause["layer_3_explanation"] = {
#                     "status": "skipped",
#                     "skip_reason": "no_retrieval",
#                 }


# def verify_contract_full(extracted_values, contract_context=None):
#     """
#     Wrapper كامل: Layer 1 (deterministic) + Layer 2 (retrieval) + Layer 3 (advisory).

#     لا يُعدّل verify_contract الأصليّة — يُغلّفها فقط لحفظ
#     ادّعاء Layer 1 deterministic (SHA-256).

#     Args:
#         extracted_values: dict من قيم العقد المُستخرَجة
#         contract_context: dict اختياري (gender, contract_type, ...)

#     Returns:
#         dict مطابق لـ verify_contract() مع حقول إضافيّة لكلّ بند:
#             - layer_2_retrieval
#             - layer_3_explanation
#     """
#     # 1. Layer 1 (الموجودة) — تحفظ الـ determinism
#     result = verify_contract(extracted_values, contract_context)

#     # 2. Cascade — Layer 2 + Layer 3 لكلّ بند
#     for clause in result.get("clauses", []):
#         _apply_cascade_to_clause(clause, contract_context)

#     return result




"""
compliance_verifier.py
محرّك التحقق الحتمي من توافق بنود العقد مع نظام العمل السعودي.

الدور:
  يأخذ بنود العقد (extracted_values) ويُصدر حكماً حتمياً على كل بند:
    - COMPLIANT:     البند متوافق مع القانون.
    - NON_COMPLIANT: البند مخالف للقانون.
    - UNVERIFIABLE:  البند غير قابل للتحقق الحتمي (يُحال للـ LLM).

المبدأ التصميمي:
  صفر هلوسة. كل حكم مدعوم بـ:
    - عتبة محدّدة من جدول article_thresholds.
    - اقتباس حرفي من نصّ المادة القانونية.
    - سلسلة المقارنة الواضحة (مثل "90 <= 180 → COMPLIANT").

الاعتماديّات:
  - canonical_fields.py  → لتحليل المفاتيح والقيم العربية.
  - src/config.py        → لمفاتيح Supabase.
  - article_thresholds   → لجلب العتبات المُراجَعة بشرياً.
"""

import sys
from supabase import create_client, Client

# استيرادات المشروع
from src.config import SUPABASE_URL, SUPABASE_KEY
from canonical_fields import analyze_contract_field


# ============================================================
# فحص أولي — التأكد أن المفاتيح محمّلة
# ============================================================
if not SUPABASE_URL or not SUPABASE_KEY:
    print("❌ خطأ: SUPABASE_URL أو SUPABASE_KEY غير محمّلة من .env")
    sys.exit(1)

# ============================================================
# إنشاء عميل Supabase
# ============================================================
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# ============================================================
# الثوابت
# ============================================================
TABLE_NAME = "article_thresholds"

# الأحكام الثلاثة الممكنة
VERDICT_COMPLIANT = "COMPLIANT"
VERDICT_NON_COMPLIANT = "NON_COMPLIANT"
VERDICT_UNVERIFIABLE = "UNVERIFIABLE"


# ============================================================
# Smart Filter للـ Layer 2/3 — التصفية الذكيّة
# (مُستخرَجة من contract4 — قد تتوسّع في الـ batch test)
# ============================================================

SKIP_ADMIN_KEYS = frozenset({
    "الرقم_الوطني_الموحد",
    "رقم_المنشأة",
    "السجل_التجاري",
    "الرقم_الوظيفي",
    "رقم_الهوية",
    "رقم_الجوال",
    "تاريخ_بداية_العقد",
    "تاريخ_مباشرة_العمل",
    "المادة_المرجعية",
})

SKIP_EOS_KEYS = frozenset({
    "مكافأة_السنوات_الخمس_الأولى",
    "مكافأة_السنوات_التالية",
    "مكافأة_الثلث",
    "مكافأة_الثلثين",
    "المكافأة_كاملة",
    "مدة_بعد_الزواج",
    "مدة_بعد_الوضع",
})


# ============================================================
# LL_84 — مكافأة نهاية الخدمة (المعدّلات السنويّة) — v1 (2026-05-17)
# ============================================================
# المادة 84 من نظام العمل السعوديّ:
#   - نصف أجر شهر × كلّ سنة من السنوات الخمس الأولى
#   - أجر شهر كامل × كلّ سنة من السنوات التالية
#   - يُحسب على آخر أجر (basic + بدلات ثابتة، المادة 2)
#
# نطاق هذه الطبقة:
#   - التحقّق من المعدّل السنويّ (rate)، لا الإجماليّ.
#   - LL_85 (تخفيض الاستقالة) لا ينطبق هنا — يُؤجَّل لطبقة post-verification.
#   - LL_87 (استثناءات المرأة) مُغطّى مستقلّاً عبر مفاتيح verifiable=True.

LL84_RATE_KEYS = frozenset({
    "مكافأة_السنوات_الخمس_الأولى",
    "مكافأة_السنوات_التالية",
})

LL84_EXPECTED_RATES = {
    "مكافأة_السنوات_الخمس_الأولى": 0.5,  # نصف شهر
    "مكافأة_السنوات_التالية": 1.0,        # شهر كامل
}

LL84_TOLERANCE_RATIO = 0.02   # 2% انحراف نسبيّ في المسار الرقميّ

_LL84_SOURCE_QUOTE = (
    "للعامل عن خدمته مكافأة نهاية الخدمة تحسب على أساس "
    "أجر نصف شهر عن كل سنة من السنوات الخمس الأولى، "
    "وأجر شهر عن كل من السنوات التالية (المادة 84)"
)

# أنماط COMPLIANT صريحة (per-key)
_LL84_OK_FIRST_5 = (
    "نصف أجر", "نصف شهر", "نصف الأجر",
    "خمسة عشر يوم", "15 يوم", "١٥ يوم",
    "شهر (",  # 2026-05-17 fix: صياغة Qiwa "شهر (30)" — 1 شهر ≥ 0.5 (الحدّ القانونيّ)
)
_LL84_OK_AFTER_5 = (
    "أجر شهر", "شهر كامل", "شهر واحد",
    "ثلاثون يوم", "30 يوم", "٣٠ يوم",
    "شهر (",  # 2026-05-17 fix: صياغة Qiwa "شهر (30)" — يطابق الحدّ القانونيّ تماماً
)

# إحالات عامّة للنظام → COMPLIANT ضمنيّ (المادة 84)
_LL84_LEGAL_REFS = (
    "حسب نظام العمل", "وفق نظام العمل", "وفقاً للنظام",
    "حسب النظام", "المادة 84", "المادة ٨٤",
    "نظام العمل السعودي",
)

# أنماط NON_COMPLIANT صريحة (per-key)
_LL84_BAD_FIRST_5 = (
    "ربع شهر", "ربع أجر", "عشرة أيام", "أسبوع",
)
_LL84_BAD_AFTER_5 = (
    # ⚠️ "نصف شهر" صحيح للأولى لكنّه ناقص للتالية
    "نصف شهر", "نصف أجر", "أسبوعين",
    "خمسة عشر يوم", "15 يوم",
)

_LL84_OK_BY_KEY = {
    "مكافأة_السنوات_الخمس_الأولى": _LL84_OK_FIRST_5,
    "مكافأة_السنوات_التالية": _LL84_OK_AFTER_5,
}
_LL84_BAD_BY_KEY = {
    "مكافأة_السنوات_الخمس_الأولى": _LL84_BAD_FIRST_5,
    "مكافأة_السنوات_التالية": _LL84_BAD_AFTER_5,
}


def _normalize_ll84_text(text):
    """تطبيع نصّيّ لأنماط LL_84.

    العمليّات:
      - lower-case
      - إزالة الـ tatweel (ـ)
      - توحيد الهمزات (أ/إ/آ → ا)
      - توحيد الياء (ى → ي)
      - توحيد التاء المربوطة (ة → ه)
      - تحويل الأرقام العربيّة-الهنديّة (٠-٩) → لاتينيّة (0-9)
      - تطبيع المسافات
    """
    import re as _re
    if text is None:
        return ""
    s = str(text).strip()
    if not s:
        return ""
    s = s.replace("ـ", "")
    s = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
    s = s.replace("ى", "ي")
    s = s.replace("ة", "ه")
    arabic_digits = "٠١٢٣٤٥٦٧٨٩"
    latin_digits = "0123456789"
    s = s.translate(str.maketrans(arabic_digits, latin_digits))
    s = _re.sub(r"\s+", " ", s)
    return s.lower()


def _ll84_synthetic_threshold(arabic_key):
    """يبني سجلّ threshold_applied اصطناعيّاً للتوثيق."""
    rate = LL84_EXPECTED_RATES[arabic_key]
    canonical_field = (
        "ll84_eos_rate_first_5_years"
        if arabic_key == "مكافأة_السنوات_الخمس_الأولى"
        else "ll84_eos_rate_after_5_years"
    )
    return {
        "chunk_id": "LL_84",
        "canonical_field": canonical_field,
        "operator": "ll84_rate_check",
        "value": rate,
        "unit": "monthly_wage_multiplier",
        "source_quote": _LL84_SOURCE_QUOTE,
        "applies_when": None,
    }


def verify_ll84_rate(arabic_key, arabic_value, contract_context=None):
    """
    تحقّق متخصّص لمعدّلات مكافأة نهاية الخدمة (المادة 84) — Layer 1.

    الاستراتيجيّة:
      1. حارس مدخل (قيمة فارغة → UNVERIFIABLE).
      2. تطبيع نصّيّ.
      3. فحص أنماط المخالفة الصريحة (per-key).
      4. فحص الإحالات العامّة للنظام (تطابق ضمنيّ).
      5. فحص أنماط المطابقة الصريحة (per-key).
      6. مسار رقميّ محافِظ: (\\d+)\\s*(يوم|شهر|%) فقط.
      7. fallback → UNVERIFIABLE.

    Args:
        arabic_key (str): واحد من LL84_RATE_KEYS.
        arabic_value (str): نصّ المعدّل من العقد (textual أو numeric).
        contract_context (dict): اختياريّ — يستخدم monthly_wage للمسار الرقميّ.

    Returns:
        dict: {verdict, comparison_string, reason, threshold_applied}.
    """
    import re as _re

    # ─── حارس مدخل ───
    assert arabic_key in LL84_RATE_KEYS, (
        f"verify_ll84_rate استُدعيت بمفتاح خارج النطاق: '{arabic_key}'"
    )
    threshold_applied = _ll84_synthetic_threshold(arabic_key)
    expected_rate = LL84_EXPECTED_RATES[arabic_key]

    if arabic_value is None or not str(arabic_value).strip():
        return {
            "verdict": VERDICT_UNVERIFIABLE,
            "comparison_string": "—",
            "reason": "قيمة العقد فارغة أو None.",
            "threshold_applied": threshold_applied,
        }

    raw_value = str(arabic_value).strip()
    norm = _normalize_ll84_text(raw_value)
    bad_patterns = _LL84_BAD_BY_KEY[arabic_key]
    ok_patterns = _LL84_OK_BY_KEY[arabic_key]

    # ─── الخطوة 3: NON_COMPLIANT أوّلاً (الأولوية: كشف المخالفة) ───
    for pattern in bad_patterns:
        if _normalize_ll84_text(pattern) in norm:
            return {
                "verdict": VERDICT_NON_COMPLIANT,
                "comparison_string": (
                    f"'{raw_value}' ✗ صياغة منخفضة "
                    f"(المطلوب: {expected_rate} × الأجر) → NON_COMPLIANT"
                ),
                "reason": (
                    f"صياغة تقلّ عن الحدّ القانونيّ: '{pattern}' "
                    f"(المتوقَّع: {expected_rate} × الأجر الشهريّ — المادة 84)."
                ),
                "threshold_applied": threshold_applied,
            }

    # ─── الخطوة 4: الإحالات العامّة للنظام ───
    for pattern in _LL84_LEGAL_REFS:
        if _normalize_ll84_text(pattern) in norm:
            return {
                "verdict": VERDICT_COMPLIANT,
                "comparison_string": (
                    f"'{raw_value}' ↪ إحالة لنظام العمل → COMPLIANT"
                ),
                "reason": (
                    "إحالة عامّة لنظام العمل (تطابق ضمنيّ — المادة 84)."
                ),
                "threshold_applied": threshold_applied,
            }

    # ─── الخطوة 5: COMPLIANT الصريح ───
    for pattern in ok_patterns:
        if _normalize_ll84_text(pattern) in norm:
            return {
                "verdict": VERDICT_COMPLIANT,
                "comparison_string": (
                    f"'{raw_value}' ✓ يطابق المعدّل القانونيّ "
                    f"({expected_rate} × الأجر) → COMPLIANT"
                ),
                "reason": (
                    f"تطابق نصّيّ مع المعدّل القانونيّ "
                    f"({expected_rate} × الأجر — المادة 84)."
                ),
                "threshold_applied": threshold_applied,
            }

    # ─── الخطوة 6: المسار الرقميّ المحافِظ ───
    # ملاحظة: بعد التطبيع، الهمزات تُوحَّد (أ→ا)، لذا "أيام"→"ايام" و"أشهر"→"اشهر".
    numeric_match = _re.search(
        r"(\d+(?:\.\d+)?)\s*(يوم|ايام|شهر|اشهر|%)", norm
    )
    if numeric_match:
        n = float(numeric_match.group(1))
        unit = numeric_match.group(2)

        monthly_wage = (contract_context or {}).get("monthly_wage")
        # ملاحظة: المقارنة الرقميّة (يوم/شهر/%) لا تتطلب monthly_wage
        # لأنّ المقارنة بالوحدة المتوقَّعة. نُبقي الحقل للتوثيق المستقبليّ.

        if unit in ("يوم", "ايام"):
            expected_value = expected_rate * 30.0
            symbol_unit = "يوم"
        elif unit in ("شهر", "اشهر"):
            expected_value = expected_rate
            symbol_unit = "شهر"
        else:  # "%"
            n = n / 100.0  # نحوّل % إلى نسبة
            expected_value = expected_rate
            symbol_unit = "× الأجر"

        dev_ratio = abs(n - expected_value) / expected_value if expected_value else 1.0
        compliant_num = dev_ratio <= LL84_TOLERANCE_RATIO
        verdict_num = (
            VERDICT_COMPLIANT if compliant_num else VERDICT_NON_COMPLIANT
        )
        symbol = "≈" if compliant_num else "≠"
        return {
            "verdict": verdict_num,
            "comparison_string": (
                f"{n:g} {symbol_unit} {symbol} {expected_value:g} {symbol_unit} "
                f"(انحراف {dev_ratio:.2%}، tolerance "
                f"{LL84_TOLERANCE_RATIO:.0%}) → {verdict_num}"
            ),
            "reason": (
                f"مقارنة رقميّة ({symbol_unit}): n={n:g}، "
                f"expected={expected_value:g}، tolerance={LL84_TOLERANCE_RATIO:.0%}."
            ),
            "threshold_applied": threshold_applied,
        }

    # ─── الخطوة 7: fallback ───
    return {
        "verdict": VERDICT_UNVERIFIABLE,
        "comparison_string": "—",
        "reason": (
            "صياغة غير معيارية — لم تطابق أيّ نمط معروف "
            "(لا COMPLIANT صريح، لا إحالة، لا قيمة رقميّة بوحدة واضحة)."
        ),
        "threshold_applied": threshold_applied,
    }


def _apply_smart_filter(arabic_key):
    """
    يُحدّد ما إذا كان البند يستحقّ معالجة Layer 2/3.

    Args:
        arabic_key: مفتاح البند المُستخرَج من العقد

    Returns:
        None              → البند مرشّح (يُعالَج بـ Layer 2/3)
        "admin_field"     → بند إداري (يُتخطّى)
        "eos_deferred"    → بند EOS (يُؤجَّل لـ EOS engine)
    """
    if arabic_key in SKIP_ADMIN_KEYS:
        return "admin_field"
    if arabic_key in SKIP_EOS_KEYS:
        return "eos_deferred"
    return None


def _invoke_layer2(arabic_key, arabic_label=None, max_results=5):
    """
    Layer 2 — Article Retrieval per clause.

    يستدعي retrieve_chunks() من src.rag.retriever باستعلام مُستخرَج
    من arabic_key. يُستخدَم في الـ cascade عند UNVERIFIABLE من Layer 1
    للبنود التي تجتاز الـ smart filter.

    Args:
        arabic_key: المفتاح الـ canonical للبند (مثل "مدة_إجازة_الوضع")
        arabic_label: التسمية البشريّة (اختياري، حالياً غير مستخدم)
        max_results: عدد المواد المُسترجَعة (default 5)

    Returns:
        dict مطابق لـ layer_2_retrieval schema:
            - status:                 "executed" أو "error"
            - skip_reason:            None أو "retrieval_failed"
            - query_used:             الـ query الفعلي المُرسَل
            - retrieved_article_ids:  list من chunk_ids
            - retrieved_chunks:       list من dicts كاملة (لـ Layer 3)
            - primary_article:        أعلى chunk_id similarity
            - top_similarity:         float (0-1)
            - error:                  str (فقط عند status == "error")
    """
    # Import محلّي لتفادي circular dependency محتمل
    from src.rag.retriever import retrieve_chunks

    # بناء الـ query من المفتاح (مع استبدال _ بمسافة)
    query = arabic_key.replace("_", " ")

    try:
        chunks = retrieve_chunks(query=query, max_results=max_results)
    except Exception as e:
        return {
            "status": "error",
            "skip_reason": "retrieval_failed",
            "query_used": query,
            "error": str(e)[:200],
            "retrieved_article_ids": [],
            "retrieved_chunks": [],
            "primary_article": None,
            "top_similarity": 0.0,
        }

    if not chunks:
        return {
            "status": "executed",
            "skip_reason": None,
            "query_used": query,
            "retrieved_article_ids": [],
            "retrieved_chunks": [],
            "primary_article": None,
            "top_similarity": 0.0,
        }

    article_ids = [c.get("chunk_id", "") for c in chunks if c.get("chunk_id")]
    top_sim = max((c.get("similarity", 0) for c in chunks), default=0.0)
    primary = chunks[0].get("chunk_id") if chunks else None

    return {
        "status": "executed",
        "skip_reason": None,
        "query_used": query,
        "retrieved_article_ids": article_ids,
        "retrieved_chunks": chunks,
        "primary_article": primary,
        "top_similarity": top_sim,
    }


def _invoke_layer3(
    clause,
    mode,
    threshold=None,
    retrieved_articles=None,
    contract_context=None,
):
    """
    Layer 3 — Explanation Generator (Advisory).

    يُنتج شرحاً بشريّاً بالعربيّة لإحدى الحالتين:
        - layer1_verdict:     شرح verdict COMPLIANT/NON_COMPLIANT من Layer 1
        - layer2_retrieval:   شرح المواد المُسترجَعة من Layer 2 (UNVERIFIABLE)

    لا يُصدر أحكاماً قضائيّة — تحليل استشاري فقط.

    Args:
        clause:              dict من verify_single_clause output
        mode:                "layer1_verdict" أو "layer2_retrieval"
        threshold:           dict العتبة (إلزامي لـ layer1_verdict)
        retrieved_articles:  list of chunks (إلزامي لـ layer2_retrieval)
        contract_context:    dict اختياري (gender, contract_type, ...)

    Returns:
        dict مطابق لـ layer_3_explanation schema:
            - status:        "executed" | "error" | "validation_failed"
            - skip_reason:   None أو سبب الفشل
            - narrative:     str (في حال executed)
            - cited_quotes:  list (في حال executed)
            - error:         str (في حال error)
    """
    import json
    import re

    # Imports محليّة لتأخير التحميل
    from anthropic import Anthropic
    from src.config import ANTHROPIC_API_KEY
    from src.prompts.system_prompt_layer3 import (
        SYSTEM_PROMPT_LAYER3,
        build_user_prompt_for_layer1_verdict,
        build_user_prompt_for_layer2_retrieval,
        validate_layer3_output,
    )

    # ========================================================
    # 1. بناء الـ user_prompt وقائمة الـ article_ids المسموحة
    # ========================================================
    if mode == "layer1_verdict":
        if not threshold:
            return {
                "status": "error",
                "skip_reason": "missing_threshold",
                "error": "Layer 1 verdict mode requires threshold",
            }
        user_prompt = build_user_prompt_for_layer1_verdict(
            clause, threshold, contract_context
        )
        retrieved_ids = [threshold.get("chunk_id", "")]
        retrieved_ids = [x for x in retrieved_ids if x]

    elif mode == "layer2_retrieval":
        if not retrieved_articles:
            return {
                "status": "error",
                "skip_reason": "no_retrieved_articles",
                "error": "Layer 2 retrieval mode requires retrieved_articles",
            }
        user_prompt = build_user_prompt_for_layer2_retrieval(
            clause, retrieved_articles, contract_context
        )
        retrieved_ids = [
            c.get("chunk_id", "")
            for c in retrieved_articles
            if c.get("chunk_id")
        ]

    else:
        return {
            "status": "error",
            "skip_reason": "invalid_mode",
            "error": f"Unknown mode: {mode}",
        }

    # ========================================================
    # 2. استدعاء Claude Sonnet
    # ========================================================
    try:
        client = Anthropic(api_key=ANTHROPIC_API_KEY)
        response = client.messages.create(
            model="claude-sonnet-5",  # قابل للتعديل
            max_tokens=1024,
            system=SYSTEM_PROMPT_LAYER3,
            messages=[{"role": "user", "content": user_prompt}],
        )
        raw_text = next(
            (block.text for block in response.content if getattr(block, "type", None) == "text"),
            "",
        ).strip()
    except Exception as e:
        return {
            "status": "error",
            "skip_reason": "llm_call_failed",
            "error": str(e)[:200],
        }

    # ========================================================
    # 3. تحليل JSON (مع دعم markdown code blocks)
    # ========================================================
    output = None
    try:
        output = json.loads(raw_text)
    except json.JSONDecodeError:
        # أولاً: ابحثي في markdown code block
        match = re.search(
            r"```(?:json)?\s*(\{.*?\})\s*```", raw_text, re.DOTALL
        )
        if not match:
            # ثانياً: أيّ JSON object في النصّ
            match = re.search(r"(\{.*\})", raw_text, re.DOTALL)
        if match:
            try:
                output = json.loads(match.group(1))
            except json.JSONDecodeError as e:
                return {
                    "status": "error",
                    "skip_reason": "json_parse_failed",
                    "error": f"{str(e)[:100]} | raw: {raw_text[:150]}",
                }
        else:
            return {
                "status": "error",
                "skip_reason": "json_parse_failed",
                "error": f"No JSON found in: {raw_text[:200]}",
            }

 # ========================================================
    # 4. Validation (مع فحص verbatim_quote ضدّ نصوص الـ chunks)
    # ========================================================
    if mode == "layer2_retrieval":
        chunks_text_for_validation = [
            c.get("embedding_text")
            or c.get("text")
            or c.get("content")
            or ""
            for c in retrieved_articles
        ]
    elif mode == "layer1_verdict":
        chunks_text_for_validation = (
            [threshold.get("source_quote", "")] if threshold else []
        )
    else:
        chunks_text_for_validation = []

    validation = validate_layer3_output(
        output, retrieved_ids, chunks_text_for_validation
    )
    if not validation["valid"]:
        return {
            "status": "validation_failed",
            "skip_reason": validation["reason"],
            "narrative": output.get("narrative", "")[:200],  # للتشخيص
            "cited_quotes": output.get("cited_quotes", []),
        }

    # ========================================================
    # 5. نجاح
    # ========================================================
    return {
        "status": "executed",
        "skip_reason": None,
        "narrative": output["narrative"],
        "cited_quotes": output["cited_quotes"],
    }




# ============================================================
# دالة جلب العتبات من Supabase
# ============================================================
def fetch_thresholds_for_chunk(chunk_id):
    """
    تجلب كل العتبات المُراجَعة بشرياً المرتبطة بمادة معيّنة.

    Args:
        chunk_id (str): معرّف المادة، مثلاً "LL_53".

    Returns:
        list[dict]: قائمة العتبات. قد تكون فارغة إذا:
                    - لم توجد عتبات لهذه المادة.
                    - المادة كلها UNVERIFIABLE (لا صفوف في الجدول).

    Raises:
        SystemExit: إذا فشل الاتصال بـ Supabase.
    """
    if not chunk_id:
        return []

    try:
        response = (
            supabase.table(TABLE_NAME)
            .select("*")
            .eq("chunk_id", chunk_id)
            .eq("verified_by_human", True)
            .execute()
        )
    except Exception as e:
        print(f"❌ فشل الاتصال بـ Supabase عند جلب عتبات {chunk_id}: {e}")
        sys.exit(1)

    return response.data if response.data else []



# ============================================================
# دالة تصفية العتبات حسب سياق العقد
# ============================================================
def _check_single_condition(condition_key, condition_value, contract_context):
    """
    تفحص شرطاً واحداً (مفتاح/قيمة) مقابل سياق العقد.
    تدعم الشروط الرقمية (_lt, _lte, _gt, _gte) والمساواة التامّة.

    Returns:
        bool: True إذا الشرط محقّق في السياق.
    """
    # الحالات الرقمية — فحص اللاحقة
    if condition_key.endswith("_lt"):
        base_key = condition_key[:-3]  # إزالة "_lt"
        actual = contract_context.get(base_key)
        return actual is not None and actual < condition_value

    if condition_key.endswith("_lte"):
        base_key = condition_key[:-4]
        actual = contract_context.get(base_key)
        return actual is not None and actual <= condition_value

    if condition_key.endswith("_gt"):
        base_key = condition_key[:-3]
        actual = contract_context.get(base_key)
        return actual is not None and actual > condition_value

    if condition_key.endswith("_gte"):
        base_key = condition_key[:-4]
        actual = contract_context.get(base_key)
        return actual is not None and actual >= condition_value

    # الحالة الافتراضية — مساواة تامّة
    actual = contract_context.get(condition_key)
    return actual == condition_value


def filter_by_context(thresholds, contract_context):
    """
    تُصفّي العتبات بناءً على سياق العقد.

    Args:
        thresholds (list[dict]): قائمة العتبات من fetch_thresholds_for_chunk.
        contract_context (dict): سياق العقد، مثلاً:
            {"contract_type": "غير_محدد_المدة", "wage_frequency": "monthly",
             "terminator": "employee", "service_years": 3}

    Returns:
        list[dict]: العتبات المُنطبقة فقط.
    """
    if not thresholds:
        return []

    if contract_context is None:
        contract_context = {}

    matching = []

    for threshold in thresholds:
        applies_when = threshold.get("applies_when")

        # الحالة 1: لا شروط — العتبة تنطبق دائماً
        if applies_when is None or applies_when == {}:
            matching.append(threshold)
            continue

        # الحالة 2: كل الشروط يجب أن تتحقّق
        all_conditions_met = all(
            _check_single_condition(key, value, contract_context)
            for key, value in applies_when.items()
        )

        if all_conditions_met:
            matching.append(threshold)

    return matching



# ============================================================
# دالة المقارنة الحتمية — قلب المُحقّق
# ============================================================

# ============================================================
# LL_77 helper — حساب الأجر الشهري من مكوّنات الأجر
# ============================================================
_WAGE_COMPONENT_KEYS = (
    "الأجر_الأساسي",
    "الأجر_الاساسي",
    "بدل_السكن",
    "بدل_السكن_الشهري",
    "بدل_النقل",
    "بدل_المواصلات",
)


def compute_monthly_wage(extracted_values):
    """يحسب الأجر الشهري (أساسي + بدلات) — float أو None."""
    import re as _re
    if not isinstance(extracted_values, dict):
        return None
    total = 0.0
    found = False
    for key in _WAGE_COMPONENT_KEYS:
        raw = extracted_values.get(key)
        if not raw:
            continue
        match = _re.search(
            r"(\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?)",
            str(raw)
        )
        if match:
            try:
                total += float(match.group(1).replace(",", ""))
                found = True
            except ValueError:
                pass
    return total if found else None


# ============================================================
# LL_77 — الحساب الشرطيّ (2026-05-16)
# ============================================================
# المادة 77 تحدّد التعويض كالآتي:
#   - عقد غير محدد المدة: أجر 15 يوم × سنوات الخدمة (حدّ أدنى شهرَين)
#   - عقد محدد المدة:     أجر المدّة الباقية (حدّ أدنى شهرَين)
#   - يؤخذ MAX(الحدّ الأدنى، الصيغة الشرطيّة)
def compute_expected_ll77_compensation(contract_context, monthly_wage):
    """
    حساب التعويض المتوقَّع وفق المادة 77 (الحساب الشرطيّ).

    Args:
        contract_context (dict): يحوي contract_type + service_years (+ remaining_months اختياريّاً)
        monthly_wage (float): الأجر الشهريّ المحسوب

    Returns:
        tuple: (expected_sar: float, case_description: str)
               أو (None, reason: str) إذا metadata ناقصة → fallback للحدّ الأدنى
    """
    if not contract_context or monthly_wage is None:
        return (None, "contract_context أو monthly_wage مفقودان")

    contract_type = contract_context.get("contract_type", "")
    # تطبيع: قد تأتي "غير محدد المدة" أو "غير_محدد_المدة"
    ct_normalized = str(contract_type).replace("_", " ").strip()

    try:
        monthly_wage = float(monthly_wage)
    except (ValueError, TypeError):
        return (None, f"monthly_wage غير رقميّ: {monthly_wage}")

    # ─── الحالة 1: غير محدد المدة → 15 يوم × سنوات الخدمة ───
    # ملاحظة: نختبر "غير محدد" أوّلاً لأنّ "محدد" substring منها
    if "غير محدد" in ct_normalized:
        service_years = contract_context.get("service_years")
        if service_years is None:
            return (None, "service_years مفقود لعقد غير محدد المدة")
        try:
            sy = float(service_years)
        except (ValueError, TypeError):
            return (None, f"service_years غير رقميّ: {service_years}")
        # 15 يوم = 0.5 شهر
        expected = 0.5 * sy * monthly_wage
        case_desc = (
            f"غير محدد المدة: (15/30) × {sy} سنة × "
            f"{monthly_wage:.2f} = {expected:.2f} ريال"
        )
        return (expected, case_desc)

    # ─── الحالة 2: محدد المدة → أجر المدّة الباقية ───
    if "محدد" in ct_normalized:
        remaining_months = contract_context.get("remaining_months")
        if remaining_months is None:
            return (None, "remaining_months مفقود لعقد محدد المدة")
        try:
            rm = float(remaining_months)
        except (ValueError, TypeError):
            return (None, f"remaining_months غير رقميّ: {remaining_months}")
        expected = rm * monthly_wage
        case_desc = (
            f"محدد المدة: {rm} شهر متبقّي × "
            f"{monthly_wage:.2f} = {expected:.2f} ريال"
        )
        return (expected, case_desc)

    return (None, f"contract_type غير معروف: '{contract_type}'")


def compare_value(contract_value, contract_unit, threshold, contract_context=None):
    """
    تُقارن قيمة من العقد مع عتبة قانونية، وتُرجع حكماً حتمياً.

    Args:
        contract_value (int|float): القيمة العددية المُستخرَجة من العقد.
        contract_unit (str): وحدة قيمة العقد (days, hours, ...).
        threshold (dict): صف من article_thresholds يحتوي على:
                         canonical_field, operator, value, unit, ...

    Returns:
        dict: نتيجة المقارنة:
            - verdict: COMPLIANT / NON_COMPLIANT / UNVERIFIABLE.
            - comparison_string: سلسلة واضحة للمنطق (للتوثيق).
            - reason: سبب الحكم.
    """
    from decimal import Decimal

    # تحويل قيمة العتبة من Decimal string (Supabase) إلى رقم
    # يدعم "180" و "180.0" و "180.50"
    threshold_value_raw = threshold["value"]
    try:
        threshold_value = float(Decimal(str(threshold_value_raw)))
    except Exception:
        return {
            "verdict": VERDICT_UNVERIFIABLE,
            "comparison_string": "—",
            "reason": f"قيمة العتبة غير قابلة للتحويل: {threshold_value_raw}",
        }

    threshold_unit = threshold["unit"]
    operator = threshold["operator"]

    # ─── حالة خاصة: min_x_monthly_wage (LL_77) ───
    # تتجاوز فحص الوحدات لأنها تخلط SAR مع months منطقياً
    # v2 (2026-05-16): تدعم الحساب الشرطيّ الكامل (نوع العقد + سنوات الخدمة)
    if operator == "min_x_monthly_wage":
        if contract_context is None:
            contract_context = {}
        monthly_wage = contract_context.get("monthly_wage")
        if monthly_wage is None:
            return {
                "verdict": VERDICT_UNVERIFIABLE,
                "comparison_string": "—",
                "reason": "monthly_wage غير متوفر — مكوّنات الأجر مفقودة.",
            }
        if contract_unit != "sar":
            return {
                "verdict": VERDICT_UNVERIFIABLE,
                "comparison_string": "—",
                "reason": f"min_x_monthly_wage يتطلب unit='sar' (وجد '{contract_unit}').",
            }
        if contract_value is None:
            return {
                "verdict": VERDICT_UNVERIFIABLE,
                "comparison_string": "—",
                "reason": "قيمة العقد مفقودة.",
            }

        # ─── الحدّ الأدنى (floor) من العتبة ───
        floor_required = threshold_value * float(monthly_wage)

        # ─── الحساب الشرطيّ ───
        expected_case, case_info = compute_expected_ll77_compensation(
            contract_context, monthly_wage
        )

        if expected_case is not None:
            # MAX(الحدّ الأدنى، الصيغة الشرطيّة)
            required_sar = max(floor_required, expected_case)
            which = "الصيغة الشرطيّة" if expected_case > floor_required else "الحدّ الأدنى"
            rationale = (
                f"max(الحدّ الأدنى = {threshold_value} × {monthly_wage:.2f} = {floor_required:.2f}, "
                f"{case_info}) = {required_sar:.2f} → الفعّال: {which}"
            )
            reason_text = "مقارنة حتمية (min_x_monthly_wage مع الحساب الشرطيّ — v2)."
        else:
            # fallback: الحدّ الأدنى فقط (السلوك السابق متوافق عكسيّاً)
            required_sar = floor_required
            rationale = (
                f"الحدّ الأدنى فقط: {threshold_value} × {monthly_wage:.2f} = "
                f"{required_sar:.2f} ريال (الحساب الشرطيّ مُتعذَّر: {case_info})"
            )
            reason_text = "مقارنة حتمية (min_x_monthly_wage — الحدّ الأدنى فقط، metadata ناقصة)."

        compliant_ll77 = contract_value >= required_sar
        verdict_ll77 = (
            VERDICT_COMPLIANT if compliant_ll77 else VERDICT_NON_COMPLIANT
        )
        return {
            "verdict": verdict_ll77,
            "comparison_string": (
                f"{contract_value} ريال vs مطلوب {required_sar:.2f} ريال → {verdict_ll77}\n"
                f"   {rationale}"
            ),
            "reason": reason_text,
        }


    # الفحص 1: تطابق الوحدات
    if contract_unit != threshold_unit:
        return {
            "verdict": VERDICT_UNVERIFIABLE,
            "comparison_string": "—",
            "reason": (
                f"اختلاف وحدات: العقد بـ '{contract_unit}' "
                f"والعتبة بـ '{threshold_unit}'. المقارنة مرفوضة."
            ),
        }

    # الفحص 2: قيمة العقد موجودة ورقمية
    if contract_value is None:
        return {
            "verdict": VERDICT_UNVERIFIABLE,
            "comparison_string": "—",
            "reason": "قيمة العقد مفقودة (None).",
        }

    # الفحص 3: تطبيق المنطق حسب operator
    # نستخدم رموزاً ≤ و ≥ للوضوح في سلسلة المقارنة
    if operator == "min":
        compliant = contract_value >= threshold_value
        symbol = "≥"
    elif operator in ("max", "max_extended"):
        compliant = contract_value <= threshold_value
        symbol = "≤"
    elif operator == "exact":
        compliant = contract_value == threshold_value
        symbol = "=="
    else:
        return {
            "verdict": VERDICT_UNVERIFIABLE,
            "comparison_string": "—",
            "reason": f"operator غير مدعوم: '{operator}'",
        }

    verdict = VERDICT_COMPLIANT if compliant else VERDICT_NON_COMPLIANT
    comparison_string = (
        f"{contract_value} {symbol} {threshold_value} → {verdict}"
    )

    return {
        "verdict": verdict,
        "comparison_string": comparison_string,
        "reason": f"مقارنة حتمية ناجحة ({operator}).",
    }



# ============================================================
# الدالة الموحّدة — التحقق من بند واحد
# ============================================================
def verify_single_clause(arabic_key, arabic_value, contract_context=None):
    """
    الدالة الرئيسية: تتحقق من توافق بند عقد مع القانون.
    تدمج كل الأقسام السابقة في استدعاء واحد.

    Args:
        arabic_key (str): المفتاح العربي من extracted_values.
        arabic_value (str): القيمة النصّية من العقد.
        contract_context (dict, optional): سياق العقد، مثلاً:
            {"contract_type": "غير_محدد_المدة",
             "wage_frequency": "monthly",
             "terminator": "employee",
             "service_years": 3}

    Returns:
        dict: تقرير شامل عن البند.
    """
    if contract_context is None:
        contract_context = {}

    # ─── الخطوة 1: تحليل المفتاح العربي ───
    field_analysis = analyze_contract_field(arabic_key, arabic_value)

    # القالب الأساسي للتقرير
    report = {
        "arabic_key": arabic_key,
        "arabic_value": arabic_value,
        "arabic_label": field_analysis["arabic_label"],
        "contract_value": field_analysis["parsed_number"],
        "contract_unit": field_analysis["parsed_unit"],
        "verdict": VERDICT_UNVERIFIABLE,
        "confidence": "deterministic",
        "threshold_applied": None,
        "comparison": None,
        "reason": None,
    }

    # ═══ NEW 2026-05-17: تدخّل LL_84 (يتجاوز verifiable=False) ═══
    # المفتاحان "مكافأة_السنوات_الخمس_الأولى" و "مكافأة_السنوات_التالية"
    # لهما verifiable=False في canonical_fields، لكنّنا نُحوّلهما لمحرّك
    # متخصّص بدلاً من إرجاع UNVERIFIABLE.
    if arabic_key in LL84_RATE_KEYS:
        ll84_result = verify_ll84_rate(arabic_key, arabic_value, contract_context)
        report["verdict"] = ll84_result["verdict"]
        report["comparison"] = ll84_result["comparison_string"]
        report["reason"] = ll84_result["reason"]
        report["threshold_applied"] = ll84_result["threshold_applied"]
        return report

    # الحالة 1: البند غير قابل للتحقق (من canonical_fields)
    if not field_analysis["ready_for_verification"]:
        report["reason"] = field_analysis["reason"]
        return report

    # ─── الخطوة 2: جلب العتبات من Supabase ───
    chunk_id = field_analysis["chunk_id"]
    all_thresholds = fetch_thresholds_for_chunk(chunk_id)

    if not all_thresholds:
        report["reason"] = f"لا توجد عتبات مُراجَعة للمادة {chunk_id}"
        return report

    # ─── الخطوة 3: تصفية العتبات حسب سياق العقد ───
    field_prefix = field_analysis["canonical_field_prefix"]
    # تصفية إضافية: فقط العتبات التي تبدأ بالبادئة المطابقة
    relevant_thresholds = [
        t for t in all_thresholds
        if t["canonical_field"].startswith(field_prefix)
    ]

    if not relevant_thresholds:
        report["reason"] = (
            f"العتبات الموجودة للمادة {chunk_id} لا تطابق البادئة '{field_prefix}'"
        )
        return report

    # تطبيق فلترة applies_when
    matching_thresholds = filter_by_context(relevant_thresholds, contract_context)

    # الحالة 2: لا تُوجد عتبة مطابقة للسياق
    if not matching_thresholds:
        report["reason"] = (
            f"لم تُطابق عتبة السياق المُعطى (chunk_id={chunk_id}). "
            f"السياق قد يكون ناقصاً."
        )
        return report

    # الحالة 3: أكثر من عتبة مطابقة (سياق غامض) — حسب قرار التصميم
    if len(matching_thresholds) > 1:
        report["reason"] = (
            f"تطابقت أكثر من عتبة ({len(matching_thresholds)}) مع السياق — "
            f"سياق العقد غير كافٍ لتحديد العتبة الصحيحة."
        )
        return report

    # ─── الخطوة 4: المقارنة الحتمية ───
    threshold = matching_thresholds[0]
    comparison_result = compare_value(
        contract_value=field_analysis["parsed_number"],
        contract_unit=field_analysis["parsed_unit"],
        threshold=threshold,
        contract_context=contract_context,
    )

    # ─── الخطوة 5: بناء التقرير النهائي ───
    report["verdict"] = comparison_result["verdict"]
    report["comparison"] = comparison_result["comparison_string"]
    report["reason"] = comparison_result["reason"]
    report["threshold_applied"] = {
        "chunk_id": threshold["chunk_id"],
        "canonical_field": threshold["canonical_field"],
        "operator": threshold["operator"],
        "value": threshold["value"],
        "unit": threshold["unit"],
        "source_quote": threshold["source_quote"],
        "applies_when": threshold.get("applies_when"),
    }

    return report


# ============================================================
# التحقق من عقد كامل — تطبيق verify_single_clause على كل البنود
# ============================================================
def verify_contract(extracted_values, contract_context=None):
    """
    تُطبّق verify_single_clause على كل بند في extracted_values،
    وتُنتج تقريراً شاملاً بإحصاءات.

    Args:
        extracted_values (dict): القاموس المُستخرَج من العقد، مثلاً:
            {"مدة_فترة_التجربة": "90 يوم",
             "مدة_الإشعار": "30 يوم",
             ...}
        contract_context (dict, optional): سياق العقد المشترك،
            مثل contract_type و wage_frequency.

    Returns:
        dict: تقرير شامل:
            - total_clauses: عدد البنود الكلّي.
            - summary: إحصاءات الأحكام.
            - clauses: قائمة تقارير البنود (نفس صيغة verify_single_clause).
            - non_compliant_clauses: البنود المخالفة فقط (للوصول السريع).
    """
    if not extracted_values:
        return {
            "total_clauses": 0,
            "summary": {"compliant": 0, "non_compliant": 0, "unverifiable": 0},
            "clauses": [],
            "non_compliant_clauses": [],
        }

    if contract_context is None:
        contract_context = {}

    # ─── حقن monthly_wage لـ LL_77 ───
    if "monthly_wage" not in contract_context:
        _mw = compute_monthly_wage(extracted_values)
        if _mw is not None:
            contract_context["monthly_wage"] = _mw

    # تطبيق verify_single_clause على كل بند
    clauses_reports = []
    summary = {
        VERDICT_COMPLIANT.lower(): 0,
        VERDICT_NON_COMPLIANT.lower(): 0,
        VERDICT_UNVERIFIABLE.lower(): 0,
    }

    for arabic_key, arabic_value in extracted_values.items():
        report = verify_single_clause(arabic_key, arabic_value, contract_context)
        clauses_reports.append(report)

        verdict = report["verdict"].lower()
        if verdict in summary:
            summary[verdict] += 1

    # تجميع البنود المخالفة للوصول السريع
    non_compliant = [
        r for r in clauses_reports
        if r["verdict"] == VERDICT_NON_COMPLIANT
    ]

    return {
        "total_clauses": len(clauses_reports),
        "summary": summary,
        "clauses": clauses_reports,
        "non_compliant_clauses": non_compliant,
    }


def print_contract_report(contract_report):
    """
    تطبع تقرير العقد بصيغة قابلة للقراءة البشرية.

    Args:
        contract_report (dict): ناتج verify_contract().
    """
    print("\n" + "=" * 70)
    print("  تقرير فحص العقد")
    print("=" * 70)

    summary = contract_report["summary"]
    total = contract_report["total_clauses"]

    print(f"\n📊 الملخّص:")
    print(f"   إجمالي البنود:        {total}")
    print(f"   ✅ متوافقة:           {summary['compliant']}")
    print(f"   ❌ مخالفة:            {summary['non_compliant']}")
    print(f"   ⚠️  غير قابلة للتحقق: {summary['unverifiable']}")

    # عرض كل بند
    print(f"\n📋 تفصيل البنود:")
    for i, clause in enumerate(contract_report["clauses"], 1):
        icon = {
            "COMPLIANT": "✅",
            "NON_COMPLIANT": "❌",
            "UNVERIFIABLE": "⚠️",
        }.get(clause["verdict"], "❓")

        print(f"\n   [{i}] {icon} {clause['arabic_label']}")
        print(f"       القيمة:  {clause['arabic_value']}")
        print(f"       الحكم:    {clause['verdict']}")

        if clause["comparison"]:
            print(f"       المقارنة: {clause['comparison']}")

        if clause["verdict"] == VERDICT_NON_COMPLIANT and clause["threshold_applied"]:
            t = clause["threshold_applied"]
            print(f"       🔴 المادة: {t['chunk_id']}")
            print(f"       🔴 الاقتباس: \"{t['source_quote']}\"")

        if clause["verdict"] == VERDICT_UNVERIFIABLE:
            print(f"       السبب:   {clause['reason']}")

    # تنبيه خاص للمخالفات
    if contract_report["non_compliant_clauses"]:
        print(f"\n{'=' * 70}")
        print(f"  🚨 تنبيه: {len(contract_report['non_compliant_clauses'])} بند مخالف للقانون")
        print(f"{'=' * 70}")

      

      # ============================================================
# نقطة الدخول — اختبار ذاتي عند تشغيل الملف مباشرة
# ============================================================
def _run_self_test():
    """
    اختبار ذاتي دائم يتم تشغيله عند تنفيذ الملف مباشرة:
        python compliance_verifier.py

    يُقدّم عرضاً سريعاً لقدرات المُحقّق على عقد محاكاة يحتوي
    على مزيج من البنود (متوافقة، مخالفة، غير قابلة للتحقق).

    لا يُستدعى عند استيراد الملف من سكريبت آخر.
    """
    print("=" * 70)
    print("  compliance_verifier.py — اختبار ذاتي")
    print("  Deterministic Compliance Verification Engine — Self-Test")
    print("=" * 70)

    # عقد محاكاة — مزيج متعمّد من الحالات
    mock_contract = {
        "مدة_فترة_التجربة": "90 يوم",         # متوافق
        "مدة_الإشعار": "30 يوم",               # يعتمد على السياق
        "مدة_الإجازة_السنوية": "18 يوم",      # مخالف (< 21)
        "مكافأة_السنوات_الخمس_الأولى": "15 يوم", # UNVERIFIABLE
        "الراتب_الأساسي": "5000 ريال",         # خارج PoC
    }

    # سياق العقد
    contract_context = {
        "contract_type": "غير_محدد_المدة",
        "wage_frequency": "monthly",
        "terminator": "employer",
        "service_years": 3,
    }

    print(f"\n🧪 عقد المحاكاة:")
    print(f"   عدد البنود: {len(mock_contract)}")
    print(f"   السياق:     {contract_context}")

    # تنفيذ التحقق
    contract_report = verify_contract(mock_contract, contract_context)

    # طباعة التقرير
    print_contract_report(contract_report)

    # تقرير ختامي للاختبار الذاتي
    s = contract_report["summary"]
    print(f"\n✅ الاختبار الذاتي اكتمل بنجاح.")
    print(
        f"   التوزيع: "
        f"{s['compliant']} متوافق | "
        f"{s['non_compliant']} مخالف | "
        f"{s['unverifiable']} غير قابل للتحقق"
    )


# ============================================================
# الاستخدام العام:
#   from compliance_verifier import verify_single_clause, verify_contract
#
# التشغيل المباشر لاختبار ذاتي:
#   python compliance_verifier.py
# ============================================================
if __name__ == "__main__":
    _run_self_test()

    # ============================================================
# Cascade Integration — Layer 1 + Layer 2 + Layer 3
# ============================================================

def _apply_cascade_to_clause(clause, contract_context):
    """
    يُثري بنداً واحداً بنتائج Layer 2 + Layer 3 (إن لزم).
    يُعدّل clause in-place.
    """
    verdict = clause.get("verdict")

    if verdict in ("COMPLIANT", "NON_COMPLIANT"):
        # Layer 1 أعطى verdict — Layer 3 يشرحه (لا Layer 2)
        threshold = clause.get("threshold_applied")
        if threshold:
            l3 = _invoke_layer3(
                clause=clause,
                mode="layer1_verdict",
                threshold=threshold,
                contract_context=contract_context,
            )
        else:
            l3 = {"status": "skipped", "skip_reason": "no_threshold"}

        clause["layer_2_retrieval"] = {
            "status": "skipped",
            "skip_reason": "deterministic_verdict",
        }
        clause["layer_3_explanation"] = l3

    elif verdict == "UNVERIFIABLE":
        # Smart filter
        skip = _apply_smart_filter(clause.get("arabic_key"))

        if skip:
            # بند إداري أو EOS → يُتخطّى كلّياً
            clause["layer_2_retrieval"] = {
                "status": "skipped",
                "skip_reason": skip,
            }
            clause["layer_3_explanation"] = {
                "status": "skipped",
                "skip_reason": skip,
            }
        else:
            # مرشّح فعلي → Layer 2 ثمّ Layer 3
            l2 = _invoke_layer2(
                clause.get("arabic_key"),
                clause.get("arabic_label"),
            )
            clause["layer_2_retrieval"] = l2

            if l2.get("status") == "executed" and l2.get("retrieved_chunks"):
                l3 = _invoke_layer3(
                    clause=clause,
                    mode="layer2_retrieval",
                    retrieved_articles=l2["retrieved_chunks"],
                    contract_context=contract_context,
                )
                clause["layer_3_explanation"] = l3
            else:
                clause["layer_3_explanation"] = {
                    "status": "skipped",
                    "skip_reason": "no_retrieval",
                }


def verify_contract_full(extracted_values, contract_context=None):
    """
    Wrapper كامل: Layer 1 (deterministic) + Layer 2 (retrieval) + Layer 3 (advisory).

    لا يُعدّل verify_contract الأصليّة — يُغلّفها فقط لحفظ
    ادّعاء Layer 1 deterministic (SHA-256).

    Args:
        extracted_values: dict من قيم العقد المُستخرَجة
        contract_context: dict اختياري (gender, contract_type, ...)

    Returns:
        dict مطابق لـ verify_contract() مع حقول إضافيّة لكلّ بند:
            - layer_2_retrieval
            - layer_3_explanation
    """
    # 1. Layer 1 (الموجودة) — تحفظ الـ determinism
    result = verify_contract(extracted_values, contract_context)

    # 2. Cascade — Layer 2 + Layer 3 لكلّ بند
    for clause in result.get("clauses", []):
        _apply_cascade_to_clause(clause, contract_context)

    return result