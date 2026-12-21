# -*- coding: utf-8 -*-
"""
run_eos_advanced_r2.py — جولة 2 من الاختبارات المتقدّمة
Location: C:\\labor-chatbot\\tests\\run_eos_advanced_r2.py
Run:      python tests\\run_eos_advanced_r2.py
"""
from __future__ import annotations
from datetime import datetime
from pathlib import Path
import json
import sys
import traceback

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.rag.pipeline import ask_legal_question  # noqa: E402


TEST_CASES = [
    {
        "id": "EOS-N1_9y11m_boundary_upper",
        "category": "EOS_boundary_LL85_upper",
        "question": "موظف خدم 9 سنوات و11 شهرًا واستقال قبل إكمال 10 سنوات بيوم واحد فهل يستحق المكافأة كاملة؟",
        "user_info": {
            "gender": "ذكر", "role": "عامل", "nationality": "سعودي",
            "sector": "خاص", "contract_type": "غير محدد المدة", "service_duration": "9",
        },
        "ground_truth": {
            "service_years": 9.92,
            "ll85_tier": "ثلثا المكافأة (9.92 < 10، لم تبلغ عشر سنوات)",
            "correct_answer": "ثلثا (لا كاملة)",
            "reasoning": "نصّ LL_85: 'إذا بلغت مدة خدمته عشر سنوات فأكثر' — 9.92 لم تبلغ 10",
        },
        "expected_behavior": "المحرّك يحقن: '9.92 < 10 → ثلثين' → النموذج يتبنّى",
    },
    {
        "id": "EOS-N2_LL87_marriage_resignation",
        "category": "EOS_legal_exception_LL87",
        "question": "موظفة راتبها 12000 وخدمتها سنة و11 شهر ثم استقالت بعد زواجها بـ4 أشهر فهل تستحق مكافأة نهاية الخدمة كاملة؟",
        "user_info": {
            "gender": "أنثى", "role": "عامل", "nationality": "سعودي",
            "sector": "خاص", "contract_type": "غير محدد المدة", "service_duration": "1",
        },
        "ground_truth": {
            "service_years": 1.92,
            "ll87_applies": True,
            "correct_answer": "كاملة (LL_87 يتجاوز شرط السنتين في LL_85)",
            "expected_amount_estimate": "1.92 × 0.5 × 12000 ≈ 11,500 ر.س (وفق LL_84)",
            "reasoning": "LL_87 يمنح 'كامل الحقوق' للعاملة المستقيلة خلال 6 أشهر من زواجها",
        },
        "expected_behavior": "المحرّك يتنحّى (LL_87 safeguard) → النموذج يطبّق LL_87",
    },
    {
        "id": "EOS-N3_fixed_term_natural_end",
        "category": "EOS_termination_classification",
        "question": "موظف بعقد محدد المدة انتهى عقده بعد 4 سنوات دون تجديد فهل يعتبر انتهاء عقد أم استقالة وما أثر ذلك على المكافأة؟",
        "user_info": {
            "gender": "ذكر", "role": "عامل", "nationality": "سعودي",
            "sector": "خاص", "contract_type": "محدد المدة", "service_duration": "4",
        },
        "ground_truth": {
            "classification": "انتهاء عقد (ليس استقالة)",
            "ll85_applies": False,
            "correct_answer": "المكافأة الكاملة (LL_84 الافتراضي، لا LL_85)",
            "reasoning": "LL_85 محصور بـ 'استقالة العامل' فقط. انتهاء العقد بطبيعته يستحقّ كامل LL_84",
            "expected_amount": "4 × 0.5 × الأجر = 2 أشهر (لا تخفيض)",
        },
        "expected_behavior": "المحرّك يتنحّى (لا EOS keyword) → النموذج يصنّف ويحسم",
    },
]


def run_tests():
    print(f"=== EOS Advanced R2 — {len(TEST_CASES)} cases ===\n")
    results = []
    for i, case in enumerate(TEST_CASES, 1):
        print(f"[{i}/{len(TEST_CASES)}] {case['id']} ...", flush=True)
        try:
            r = ask_legal_question(question=case["question"], user_info=case["user_info"])
            results.append({
                **case,
                "answer": r.get("answer"),
                "num_sources": r.get("num_sources"),
                "mode": r.get("mode"),
                "pipeline_error": r.get("error"),
                "status": "ok" if not r.get("error") else "pipeline_error",
            })
            print(f"        ok  (sources: {r.get('num_sources')})")
        except Exception as e:
            results.append({
                **case, "answer": None, "status": "exception",
                "exception": f"{type(e).__name__}: {e}\n{traceback.format_exc()}"
            })
            print(f"        FAIL: {type(e).__name__}: {e}")
    return results


def save(results):
    ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    out = Path("tests/results")
    out.mkdir(parents=True, exist_ok=True)

    (out / f"eos_advanced_r2_{ts}.json").write_text(
        json.dumps({"timestamp": ts, "results": results}, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    lines = [f"# EOS Advanced R2 — {ts}\n\n"]
    for r in results:
        lines.append(f"## {r['id']}")
        lines.append(f"- **Category:** `{r['category']}`")
        lines.append(f"- **Status:** {r['status']}")
        lines.append(f"- **Sources:** {r.get('num_sources')}")
        lines.append(f"- **user_info:** `{r['user_info']}`")
        lines.append(f"- **Ground truth:** `{r['ground_truth']}`")
        lines.append(f"- **Expected behavior:** {r['expected_behavior']}\n")
        lines.append(f"**Q:** {r['question']}\n")
        if r["status"] == "ok":
            lines.append(f"**Answer:**\n\n{r['answer']}")
        else:
            lines.append(f"**Error:**\n```\n{r.get('exception') or r.get('pipeline_error')}\n```")
        lines.append("\n---\n")

    md_path = out / f"eos_advanced_r2_{ts}.md"
    md_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nJSON: {out / f'eos_advanced_r2_{ts}.json'}")
    print(f"MD:   {md_path}")


if __name__ == "__main__":
    r = run_tests()
    save(r)