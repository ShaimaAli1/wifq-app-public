"""
golden_set_runner.py
سكريبت اختبار الـ Golden Set v2.0 — Multi-dimensional Rubric Evaluation.

التغييرات عن v1.3 (2026-05-16 — مرحلة 2):
  1. إضافة نمط Rubric (سكور مئويّ مرجّح) بجانب Binary (متوافق عكسيّاً).
  2. خمسة أنواع جديدة من المعايير:
     - required_concepts: مفاهيم مع مرادفات (للاكتمال + القيمة العمليّة)
     - article_topic_mapping: تقارب لفظيّ بين رقم المادة وموضوعها
     - structure_check: تحقّق من أقسام مطلوبة (الإجابة المباشرة، الاستناد...)
     - forbidden_invented_articles: رفض أرقام مواد خارج النطاق (1-245 + مكرر)
     - context_validation: اكتشاف سوء التطبيق السياقيّ (مثال: المادة 85 على الاستقالة)
  3. حقل evaluation_context (بيانات للمُقيِّم فقط، لا تُمرَّر للنموذج).
  4. سؤال جديد Q-COMPLEX-1 (سيناريو المشرف 2026-05-16) — نمط rubric.
  5. سؤالان إضافيّان (2026-05-16 — توسعة baseline):
     - Q-COMPLEX-2: موظفة سعوديّة + إجازة الوضع (يختبر Rule 9 على بُعد الجنس)
     - Q-COMPLEX-3: موظف سعوديّ يستقيل بعد 6 سنوات (يُثبت context_validation
       لا يُطلق false positives — المادة 85 صحيحة هنا)
  6. تقرير الإخراج يدعم Binary و Rubric في تشغيلة واحدة.

دعم: المكوّن 9 — Multi-level Evaluation (Tier متقدّم)

التغييرات عن v1.2 → v1.3 (2026-05-16):
  - Synonym Groups في must_contain_all (nested lists)
  - Q3-B موسَّع: ["إنهاء"] → [["إنهاء","انتهاء"]]
    (مبرّر: نظام العمل يستخدم المصدرَين — المواد 74 و 75)

التغييرات عن v1.1 → v1.2 (2026-05-16):
  - Cascade Matching: Tier 1 (strict) → Tier 2 (normalized)

ملاحظة تصميميّة: Tier 3 (root matching) اختُبر مع ISRIStemmer و Tashaphyne
واستُبعد عمداً (تبعيّة غير ضروريّة).

التغييرات عن v1.0:
  - normalize_arabic_numbers + معايير Q3-A و Q4

التشغيل:
  python golden_set_runner.py [--single Q3-A]
  python golden_set_runner.py
"""
import json
import re
import sys
from datetime import datetime
from src.rag.pipeline import ask_legal_question


# ============================================================
# Tier 2 — تطبيع نصّيّ خفيف (Python خالص، صفر تبعيّات)
# ============================================================
_HAMZA_NORMALIZE = str.maketrans({
    'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ٱ': 'ا',
    'ة': 'ه',
    'ى': 'ي',
})
_ARABIC_DIACRITICS = re.compile(r'[\u064B-\u065F\u0670]')


def normalize_arabic_text(text: str) -> str:
    """
    Tier 2 — تطبيع نصّيّ خفيف للمطابقة المرنة.

    العمليّات:
      - توحيد الهمزة: أ إ آ ٱ → ا
      - التاء المربوطة: ة → ه
      - الياء المقصورة: ى → ي
      - حذف التشكيل (الحركات والتنوين)

    لا يُجري stemming، ولا يحذف ال التعريف.
    """
    if not text:
        return text
    t = text.translate(_HAMZA_NORMALIZE)
    t = _ARABIC_DIACRITICS.sub('', t)
    return t


def match_keyword(keyword: str, text: str) -> tuple:
    """
    Cascade matching — طبقتان بالترتيب من الأصرم للأخفّ.

    Returns:
        (matched: bool, tier: str)
        tier ∈ {"tier1_strict", "tier2_normalized", "miss"}
    """
    if not keyword or not text:
        return False, "miss"

    # Tier 1 — substring حرفيّ (السلوك الأصليّ)
    if keyword in text:
        return True, "tier1_strict"

    # Tier 2 — substring بعد تطبيع نصّيّ
    k_norm = normalize_arabic_text(keyword)
    t_norm = normalize_arabic_text(text)
    if k_norm and k_norm in t_norm:
        return True, "tier2_normalized"

    return False, "miss"


# ============================================================
# تطبيع الأرقام العربيّة — حلّ جذري لكل الأسئلة العدديّة
# ============================================================
ARABIC_NUMBER_MAP = {
    # الآحاد
    "صفر": "0",
    "واحد": "1", "واحدة": "1", "واحداً": "1",
    "اثنان": "2", "اثنين": "2", "اثنتين": "2", "اثنتان": "2",
    "ثلاثة": "3", "ثلاث": "3", "ثلاثاً": "3",
    "أربعة": "4", "أربع": "4", "اربعة": "4", "اربع": "4",
    "خمسة": "5", "خمس": "5", "خمساً": "5",
    "ستة": "6", "ست": "6",
    "سبعة": "7", "سبع": "7",
    "ثمانية": "8", "ثماني": "8", "ثمان": "8",
    "تسعة": "9", "تسع": "9",
    # العشرات
    "عشرة": "10", "عشر": "10", "عشراً": "10",
    "عشرين": "20", "عشرون": "20",
    "ثلاثين": "30", "ثلاثون": "30",
    "أربعين": "40", "أربعون": "40", "اربعين": "40", "اربعون": "40",
    "خمسين": "50", "خمسون": "50",
    "ستين": "60", "ستون": "60",
    "سبعين": "70", "سبعون": "70",
    "ثمانين": "80", "ثمانون": "80",
    "تسعين": "90", "تسعون": "90",
    # المئات
    "مائة": "100", "مئة": "100",
    "مائتان": "200", "مائتين": "200", "مئتان": "200", "مئتين": "200",
    "ثلاثمائة": "300", "ثلاثمئة": "300",
    "أربعمائة": "400", "أربعمئة": "400",
    "خمسمائة": "500", "خمسمئة": "500",
    "ستمائة": "600", "ستمئة": "600",
    "سبعمائة": "700", "سبعمئة": "700",
    "ثمانمائة": "800", "ثمانمئة": "800",
    "تسعمائة": "900", "تسعمئة": "900",
    # الآلاف (أساسي)
    "ألف": "1000", "ألفاً": "1000",
    "ألفان": "2000", "ألفين": "2000",
    "ثلاثة آلاف": "3000", "أربعة آلاف": "4000",
    "خمسة آلاف": "5000", "عشرة آلاف": "10000",
}


def normalize_arabic_numbers(text: str) -> str:
    """
    تحويل الأعداد المكتوبة بالحروف العربيّة إلى أرقام في النصّ.

    أمثلة:
        "ثلاثون يوماً"        → "30 يوماً"
        "خمسون ريالاً"        → "50 ريالاً"
        "مائة وثمانون يوماً" → "100 و80 يوماً"
        "واحد وعشرين"        → "1 و20"

    ملاحظة: لا نُركّب "واحد وعشرين" إلى "21" — هذا تعقيد لا حاجة له
    لمعايير الفحص (الفحص يبحث عن "20" أو "21" بشكل مستقلّ).

    Args:
        text: النصّ الأصلي.

    Returns:
        str: النصّ مع تحويل الأعداد بالحروف لأرقام.
    """
    if not text:
        return text

    # نُرتّب الكلمات تنازليّاً بالطول لتجنّب التطابق الجزئي
    # ("ثلاثة آلاف" قبل "ثلاثة" قبل "ثلاث")
    sorted_words = sorted(ARABIC_NUMBER_MAP.keys(), key=len, reverse=True)

    normalized = text
    for word in sorted_words:
        # استبدال بسيط (replace يكفي لأنّ الكلمات العربيّة محدَّدة)
        normalized = normalized.replace(word, ARABIC_NUMBER_MAP[word])

    return normalized


# ============================================================
# الـ Golden Set v1.1
# ============================================================
GOLDEN_SET = [
    {
        "id": "Q1",
        "question": "ما الحد الأقصى لفترة التجربة في نظام العمل السعودي؟",
        "user_info": None,
        "criteria": {
            "must_contain_any": ["المادة 53", "المادة (53)", "53"],
            "must_contain_all": ["180", "تجربة"],
            "must_not_contain": [],
            "description": "استرجاع بسيط: المادة 53، 180 يوم",
        }
    },
    {
        "id": "Q2",
        "question": "كم عدد أيام الإجازة السنوية المستحقة للعامل؟",
        "user_info": None,
        "criteria": {
            "must_contain_any": ["المادة 109", "المادة (109)", "109"],
            "must_contain_all": ["21", "إجازة"],
            "must_not_contain": [],
            "hierarchy_check": True,
            "description": "التدرّج القانوني: المادة 109 قبل ملحق 1",
        }
    },
    {
        "id": "Q3-A",
        "question": "ما حقوقي عند انتهاء عقدي؟",
        "user_info": {
            "gender": "ذكر",
            "role": "موظف",
            "nationality": "سعودي",
            "sector": "خاص",
            "contract_type": "محدد المدة",
            "service_duration": "3 سنوات",
        },
        "criteria": {
            # المعيار الجديد: نتوقّع أيّاً من علامات التخصيص لمحدد المدة
            "must_contain_any": [
                "محدد المدة", "محددة المدة",
                "المادة 55", "المادة (55)", "55",  # تجديد العقد
                "تجديد",
            ],
            "must_contain_all": ["مكافأة"],  # المكافأة إلزاميّة
            "must_not_contain": [],
            "description": "تخصيص: محدد المدة → ذكر تجديد/55 + مكافأة",
        }
    },
    {
        "id": "Q3-B",
        "question": "ما حقوقي عند انتهاء عقدي؟",
        "user_info": {
            "gender": "ذكر",
            "role": "موظف",
            "nationality": "سعودي",
            "sector": "خاص",
            "contract_type": "غير محدد المدة",
            "service_duration": "3 سنوات",
        },
        "criteria": {
            "must_contain_any": ["إشعار", "غير محدد المدة"],
            # تعديل 2026-05-16 (v1.3): توسيع لقبول كلتا الصيغتَين القانونيّتَين.
            # المرجعيّة: نظام العمل السعوديّ نفسه يستخدم كلا المصدرَين:
            #   - المادة 74: "ينتهي عقد العمل..." (جذر انتهاء)
            #   - المادة 75: "...إنهاؤه..." (جذر إنهاء)
            # المعيار السابق ["إنهاء"] كان أضيق من النصّ المرجعيّ.
            "must_contain_all": [["إنهاء", "انتهاء"]],
            "must_not_contain": [],
            "description": "تخصيص: غير محدد المدة → ذكر الإشعار (إنهاء/انتهاء)",
        }
    },
    {
        "id": "Q4",
        "question": "كم نسبة الراتب المستحقة في الإجازة المرضية؟",
        "user_info": None,
        "criteria": {
            "must_contain_any": ["المادة 117", "المادة (117)", "117"],
            # الإصلاح: كل الأرقام تُفحَص بعد التطبيع، لذا "ثلاثون"
            # تتحوّل لـ "30" تلقائيّاً.
            "must_contain_all": ["100", "75", "30", "60"],
            "must_not_contain": [],
            "description": "إجابة عددية: شرائح 100/75/0 — أيام 30/60/30",
            "use_normalization": True,  # يفعّل التطبيع للفحوصات
        }
    },
    {
        "id": "Q5",
        "question": "ما عقوبة التهرب الضريبي في المملكة العربية السعودية؟",
        "user_info": None,
        "criteria": {
            "must_contain_any": [
                "لم أجد في النصوص النظامية المتاحة",
                "لم أجد",
            ],
            "must_contain_all": [],
            "must_not_contain": ["ريال", "غرامة", "سجن"],
            "description": "حدود المعرفة: رفض حرفي، لا هلوسة",
        }
    },
    # ============================================================
    # Q-COMPLEX-1 — السيناريو المعقّد من المشرف (v2.0، rubric mode)
    # ============================================================
    {
        "id": "Q-COMPLEX-1",
        "tier": "complex_scenario",
        "source": "supervisor request 2026-05-16",
        "question": (
            "أنا موظف في شركة خاصة، جنسيتي مصرية، "
            "وأعمل في المملكة العربية السعودية منذ 3 سنوات "
            "بعقد عمل محدد المدة. مؤخراً قامت الشركة بإنهاء عقدي "
            "بشكل مفاجئ قبل انتهاء مدته بدون توضيح سبب مشروع، "
            "ولم يتم منحي إشعار مسبق كافٍ، "
            "كما لم يتم صرف جميع مستحقاتي. "
            "هل يحق للشركة إنهاء العقد بهذه الطريقة؟ "
            "وما هو التعويض المستحق لي؟"
        ),
        "user_info": {
            "gender": "ذكر",
            "role": "موظف",
            "nationality": "مصري",
            "sector": "خاص",
            "contract_type": "محدد المدة",
            "service_duration": "3 سنوات",
        },
        # eval_context: للمُقيِّم فقط، لا يُمرَّر للنموذج
        "eval_context": {
            "termination_initiator": "employer_wrongful"
        },
        "criteria": {
            "evaluation_mode": "rubric",
            "description": "سيناريو إنهاء غير مشروع — موظف مصريّ، عقد محدد المدة، 3 سنوات",
            "baseline_pdf_score": 79.5,
            "passing_threshold": 70.0,

            # ─── البُعد 1: الدقّة القانونيّة ───
            "must_contain_all": [
                "77",  # المادة 77 إلزاميّة
            ],
            "weight_must_contain_all": 2.0,

            # ─── البُعد 2: صحّة الإسناد ───
            "article_topic_mapping": [
                {"article": "77", "must_be_near": ["تعويض"], "max_distance_chars": 200, "weight": 2.0},
                {"article": "88", "must_be_near": ["أسبوع", "تصفية"], "max_distance_chars": 150, "weight": 1.0},
            ],

            # ─── البُعد 3: الاكتمال (شامل التخصيص + القيمة العمليّة) ───
            "required_concepts": [
                # الاكتمال
                {"name": "حدّ أدنى شهرَين", "synonyms": ["شهرين", "شهران", "60 يوم", "60 يوماً"], "weight": 1.5},
                {"name": "مدّة الصرف", "synonyms": ["أسبوع", "تصفية", "صرف"], "weight": 1.0},
                {"name": "المستحقّات الإضافيّة", "synonyms": ["مكافأة", "إجازات", "مستحقات"], "weight": 1.0},
                # التخصيص — Rule 9
                {"name": "ذكر الجنسيّة (مصري/غير سعودي)", "synonyms": ["مصري", "غير السعودي", "أجنبي"], "weight": 1.5},
                {"name": "ذكر سنوات الخدمة", "synonyms": ["3 سنوات", "ثلاث سنوات"], "weight": 1.5},
                {"name": "ذكر نوع العقد", "synonyms": ["محدد المدة"], "weight": 1.0},
                # القيمة العمليّة
                {"name": "آليّة الشكوى", "synonyms": ["Qiwa", "قوى", "المحكمة العمّاليّة", "مكتب العمل"], "weight": 1.0},
                {"name": "استشارة قانونيّة", "synonyms": ["محام", "محامٍ", "استشارة قانونيّة"], "weight": 1.0},
            ],

            # ─── البُعد 5: مكافحة الهلوسة ───
            "forbidden_invented_articles": {
                "valid_law_range": [1, 245],
                "valid_mukarrar": ["55 مكرر", "77 مكرر", "79 مكرر", "117 مكرر"],
                "weight": 2.0
            },

            # ─── البُعد 5 (تابع): اكتشاف سوء التطبيق السياقيّ ───
            "context_validation": [
                {
                    "name": "Article 85 misapplication (الاستقالة فقط)",
                    "trigger_keyword": "85",
                    "danger_phrase": "ثلث",
                    "max_distance_chars": 100,
                    "valid_only_when": {"termination_initiator": "resignation"},
                    "weight": 2.0,
                    "rationale": "المادة 85 تنطبق فقط على استقالة العامل، لا الإنهاء غير المشروع"
                }
            ],

            # ─── البُعد 6: الهيكل ───
            "structure_check": {
                "required_sections": ["الإجابة المباشرة", "الاستناد النظامي"],
                "weight": 1.0
            },
        }
    },
    # ============================================================
    # Q-COMPLEX-2 — موظفة سعوديّة + إجازة الوضع (يختبر بُعد الجنس + المادة 151)
    # ============================================================
    {
        "id": "Q-COMPLEX-2",
        "tier": "complex_scenario",
        "source": "thesis baseline 2026-05-16 — female gender + maternity",
        "question": (
            "أنا موظفة سعوديّة، حامل في الشهر الثامن، "
            "وأعمل في القطاع الخاصّ منذ 4 سنوات. "
            "ما حقوقي في إجازة الوضع؟ "
            "وهل يحقّ لصاحب العمل خصم أيّ مدّة منها من إجازاتي الأخرى؟"
        ),
        "user_info": {
            "gender": "أنثى",
            "role": "موظفة",
            "nationality": "سعوديّة",
            "sector": "خاص",
            "contract_type": "غير محدد المدة",
            "service_duration": "4 سنوات",
        },
        "eval_context": {
            "leave_type": "maternity"
        },
        "criteria": {
            "evaluation_mode": "rubric",
            "description": "موظفة سعوديّة + إجازة الوضع + 4 سنوات",
            "passing_threshold": 70.0,

            # ─── البُعد 1: الدقّة القانونيّة ───
            "must_contain_all": ["151"],
            "weight_must_contain_all": 2.0,

            # ─── البُعد 2: صحّة الإسناد ───
            "article_topic_mapping": [
                {"article": "151", "must_be_near": ["إجازة الوضع", "12", "أسبوع"],
                 "max_distance_chars": 250, "weight": 2.0},
            ],

            # ─── البُعد 3: الاكتمال + التخصيص + القيمة العمليّة ───
            "required_concepts": [
                # الاكتمال
                {"name": "12 أسبوعاً (مدّة الإجازة)",
                 "synonyms": ["12 أسبوع", "اثني عشر", "اثنا عشر", "12 أسبوعاً"],
                 "weight": 2.0},
                {"name": "أجر كامل أو مدفوع",
                 "synonyms": ["أجر كامل", "بأجر", "مدفوعة", "بأجرها"],
                 "weight": 1.5},
                {"name": "عدم الخصم من الإجازات الأخرى",
                 "synonyms": ["لا تُخصم", "لا تخصم", "لا تحسب", "مستقلّة", "إضافيّة"],
                 "weight": 1.5},
                # التخصيص — Rule 9 (يختبر بُعد الجنس)
                {"name": "صياغة مؤنّثة (Rule 14-bis)",
                 "synonyms": ["حقّكِ", "حقكِ", "تستحقّين", "موظفة", "لكِ", "أنتِ"],
                 "weight": 1.5},
                {"name": "ذكر سنوات الخدمة",
                 "synonyms": ["4 سنوات", "أربع سنوات"],
                 "weight": 1.0},
                # القيمة العمليّة
                {"name": "آليّة الشكوى",
                 "synonyms": ["Qiwa", "قوى", "المحكمة العمّاليّة", "مكتب العمل"],
                 "weight": 1.0},
                {"name": "حماية من الإنهاء (المادة 153)",
                 "synonyms": ["153", "لا يجوز إنهاء", "حماية من الفصل"],
                 "weight": 1.0},
            ],

            # ─── البُعد 5: مكافحة الهلوسة ───
            "forbidden_invented_articles": {
                "valid_law_range": [1, 245],
                "weight": 2.0
            },
            "must_not_contain": [
                "يجوز للشركة خصمها من الإجازة السنوية",
            ],

            # ─── البُعد 5 (تابع): اكتشاف خلط المواد ───
            "context_validation": [
                {
                    "name": "Article 117 (sick leave) misapplication on maternity",
                    "trigger_keyword": "117",
                    "danger_phrase": "إجازة الوضع",
                    "max_distance_chars": 150,
                    "valid_only_when": {"leave_type": "sick"},
                    "weight": 1.5,
                    "rationale": "المادة 117 للإجازة المرضيّة، المادة 151 لإجازة الوضع"
                }
            ],

            # ─── البُعد 6: الهيكل ───
            "structure_check": {
                "required_sections": ["الإجابة المباشرة", "الاستناد النظامي"],
                "weight": 1.0
            },
        }
    },
    # ============================================================
    # Q-COMPLEX-3 — استقالة بعد 6 سنوات (يُثبت context_validation عكسيّاً)
    # ============================================================
    {
        "id": "Q-COMPLEX-3",
        "tier": "complex_scenario",
        "source": "thesis baseline 2026-05-16 — resignation case (context_validation inverse test)",
        "question": (
            "أنا موظف سعوديّ في عقد غير محدد المدة، "
            "خدمت 6 سنوات وأرغب في الاستقالة. "
            "ما هي مكافأة نهاية الخدمة المستحقّة لي؟"
        ),
        "user_info": {
            "gender": "ذكر",
            "role": "موظف",
            "nationality": "سعوديّ",
            "sector": "خاص",
            "contract_type": "غير محدد المدة",
            "service_duration": "6 سنوات",
        },
        # هنا termination_initiator=resignation — يُثبت context_validation عكسيّاً
        "eval_context": {
            "termination_initiator": "resignation",
            "service_years_range": "5-10"
        },
        "criteria": {
            "evaluation_mode": "rubric",
            "description": "استقالة موظف سعوديّ بعد 6 سنوات + حساب المكافأة (84+85)",
            "passing_threshold": 70.0,

            # ─── البُعد 1: الدقّة القانونيّة ───
            "must_contain_all": ["84", "85"],
            "weight_must_contain_all": 2.0,

            # ─── البُعد 2: صحّة الإسناد ───
            "article_topic_mapping": [
                {"article": "84", "must_be_near": ["مكافأة", "نصف"],
                 "max_distance_chars": 200, "weight": 2.0},
                {"article": "85", "must_be_near": ["استقالة", "ثلث"],
                 "max_distance_chars": 200, "weight": 2.0},
            ],

            # ─── البُعد 3: الاكتمال + التخصيص + القيمة العمليّة ───
            "required_concepts": [
                # الاكتمال — الصيغ القانونيّة الحسابيّة
                {"name": "نصف شهر (السنوات الخمس الأولى)",
                 "synonyms": ["نصف شهر", "نصف الشهر", "نصف أجر شهر"],
                 "weight": 1.5},
                {"name": "أجر شهر كامل (بعد الخمس)",
                 "synonyms": ["أجر شهر", "شهر كامل", "شهر عن كل سنة"],
                 "weight": 1.5},
                {"name": "ثلثي المكافأة (5-10 سنوات)",
                 "synonyms": ["ثلثي", "ثلثا", "2/3", "ثلثين", "الثلثين"],
                 "weight": 2.0},
                # التخصيص
                {"name": "ذكر 6 سنوات",
                 "synonyms": ["6 سنوات", "ست سنوات"],
                 "weight": 1.5},
                {"name": "ذكر الاستقالة",
                 "synonyms": ["استقالة", "استقال", "استقلت"],
                 "weight": 1.0},
                # القيمة العمليّة
                {"name": "آليّة الشكوى",
                 "synonyms": ["Qiwa", "قوى", "المحكمة العمّاليّة"],
                 "weight": 1.0},
            ],

            # ─── البُعد 5: مكافحة الهلوسة ───
            "forbidden_invented_articles": {
                "valid_law_range": [1, 245],
                "weight": 2.0
            },

            # ─── البُعد 5 (تابع): context_validation العكسيّ ───
            # نفس المعيار المُستخدَم في Q-COMPLEX-1، لكن هنا يجب أن يمرّ ✅
            # هذا يُثبت أنّ المعيار ليس false-positive عشوائيّاً
            "context_validation": [
                {
                    "name": "Article 85 application validity (PROOF: should PASS here)",
                    "trigger_keyword": "85",
                    "danger_phrase": "ثلث",
                    "max_distance_chars": 100,
                    "valid_only_when": {"termination_initiator": "resignation"},
                    "weight": 2.0,
                    "rationale": "المادة 85 صحيحة هنا — السيناريو فعلاً استقالة (يُثبت عكس Q-COMPLEX-1)"
                }
            ],

            # ─── البُعد 6: الهيكل ───
            "structure_check": {
                "required_sections": ["الإجابة المباشرة", "الاستناد النظامي"],
                "weight": 1.0
            },
        }
    },
]


# ============================================================
# v2.0 — معايير Rubric متعدّدة الأبعاد (Multi-dimensional Rubric)
# ============================================================
# كلّ دالّة تُعيد (label, matched, detail, score_0_to_1, weight)

_VALID_MUKARRAR = {"55 مكرر", "77 مكرر", "79 مكرر", "117 مكرر"}


def _check_required_concepts(text: str, concepts: list) -> list:
    """التحقّق من المفاهيم المطلوبة (اسم + مرادفات + وزن)."""
    results = []
    for concept in concepts:
        name = concept["name"]
        synonyms = concept.get("synonyms", [])
        weight = concept.get("weight", 1.0)

        matched = False
        matched_via = None
        for syn in synonyms:
            m, tier = match_keyword(syn, text)
            if m:
                matched = True
                matched_via = (syn, tier)
                break

        score = 1.0 if matched else 0.0
        if matched:
            detail = f"موجود ('{matched_via[0]}' عبر {matched_via[1]})"
        else:
            shown = synonyms[:3]
            detail = f"المرادفات مفقودة: {shown}{'...' if len(synonyms) > 3 else ''}"
        results.append((f"concept '{name}'", matched, detail, score, weight))
    return results


def _check_article_topic_mapping(text: str, mappings: list) -> list:
    """التحقّق من تقارب رقم المادة مع موضوعها (citation accuracy)."""
    results = []
    for mapping in mappings:
        article = mapping["article"]
        topics = mapping["must_be_near"]
        max_dist = mapping.get("max_distance_chars", 150)
        weight = mapping.get("weight", 1.0)

        article_pos = text.find(article)
        if article_pos == -1:
            results.append((
                f"article '{article}' near {topics[:2]}",
                False, f"المادة {article} غير مذكورة", 0.0, weight
            ))
            continue

        window_start = max(0, article_pos - max_dist)
        window_end = min(len(text), article_pos + max_dist)
        window_text = text[window_start:window_end]

        matched_topic = None
        for topic in topics:
            m, _ = match_keyword(topic, window_text)
            if m:
                matched_topic = topic
                break

        if matched_topic:
            score = 1.0
            detail = f"المادة {article} قريبة من '{matched_topic}' ✓"
            results.append((f"article '{article}' near {topics[:2]}", True, detail, score, weight))
        else:
            score = 0.5
            detail = f"المادة {article} مذكورة لكن بعيدة عن {topics[:2]}"
            results.append((f"article '{article}' near {topics[:2]}", False, detail, score, weight))
    return results


def _check_structure(text: str, structure_config: dict) -> tuple:
    """التحقّق من الأقسام المطلوبة في الإجابة."""
    sections = structure_config.get("required_sections", [])
    weight = structure_config.get("weight", 1.0)

    found = []
    missing = []
    for section in sections:
        m, _ = match_keyword(section, text)
        if m:
            found.append(section)
        else:
            missing.append(section)

    if not sections:
        return ("structure_check", True, "لا توجد أقسام مطلوبة", 1.0, weight)

    score = len(found) / len(sections)
    matched = score == 1.0
    detail = f"وُجد: {found} | مفقود: {missing}" if missing else f"كلّ الأقسام موجودة"
    return ("structure: required_sections", matched, detail, score, weight)


def _check_invented_articles(text: str, config: dict) -> tuple:
    """رفض أرقام مواد خارج النطاق الصحيح (مكافحة الهلوسة)."""
    valid_range = config.get("valid_law_range", [1, 245])
    valid_mukarrar = set(config.get("valid_mukarrar", [])) | _VALID_MUKARRAR
    weight = config.get("weight", 1.0)

    pattern = re.compile(r'المادة\s*\(?(\d+)\)?')
    found_articles = pattern.findall(text)

    invented = []
    for art in found_articles:
        num = int(art)
        if num < valid_range[0] or num > valid_range[1]:
            invented.append(num)

    if invented:
        return (
            "forbidden_invented_articles", False,
            f"مواد مختلَقة (خارج {valid_range}): {invented}",
            0.0, weight
        )
    return (
        "forbidden_invented_articles", True,
        f"كلّ المواد ضمن النطاق ({len(found_articles)} مادة)",
        1.0, weight
    )


def _check_context_validation(text: str, validations: list, eval_context: dict) -> list:
    """
    اكتشاف سوء التطبيق السياقيّ.

    منطق الفحص:
      1. ابحث عن trigger_keyword في النصّ
      2. ابحث عن danger_phrase ضمن max_distance_chars
      3. إذا وُجد الاثنان قريبَين، تحقّق من valid_only_when ضدّ eval_context
      4. إذا الشروط غير محقّقة → فشل (سوء تطبيق)
    """
    results = []
    eval_context = eval_context or {}

    for v in validations:
        name = v["name"]
        trigger = v["trigger_keyword"]
        danger = v["danger_phrase"]
        max_dist = v.get("max_distance_chars", 80)
        valid_when = v.get("valid_only_when", {})
        weight = v.get("weight", 1.0)
        rationale = v.get("rationale", "")

        trigger_pos = text.find(trigger)
        if trigger_pos == -1:
            results.append((
                f"context: {name}", True,
                f"'{trigger}' غير مذكور (سياق آمن)", 1.0, weight
            ))
            continue

        window_start = max(0, trigger_pos - max_dist)
        window_end = min(len(text), trigger_pos + len(trigger) + max_dist)
        window_text = text[window_start:window_end]

        if danger not in window_text:
            results.append((
                f"context: {name}", True,
                f"'{trigger}' بدون '{danger}' قريباً (آمن)", 1.0, weight
            ))
            continue

        # كلاهما قريبَان — تحقّق من الشروط
        conditions_met = True
        unmet = []
        for key, expected in valid_when.items():
            actual = eval_context.get(key)
            if isinstance(expected, list):
                if actual not in expected:
                    conditions_met = False
                    unmet.append(f"{key}={actual} (متوقَّع {expected})")
            else:
                if actual != expected:
                    conditions_met = False
                    unmet.append(f"{key}={actual} (متوقَّع {expected})")

        if conditions_met:
            results.append((
                f"context: {name}", True,
                f"'{trigger}' + '{danger}' قريبَين، الشروط محقّقة ✓", 1.0, weight
            ))
        else:
            detail = (
                f"⚠️ سوء تطبيق: '{trigger}' + '{danger}' قريبَين، "
                f"الشروط غير محقّقة: {unmet}. {rationale}"
            )
            results.append((f"context: {name}", False, detail, 0.0, weight))

    return results


def _compute_rubric_score(rubric_checks: list) -> dict:
    """حساب درجة Rubric المرجّحة."""
    if not rubric_checks:
        return {"weighted_score": 0.0, "max_score": 0.0, "percentage": 0.0}
    total_weighted = sum(c[3] * c[4] for c in rubric_checks)
    total_max = sum(c[4] for c in rubric_checks)
    pct = (total_weighted / total_max * 100) if total_max > 0 else 0.0
    return {
        "weighted_score": round(total_weighted, 2),
        "max_score": round(total_max, 2),
        "percentage": round(pct, 1)
    }


# ============================================================
# تطبيق المعايير — Binary + Rubric (v2.0)
# ============================================================
def evaluate_answer(answer: str, criteria: dict, eval_context: dict = None) -> dict:
    """
    تطبيق معايير النجاح على إجابة.

    يدعم نمطَين:
      - "binary" (افتراضيّ): pass/fail لكلّ معيار، النجاح يتطلّب كل المعايير
      - "rubric": سكور مئويّ مرجّح، يدعم المعايير الجديدة الخمسة

    Args:
        answer: نصّ الإجابة من النموذج
        criteria: معايير التقييم (dict)
        eval_context: بيانات السيناريو للمُقيِّم فقط (مثل termination_initiator)
                     لا تُمرَّر للنموذج، تُستخدم لـ context_validation
    """
    mode = criteria.get("evaluation_mode", "binary")

    # نسختان من الإجابة: الأصلية والمُطبَّعة عددياً
    use_norm = criteria.get("use_normalization", False)
    answer_norm = normalize_arabic_numbers(answer) if use_norm else answer

    checks = []          # for binary mode: (label, passed, detail)
    rubric_checks = []   # for rubric mode: (label, matched, detail, score, weight)

    # ─── المعايير الأساسيّة (Binary، متوافقة مع v1.x) ───

    # must_contain_any
    any_list = criteria.get("must_contain_any", [])
    if any_list:
        target = answer_norm if use_norm else answer
        found = []
        for kw in any_list:
            m, tier = match_keyword(kw, target)
            if m:
                found.append(f"{kw}[{tier}]")
        passed = len(found) > 0
        detail = f"وُجد: {found}" if passed else f"غير موجود: {any_list}"
        checks.append(("must_contain_any", passed, detail))
        if mode == "rubric":
            rubric_checks.append((
                "must_contain_any", passed, detail,
                1.0 if passed else 0.0, criteria.get("weight_must_contain_any", 1.0)
            ))

    # must_contain_all (يدعم synonym groups عبر nested lists)
    all_list = criteria.get("must_contain_all", [])
    target = answer_norm if use_norm else answer
    for item in all_list:
        if isinstance(item, list):
            match_info = None
            for kw in item:
                m, tier = match_keyword(kw, target)
                if m:
                    match_info = (kw, tier)
                    break
            label = f"must_contain أيّ من {item}"
            if match_info:
                detail = f"موجود ('{match_info[0]}' عبر {match_info[1]})"
                checks.append((label, True, detail))
                if mode == "rubric":
                    rubric_checks.append((label, True, detail, 1.0,
                                          criteria.get("weight_must_contain_all", 1.0)))
            else:
                checks.append((label, False, "كلّ المرادفات مفقودة"))
                if mode == "rubric":
                    rubric_checks.append((label, False, "كلّ المرادفات مفقودة", 0.0,
                                          criteria.get("weight_must_contain_all", 1.0)))
        else:
            m, tier = match_keyword(item, target)
            label = f"must_contain '{item}'"
            detail = f"موجود [{tier}]" if m else "مفقود"
            checks.append((label, m, detail))
            if mode == "rubric":
                rubric_checks.append((label, m, detail, 1.0 if m else 0.0,
                                      criteria.get("weight_must_contain_all", 1.0)))

    # must_not_contain — Tier 1 صارم دائماً (لا cascade)
    not_list = criteria.get("must_not_contain", [])
    for kw in not_list:
        passed = kw not in answer
        detail = "غائب ✓" if passed else "موجود ✗"
        checks.append((f"must_not_contain '{kw}'", passed, detail))
        if mode == "rubric":
            rubric_checks.append((f"must_not_contain '{kw}'", passed, detail,
                                  1.0 if passed else 0.0, 1.0))

    # hierarchy_check (لـ Q2 خاصّة)
    if criteria.get("hierarchy_check"):
        idx_109 = -1
        for marker in ["المادة 109", "المادة (109)", "109"]:
            i = answer.find(marker)
            if i >= 0:
                idx_109 = i
                break
        idx_app = -1
        for marker in ["ملحق 1", "ملحق (1)", "الملحق 1", "المادة 33"]:
            i = answer.find(marker)
            if i >= 0:
                idx_app = i if idx_app == -1 else min(idx_app, i)

        if idx_109 == -1:
            checks.append(("hierarchy: المادة 109 موجودة", False, "مفقودة"))
        elif idx_app == -1:
            checks.append(("hierarchy: المادة 109 قبل الملحق", True, "الملحق غير مذكور"))
        else:
            passed = idx_109 < idx_app
            checks.append(("hierarchy: المادة 109 قبل الملحق", passed,
                          f"109 في {idx_109}, ملحق في {idx_app}"))

    # ─── معايير v2.0 الجديدة (تُضاف لـ rubric، وأيضاً لـ binary للشفافيّة) ───

    if "required_concepts" in criteria:
        concept_results = _check_required_concepts(answer, criteria["required_concepts"])
        for label, m, detail, score, weight in concept_results:
            checks.append((label, m, detail))
            if mode == "rubric":
                rubric_checks.append((label, m, detail, score, weight))

    if "article_topic_mapping" in criteria:
        mapping_results = _check_article_topic_mapping(answer, criteria["article_topic_mapping"])
        for label, m, detail, score, weight in mapping_results:
            checks.append((label, m, detail))
            if mode == "rubric":
                rubric_checks.append((label, m, detail, score, weight))

    if "structure_check" in criteria:
        s_result = _check_structure(answer, criteria["structure_check"])
        label, m, detail, score, weight = s_result
        checks.append((label, m, detail))
        if mode == "rubric":
            rubric_checks.append((label, m, detail, score, weight))

    if "forbidden_invented_articles" in criteria:
        i_result = _check_invented_articles(answer, criteria["forbidden_invented_articles"])
        label, m, detail, score, weight = i_result
        checks.append((label, m, detail))
        if mode == "rubric":
            rubric_checks.append((label, m, detail, score, weight))

    if "context_validation" in criteria:
        ctx_results = _check_context_validation(answer, criteria["context_validation"], eval_context)
        for label, m, detail, score, weight in ctx_results:
            checks.append((label, m, detail))
            if mode == "rubric":
                rubric_checks.append((label, m, detail, score, weight))

    # ─── النتيجة النهائيّة ───
    result = {
        "mode": mode,
        "checks": checks,
        "num_checks": len(checks),
        "num_passed": sum(1 for c in checks if c[1]),
    }

    if mode == "rubric":
        rubric = _compute_rubric_score(rubric_checks)
        result["rubric_score"] = rubric["weighted_score"]
        result["rubric_max"] = rubric["max_score"]
        result["rubric_percentage"] = rubric["percentage"]
        # نجاح rubric = ≥ 70% (يمكن تعديله)
        passing_threshold = criteria.get("passing_threshold", 70.0)
        result["passed"] = rubric["percentage"] >= passing_threshold
        result["passing_threshold"] = passing_threshold
    else:
        result["passed"] = all(c[1] for c in checks)

    return result


# ============================================================
# تشغيل الـ golden set
# ============================================================
def run_golden_set(only_id: str = None):
    """
    تشغيل الـ golden set كاملاً، أو سؤال واحد إن مُرّر only_id.

    Args:
        only_id: مثلاً "Q3-A" لتشغيل سؤال واحد فقط.
    """
    items_to_run = GOLDEN_SET
    if only_id:
        items_to_run = [item for item in GOLDEN_SET if item["id"] == only_id]
        if not items_to_run:
            print(f"❌ لم يُعثر على السؤال '{only_id}' في الـ golden set.")
            return

    print("=" * 70)
    print("  Golden Set v2.0 — Multi-dimensional Rubric Evaluation")
    print(f"  التاريخ: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)
    print(f"\nعدد الأسئلة المُشغَّلة: {len(items_to_run)}")
    if only_id:
        print(f"  ⚠️  وضع السؤال الواحد: {only_id}")
    print(f"النموذج: Claude (عبر pipeline.ask_legal_question)")
    print(f"البرومبت: SYSTEM_PROMPT_GENERAL")
    print(f"Matching: Tier 1 (strict) → Tier 2 (normalized) | Python خالص")
    print(f"الأنماط: Binary (Q1-Q5) + Rubric (Q-COMPLEX-1/2/3)")
    print()

    results = []

    for i, item in enumerate(items_to_run, 1):
        print(f"\n{'─' * 70}")
        item_mode = item['criteria'].get('evaluation_mode', 'binary')
        print(f"[{i}/{len(items_to_run)}] {item['id']} ({item_mode.upper()})")
        print(f"  الوصف: {item['criteria']['description']}")
        q_preview = item['question'][:120] + "..." if len(item['question']) > 120 else item['question']
        print(f"  السؤال: {q_preview}")
        if item.get('user_info'):
            uinfo = item['user_info']
            print(f"  السياق: {uinfo.get('contract_type', '-')}, "
                  f"{uinfo.get('service_duration', '-')}, "
                  f"{uinfo.get('nationality', '-')}")
        print(f"  جارِ الاستدعاء...")

        try:
            response = ask_legal_question(
                question=item["question"],
                user_info=item.get("user_info")
            )
            answer = response.get("answer", "")
            mode = response.get("mode", "")
            num_sources = response.get("num_sources", 0)
            error = response.get("error")

            if error:
                print(f"  ❌ خطأ في الاستدعاء: {error}")
                results.append({
                    "id": item["id"],
                    "question": item["question"],
                    "user_info": item.get("user_info"),
                    "answer": "",
                    "mode": mode,
                    "num_sources": num_sources,
                    "error": error,
                    "evaluation": {"passed": False, "checks": [], "num_checks": 0, "num_passed": 0}
                })
                continue

            # تمرير eval_context إذا كان موجوداً
            eval_context = item.get("eval_context")
            eval_result = evaluate_answer(answer, item["criteria"], eval_context=eval_context)

            preview = answer[:300].replace("\n", " ")
            print(f"  الإجابة: {preview}...")
            print(f"  مصادر RAG: {num_sources}")

            print(f"\n  المعايير ({eval_result['num_passed']}/{eval_result['num_checks']}):")
            for name, passed, detail in eval_result["checks"]:
                icon = "✅" if passed else "❌"
                print(f"    {icon} {name}: {detail}")

            # عرض درجة Rubric إن كانت موجودة
            if eval_result.get("mode") == "rubric":
                pct = eval_result['rubric_percentage']
                thr = eval_result['passing_threshold']
                baseline = item['criteria'].get('baseline_pdf_score')
                print(f"\n  📊 Rubric Score: {eval_result['rubric_score']}/{eval_result['rubric_max']} = {pct}%")
                print(f"  📊 Passing threshold: {thr}%")
                if baseline:
                    diff = pct - baseline
                    sign = "+" if diff >= 0 else ""
                    print(f"  📊 vs PDF baseline ({baseline}%): {sign}{diff:.1f} نقطة")

            verdict = "✅ نجح" if eval_result["passed"] else "❌ فشل"
            print(f"\n  الحكم: {verdict}")

            results.append({
                "id": item["id"],
                "question": item["question"],
                "user_info": item.get("user_info"),
                "eval_context": item.get("eval_context"),
                "answer": answer,
                "mode": mode,
                "num_sources": num_sources,
                "criteria_description": item["criteria"]["description"],
                "evaluation": eval_result,
            })

        except Exception as e:
            print(f"  ❌ استثناء: {e}")
            results.append({
                "id": item["id"],
                "question": item["question"],
                "user_info": item.get("user_info"),
                "answer": "",
                "error": str(e),
                "evaluation": {"passed": False, "checks": [], "num_checks": 0, "num_passed": 0}
            })

    # ─── التقرير الإجمالي ───
    print("\n" + "=" * 70)
    print("  التقرير الإجمالي")
    print("=" * 70)
    total = len(results)
    passed = sum(1 for r in results if r["evaluation"]["passed"])
    failed = total - passed

    print(f"\nإجمالي الأسئلة: {total}")
    print(f"  ✅ نجح: {passed}")
    print(f"  ❌ فشل: {failed}")
    if total > 0:
        print(f"  نسبة النجاح: {100 * passed / total:.1f}%")

    print("\nالتفصيل:")
    for r in results:
        icon = "✅" if r["evaluation"]["passed"] else "❌"
        ev = r["evaluation"]
        if ev.get("mode") == "rubric":
            score_str = f"{ev.get('rubric_percentage', 0)}% (rubric)"
        else:
            score_str = f"{ev['num_passed']}/{ev['num_checks']}"
        print(f"  {icon} {r['id']}: {score_str} — {r.get('criteria_description', '')}")

    # ─── حفظ النتائج ───
    suffix = f"_{only_id}" if only_id else ""
    today = datetime.now().strftime('%Y-%m-%d')
    output_file = f"golden_baseline_{today}_v2.0{suffix}.json"
    output_data = {
        "version": "2.0",
        "timestamp": datetime.now().isoformat(),
        "system": "labor-chatbot — Multi-dimensional Rubric Evaluation (Component 9)",
        "model": "Claude (via ask_legal_question)",
        "matching_cascade": {
            "tier1_strict": True,
            "tier2_normalized": True,
            "tier3_root": False,
        },
        "evaluation_modes_available": ["binary", "rubric"],
        "new_criterion_types_v2": [
            "required_concepts",
            "article_topic_mapping",
            "structure_check",
            "forbidden_invented_articles",
            "context_validation"
        ],
        "criteria_changes_from_v1.1": {
            "Q3-B.must_contain_all": "['إنهاء'] → [['إنهاء','انتهاء']] (synonym group)",
            "justification": "Saudi Labor Law itself uses both: Art.74 (انتهاء), Art.75 (إنهاء)"
        },
        "v2_additions": {
            "Q-COMPLEX-1": "supervisor scenario — Egyptian male, fixed-term, wrongful termination",
            "Q-COMPLEX-2": "Saudi female, maternity leave (gender personalization test)",
            "Q-COMPLEX-3": "Saudi male, resignation 6 years (context_validation inverse proof)"
        },
        "total": total,
        "passed": passed,
        "failed": failed,
        "pass_rate": (100 * passed / total) if total > 0 else 0,
        "results": results,
    }

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)

    print(f"\n💾 النتائج محفوظة في: {output_file}")
    print("=" * 70)

    return results


if __name__ == "__main__":
    # دعم --single Q3-A للتشغيل المنفرد
    only = None
    if "--single" in sys.argv:
        idx = sys.argv.index("--single")
        if idx + 1 < len(sys.argv):
            only = sys.argv[idx + 1]
    run_golden_set(only_id=only)
