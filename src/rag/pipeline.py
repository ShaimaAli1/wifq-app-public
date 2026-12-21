# """
# pipeline.py
# Mode-aware RAG pipeline for Claude (Anthropic).

# ثلاثة أوضاع للاستدعاء:
#   - Scenario A — General:           ask_legal_question()
#                                     سؤال قانوني عامّ، لا عقد، لا محرّك.
#   - Scenario B — Contract:          ask_about_contract()
#                                     تحليل عقد جديد مع تقرير المحرّك.
#   - Scenario C — Contract Followup: ask_contract_followup()
#                                     سؤال متابعة على عقد سبق رفعه؛ يُعاد
#                                     استخدام تقرير المحرّك دون إعادة استدعائه.

# البرومبتات:
#   - Scenario A          → SYSTEM_PROMPT_GENERAL  (نظيف من قواعد العقود)
#   - Scenarios B & C     → SYSTEM_PROMPT_CONTRACT (قواعد العقود + المحرّك)

# المبادئ التصميمية:
#   - تدهور رشيق: فشل المحرّك (verifier_report=None) لا يكسر التحليل،
#     ينتقل للقاعدة 20 (لغة حذرة).
#   - حماية التوقيعات القديمة: verifier_report آخر معامل في
#     ask_about_contract — أيّ استدعاء قديم بدون keyword يعمل كما هو.
#   - logging إنتاجي: كل قيمة مُرجَعة تحوي حقل mode + (عند الفشل) error.
# """

# from anthropic import Anthropic
# from src.config import ANTHROPIC_API_KEY, CLAUDE_MODEL
# from src.rag.retriever import retrieve_chunks
# from src.prompts.system_prompt_general import SYSTEM_PROMPT_GENERAL
# from src.prompts.system_prompt_contract import SYSTEM_PROMPT_CONTRACT
# from verifier_formatter import format_verifier_report
# from src.calc.eos_calculator import try_compute_eos

# client = Anthropic(api_key=ANTHROPIC_API_KEY)


# # ============================================================
# # الثوابت — لم تتغيّر عن النسخة القديمة
# # ============================================================
# DOC_TYPE_PRIORITY = {
#     "نظام العمل": 1,
#     "labor_law": 1,
#     "اللائحة التنفيذية": 2,
#     "executive_regulations": 2,
#     "ملحق": 3,
#     "appendix": 3,
# }

# # ============================================================
# # مواد الباب الثالث (توظيف غير السعوديين) — لا تنطبق على السعوديين
# # تُستخدم في filter_chunks_by_nationality لمنع الاستشهاد بها
# # في إجابات المستخدمين السعوديين أو غير محدّدي الجنسيّة.
# # مرجع قانوني: نظام العمل السعودي، الباب الثالث، المواد 32-41.
# # ============================================================
# NON_SAUDI_ONLY_ARTICLES = frozenset({
#     "LL_32", "LL_33", "LL_34", "LL_35", "LL_36",
#     "LL_37", "LL_38", "LL_39", "LL_40", "LL_41",
# })


# # ============================================================
# # دوالّ الترتيب والتنسيق — لم تتغيّر عن النسخة القديمة
# # ============================================================
# def sort_by_source_priority(chunks: list) -> list:
#     """Sort chunks: نظام العمل first, then اللائحة, then ملحق."""
#     def get_priority(chunk):
#         doc_type = chunk.get("doc_type", "").lower()
#         for key, priority in DOC_TYPE_PRIORITY.items():
#             if key in doc_type or doc_type in key:
#                 return priority
#         return 4

#     return sorted(chunks, key=lambda c: (get_priority(c), -c.get("similarity", 0)))


# def format_context(chunks: list) -> str:
#     """Format retrieved chunks as context for the prompt."""
#     context_parts = []
#     for i, chunk in enumerate(chunks, 1):
#         article = chunk.get("article_number_display", "")
#         article_name = chunk.get("article_name", "")
#         doc_type = chunk.get("doc_type", "")
#         text = chunk.get("embedding_text", "")
#         similarity = chunk.get("similarity", 0)
#         part = (
#             f"--- المصدر {i} (تطابق: {similarity:.2f}) ---\n"
#             f"المادة: {article}\n"
#             f"عنوان المادة: {article_name}\n"
#             f"المصدر: {doc_type}\n"
#             f"النص:\n{text}"
#         )
#         context_parts.append(part)
#     return "\n\n".join(context_parts)


# def format_contract_context(contract_data: dict) -> str:
#     """تحويل نتائج تحليل العقد إلى نص سياق مقروء للـ system prompt."""
#     clauses = contract_data.get("clauses", [])
#     metadata = contract_data.get("contract_metadata", {})

#     lines = []
#     lines.append("═══ سياق عقد المستخدم ═══")
#     lines.append(f"اسم العامل: {metadata.get('employee_name', 'غير محدد')}")
#     lines.append(f"صاحب العمل: {metadata.get('employer_name', 'غير محدد')}")
#     lines.append(f"رقم العقد: {metadata.get('contract_id', 'غير محدد')}")
#     lines.append(f"تاريخ بداية العقد: {metadata.get('start_date', 'غير محدد')}")
#     lines.append(f"نوع العقد: {metadata.get('contract_type', 'غير محدد')}")
#     lines.append("")
#     lines.append("بنود العقد المستخرجة:")

#     for clause in clauses:
#         if clause.get("skipped"):
#             continue

#         num = clause.get("clause_number", "")
#         title = clause.get("clause_title", "")
#         text = clause.get("clause_text", "")
#         articles = clause.get("related_articles", [])

#         lines.append(f"\nالبند {num} — {title}:")
#         lines.append(f"  نص البند: {text}")

#         if articles:
#             best = articles[0]
#             lines.append(
#                 f"  المادة المرجعية: {best.get('article_number', '')} "
#                 f"({best.get('doc_type', '')}) — "
#                 f"نوع الربط: {best.get('match_type', '')}"
#             )
#             if best.get("text_preview"):
#                 lines.append(f"  نص المادة: {best.get('text_preview', '')}")

#     return "\n".join(lines)


# def extract_user_info_from_contract(contract_data: dict) -> dict:
#     """
#     استخراج بيانات المستخدم تلقائياً من بيانات العقد المحلّل.
#     يُستخدم كبديل عن الإدخال اليدوي عند توفر العقد.
#     """
#     metadata = contract_data.get("contract_metadata", {})
#     clauses = contract_data.get("clauses", [])

#     extracted = {
#         "gender": metadata.get("gender", "غير محدد"),
#         "role": metadata.get("job_title", "غير محدد"),
#         "nationality": metadata.get("nationality", "غير محدد"),
#         "sector": metadata.get("sector", "خاص"),
#         "contract_type": metadata.get("contract_type", "غير محدد"),
#         "service_duration": str(metadata.get("service_years", "غير محدد")),
#     }

#     all_text = " ".join(c.get("clause_text", "") for c in clauses)

#     if extracted["contract_type"] == "غير محدد":
#         if "محدد المدة" in all_text:
#             extracted["contract_type"] = "محدد المدة"
#         elif "غير محدد المدة" in all_text:
#             extracted["contract_type"] = "غير محدد المدة"

#     return extracted


# # ============================================================
# # دوالّ مساعدة جديدة — لتقليل التكرار بين الدوالّ الثلاث
# # ============================================================

# # ─── إثراء السؤال للـ retriever (نظام قابل للتوسعة) ───
# # يعمل على مبدأ: لكل متغيّر تخصيص، قائمة "إثراءات" مرتبطة بـ keyword guards.
# # الـ keyword guard يمنع الإثراء غير الموجَّه (مثلاً لا نُضيف "تشغيل النساء"
# # لسؤال "ما حدّ ساعات العمل؟" حتّى لو كان المستخدم أنثى — السؤال محايد).
# #
# # مبدأ تصميم المصطلحات:
# #   - تُؤخذ المصطلحات حرفيّاً من نصوص المواد المستهدَفة (لا اشتقاق دلالي).
# #   - هذا يضمن مطابقة embeddings قويّة بين السؤال المُثرى والـ chunks.
# #   - مثال: "تحوّل العقد إلى غير محدد المدة" أقوى دلاليّاً من "تجديد".
# #
# # الإضافة المستقبليّة لمتغيّر جديد = إضافة صفّ في القاموس فقط.
# ENRICHMENT_RULES = {
#     "contract_type": {
#         # العقد محدد المدة → استهداف المواد 55 (التجديد + التحوّل) و 77 و 84
#         "محدد المدة": [
#             "العقد محدد المدة",
#             "تحول العقد إلى غير محدد المدة",      # نصّ المادة 55
#             "تجدد العقد لمدة مماثلة",              # نصّ المادة 55
#             "أجر المدة الباقية من العقد",          # نصّ المادة 77
#             "مكافأة نهاية الخدمة",                  # المادة 84
#             "نصف أجر عن كل سنة",                   # نصّ المادة 84
#         ],
#         "محددة المدة": [
#             "العقد محدد المدة",
#             "تحول العقد إلى غير محدد المدة",
#             "تجدد العقد لمدة مماثلة",
#             "أجر المدة الباقية من العقد",
#             "مكافأة نهاية الخدمة",
#             "نصف أجر عن كل سنة",
#         ],
#         # العقد غير محدد المدة → استهداف المواد 75 (الإشعار) و 77 و 84
#         "غير محدد المدة": [
#             "العقد غير محدد المدة",
#             "إشعار الطرف الآخر",                    # نصّ المادة 75
#             "ستين يوماً قبل الإنهاء",                # نصّ المادة 75
#             "إنهاء العقد لسبب غير مشروع",          # نصّ المادة 77
#             "مكافأة نهاية الخدمة",                  # المادة 84
#         ],
#         "غير محددة المدة": [
#             "العقد غير محدد المدة",
#             "إشعار الطرف الآخر",
#             "ستين يوماً قبل الإنهاء",
#             "إنهاء العقد لسبب غير مشروع",
#             "مكافأة نهاية الخدمة",
#         ],
#     },
#     "nationality": {
#         # غير سعودي → استهداف المادة 37 + أحكام الاستقدام
#         "_default_non_saudi": [
#             "عقد العامل غير السعودي محدد المدة",   # نصّ المادة 37
#             "استقدام العمالة الوافدة",
#             "نقل خدمات العامل غير السعودي",
#         ],
#     },
#     "sector": {
#         "منزلي": [
#             "نظام العمالة المنزلية",
#             "العامل المنزلي",
#             "ملحق العمالة المنزلية",
#         ],
#         "منزلية": [
#             "نظام العمالة المنزلية",
#             "العامل المنزلي",
#             "ملحق العمالة المنزلية",
#         ],
#         "حكومي": [
#             "نظام الخدمة المدنية",
#             "الموظف الحكومي",
#         ],
#         # القطاع الخاص = الافتراضي، لا يحتاج إثراء
#         # القطاع غير الربحي = يخضع لنظام العمل مثل الخاص، لا يحتاج إثراء
#     },
#     "gender": {
#         # محروسة بكلمات مفتاحيّة في السؤال — راجع _FEMALE_RELEVANT_KEYWORDS
#         # المصطلحات مأخوذة من نصوص الباب التاسع
#         "أنثى": [
#             "تشغيل النساء",                         # عنوان الباب التاسع
#             "إجازة الوضع",                          # المادة 151
#             "ساعة الرضاعة",                         # المادة 152
#             "حظر تشغيل المرأة",                     # المادة 149
#         ],
#     },
#     "service_duration": {
#         # محروس بـ _LONG_SERVICE_KEYWORDS + _is_long_service
#         # المصطلحات من نصّ المادة 84 الحرفي
#         "_long_service": [
#             "مكافأة نهاية الخدمة",
#             "نصف أجر عن كل سنة من السنوات الخمس الأولى",
#             "أجر شهر عن كل سنة من السنوات التالية",
#         ],
#     },
#     "role": {
#         # لا إثراء افتراضي — الدور يؤثّر على الصياغة لا على المواد
#     },
#     "topic": {
#         # موضوع ساعات العمل: يحقن مواد الباب السادس (LL_98-LL_106)
#         "_working_hours": [
#             "ساعات العمل اليومية المادة 98",
#             "الحد الأقصى لساعات العمل في اليوم",
#             "ساعات العمل الفعلية",
#         ],
#         # موضوع الخصم من الأجر: يستهدف LL_92, LL_93, LL_69 — لا LL_88
#         # مُضاف 2026-05-24 لمعالجة Q28 (الاستشهاد بـ LL_88 بدل LL_92/93)
#         "_wage_deduction": [
#             "حماية الأجر",
#             "حدود الحسم من الأجر",
#             "النصف من الأجر",
#             "اقتطاع من الأجر",
#             "الجزاءات على العامل",
#             "الخصم بسبب الغياب",
#         ],
#         # موضوع الفصل أثناء الحمل/الأمومة: يستهدف LL_155 (الحماية) + LL_151
#         # مُضاف 2026-05-24 لمعالجة Q35 (LL_155 لم يُسترجَع)
#         "_pregnancy_firing": [
#             "فصل العاملة أثناء حملها",
#             "الفصل أثناء إجازة الوضع",
#             "حماية المرأة الحامل من الفصل",
#             "إجازة الوضع",
#             "حظر إنذار العاملة بالفصل",
#         ],
#     },
# }

# # كلمات تدلّ على أنّ السؤال يخصّ النساء (للحراسة)
# _FEMALE_RELEVANT_KEYWORDS = (
#     "إجازة", "أمومة", "حمل", "وضع", "رضاعة", "ساعات",
#     "العمل ليلاً", "حضانة", "اختلاط", "مكان عمل",
# )

# # كلمات تدلّ على أنّ السؤال يخصّ مكافأة نهاية الخدمة / مدّة الخدمة
# _LONG_SERVICE_KEYWORDS = (
#     "مكافأة", "نهاية الخدمة", "تعويض", "استحقاق",
#     "إنهاء العقد", "انتهاء العقد", "حقوقي",
# )
# # كلمات تدلّ على أنّ السؤال يخصّ ساعات العمل اليومية
# # مُضافة 2026-05-01 لمعالجة ثغرة (ز): الـ retriever يفوّت LL_98-LL_106
# _WORKING_HOURS_KEYWORDS = (
#     "ساعة العمل", "ساعات العمل", "كم ساعة",
#     "الدوام اليومي", "ساعات الدوام",
# )

# # كلمات تدلّ على سؤال عن الخصم من الراتب — مُضاف 2026-05-24
# _DEDUCTION_KEYWORDS = (
#     "خصم", "خصموا", "اقتطاع", "حسم",
#     "نقص من راتبي", "خصم من الراتب", "حسم من الأجر",
# )

# # كلمات تدلّ على الحمل/الأمومة — مُضاف 2026-05-24
# _PREGNANCY_KEYWORDS = (
#     "حامل", "حملي", "أمومة", "إجازة الوضع",
#     "إجازة وضع", "وضعي",
# )

# # كلمات تدلّ على الفصل — مُضاف 2026-05-24
# _FIRING_KEYWORDS = (
#     "فصل", "فصلت", "فصلوا", "تم فصلي",
#     "إنهاء عقد", "تم إنهاء", "أنهى صاحب العمل",
# )


# def _is_long_service(service_duration: str) -> bool:
#     """يحدّد إن كانت مدّة الخدمة 'طويلة' (>= 5 سنوات) لتفعيل إثراء المكافأة."""
#     if not service_duration or service_duration == "غير محدد":
#         return False
#     # نبحث عن أرقام في النصّ
#     import re
#     nums = re.findall(r"\d+", service_duration)
#     if not nums:
#         return False
#     try:
#         years = int(nums[0])
#         return years >= 5
#     except ValueError:
#         return False


# def _is_non_saudi(nationality: str) -> bool:
#     """يحدّد إن كانت الجنسيّة غير سعوديّة."""
#     if not nationality or nationality == "غير محدد":
#         return False
#     saudi_terms = ("سعودي", "سعودية", "سعوديّ", "سعوديّة")
#     return nationality.strip() not in saudi_terms


# def filter_chunks_by_nationality(chunks: list, nationality: str) -> list:
#     """
#     يُزيل مواد الباب الثالث (LL_32 إلى LL_41 — توظيف غير السعوديين)
#     من الـ chunks إن كان المستخدم سعوديّاً أو جنسيّته غير محدّدة.

#     منطق الفلترة:
#         - سُعوديّ → فلتر (المواد لا تنطبق قانونيّاً)
#         - غير محدّد / None → فلتر (احتياط: تجنّب الاستشهاد بمادّة قد لا تنطبق)
#         - غير سُعوديّ → مرّر (المواد تنطبق قانونيّاً)

#     Args:
#         chunks: قائمة chunks مُستَرجَعة من retriever (كلّ chunk يحوي 'chunk_id').
#         nationality: قيمة الجنسيّة من user_info.

#     Returns:
#         قائمة chunks مُفلتَرة (أو نفس القائمة إن كان المستخدم غير سعوديّ).
#     """
#     if _is_non_saudi(nationality):
#         return chunks
#     return [c for c in chunks if c.get("chunk_id") not in NON_SAUDI_ONLY_ARTICLES]


# def _enrich_question_with_context(question: str, user_info: dict = None) -> str:
#     """
#     إثراء السؤال بمصطلحات من user_info قبل إرساله للـ retriever.

#     الغرض: جعل الـ embeddings تجلب مواد ذات صلة بالسياق الشخصي
#            (نوع العقد، الجنسيّة، الجنس، إلخ) لا مواد عامّة فقط.

#     لا يلمس retriever.py — يعمل في pipeline.py قبل الاستدعاء.

#     البنية: قاموس قواعد قابل للتوسعة (ENRICHMENT_RULES). إضافة قاعدة
#     جديدة لا تحتاج تعديل المنطق، فقط إضافة صفّ في القاموس.

#     الحراسات: بعض الإثراءات لا تُفعَّل إلا إن كان السؤال متعلّقاً
#     بمجالها (مثلاً إثراء "تشغيل النساء" لا يحدث لسؤال محايد).

#     Args:
#         question: السؤال الأصلي.
#         user_info: dict ببيانات المستخدم الستّ.

#     Returns:
#         str: السؤال المُثرى للـ retriever (الأصلي يُمرَّر للـ LLM).
#     """
#     additions = []

#     # topic.working_hours: لا يعتمد على user_info - يعمل أولاً
#     # مضاف 2026-05-01 لمعالجة ثغرة (z): retriever يفوت LL_98-LL_106
#     if any(kw in question for kw in _WORKING_HOURS_KEYWORDS):
#         additions.extend(ENRICHMENT_RULES["topic"]["_working_hours"])

# # topic.wage_deduction: مُضاف 2026-05-24 لمعالجة Q28
#     if any(kw in question for kw in _DEDUCTION_KEYWORDS):
#         additions.extend(ENRICHMENT_RULES["topic"]["_wage_deduction"])

#     # topic.pregnancy_firing: مُضاف 2026-05-24 لمعالجة Q35
#     # شرط مركّب: الحمل/الأمومة + الفصل معاً
#     if any(kw in question for kw in _PREGNANCY_KEYWORDS) and \
#        any(kw in question for kw in _FIRING_KEYWORDS):
#         additions.extend(ENRICHMENT_RULES["topic"]["_pregnancy_firing"])

#     # القواعد التالية تعتمد على user_info
#     if not user_info:
#         if additions:
#             return question + " " + " ".join(additions)
#         return question

#     # contract_type: مباشر، بدون حراسة
#     ct = user_info.get("contract_type", "")
#     if ct in ENRICHMENT_RULES["contract_type"]:
#         additions.extend(ENRICHMENT_RULES["contract_type"][ct])

#     # nationality: حراسة بـ _is_non_saudi
#     nat = user_info.get("nationality", "")
#     if _is_non_saudi(nat):
#         additions.extend(ENRICHMENT_RULES["nationality"]["_default_non_saudi"])

#     # sector: مباشر
#     sec = user_info.get("sector", "")
#     if sec in ENRICHMENT_RULES["sector"]:
#         additions.extend(ENRICHMENT_RULES["sector"][sec])

#     # gender: محروس بكلمات السؤال
#     gen = user_info.get("gender", "")
#     if gen == "أنثى":
#         if any(kw in question for kw in _FEMALE_RELEVANT_KEYWORDS):
#             additions.extend(ENRICHMENT_RULES["gender"]["أنثى"])

#     # service_duration: محروس بكلمات السؤال + شرط الخدمة الطويلة
#     sd = user_info.get("service_duration", "")
#     if _is_long_service(sd):
#         if any(kw in question for kw in _LONG_SERVICE_KEYWORDS):
#             additions.extend(ENRICHMENT_RULES["service_duration"]["_long_service"])

#     # تجنّب التكرار + الحفاظ على الترتيب
#     seen = set()
#     unique_additions = []
#     for a in additions:
#         if a not in seen:
#             seen.add(a)
#             unique_additions.append(a)

#     if unique_additions:
#         return question + " " + " ".join(unique_additions)
#     return question


# def _build_user_info(user_info: dict = None, contract_data: dict = None) -> dict:
#     """
#     دمج بيانات المستخدم اليدوية مع المستخرَجة من العقد.
#     العقد يُقدَّم على الإدخال اليدوي عند توفّر القيمة.
#     """
#     info = dict(user_info) if user_info else {}

#     if contract_data:
#         auto_info = extract_user_info_from_contract(contract_data)
#         for key, value in auto_info.items():
#             if value != "غير محدد" and (
#                 key not in info or info[key] == "غير محدد"
#             ):
#                 info[key] = value

#     return info


# def _fill_user_vars(prompt_template: str, info: dict, context: str) -> str:
#     """تعبئة متغيّرات البرومبت الستّ + السياق."""
#     return prompt_template.format(
#         gender=info.get("gender", "غير محدد"),
#         user_role=info.get("role", "غير محدد"),
#         nationality=info.get("nationality", "غير محدد"),
#         sector=info.get("sector", "غير محدد"),
#         contract_type=info.get("contract_type", "غير محدد"),
#         service_duration=info.get("service_duration", "غير محدد"),
#         context=context,
#     )


# def _call_claude(system: str, question: str) -> str:
#     """استدعاء موحَّد لـ Claude API."""
#     response = client.messages.create(
#         model=CLAUDE_MODEL,
        
#         max_tokens=2000,
#         temperature=0.3,
#         system=system,
#         messages=[{"role": "user", "content": question}],
#     )
#     return response.content[0].text

# def _rewrite_query_with_history(question: str, history: list = None) -> str:
#     """
#     إعادة صياغة السؤال إلى صيغة مستقلّة باستخدام تاريخ المحادثة.
#     يُستخدم لإصلاح أسئلة المتابعة القصيرة (مثل "نعم"، "أعطني المزيد")
#     قبل إرسالها للـ retriever.

#     إذا كان السؤال طويلاً ومستقلاً (>4 كلمات)، يُرجع كما هو دون استدعاء LLM.
#     """
#     # لا حاجة لإعادة الصياغة إن لم يوجد تاريخ
#     if not history or len(history) == 0:
#         return question

#     # heuristic: السؤال الطويل (>4 كلمات) عادةً مستقلّ
#     if len(question.split()) > 4:
#         return question

#     # بناء نصّ المحادثة السابقة (آخر 6 رسائل)
#     history_text = "\n".join(
#         f"{'المستخدم' if msg.get('role') == 'user' else 'المساعد'}: {str(msg.get('content', ''))[:300]}"
#         for msg in history[-6:]
#     )

#     rewrite_prompt = (
#         "أعد صياغة السؤال التالي ليصبح سؤالاً مستقلاً مكتملاً، "
#         "باستخدام السياق من المحادثة السابقة. "
#         "أعد السؤال المُعاد صياغته فقط، بدون شرح أو مقدمة.\n\n"
#         f"المحادثة السابقة:\n{history_text}\n\n"
#         f"السؤال الحالي: {question}\n\n"
#         "السؤال المستقلّ:"
#     )

#     try:
#         response = client.messages.create(
#             model=CLAUDE_MODEL,
#             max_tokens=200,
#             temperature=0.1,
#             messages=[{"role": "user", "content": rewrite_prompt}],
#         )
#         rewritten = response.content[0].text.strip()
#         # تنظيف: إن كان النصّ المُعاد قصيراً جداً، نعود للأصلي
#         if rewritten and len(rewritten.split()) >= len(question.split()):
#             return rewritten
#         return question
#     except Exception:
#         # تدهور رشيق: عند فشل LLM، نعود للسؤال الأصلي
#         return question


# def _call_claude_with_history(
#     system: str,
#     question: str,
#     history: list = None,
# ) -> str:
#     """
#     استدعاء Claude API مع تاريخ المحادثة (إن وُجد).

#     Args:
#         system: System prompt.
#         question: السؤال الحالي.
#         history: قائمة الرسائل السابقة (بصيغة [{role, content}, ...]).
#                  آخر 6 رسائل كحدّ أقصى تُؤخذ تلقائياً.
#     """
#     messages = []

#     # إضافة آخر 6 رسائل من التاريخ
#     if history:
#         for msg in history[-6:]:
#             role = msg.get("role")
#             content = str(msg.get("content", ""))
#             if role in ("user", "assistant") and content:
#                 messages.append({"role": role, "content": content})

#     # إضافة السؤال الحالي في النهاية
#     messages.append({"role": "user", "content": question})

#     response = client.messages.create(
#         model=CLAUDE_MODEL,
#         max_tokens=2000,
#         temperature=0.3,
#         system=system,
#         messages=messages,
#     )
#     return response.content[0].text


# def _build_combined_context(
#     contract_data: dict,
#     verifier_report: dict = None,
#     rag_chunks: list = None,
#     clause_focus: str = None,
# ) -> str:
#     """
#     تركيب السياق الموحَّد للوضع العقدي (Scenarios B و C).

#     الترتيب:
#         [1] السياق العقدي
#         [2] VERIFIER_REPORT (إن توفّر — تدهور رشيق)
#         [3] البند المُسأَل عنه clause_focus (السيناريو C فقط)
#         [4] المواد القانونيّة ذات الصلة (RAG)
#     """
#     parts = []

#     # [1] السياق العقدي
#     parts.append(format_contract_context(contract_data))

#     # [2] VERIFIER_REPORT — تدهور رشيق إن لم يتوفّر
#     verifier_text = format_verifier_report(verifier_report) if verifier_report else ""
#     if verifier_text:
#         parts.append(verifier_text)

#     # [3] clause_focus (السيناريو C)
#     if clause_focus:
#         parts.append(
#             f"═══ البند المُسأَل عنه (clause_focus) ═══\n"
#             f"البند: {clause_focus}\n"
#             f"(تطبّق القاعدة 21 — التركيز على هذا البند تحديداً)"
#         )

#     # [4] RAG
#     if rag_chunks:
#         rag_text = format_context(rag_chunks)
#         parts.append("═══ المواد القانونية ذات الصلة ═══\n" + rag_text)
#     else:
#         parts.append("═══ المواد القانونية ذات الصلة ═══\nلا توجد مواد مسترجعة.")

#     return "\n\n".join(parts)


# # ============================================================
# # Scenario A — Mode: general
# # ============================================================
# def ask_legal_question(
#     question: str,
#     user_info: dict = None,
#     history: list = None,
# ) -> dict:
#     """
#     سؤال قانوني عامّ — لا عقد، لا محرّك.

#     Args:
#         question: السؤال بالعربيّة.
#         user_info: بيانات المستخدم الستّ (اختياري).

#     Returns:
#         dict موحَّد: answer, sources, num_sources, mode, [error].
#     """
#     try:
#         # 1. بناء بيانات المستخدم أوّلاً (لإمكانيّة استخدامها في الإثراء)
#         info = _build_user_info(user_info)

#         # 2a. إعادة صياغة السؤال إن كان متابعة قصيرة (heuristic + LLM)
#         standalone_question = _rewrite_query_with_history(question, history)

#         # 2b. إثراء السؤال (المُعاد صياغته) بسياق المستخدم قبل الـ retriever
#         enriched_question = _enrich_question_with_context(standalone_question, info)

#         # 3. استرجاع
#         chunks = retrieve_chunks(enriched_question)

#         if not chunks:
#             return {
#                 "answer": "لم أجد مواد قانونية مرتبطة بسؤالك. يرجى إعادة صياغة السؤال.",
#                 "sources": [],
#                 "num_sources": 0,
#                 "mode": "general",
#             }

#         # 3.5 فلترة المادة 37 (الباب الثالث) إذا كان المستخدم سعوديّاً أو غير محدّد
#         # — يمنع الاستشهاد بمواد توظيف غير السعوديين في إجاباتهم.
#         chunks = filter_chunks_by_nationality(chunks, info.get("nationality"))

#         # 3.6 فحص احتياطيّ: إن أزالت الفلترة كلّ النتائج (حالة نادرة جدّاً —
#         # كلّ chunks المُسترجَعة كانت من الباب الثالث ولمستخدم سعوديّ)،
#         # نُرجع رسالة واضحة بدل المتابعة بسياق فارغ.
#         if not chunks:
#             return {
#                 "answer": "لم أجد مواد قانونية مرتبطة بسؤالك. يرجى إعادة صياغة السؤال.",
#                 "sources": [],
#                 "num_sources": 0,
#                 "mode": "general",
#             }

#         # 4. ترتيب
#         chunks = sort_by_source_priority(chunks)

#         # 5. سياق
#         context = format_context(chunks)

#         # 5.5 حقن محرّك EOS الحتمي — مُضاف 2026-05-24
#         # يفحص هل السؤال عن مكافأة نهاية الخدمة، وإن كان، يحقن الحساب
#         # الصحيح في السياق ليمنع الهلوسة الحسابيّة (Q9 + Q16).
#         eos_result = try_compute_eos(question, info)
#         if eos_result["computed"]:
#             context = eos_result["block_text"] + "\n\n" + context

#         # 6. بناء البرومبت — السؤال الأصلي يُمرَّر للـ LLM، لا المُثرى
#         system = _fill_user_vars(SYSTEM_PROMPT_GENERAL, info, context)

#         # 7. استدعاء Claude بالسؤال الأصلي + تاريخ المحادثة
#         answer = _call_claude_with_history(system, question, history)

#         return {
#             "answer": answer,
#             "sources": chunks,
#             "num_sources": len(chunks),
#             "mode": "general",
#         }

#     except Exception as e:
#         return {
#             "answer": f"حدث خطأ أثناء معالجة سؤالك: {str(e)}",
#             "sources": [],
#             "num_sources": 0,
#             "mode": "general",
#             "error": str(e),
#         }


# # ============================================================
# # Scenario B — Mode: contract
# # ============================================================
# def ask_about_contract(
#     question: str,
#     contract_data: dict,
#     user_info: dict = None,
#     verifier_report: dict = None,
# ) -> dict:
#     """
#     تحليل عقد جديد مع تقرير المحرّك.

#     Args:
#         question: السؤال بالعربيّة (عادةً "حلّل هذا العقد").
#         contract_data: ناتج clause_segmentation_pdf + clause_rag_linker.
#         user_info: بيانات المستخدم الستّ (اختياري).
#         verifier_report: ناتج compliance_verifier.verify_contract() — اختياري.
#                          عند None: تدهور رشيق (القاعدة 20 تتفعّل).

#     Returns:
#         dict موحَّد: answer, sources, num_sources, mode, verifier_used,
#                    [error].
#     """
#     try:
#         # 1. بناء بيانات المستخدم (يدوي + من العقد) — أوّلاً للإثراء
#         info = _build_user_info(user_info, contract_data)

#         # 2. إثراء السؤال بسياق المستخدم قبل الـ retriever
#         enriched_question = _enrich_question_with_context(question, info)

#         # 3. استرجاع RAG
#         chunks = retrieve_chunks(enriched_question)
#         chunks = filter_chunks_by_nationality(chunks, info.get("nationality"))
#         chunks = sort_by_source_priority(chunks) if chunks else []

#         # 4. تركيب السياق الموحَّد
#         combined_context = _build_combined_context(
#             contract_data=contract_data,
#             verifier_report=verifier_report,
#             rag_chunks=chunks,
#         )

#         # 5. بناء البرومبت
#         system = _fill_user_vars(SYSTEM_PROMPT_CONTRACT, info, combined_context)

#         # 6. استدعاء Claude بالسؤال الأصلي
#         answer = _call_claude(system, question)

#         return {
#             "answer": answer,
#             "sources": chunks,
#             "num_sources": len(chunks),
#             "mode": "contract",
#             "verifier_used": bool(verifier_report),
#         }

#     except Exception as e:
#         return {
#             "answer": f"حدث خطأ أثناء معالجة سؤالك: {str(e)}",
#             "sources": [],
#             "num_sources": 0,
#             "mode": "contract",
#             "verifier_used": False,
#             "error": str(e),
#         }


# # ============================================================
# # Scenario C — Mode: contract_followup
# # ============================================================
# def ask_contract_followup(
#     question: str,
#     contract_data: dict,
#     verifier_report: dict,
#     clause_focus: str = None,
#     user_info: dict = None,
#     history: list = None,
# ) -> dict:
#     """
#     سؤال متابعة على عقد سبق رفعه. يُعاد استخدام verifier_report المحفوظ
#     دون إعادة استدعاء المحرّك.

#     Args:
#         question: السؤال بالعربيّة.
#         contract_data: العقد المحفوظ من الجلسة.
#         verifier_report: تقرير المحرّك المحفوظ من الجلسة.
#         clause_focus: اسم/رقم البند المُسأَل عنه (اختياري).
#                       عند توفّره: تتفعّل القاعدة 21 (التركيز).
#         user_info: بيانات المستخدم الستّ (اختياري).

#     Returns:
#         dict موحَّد: answer, sources, num_sources, mode, verifier_reused,
#                    clause_focus, [error].
#     """
#     try:
#         # 1. بناء بيانات المستخدم — أوّلاً للإثراء
#         info = _build_user_info(user_info, contract_data)

#         # 2a. إعادة صياغة السؤال إن كان متابعة قصيرة (heuristic + LLM)
#         standalone_question = _rewrite_query_with_history(question, history)

#         # 2b. إثراء سؤال المتابعة بسياق المستخدم
#         enriched_question = _enrich_question_with_context(standalone_question, info)

#         # 3. استرجاع RAG لسؤال المتابعة
#         chunks = retrieve_chunks(enriched_question)
#         chunks = filter_chunks_by_nationality(chunks, info.get("nationality"))
#         chunks = sort_by_source_priority(chunks) if chunks else []

#         # 4. تركيب السياق مع clause_focus
#         combined_context = _build_combined_context(
#             contract_data=contract_data,
#             verifier_report=verifier_report,
#             rag_chunks=chunks,
#             clause_focus=clause_focus,
#         )

#         # 5. بناء البرومبت (نفس برومبت العقد)
#         system = _fill_user_vars(SYSTEM_PROMPT_CONTRACT, info, combined_context)

#         # 6. استدعاء Claude بالسؤال الأصلي + تاريخ المحادثة
#         answer = _call_claude_with_history(system, question, history)

#         return {
#             "answer": answer,
#             "sources": chunks,
#             "num_sources": len(chunks),
#             "mode": "contract_followup",
#             "verifier_reused": bool(verifier_report),
#             "clause_focus": clause_focus,
#         }

#     except Exception as e:
#         return {
#             "answer": f"حدث خطأ أثناء معالجة سؤالك: {str(e)}",
#             "sources": [],
#             "num_sources": 0,
#             "mode": "contract_followup",
#             "verifier_reused": False,
#             "clause_focus": clause_focus,
#             "error": str(e),
#         }




"""
pipeline.py
Mode-aware RAG pipeline for Claude (Anthropic).

ثلاثة أوضاع للاستدعاء:
  - Scenario A — General:           ask_legal_question()
                                    سؤال قانوني عامّ، لا عقد، لا محرّك.
  - Scenario B — Contract:          ask_about_contract()
                                    تحليل عقد جديد مع تقرير المحرّك.
  - Scenario C — Contract Followup: ask_contract_followup()
                                    سؤال متابعة على عقد سبق رفعه؛ يُعاد
                                    استخدام تقرير المحرّك دون إعادة استدعائه.

البرومبتات:
  - Scenario A          → SYSTEM_PROMPT_GENERAL  (نظيف من قواعد العقود)
  - Scenarios B & C     → SYSTEM_PROMPT_CONTRACT (قواعد العقود + المحرّك)

المبادئ التصميمية:
  - تدهور رشيق: فشل المحرّك (verifier_report=None) لا يكسر التحليل،
    ينتقل للقاعدة 20 (لغة حذرة).
  - حماية التوقيعات القديمة: verifier_report آخر معامل في
    ask_about_contract — أيّ استدعاء قديم بدون keyword يعمل كما هو.
  - logging إنتاجي: كل قيمة مُرجَعة تحوي حقل mode + (عند الفشل) error.
"""

from anthropic import Anthropic
from src.config import ANTHROPIC_API_KEY, CLAUDE_MODEL
from src.rag.retriever import retrieve_chunks
from src.prompts.system_prompt_general import SYSTEM_PROMPT_GENERAL
from src.prompts.system_prompt_contract import SYSTEM_PROMPT_CONTRACT
from verifier_formatter import format_verifier_report
from src.calc.eos_calculator import try_compute_eos

client = Anthropic(api_key=ANTHROPIC_API_KEY)


# ============================================================
# الثوابت — لم تتغيّر عن النسخة القديمة
# ============================================================
DOC_TYPE_PRIORITY = {
    "نظام العمل": 1,
    "labor_law": 1,
    "اللائحة التنفيذية": 2,
    "executive_regulations": 2,
    "ملحق": 3,
    "appendix": 3,
}

# ============================================================
# مواد الباب الثالث (توظيف غير السعوديين) — لا تنطبق على السعوديين
# تُستخدم في filter_chunks_by_nationality لمنع الاستشهاد بها
# في إجابات المستخدمين السعوديين أو غير محدّدي الجنسيّة.
# مرجع قانوني: نظام العمل السعودي، الباب الثالث، المواد 32-41.
# ============================================================
NON_SAUDI_ONLY_ARTICLES = frozenset({
    "LL_32", "LL_33", "LL_34", "LL_35", "LL_36",
    "LL_37", "LL_38", "LL_39", "LL_40", "LL_41",
})


# ============================================================
# دوالّ الترتيب والتنسيق — لم تتغيّر عن النسخة القديمة
# ============================================================
def sort_by_source_priority(chunks: list) -> list:
    """Sort chunks: نظام العمل first, then اللائحة, then ملحق."""
    def get_priority(chunk):
        doc_type = chunk.get("doc_type", "").lower()
        for key, priority in DOC_TYPE_PRIORITY.items():
            if key in doc_type or doc_type in key:
                return priority
        return 4

    return sorted(chunks, key=lambda c: (get_priority(c), -c.get("similarity", 0)))


def format_context(chunks: list) -> str:
    """Format retrieved chunks as context for the prompt."""
    context_parts = []
    for i, chunk in enumerate(chunks, 1):
        article = chunk.get("article_number_display", "")
        article_name = chunk.get("article_name", "")
        doc_type = chunk.get("doc_type", "")
        text = chunk.get("embedding_text", "")
        similarity = chunk.get("similarity", 0)
        part = (
            f"--- المصدر {i} (تطابق: {similarity:.2f}) ---\n"
            f"المادة: {article}\n"
            f"عنوان المادة: {article_name}\n"
            f"المصدر: {doc_type}\n"
            f"النص:\n{text}"
        )
        context_parts.append(part)
    return "\n\n".join(context_parts)


def format_contract_context(contract_data: dict) -> str:
    """تحويل نتائج تحليل العقد إلى نص سياق مقروء للـ system prompt."""
    clauses = contract_data.get("clauses", [])
    metadata = contract_data.get("contract_metadata", {})

    lines = []
    lines.append("═══ سياق عقد المستخدم ═══")
    lines.append(f"اسم العامل: {metadata.get('employee_name', 'غير محدد')}")
    lines.append(f"صاحب العمل: {metadata.get('employer_name', 'غير محدد')}")
    lines.append(f"رقم العقد: {metadata.get('contract_id', 'غير محدد')}")
    lines.append(f"تاريخ بداية العقد: {metadata.get('start_date', 'غير محدد')}")
    lines.append(f"نوع العقد: {metadata.get('contract_type', 'غير محدد')}")
    lines.append("")
    lines.append("بنود العقد المستخرجة:")

    for clause in clauses:
        if clause.get("skipped"):
            continue

        num = clause.get("clause_number", "")
        title = clause.get("clause_title", "")
        text = clause.get("clause_text", "")
        articles = clause.get("related_articles", [])

        lines.append(f"\nالبند {num} — {title}:")
        lines.append(f"  نص البند: {text}")

        if articles:
            best = articles[0]
            lines.append(
                f"  المادة المرجعية: {best.get('article_number', '')} "
                f"({best.get('doc_type', '')}) — "
                f"نوع الربط: {best.get('match_type', '')}"
            )
            if best.get("text_preview"):
                lines.append(f"  نص المادة: {best.get('text_preview', '')}")

    return "\n".join(lines)


def extract_user_info_from_contract(contract_data: dict) -> dict:
    """
    استخراج بيانات المستخدم تلقائياً من بيانات العقد المحلّل.
    يُستخدم كبديل عن الإدخال اليدوي عند توفر العقد.
    """
    metadata = contract_data.get("contract_metadata", {})
    clauses = contract_data.get("clauses", [])

    extracted = {
        "gender": metadata.get("gender", "غير محدد"),
        "role": metadata.get("job_title", "غير محدد"),
        "nationality": metadata.get("nationality", "غير محدد"),
        "sector": metadata.get("sector", "خاص"),
        "contract_type": metadata.get("contract_type", "غير محدد"),
        "service_duration": str(metadata.get("service_years", "غير محدد")),
    }

    all_text = " ".join(c.get("clause_text", "") for c in clauses)

    if extracted["contract_type"] == "غير محدد":
        if "محدد المدة" in all_text:
            extracted["contract_type"] = "محدد المدة"
        elif "غير محدد المدة" in all_text:
            extracted["contract_type"] = "غير محدد المدة"

    return extracted


# ============================================================
# دوالّ مساعدة جديدة — لتقليل التكرار بين الدوالّ الثلاث
# ============================================================

# ─── إثراء السؤال للـ retriever (نظام قابل للتوسعة) ───
# يعمل على مبدأ: لكل متغيّر تخصيص، قائمة "إثراءات" مرتبطة بـ keyword guards.
# الـ keyword guard يمنع الإثراء غير الموجَّه (مثلاً لا نُضيف "تشغيل النساء"
# لسؤال "ما حدّ ساعات العمل؟" حتّى لو كان المستخدم أنثى — السؤال محايد).
#
# مبدأ تصميم المصطلحات:
#   - تُؤخذ المصطلحات حرفيّاً من نصوص المواد المستهدَفة (لا اشتقاق دلالي).
#   - هذا يضمن مطابقة embeddings قويّة بين السؤال المُثرى والـ chunks.
#   - مثال: "تحوّل العقد إلى غير محدد المدة" أقوى دلاليّاً من "تجديد".
#
# الإضافة المستقبليّة لمتغيّر جديد = إضافة صفّ في القاموس فقط.
ENRICHMENT_RULES = {
    "contract_type": {
        # العقد محدد المدة → استهداف المواد 55 (التجديد + التحوّل) و 77 و 84
        "محدد المدة": [
            "العقد محدد المدة",
            "تحول العقد إلى غير محدد المدة",      # نصّ المادة 55
            "تجدد العقد لمدة مماثلة",              # نصّ المادة 55
            "أجر المدة الباقية من العقد",          # نصّ المادة 77
            "مكافأة نهاية الخدمة",                  # المادة 84
            "نصف أجر عن كل سنة",                   # نصّ المادة 84
        ],
        "محددة المدة": [
            "العقد محدد المدة",
            "تحول العقد إلى غير محدد المدة",
            "تجدد العقد لمدة مماثلة",
            "أجر المدة الباقية من العقد",
            "مكافأة نهاية الخدمة",
            "نصف أجر عن كل سنة",
        ],
        # العقد غير محدد المدة → استهداف المواد 75 (الإشعار) و 77 و 84
        "غير محدد المدة": [
            "العقد غير محدد المدة",
            "إشعار الطرف الآخر",                    # نصّ المادة 75
            "ستين يوماً قبل الإنهاء",                # نصّ المادة 75
            "إنهاء العقد لسبب غير مشروع",          # نصّ المادة 77
            "مكافأة نهاية الخدمة",                  # المادة 84
        ],
        "غير محددة المدة": [
            "العقد غير محدد المدة",
            "إشعار الطرف الآخر",
            "ستين يوماً قبل الإنهاء",
            "إنهاء العقد لسبب غير مشروع",
            "مكافأة نهاية الخدمة",
        ],
    },
    "nationality": {
        # غير سعودي → استهداف المادة 37 + أحكام الاستقدام
        "_default_non_saudi": [
            "عقد العامل غير السعودي محدد المدة",   # نصّ المادة 37
            "استقدام العمالة الوافدة",
            "نقل خدمات العامل غير السعودي",
        ],
    },
    "sector": {
        "منزلي": [
            "نظام العمالة المنزلية",
            "العامل المنزلي",
            "ملحق العمالة المنزلية",
        ],
        "منزلية": [
            "نظام العمالة المنزلية",
            "العامل المنزلي",
            "ملحق العمالة المنزلية",
        ],
        "حكومي": [
            "نظام الخدمة المدنية",
            "الموظف الحكومي",
        ],
        # القطاع الخاص = الافتراضي، لا يحتاج إثراء
        # القطاع غير الربحي = يخضع لنظام العمل مثل الخاص، لا يحتاج إثراء
    },
    "gender": {
        # محروسة بكلمات مفتاحيّة في السؤال — راجع _FEMALE_RELEVANT_KEYWORDS
        # المصطلحات مأخوذة من نصوص الباب التاسع
        "أنثى": [
            "تشغيل النساء",                         # عنوان الباب التاسع
            "إجازة الوضع",                          # المادة 151
            "ساعة الرضاعة",                         # المادة 152
            "حظر تشغيل المرأة",                     # المادة 149
        ],
    },
    "service_duration": {
        # محروس بـ _LONG_SERVICE_KEYWORDS + _is_long_service
        # المصطلحات من نصّ المادة 84 الحرفي
        "_long_service": [
            "مكافأة نهاية الخدمة",
            "نصف أجر عن كل سنة من السنوات الخمس الأولى",
            "أجر شهر عن كل سنة من السنوات التالية",
        ],
    },
    "role": {
        # لا إثراء افتراضي — الدور يؤثّر على الصياغة لا على المواد
    },
    "topic": {
        # موضوع ساعات العمل: يحقن مواد الباب السادس (LL_98-LL_106)
        "_working_hours": [
            "ساعات العمل اليومية المادة 98",
            "الحد الأقصى لساعات العمل في اليوم",
            "ساعات العمل الفعلية",
        ],
        # موضوع الخصم من الأجر: يستهدف LL_92, LL_93, LL_69 — لا LL_88
        # مُضاف 2026-05-24 لمعالجة Q28 (الاستشهاد بـ LL_88 بدل LL_92/93)
        "_wage_deduction": [
            "حماية الأجر",
            "حدود الحسم من الأجر",
            "النصف من الأجر",
            "اقتطاع من الأجر",
            "الجزاءات على العامل",
            "الخصم بسبب الغياب",
        ],
        # موضوع الفصل أثناء الحمل/الأمومة: يستهدف LL_155 (الحماية) + LL_151
        # مُضاف 2026-05-24 لمعالجة Q35 (LL_155 لم يُسترجَع)
        "_pregnancy_firing": [
            "فصل العاملة أثناء حملها",
            "الفصل أثناء إجازة الوضع",
            "حماية المرأة الحامل من الفصل",
            "إجازة الوضع",
            "حظر إنذار العاملة بالفصل",
        ],
    },
}

# كلمات تدلّ على أنّ السؤال يخصّ النساء (للحراسة)
_FEMALE_RELEVANT_KEYWORDS = (
    "إجازة", "أمومة", "حمل", "وضع", "رضاعة", "ساعات",
    "العمل ليلاً", "حضانة", "اختلاط", "مكان عمل",
)

# كلمات تدلّ على أنّ السؤال يخصّ مكافأة نهاية الخدمة / مدّة الخدمة
_LONG_SERVICE_KEYWORDS = (
    "مكافأة", "نهاية الخدمة", "تعويض", "استحقاق",
    "إنهاء العقد", "انتهاء العقد", "حقوقي",
)
# كلمات تدلّ على أنّ السؤال يخصّ ساعات العمل اليومية
# مُضافة 2026-05-01 لمعالجة ثغرة (ز): الـ retriever يفوّت LL_98-LL_106
_WORKING_HOURS_KEYWORDS = (
    "ساعة العمل", "ساعات العمل", "كم ساعة",
    "الدوام اليومي", "ساعات الدوام",
)

# كلمات تدلّ على سؤال عن الخصم من الراتب — مُضاف 2026-05-24
_DEDUCTION_KEYWORDS = (
    "خصم", "خصموا", "اقتطاع", "حسم",
    "نقص من راتبي", "خصم من الراتب", "حسم من الأجر",
)

# كلمات تدلّ على الحمل/الأمومة — مُضاف 2026-05-24
_PREGNANCY_KEYWORDS = (
    "حامل", "حملي", "أمومة", "إجازة الوضع",
    "إجازة وضع", "وضعي",
)

# كلمات تدلّ على الفصل — مُضاف 2026-05-24
_FIRING_KEYWORDS = (
    "فصل", "فصلت", "فصلوا", "تم فصلي",
    "إنهاء عقد", "تم إنهاء", "أنهى صاحب العمل",
)


def _is_long_service(service_duration: str) -> bool:
    """يحدّد إن كانت مدّة الخدمة 'طويلة' (>= 5 سنوات) لتفعيل إثراء المكافأة."""
    if not service_duration or service_duration == "غير محدد":
        return False
    # نبحث عن أرقام في النصّ
    import re
    nums = re.findall(r"\d+", service_duration)
    if not nums:
        return False
    try:
        years = int(nums[0])
        return years >= 5
    except ValueError:
        return False


def _is_non_saudi(nationality: str) -> bool:
    """يحدّد إن كانت الجنسيّة غير سعوديّة."""
    if not nationality or nationality == "غير محدد":
        return False
    saudi_terms = ("سعودي", "سعودية", "سعوديّ", "سعوديّة")
    return nationality.strip() not in saudi_terms


def filter_chunks_by_nationality(chunks: list, nationality: str) -> list:
    """
    يُزيل مواد الباب الثالث (LL_32 إلى LL_41 — توظيف غير السعوديين)
    من الـ chunks إن كان المستخدم سعوديّاً أو جنسيّته غير محدّدة.

    منطق الفلترة:
        - سُعوديّ → فلتر (المواد لا تنطبق قانونيّاً)
        - غير محدّد / None → فلتر (احتياط: تجنّب الاستشهاد بمادّة قد لا تنطبق)
        - غير سُعوديّ → مرّر (المواد تنطبق قانونيّاً)

    Args:
        chunks: قائمة chunks مُستَرجَعة من retriever (كلّ chunk يحوي 'chunk_id').
        nationality: قيمة الجنسيّة من user_info.

    Returns:
        قائمة chunks مُفلتَرة (أو نفس القائمة إن كان المستخدم غير سعوديّ).
    """
    if _is_non_saudi(nationality):
        return chunks
    return [c for c in chunks if c.get("chunk_id") not in NON_SAUDI_ONLY_ARTICLES]


def _enrich_question_with_context(question: str, user_info: dict = None) -> str:
    """
    إثراء السؤال بمصطلحات من user_info قبل إرساله للـ retriever.

    الغرض: جعل الـ embeddings تجلب مواد ذات صلة بالسياق الشخصي
           (نوع العقد، الجنسيّة، الجنس، إلخ) لا مواد عامّة فقط.

    لا يلمس retriever.py — يعمل في pipeline.py قبل الاستدعاء.

    البنية: قاموس قواعد قابل للتوسعة (ENRICHMENT_RULES). إضافة قاعدة
    جديدة لا تحتاج تعديل المنطق، فقط إضافة صفّ في القاموس.

    الحراسات: بعض الإثراءات لا تُفعَّل إلا إن كان السؤال متعلّقاً
    بمجالها (مثلاً إثراء "تشغيل النساء" لا يحدث لسؤال محايد).

    Args:
        question: السؤال الأصلي.
        user_info: dict ببيانات المستخدم الستّ.

    Returns:
        str: السؤال المُثرى للـ retriever (الأصلي يُمرَّر للـ LLM).
    """
    additions = []

    # topic.working_hours: لا يعتمد على user_info - يعمل أولاً
    # مضاف 2026-05-01 لمعالجة ثغرة (z): retriever يفوت LL_98-LL_106
    if any(kw in question for kw in _WORKING_HOURS_KEYWORDS):
        additions.extend(ENRICHMENT_RULES["topic"]["_working_hours"])

# topic.wage_deduction: مُضاف 2026-05-24 لمعالجة Q28
    if any(kw in question for kw in _DEDUCTION_KEYWORDS):
        additions.extend(ENRICHMENT_RULES["topic"]["_wage_deduction"])

    # topic.pregnancy_firing: مُضاف 2026-05-24 لمعالجة Q35
    # شرط مركّب: الحمل/الأمومة + الفصل معاً
    if any(kw in question for kw in _PREGNANCY_KEYWORDS) and \
       any(kw in question for kw in _FIRING_KEYWORDS):
        additions.extend(ENRICHMENT_RULES["topic"]["_pregnancy_firing"])

    # القواعد التالية تعتمد على user_info
    if not user_info:
        if additions:
            return question + " " + " ".join(additions)
        return question

    # contract_type: مباشر، بدون حراسة
    ct = user_info.get("contract_type", "")
    if ct in ENRICHMENT_RULES["contract_type"]:
        additions.extend(ENRICHMENT_RULES["contract_type"][ct])

    # nationality: حراسة بـ _is_non_saudi
    nat = user_info.get("nationality", "")
    if _is_non_saudi(nat):
        additions.extend(ENRICHMENT_RULES["nationality"]["_default_non_saudi"])

    # sector: مباشر
    sec = user_info.get("sector", "")
    if sec in ENRICHMENT_RULES["sector"]:
        additions.extend(ENRICHMENT_RULES["sector"][sec])

    # gender: محروس بكلمات السؤال
    gen = user_info.get("gender", "")
    if gen == "أنثى":
        if any(kw in question for kw in _FEMALE_RELEVANT_KEYWORDS):
            additions.extend(ENRICHMENT_RULES["gender"]["أنثى"])

    # service_duration: محروس بكلمات السؤال + شرط الخدمة الطويلة
    sd = user_info.get("service_duration", "")
    if _is_long_service(sd):
        if any(kw in question for kw in _LONG_SERVICE_KEYWORDS):
            additions.extend(ENRICHMENT_RULES["service_duration"]["_long_service"])

    # تجنّب التكرار + الحفاظ على الترتيب
    seen = set()
    unique_additions = []
    for a in additions:
        if a not in seen:
            seen.add(a)
            unique_additions.append(a)

    if unique_additions:
        return question + " " + " ".join(unique_additions)
    return question


def _build_user_info(user_info: dict = None, contract_data: dict = None) -> dict:
    """
    دمج بيانات المستخدم اليدوية مع المستخرَجة من العقد.
    العقد يُقدَّم على الإدخال اليدوي عند توفّر القيمة.
    """
    info = dict(user_info) if user_info else {}

    if contract_data:
        auto_info = extract_user_info_from_contract(contract_data)
        for key, value in auto_info.items():
            if value != "غير محدد" and (
                key not in info or info[key] == "غير محدد"
            ):
                info[key] = value

    return info


def _fill_user_vars(prompt_template: str, info: dict, context: str) -> str:
    """تعبئة متغيّرات البرومبت الستّ + السياق."""
    return prompt_template.format(
        gender=info.get("gender", "غير محدد"),
        user_role=info.get("role", "غير محدد"),
        nationality=info.get("nationality", "غير محدد"),
        sector=info.get("sector", "غير محدد"),
        contract_type=info.get("contract_type", "غير محدد"),
        service_duration=info.get("service_duration", "غير محدد"),
        context=context,
    )


def _extract_text(response) -> str:
    """يستخرج النص الفعلي من response.content بغض النظر عن ترتيب الـ blocks.
    Claude Sonnet 5 يرجّع ThinkingBlock (تفكير داخلي) قبل TextBlock أحياناً
    بسبب Extended Thinking التلقائي — content[0] لم يعد يضمن أنه نص.
    """
    for block in response.content:
        if getattr(block, "type", None) == "text":
            return block.text
    return ""


def _call_claude(system: str, question: str) -> str:
    """استدعاء موحَّد لـ Claude API."""
    response = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=2000,
        system=system,
        messages=[{"role": "user", "content": question}],
    )
    return _extract_text(response)

def _rewrite_query_with_history(question: str, history: list = None) -> str:
    """
    إعادة صياغة السؤال إلى صيغة مستقلّة باستخدام تاريخ المحادثة.
    يُستخدم لإصلاح أسئلة المتابعة القصيرة (مثل "نعم"، "أعطني المزيد")
    قبل إرسالها للـ retriever.

    إذا كان السؤال طويلاً ومستقلاً (>4 كلمات)، يُرجع كما هو دون استدعاء LLM.
    """
    # لا حاجة لإعادة الصياغة إن لم يوجد تاريخ
    if not history or len(history) == 0:
        return question

    # heuristic: السؤال الطويل (>4 كلمات) عادةً مستقلّ
    if len(question.split()) > 4:
        return question

    # بناء نصّ المحادثة السابقة (آخر 6 رسائل)
    history_text = "\n".join(
        f"{'المستخدم' if msg.get('role') == 'user' else 'المساعد'}: {str(msg.get('content', ''))[:300]}"
        for msg in history[-6:]
    )

    rewrite_prompt = (
        "أعد صياغة السؤال التالي ليصبح سؤالاً مستقلاً مكتملاً، "
        "باستخدام السياق من المحادثة السابقة. "
        "أعد السؤال المُعاد صياغته فقط، بدون شرح أو مقدمة.\n\n"
        f"المحادثة السابقة:\n{history_text}\n\n"
        f"السؤال الحالي: {question}\n\n"
        "السؤال المستقلّ:"
    )

    try:
        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=200,
            messages=[{"role": "user", "content": rewrite_prompt}],
        )
        rewritten = _extract_text(response).strip()
        # تنظيف: إن كان النصّ المُعاد قصيراً جداً، نعود للأصلي
        if rewritten and len(rewritten.split()) >= len(question.split()):
            return rewritten
        return question
    except Exception:
        # تدهور رشيق: عند فشل LLM، نعود للسؤال الأصلي
        return question


def _call_claude_with_history(
    system: str,
    question: str,
    history: list = None,
) -> str:
    """
    استدعاء Claude API مع تاريخ المحادثة (إن وُجد).

    Args:
        system: System prompt.
        question: السؤال الحالي.
        history: قائمة الرسائل السابقة (بصيغة [{role, content}, ...]).
                 آخر 6 رسائل كحدّ أقصى تُؤخذ تلقائياً.
    """
    messages = []

    # إضافة آخر 6 رسائل من التاريخ
    if history:
        for msg in history[-6:]:
            role = msg.get("role")
            content = str(msg.get("content", ""))
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content})

    # إضافة السؤال الحالي في النهاية
    messages.append({"role": "user", "content": question})

    response = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=2000,
        system=system,
        messages=messages,
    )
    return _extract_text(response)


def _build_combined_context(
    contract_data: dict,
    verifier_report: dict = None,
    rag_chunks: list = None,
    clause_focus: str = None,
) -> str:
    """
    تركيب السياق الموحَّد للوضع العقدي (Scenarios B و C).

    الترتيب:
        [1] السياق العقدي
        [2] VERIFIER_REPORT (إن توفّر — تدهور رشيق)
        [3] البند المُسأَل عنه clause_focus (السيناريو C فقط)
        [4] المواد القانونيّة ذات الصلة (RAG)
    """
    parts = []

    # [1] السياق العقدي
    parts.append(format_contract_context(contract_data))

    # [2] VERIFIER_REPORT — تدهور رشيق إن لم يتوفّر
    verifier_text = format_verifier_report(verifier_report) if verifier_report else ""
    if verifier_text:
        parts.append(verifier_text)

    # [3] clause_focus (السيناريو C)
    if clause_focus:
        parts.append(
            f"═══ البند المُسأَل عنه (clause_focus) ═══\n"
            f"البند: {clause_focus}\n"
            f"(تطبّق القاعدة 21 — التركيز على هذا البند تحديداً)"
        )

    # [4] RAG
    if rag_chunks:
        rag_text = format_context(rag_chunks)
        parts.append("═══ المواد القانونية ذات الصلة ═══\n" + rag_text)
    else:
        parts.append("═══ المواد القانونية ذات الصلة ═══\nلا توجد مواد مسترجعة.")

    return "\n\n".join(parts)


# ============================================================
# Scenario A — Mode: general
# ============================================================
def ask_legal_question(
    question: str,
    user_info: dict = None,
    history: list = None,
) -> dict:
    """
    سؤال قانوني عامّ — لا عقد، لا محرّك.

    Args:
        question: السؤال بالعربيّة.
        user_info: بيانات المستخدم الستّ (اختياري).

    Returns:
        dict موحَّد: answer, sources, num_sources, mode, [error].
    """
    try:
        # 1. بناء بيانات المستخدم أوّلاً (لإمكانيّة استخدامها في الإثراء)
        info = _build_user_info(user_info)

        # 2a. إعادة صياغة السؤال إن كان متابعة قصيرة (heuristic + LLM)
        standalone_question = _rewrite_query_with_history(question, history)

        # 2b. إثراء السؤال (المُعاد صياغته) بسياق المستخدم قبل الـ retriever
        enriched_question = _enrich_question_with_context(standalone_question, info)

        # 3. استرجاع
        chunks = retrieve_chunks(enriched_question)

        if not chunks:
            return {
                "answer": "لم أجد مواد قانونية مرتبطة بسؤالك. يرجى إعادة صياغة السؤال.",
                "sources": [],
                "num_sources": 0,
                "mode": "general",
            }

        # 3.5 فلترة المادة 37 (الباب الثالث) إذا كان المستخدم سعوديّاً أو غير محدّد
        # — يمنع الاستشهاد بمواد توظيف غير السعوديين في إجاباتهم.
        chunks = filter_chunks_by_nationality(chunks, info.get("nationality"))

        # 3.6 فحص احتياطيّ: إن أزالت الفلترة كلّ النتائج (حالة نادرة جدّاً —
        # كلّ chunks المُسترجَعة كانت من الباب الثالث ولمستخدم سعوديّ)،
        # نُرجع رسالة واضحة بدل المتابعة بسياق فارغ.
        if not chunks:
            return {
                "answer": "لم أجد مواد قانونية مرتبطة بسؤالك. يرجى إعادة صياغة السؤال.",
                "sources": [],
                "num_sources": 0,
                "mode": "general",
            }

        # 4. ترتيب
        chunks = sort_by_source_priority(chunks)

        # 5. سياق
        context = format_context(chunks)

        # 5.5 حقن محرّك EOS الحتمي — مُضاف 2026-05-24
        # يفحص هل السؤال عن مكافأة نهاية الخدمة، وإن كان، يحقن الحساب
        # الصحيح في السياق ليمنع الهلوسة الحسابيّة (Q9 + Q16).
        eos_result = try_compute_eos(question, info)
        if eos_result["computed"]:
            context = eos_result["block_text"] + "\n\n" + context

        # 6. بناء البرومبت — السؤال الأصلي يُمرَّر للـ LLM، لا المُثرى
        system = _fill_user_vars(SYSTEM_PROMPT_GENERAL, info, context)

        # 7. استدعاء Claude بالسؤال الأصلي + تاريخ المحادثة
        answer = _call_claude_with_history(system, question, history)

        return {
            "answer": answer,
            "sources": chunks,
            "num_sources": len(chunks),
            "mode": "general",
        }

    except Exception as e:
        return {
            "answer": f"حدث خطأ أثناء معالجة سؤالك: {str(e)}",
            "sources": [],
            "num_sources": 0,
            "mode": "general",
            "error": str(e),
        }


# ============================================================
# Scenario B — Mode: contract
# ============================================================
def ask_about_contract(
    question: str,
    contract_data: dict,
    user_info: dict = None,
    verifier_report: dict = None,
) -> dict:
    """
    تحليل عقد جديد مع تقرير المحرّك.

    Args:
        question: السؤال بالعربيّة (عادةً "حلّل هذا العقد").
        contract_data: ناتج clause_segmentation_pdf + clause_rag_linker.
        user_info: بيانات المستخدم الستّ (اختياري).
        verifier_report: ناتج compliance_verifier.verify_contract() — اختياري.
                         عند None: تدهور رشيق (القاعدة 20 تتفعّل).

    Returns:
        dict موحَّد: answer, sources, num_sources, mode, verifier_used,
                   [error].
    """
    try:
        # 1. بناء بيانات المستخدم (يدوي + من العقد) — أوّلاً للإثراء
        info = _build_user_info(user_info, contract_data)

        # 2. إثراء السؤال بسياق المستخدم قبل الـ retriever
        enriched_question = _enrich_question_with_context(question, info)

        # 3. استرجاع RAG
        chunks = retrieve_chunks(enriched_question)
        chunks = filter_chunks_by_nationality(chunks, info.get("nationality"))
        chunks = sort_by_source_priority(chunks) if chunks else []

        # 4. تركيب السياق الموحَّد
        combined_context = _build_combined_context(
            contract_data=contract_data,
            verifier_report=verifier_report,
            rag_chunks=chunks,
        )

        # 5. بناء البرومبت
        system = _fill_user_vars(SYSTEM_PROMPT_CONTRACT, info, combined_context)

        # 6. استدعاء Claude بالسؤال الأصلي
        answer = _call_claude(system, question)

        return {
            "answer": answer,
            "sources": chunks,
            "num_sources": len(chunks),
            "mode": "contract",
            "verifier_used": bool(verifier_report),
        }

    except Exception as e:
        return {
            "answer": f"حدث خطأ أثناء معالجة سؤالك: {str(e)}",
            "sources": [],
            "num_sources": 0,
            "mode": "contract",
            "verifier_used": False,
            "error": str(e),
        }


# ============================================================
# Scenario C — Mode: contract_followup
# ============================================================
def ask_contract_followup(
    question: str,
    contract_data: dict,
    verifier_report: dict,
    clause_focus: str = None,
    user_info: dict = None,
    history: list = None,
) -> dict:
    """
    سؤال متابعة على عقد سبق رفعه. يُعاد استخدام verifier_report المحفوظ
    دون إعادة استدعاء المحرّك.

    Args:
        question: السؤال بالعربيّة.
        contract_data: العقد المحفوظ من الجلسة.
        verifier_report: تقرير المحرّك المحفوظ من الجلسة.
        clause_focus: اسم/رقم البند المُسأَل عنه (اختياري).
                      عند توفّره: تتفعّل القاعدة 21 (التركيز).
        user_info: بيانات المستخدم الستّ (اختياري).

    Returns:
        dict موحَّد: answer, sources, num_sources, mode, verifier_reused,
                   clause_focus, [error].
    """
    try:
        # 1. بناء بيانات المستخدم — أوّلاً للإثراء
        info = _build_user_info(user_info, contract_data)

        # 2a. إعادة صياغة السؤال إن كان متابعة قصيرة (heuristic + LLM)
        standalone_question = _rewrite_query_with_history(question, history)

        # 2b. إثراء سؤال المتابعة بسياق المستخدم
        enriched_question = _enrich_question_with_context(standalone_question, info)

        # 3. استرجاع RAG لسؤال المتابعة
        chunks = retrieve_chunks(enriched_question)
        chunks = filter_chunks_by_nationality(chunks, info.get("nationality"))
        chunks = sort_by_source_priority(chunks) if chunks else []

        # 4. تركيب السياق مع clause_focus
        combined_context = _build_combined_context(
            contract_data=contract_data,
            verifier_report=verifier_report,
            rag_chunks=chunks,
            clause_focus=clause_focus,
        )

        # 5. بناء البرومبت (نفس برومبت العقد)
        system = _fill_user_vars(SYSTEM_PROMPT_CONTRACT, info, combined_context)

        # 6. استدعاء Claude بالسؤال الأصلي + تاريخ المحادثة
        answer = _call_claude_with_history(system, question, history)

        return {
            "answer": answer,
            "sources": chunks,
            "num_sources": len(chunks),
            "mode": "contract_followup",
            "verifier_reused": bool(verifier_report),
            "clause_focus": clause_focus,
        }

    except Exception as e:
        return {
            "answer": f"حدث خطأ أثناء معالجة سؤالك: {str(e)}",
            "sources": [],
            "num_sources": 0,
            "mode": "contract_followup",
            "verifier_reused": False,
            "clause_focus": clause_focus,
            "error": str(e),
        }