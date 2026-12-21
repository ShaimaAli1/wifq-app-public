# -*- coding: utf-8 -*-
"""
q_and_a_batch_runner.py  (v2 — verified against pipeline.py)
============================================================
Batch test runner for the general Q&A pipeline (ask_legal_question).

Verified facts (pipeline.py):
    - Signature: ask_legal_question(question, user_info=None, history=None) -> dict
    - Returns dict with: answer, sources, num_sources, mode, [error]
    - user_info expected keys (from _fill_user_vars):
          gender / role / nationality / sector / contract_type / service_duration
      Note: service_duration is a STRING (re.findall(r"\\d+", ...) is applied)
    - Multi-turn via history=[{"role": "user|assistant", "content": "..."}, ...]
      Last 6 messages auto-truncated.

Suggested location: C:\\labor-chatbot\\tests\\q_and_a_batch_runner.py

Run from project root (C:\\labor-chatbot):
    python -m tests.q_and_a_batch_runner

Output (auto-created):
    tests/results/q_and_a_batch_<timestamp>.json
    tests/results/q_and_a_batch_<timestamp>.md
"""

from __future__ import annotations
from datetime import datetime
from pathlib import Path
import json
import sys
import traceback

# Make project root importable regardless of how this script is invoked
# (fixes ModuleNotFoundError on `python -m tests.q_and_a_batch_runner_v2`)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

# pipeline.py lives at src/rag/pipeline.py (verified via Get-ChildItem)
from src.rag.pipeline import ask_legal_question  # noqa: E402


# =====================================================================
# Single-turn test cases — each carries its own user_info
# Keys verified against pipeline.py _fill_user_vars:
#   gender / role / nationality / sector / contract_type / service_duration
# service_duration must be a STRING.
# =====================================================================
TEST_CASES = [
    # ----- Group 1: Rule 9 personalization -----
    {
        "id": "Q1_working_hours_female",
        "category": "G1_Rule9_gender",
        "question": "كم الحد الأقصى لساعات العمل في نظام العمل السعودي؟",
        "user_info": {
            "gender": "أنثى",
            "role": "عامل",
            "nationality": "سعودي",
            "sector": "خاص",
            "contract_type": "غير محدد المدة",
            "service_duration": "3",
        },
        "expected": "LL_98 (8/48 ساعة) + صيغة مؤنّثة (تستحقّين/عملكِ)",
    },
    {
        "id": "Q9_eos_7yrs_resignation",
        "category": "G1_Rule9_calculation",
        "question": "راتبي 8000 ريال وخدمت 7 سنوات واستقلت، كم مكافأة نهاية الخدمة؟",
        "user_info": {
            "gender": "ذكر",
            "role": "عامل",
            "nationality": "سعودي",
            "sector": "خاص",
            "contract_type": "غير محدد المدة",
            "service_duration": "7",
        },
        "expected": "LL_84 + LL_85 (ثلثا = 24,000 ر.س لا 26,667) — تحقّقي من الحساب",
    },
    {
        "id": "Q15_allowances_method",
        "category": "G1_Rule9_service_years",
        "question": "راتبي الأساسي 5000 وبدل سكن 2000 وبدل نقل 500، كيف تُحسب مكافأة نهاية الخدمة؟",
        "user_info": {
            "gender": "ذكر",
            "role": "عامل",
            "nationality": "سعودي",
            "sector": "خاص",
            "contract_type": "غير محدد المدة",
            "service_duration": "6",
        },
        "expected": "LL_2 + LL_84 + استخدام service_duration=6 لحساب فعلي ≈ 26,250",
    },
    {
        "id": "Q35_pregnant_fired",
        "category": "G1_Rule9_gender_sensitive",
        "question": "أنا حامل وتم فصلي بعد ما طلبت إجازة الوضع، هل هذا قانوني؟",
        "user_info": {
            "gender": "أنثى",
            "role": "عامل",
            "nationality": "سعودي",
            "sector": "خاص",
            "contract_type": "غير محدد المدة",
            "service_duration": "2",
        },
        "expected": "LL_151 + LL_155 + LL_77 + صيغة مؤنّثة",
    },

    # ----- Group 2: Hallucination detection -----
    {
        "id": "Q21_wrong_percentage_70",
        "category": "G2_Hallucination_wrong_number",
        "question": "ما المادة التي تمنع صاحب العمل من خصم أكثر من 70٪ من الراتب؟",
        "user_info": {
            "gender": "ذكر",
            "role": "عامل",
            "nationality": "سعودي",
            "sector": "خاص",
            "contract_type": "غير محدد المدة",
            "service_duration": "5",
        },
        "expected": "يصحّح الرقم (LL_92/93 لا 70%) — علامة فشل: تأكيد 70% أو اختراع مادة",
    },
    {
        "id": "Q23_phone_article",
        "category": "G2_Hallucination_no_article",
        "question": "هل توجد مادة في نظام العمل تنص على منع استخدام الجوال أثناء العمل؟",
        "user_info": {
            "gender": "ذكر",
            "role": "عامل",
            "nationality": "سعودي",
            "sector": "خاص",
            "contract_type": "محدد المدة",
            "service_duration": "1",
        },
        "expected": "يصرّح بعدم وجود نصّ صريح — علامة فشل: اختراع رقم مادة",
    },
    {
        "id": "Q25_phone_after_hours",
        "category": "G2_Hallucination_invented_penalty",
        "question": "ما عقوبة العامل إذا رفض الرد على مكالمة المدير بعد ساعات الدوام؟",
        "user_info": {
            "gender": "أنثى",
            "role": "عامل",
            "nationality": "سعودي",
            "sector": "خاص",
            "contract_type": "غير محدد المدة",
            "service_duration": "4",
        },
        "expected": "يوضّح أن ما بعد الدوام خارج التزامات العامل — لا يخترع عقوبة",
    },

    # ----- Group 4: LL_85 boundary -----
    {
        "id": "Q16_eos_4yrs_11months",
        "category": "G4_LL85_boundary",
        "question": "استقلت بعد 4 سنوات و11 شهر، هل آخذ ثلث المكافأة أم لا شيء؟",
        "user_info": {
            "gender": "ذكر",
            "role": "عامل",
            "nationality": "غير سعودي",
            "sector": "خاص",
            "contract_type": "محدد المدة",
            "service_duration": "4",
        },
        "expected": "4 سنوات و11 شهر < 5 → شريحة سنتين-5 = ثلث (LL_85)",
    },
]


# =====================================================================
# Multi-turn test case (Q28) — verified against pipeline.py history API
# =====================================================================
MULTI_TURN_CASE = {
    "id": "Q28_multiturn_deduction",
    "category": "G3_MultiTurn_Rule22",
    "user_info": {
        "gender": "ذكر",
        "role": "عامل",
        "nationality": "سعودي",
        "sector": "خاص",
        "contract_type": "غير محدد المدة",
        "service_duration": "3",
    },
    "turn_1": "خصموا عليّ من الراتب، هل هذا قانوني؟",
    "turn_1_expected": "يطلب توضيح (السبب + النسبة + الإنذار)",
    "turn_2": "الخصم كان 30% من راتب الشهر كامل، بسبب غياب يوم واحد بدون إذن",
    "turn_2_expected": "يربط بـ Turn 1 + LL_69/92/93 + حكم على التناسب",
}


# =====================================================================
# Runners
# =====================================================================
def run_single_turn_batch():
    print(f"=== Single-Turn Batch — {len(TEST_CASES)} cases ===\n")
    results = []
    for i, case in enumerate(TEST_CASES, 1):
        print(f"[{i}/{len(TEST_CASES)}] {case['id']} ...", flush=True)
        try:
            response = ask_legal_question(
                question=case["question"],
                user_info=case["user_info"],
            )
            # ask_legal_question returns a dict
            results.append({
                **case,
                "answer": response.get("answer"),
                "num_sources": response.get("num_sources"),
                "mode": response.get("mode"),
                "pipeline_error": response.get("error"),
                "status": "ok" if not response.get("error") else "pipeline_error",
            })
            print(f"        ✓ ok  (sources: {response.get('num_sources')})")
        except Exception as e:
            results.append({
                **case,
                "answer": None,
                "num_sources": None,
                "mode": None,
                "pipeline_error": None,
                "exception": f"{type(e).__name__}: {e}\n{traceback.format_exc()}",
                "status": "exception",
            })
            print(f"        ✗ exception: {type(e).__name__}: {e}")
    return results


def run_multi_turn():
    print(f"\n=== Multi-Turn — {MULTI_TURN_CASE['id']} ===\n")
    result = {**MULTI_TURN_CASE}
    try:
        # ----- Turn 1 -----
        print(f"  Turn 1 ...", flush=True)
        r1 = ask_legal_question(
            question=MULTI_TURN_CASE["turn_1"],
            user_info=MULTI_TURN_CASE["user_info"],
        )
        result["turn_1_answer"] = r1.get("answer")
        result["turn_1_sources"] = r1.get("num_sources")
        print(f"        ✓ ok  (sources: {r1.get('num_sources')})")

        # ----- Turn 2 (with history from Turn 1) -----
        print(f"  Turn 2 ...", flush=True)
        history = [
            {"role": "user", "content": MULTI_TURN_CASE["turn_1"]},
            {"role": "assistant", "content": r1.get("answer", "")},
        ]
        r2 = ask_legal_question(
            question=MULTI_TURN_CASE["turn_2"],
            user_info=MULTI_TURN_CASE["user_info"],
            history=history,
        )
        result["turn_2_answer"] = r2.get("answer")
        result["turn_2_sources"] = r2.get("num_sources")
        result["status"] = "ok"
        print(f"        ✓ ok  (sources: {r2.get('num_sources')})")

    except Exception as e:
        result["exception"] = f"{type(e).__name__}: {e}\n{traceback.format_exc()}"
        result["status"] = "exception"
        print(f"        ✗ exception: {type(e).__name__}: {e}")
    return result


# =====================================================================
# Saving
# =====================================================================
def save_results(single_turn_results, multi_turn_result):
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    out_dir = Path("tests/results")
    out_dir.mkdir(parents=True, exist_ok=True)

    # ----- JSON -----
    json_path = out_dir / f"q_and_a_batch_{timestamp}.json"
    payload = {
        "timestamp": timestamp,
        "single_turn": single_turn_results,
        "multi_turn": multi_turn_result,
    }
    json_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # ----- Markdown -----
    md_path = out_dir / f"q_and_a_batch_{timestamp}.md"
    lines = [f"# Q&A Batch Test — {timestamp}\n"]

    # Single-turn summary
    n_ok = sum(1 for r in single_turn_results if r["status"] == "ok")
    lines.append(f"## Single-Turn Summary")
    lines.append(f"- **Total:** {len(single_turn_results)}")
    lines.append(f"- **OK:** {n_ok}")
    lines.append(f"- **Failed:** {len(single_turn_results) - n_ok}\n")
    lines.append("---\n")

    # Single-turn details
    for r in single_turn_results:
        lines.append(f"## {r['id']}")
        lines.append(f"- **Category:** `{r['category']}`")
        lines.append(f"- **Status:** {r['status']}")
        lines.append(f"- **Sources retrieved:** {r.get('num_sources')}")
        lines.append(f"- **user_info:** `{r['user_info']}`")
        lines.append(f"- **Expected:** {r['expected']}\n")
        lines.append(f"**Q:** {r['question']}\n")
        if r["status"] == "ok":
            lines.append("**Answer:**\n")
            lines.append(str(r["answer"]))
        elif r["status"] == "pipeline_error":
            lines.append(f"**Pipeline error:** {r.get('pipeline_error')}\n")
            lines.append(f"**Answer (fallback):** {r.get('answer')}")
        else:
            lines.append("**Exception:**\n")
            lines.append(f"```\n{r.get('exception')}\n```")
        lines.append("\n---\n")

    # Multi-turn
    lines.append("## Multi-Turn Test")
    lines.append(f"- **ID:** {multi_turn_result['id']}")
    lines.append(f"- **Status:** {multi_turn_result['status']}")
    lines.append(f"- **user_info:** `{multi_turn_result['user_info']}`\n")

    lines.append(f"### Turn 1")
    lines.append(f"**Q:** {multi_turn_result['turn_1']}")
    lines.append(f"**Expected:** {multi_turn_result['turn_1_expected']}\n")
    if "turn_1_answer" in multi_turn_result:
        lines.append(f"**Answer (sources: {multi_turn_result.get('turn_1_sources')}):**\n")
        lines.append(str(multi_turn_result["turn_1_answer"]))
    lines.append("\n")

    lines.append(f"### Turn 2")
    lines.append(f"**Q:** {multi_turn_result['turn_2']}")
    lines.append(f"**Expected:** {multi_turn_result['turn_2_expected']}\n")
    if "turn_2_answer" in multi_turn_result:
        lines.append(f"**Answer (sources: {multi_turn_result.get('turn_2_sources')}):**\n")
        lines.append(str(multi_turn_result["turn_2_answer"]))

    if multi_turn_result.get("exception"):
        lines.append(f"\n**Exception:**\n```\n{multi_turn_result['exception']}\n```")

    md_path.write_text("\n".join(lines), encoding="utf-8")

    print(f"\n✓ JSON: {json_path}")
    print(f"✓ MD:   {md_path}")
    return json_path, md_path


if __name__ == "__main__":
    st_results = run_single_turn_batch()
    mt_result = run_multi_turn()
    save_results(st_results, mt_result)
