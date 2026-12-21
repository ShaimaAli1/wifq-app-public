"""
threshold_extractor.py
  مستخرج العتبات القانونية العددية
Component: Legal Threshold Extractor

يقرأ المواد القانونية المستهدفة من all_chunks.jsonl
ويستخرج العتبات العددية منها باستخدام Claude API
ليتم إدراجها لاحقاً في جدول article_thresholds بعد المراجعة البشرية.
"""

import anthropic
import json
import os
import sys
from datetime import datetime, timezone

# ============================================================
# إعدادات الأمان — قراءة المفتاح من متغيّر البيئة فقط
# ============================================================
API_KEY = os.getenv("ANTHROPIC_API_KEY_NEW")

if not API_KEY:
    print("❌ خطأ: متغيّر البيئة ANTHROPIC_API_KEY_NEW غير مضبوط.")
    print("   الرجاء ضبطه ثم إعادة تشغيل PowerShell قبل تنفيذ السكريبت.")
    sys.exit(1)

client = anthropic.Anthropic(api_key=API_KEY)

# ============================================================
# الثوابت
# ============================================================
MODEL_NAME = "claude-sonnet-4-5"

TARGET_CHUNK_IDS = [
    # "LL_53",    # ✅ تم إدراجها سابقاً
    # "LL_75",    # ✅ تم إدراجها سابقاً
    # "LL_84",    # ✅ تم إدراجها سابقاً (UNVERIFIABLE)
    # "LL_109",   # ✅ تم إدراجها سابقاً
    # "LL_117",   # ✅ تم إدراجها سابقاً
    "LL_98",      # 🆕 ساعات العمل اليومية والأسبوعية
    "LL_107",     # 🆕 نسبة العمل الإضافي
]

INPUT_FILE = "all_chunks.jsonl"
OUTPUT_FILE = "extracted_thresholds_batch2.json"

# ============================================================
# البرومبت — تعليمات استخراج العتبات
# ============================================================
EXTRACTION_PROMPT = """أنت محلّل قانوني متخصّص في نظام العمل السعودي. مهمّتك استخراج العتبات العددية الحتمية من نصّ المادة القانونية المرفقة، بدقّة مطلقة وبدون أي هلوسة.

## تعريف "العتبة العددية الحتمية":
قيمة رقمية محدّدة (مع وحدة قياس) يفرضها نصّ المادة كحدّ أدنى، أو أقصى، أو قيمة محدّدة. مثال: "الإجازة لا تقل عن 21 يوماً" → عتبة (min = 21، days).

## ما لا يُعتبر عتبة:
- الصياغات الوصفية العامّة دون أرقام.
- المعادلات الحسابية (مثل: "أجر نصف شهر عن كل سنة"). هذه ليست عتبة — أعدها كـ UNVERIFIABLE.
- الإشارات لمواد أخرى دون قيم عددية.

## القيم المسموحة فقط لحقل operator:
- "min"          → حدّ أدنى (مثل: "لا تقل عن")
- "max"          → حدّ أقصى (مثل: "لا تزيد عن")
- "max_extended" → حدّ أقصى شامل كل التمديدات (مثل: "لا يزيد مجموع المدة في جميع الأحوال على")
- "exact"        → قيمة محدّدة بالضبط (نادرة)

أي قيمة أخرى = خطأ فادح.

## القيم المسموحة فقط لحقل unit:
- "days", "hours", "months", "years", "sar", "percent"

## حقل applies_when:
إذا كانت العتبة مشروطة بحالة معيّنة (مثل نوع العقد أو المنهي للعقد)، صِف الشرط بصيغة JSON بسيطة.
أمثلة:
- {"terminator": "employee", "wage_frequency": "monthly"}
- {"service_years_gte": 5}
- {"contract_type": "غير_محدد_المدة"}
- {"tier": 1}

إذا لم توجد شروط، اجعل applies_when = null.

## حقل source_quote:
الاقتباس الحرفي من المادة الذي يُثبت العتبة. يجب أن يكون **جزءاً فعلياً من النصّ** كما هو، بدون إعادة صياغة.

## حالة UNVERIFIABLE:
إذا كانت المادة:
- معادلة حسابية (ليست عتبة عددية ثابتة)
- نصّ وصفي لا يحتوي قيماً رقمية قابلة للتحقق
- قائمة بنود نصّية غير عددية

أعد النتيجة بالصيغة:
{
  "status": "unverifiable",
  "reason": "اشرح السبب بإيجاز",
  "thresholds": []
}

## صيغة الإخراج المطلوبة:
أرجع JSON فقط بلا أي نصّ إضافي قبله أو بعده. استخدم إحدى الصيغتين:

الصيغة 1 — نجاح:
{
  "status": "success",
  "thresholds": [
    {
      "canonical_field": "اسم_بالإنجليزية_snake_case",
      "operator": "min",
      "value": 30,
      "unit": "days",
      "source_quote": "الاقتباس الحرفي من المادة",
      "applies_when": null,
      "extraction_confidence": "high"
    }
  ]
}

الصيغة 2 — غير قابل للتحقق:
{
  "status": "unverifiable",
  "reason": "السبب",
  "thresholds": []
}

## قواعد صارمة:
1. **لا تخترع قيماً غير موجودة في النصّ.**
2. **لا تعيد صياغة** source_quote — انسخه حرفياً من النصّ.
3. **استخرج كلّ** العتبات، لا تُهمل أي واحدة.
4. **extraction_confidence** يجب أن يكون "high" أو "medium" أو "low" فقط.
5. **canonical_field** بالإنجليزية، snake_case، وصفي ومحدّد (مثل probation_days لا just days).

الآن استخرج العتبات من المادة التالية:

---
{ARTICLE_TEXT}
---"""

# ============================================================
# دالة تحميل المواد المستهدفة من JSONL
# ============================================================
def load_target_chunks():
    """
    تقرأ ملف all_chunks.jsonl وتُرجع المواد الخمس المستهدفة فقط.

    Returns:
        list[dict]: قائمة بالمواد المستهدفة بترتيب TARGET_CHUNK_IDS.

    Raises:
        FileNotFoundError: إذا لم يُعثر على ملف الإدخال.
        ValueError: إذا فُقدت أي مادة من المواد الخمس.
    """
    if not os.path.exists(INPUT_FILE):
        raise FileNotFoundError(
            f"❌ ملف الإدخال غير موجود: {INPUT_FILE}\n"
            f"   تأكّدي أن الملف في نفس مجلد السكريبت."
        )

    # قراءة كل الـ chunks من الملف
    all_chunks = []
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                all_chunks.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise ValueError(
                    f"❌ خطأ في تحليل JSON في السطر {line_num}: {e}"
                )

    # تصفية المواد المستهدفة فقط
    chunks_by_id = {c["chunk_id"]: c for c in all_chunks}
    target_chunks = []
    missing = []

    for target_id in TARGET_CHUNK_IDS:
        if target_id in chunks_by_id:
            target_chunks.append(chunks_by_id[target_id])
        else:
            missing.append(target_id)

    if missing:
        raise ValueError(
            f"❌ المواد التالية غير موجودة في {INPUT_FILE}: {missing}"
        )

    print(f"✅ تم تحميل {len(target_chunks)} مواد مستهدفة من أصل {len(all_chunks)} chunk.")
    return target_chunks

# ============================================================
# دالة الاستخراج — إرسال مادة لـ Claude واستقبال النتيجة
# ============================================================
def extract_thresholds_from_article(chunk):
    """
    ترسل نصّ المادة لـ Claude API وتستقبل العتبات المستخرجة كـ JSON.

    Args:
        chunk (dict): المادة القانونية (من all_chunks.jsonl).

    Returns:
        dict: نتيجة الاستخراج بإحدى الصيغ:
              - {"status": "success", "thresholds": [...]}
              - {"status": "unverifiable", "reason": "...", "thresholds": []}
              - {"status": "failed", "error": "...", "thresholds": []}
    """
    chunk_id = chunk["chunk_id"]
    article_text = chunk["text"]

    # تجهيز البرومبت بالنصّ الفعلي
    filled_prompt = EXTRACTION_PROMPT.replace("{ARTICLE_TEXT}", article_text)

    print(f"\n  → إرسال {chunk_id} إلى Claude...")

    try:
        response = client.messages.create(
            model=MODEL_NAME,
            max_tokens=2000,
            temperature=0,
            messages=[
                {"role": "user", "content": filled_prompt}
            ],
        )
    except anthropic.APIError as e:
        print(f"  ⚠️ فشل استدعاء API لـ {chunk_id}: {e}")
        return {
            "status": "failed",
            "error": f"API error: {str(e)}",
            "thresholds": [],
        }

    # استخراج النصّ من الرد
    raw_text = response.content[0].text.strip()

    # محاولة تحليل JSON
    try:
        # استخراج JSON من الرد (احتياط في حال أضاف النموذج نصّاً إضافياً)
        json_start = raw_text.find("{")
        json_end = raw_text.rfind("}") + 1
        if json_start == -1 or json_end == 0:
            raise ValueError("لم يُعثر على JSON في الرد")
        json_text = raw_text[json_start:json_end]
        result = json.loads(json_text)
    except (json.JSONDecodeError, ValueError) as e:
        print(f"  ⚠️ فشل تحليل JSON لـ {chunk_id}: {e}")
        print(f"     الرد الخام: {raw_text[:200]}...")
        return {
            "status": "failed",
            "error": f"JSON parse error: {str(e)}",
            "thresholds": [],
            "raw_response": raw_text,
        }

    # تقرير سريع
    status = result.get("status", "unknown")
    count = len(result.get("thresholds", []))
    if status == "success":
        print(f"  ✅ {chunk_id}: استُخرجت {count} عتبة")
    elif status == "unverifiable":
        reason = result.get("reason", "غير محدّد")
        print(f"  ⚠️ {chunk_id}: UNVERIFIABLE — {reason}")
    else:
        print(f"  ❓ {chunk_id}: حالة غير متوقّعة '{status}'")

    return result

# ============================================================
# دالة التشغيل على كل المواد المستهدفة
# ============================================================
def run_extraction_on_all_targets():
    """
    تشغّل دالة الاستخراج على كل المواد الخمس المستهدفة،
    وتُجمّع النتائج مع metadata كاملة.

    Returns:
        dict: الهيكل الكامل الجاهز للحفظ في JSON.
    """
    # تحميل المواد
    target_chunks = load_target_chunks()

    # هيكل النتيجة النهائية
    output = {
        "metadata": {
            "extraction_date_utc": datetime.now(timezone.utc).isoformat(),
            "model_used": MODEL_NAME,
            "articles_processed": 0,
            "total_thresholds_extracted": 0,
            "success_count": 0,
            "unverifiable_count": 0,
            "failed_count": 0,
        },
        "results": [],
    }

    print(f"\n{'='*60}")
    print(f"  بدء الاستخراج على {len(target_chunks)} مواد")
    print(f"{'='*60}")

    for chunk in target_chunks:
        result = extract_thresholds_from_article(chunk)

        # إضافة chunk_id و article_name للنتيجة
        result["chunk_id"] = chunk["chunk_id"]
        result["article_name"] = chunk.get("article_name", "")

        # تحديث الإحصاءات
        output["metadata"]["articles_processed"] += 1
        status = result.get("status", "unknown")
        if status == "success":
            output["metadata"]["success_count"] += 1
            output["metadata"]["total_thresholds_extracted"] += len(result.get("thresholds", []))
        elif status == "unverifiable":
            output["metadata"]["unverifiable_count"] += 1
        else:
            output["metadata"]["failed_count"] += 1

        output["results"].append(result)

    return output


def save_extraction_results(output):
    """
    يحفظ النتائج في ملف JSON.
    """
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    meta = output["metadata"]
    print(f"\n{'='*60}")
    print(f"  ✅ تم حفظ النتائج في: {OUTPUT_FILE}")
    print(f"{'='*60}")
    print(f"  المواد المعالجة:          {meta['articles_processed']}")
    print(f"  ناجحة:                   {meta['success_count']}")
    print(f"  غير قابلة للتحقق:         {meta['unverifiable_count']}")
    print(f"  فاشلة:                   {meta['failed_count']}")
    print(f"  إجمالي العتبات المستخرجة: {meta['total_thresholds_extracted']}")
    print(f"{'='*60}")


# سطر اختبار مؤقّت — سنحذفه في القسم 7
if __name__ == "__main__":
    output = run_extraction_on_all_targets()
    save_extraction_results(output)