# -*- coding: utf-8 -*-
"""
run_quick_test.py — اختبار سريع لسؤال واحد
Location: C:\\labor-chatbot\\tests\\run_quick_test.py
Run:      python tests\\run_quick_test.py
"""
from __future__ import annotations
from pathlib import Path
import sys

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.rag.pipeline import ask_legal_question  # noqa: E402


QUESTION = "استقلت بعد 4 سنوات و11 شهر، هل آخذ ثلث المكافأة أم لا شيء؟"

USER_INFO = {
    "gender": "أنثى",
    "role": "عامل",
    "nationality": "سعودي",
    "sector": "خاص",
    "contract_type": "غير محدد المدة",
    "service_duration": "4",
}

EXPECTED = "ثلث المكافأة (4.92 < 5، ضمن شريحة سنتين-5)"

if __name__ == "__main__":
    print("=" * 60)
    print(f"Q: {QUESTION}")
    print(f"user_info: {USER_INFO}")
    print(f"Expected: {EXPECTED}")
    print("=" * 60)

    r = ask_legal_question(question=QUESTION, user_info=USER_INFO)
    print(f"\nSources retrieved: {r.get('num_sources')}")
    print(f"Mode: {r.get('mode')}\n")
    print("--- ANSWER ---\n")
    print(r.get("answer"))
    print("\n--- END ---")
