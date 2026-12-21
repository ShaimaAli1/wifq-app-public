# """
# src/ui/utils/backend_bridge.py
# ==============================
# الجسر الوحيد بين الـ UI و backend.
# """
# import sys
# from pathlib import Path
# from typing import Optional
# # ============================================================
# # إعداد المسار — لتمكين الاستيراد من جذر المشروع
# # ============================================================
# _PROJECT_ROOT = Path(__file__).resolve().parents[3]
# if str(_PROJECT_ROOT) not in sys.path:
#     sys.path.insert(0, str(_PROJECT_ROOT))
# # ============================================================
# # 1. General Q&A — ask_legal_question
# # ============================================================
# def ask_legal_question(
#     question: str,
#     user_info: Optional[dict] = None,
#     history: Optional[list] = None,
# ) -> dict:
#     """استدعاء آمن لـ pipeline.ask_legal_question."""
#     try:
#         from src.rag.pipeline import ask_legal_question as _pipeline_func
#         return _pipeline_func(
#             question=question,
#             user_info=user_info,
#             history=history,
#         )
#     except ImportError as e:
#         return {
#             "answer": "❌ تعذّر تحميل النظام (pipeline.py).",
#             "sources": [], "num_sources": 0, "mode": "general",
#             "error": f"ImportError: {str(e)}",
#         }
#     except Exception as e:
#         return {
#             "answer": f"❌ خطأ غير متوقَّع: {type(e).__name__}",
#             "sources": [], "num_sources": 0, "mode": "general",
#             "error": f"{type(e).__name__}: {str(e)}",
#         }
# # ============================================================
# # 2. Contract Segmentation
# # ============================================================
# def segment_contract_pdf(pdf_path: str) -> dict:
#     """
#     استدعاء آمن لـ clause_segmentation_pdf.segment_contract_from_pdf.
#     Args:
#         pdf_path: المسار المطلق لـ PDF محلّيّ.
#     Returns:
#         {
#             "success": bool,
#             "data": dict | None,   # {contract_metadata, clauses, total_clauses}
#             "error": str | None,
#         }
#     """
#     try:
#         from clause_segmentation_pdf import segment_contract_from_pdf
#         result = segment_contract_from_pdf(pdf_path)
#         if result is None:
#             return {
#                 "success": False, "data": None,
#                 "error": "فشل تحليل JSON من Claude. قد يكون العقد غير قابل للقراءة.",
#             }
#         return {"success": True, "data": result, "error": None}
#     except ImportError as e:
#         return {
#             "success": False, "data": None,
#             "error": f"ImportError: {str(e)}",
#         }
#     except Exception as e:
#         return {
#             "success": False, "data": None,
#             "error": f"{type(e).__name__}: {str(e)}",
#         }
# # ============================================================
# # 3. Contract Verification
# # ============================================================
# def verify_contract(segmented_data: dict, user_info: Optional[dict] = None) -> dict:
#     """
#     استدعاء آمن لـ compliance_verifier.verify_contract.
#     Args:
#         segmented_data: dict مخرَج segment_contract_pdf (يحوي contract_metadata + clauses).
#         user_info: dict اختياري يحوي user_role (الذي لا يُستخرَج من PDF).
#     Returns:
#         {
#             "success": bool,
#             "data": dict | None,  # {total_clauses, summary, clauses, non_compliant_clauses}
#             "error": str | None,
#         }
#     """
#     try:
#         from compliance_verifier import verify_contract as _verify
#         # 1. تجميع extracted_values من كلّ الـ clauses
#         extracted_values = {}
#         for clause in segmented_data.get("clauses", []):
#             extracted_values.update(clause.get("extracted_values", {}))
#         # 2. بناء contract_context من metadata + user_info
#         metadata = segmented_data.get("contract_metadata", {})
#         contract_context = {
#             "gender": metadata.get("gender"),
#             "nationality": metadata.get("nationality"),
#             "sector": metadata.get("sector"),
#             "contract_type": metadata.get("contract_type"),
#             "service_years": metadata.get("service_years"),
#         }
#         # user_role لا يُستخرَج من PDF — يأتي من الـ UI
#         if user_info and "user_role" in user_info:
#             contract_context["user_role"] = user_info["user_role"]
#         # 3. الاستدعاء
#         result = _verify(extracted_values, contract_context)
#         return {"success": True, "data": result, "error": None}
#     except Exception as e:
#         return {
#             "success": False, "data": None,
#             "error": f"{type(e).__name__}: {str(e)}",
#         }# ============================================================
# # 4. Contract Follow-up Chat
# # ============================================================
# def ask_contract_followup(
#     question: str,
#     contract_data: dict,
#     verifier_report: dict,
#     user_info: Optional[dict] = None,
#     clause_focus: Optional[str] = None,
#     history: Optional[list] = None,
# ) -> dict:
#     """استدعاء آمن لـ pipeline.ask_contract_followup.
#     Args:
#         question: السؤال بالعربيّة.
#         contract_data: العقد المُقطَّع (من segment_contract_pdf).
#         verifier_report: تقرير المحرّك (من verify_contract).
#         user_info: {"user_role": "عامل" | "صاحب عمل"}.
#         clause_focus: اسم/رقم البند المُسأَل عنه (اختياري).
#     Returns:
#         dict موحَّد: {answer, sources, num_sources, mode,
#                      verifier_reused, clause_focus, [error]}.
#     """
#     try:
#         from src.rag.pipeline import ask_contract_followup as _pipeline_func
#         return _pipeline_func(
#             question=question,
#             contract_data=contract_data,
#             verifier_report=verifier_report,
#             clause_focus=clause_focus,
#             user_info=user_info,
#             history=history,
#         )
#     except ImportError as e:
#         return {
#             "answer": "❌ تعذّر تحميل النظام (pipeline.py).",
#             "sources": [], "num_sources": 0, "mode": "contract_followup",
#             "verifier_reused": False, "clause_focus": clause_focus,
#             "error": f"ImportError: {str(e)}",
#         }
#     except Exception as e:
#         return {
#             "answer": f"❌ خطأ غير متوقَّع: {type(e).__name__}",
#             "sources": [], "num_sources": 0, "mode": "contract_followup",
#             "verifier_reused": False, "clause_focus": clause_focus,
#             "error": f"{type(e).__name__}: {str(e)}",
#         }



"""
src/ui/utils/backend_bridge.py
==============================
الجسر الوحيد بين الـ UI و backend.
"""
import sys
from pathlib import Path
from typing import Optional
# ============================================================
# إعداد المسار — لتمكين الاستيراد من جذر المشروع
# ============================================================
_PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from src.ui.rate_limit import check_rate_limit, increment_rate_limit
# ============================================================
# 1. General Q&A — ask_legal_question
# ============================================================
def ask_legal_question(
    question: str,
    user_info: Optional[dict] = None,
    history: Optional[list] = None,
) -> dict:
    """استدعاء آمن لـ pipeline.ask_legal_question."""
    check_rate_limit()
    try:
        from src.rag.pipeline import ask_legal_question as _pipeline_func
        result = _pipeline_func(
            question=question,
            user_info=user_info,
            history=history,
        )
        increment_rate_limit()
        return result
    except ImportError as e:
        return {
            "answer": "❌ تعذّر تحميل النظام (pipeline.py).",
            "sources": [], "num_sources": 0, "mode": "general",
            "error": f"ImportError: {str(e)}",
        }
    except Exception as e:
        return {
            "answer": f"❌ خطأ غير متوقَّع: {type(e).__name__}",
            "sources": [], "num_sources": 0, "mode": "general",
            "error": f"{type(e).__name__}: {str(e)}",
        }
# ============================================================
# 2. Contract Segmentation
# ============================================================
def segment_contract_pdf(pdf_path: str) -> dict:
    """
    استدعاء آمن لـ clause_segmentation_pdf.segment_contract_from_pdf.
    Args:
        pdf_path: المسار المطلق لـ PDF محلّيّ.
    Returns:
        {
            "success": bool,
            "data": dict | None,   # {contract_metadata, clauses, total_clauses}
            "error": str | None,
        }
    """
    check_rate_limit()
    try:
        from clause_segmentation_pdf import segment_contract_from_pdf
        result = segment_contract_from_pdf(pdf_path)
        if result is None:
            return {
                "success": False, "data": None,
                "error": "فشل تحليل JSON من Claude. قد يكون العقد غير قابل للقراءة.",
            }
        increment_rate_limit()
        return {"success": True, "data": result, "error": None}
    except ImportError as e:
        return {
            "success": False, "data": None,
            "error": f"ImportError: {str(e)}",
        }
    except Exception as e:
        return {
            "success": False, "data": None,
            "error": f"{type(e).__name__}: {str(e)}",
        }
# ============================================================
# 3. Contract Verification
# ============================================================
def verify_contract(segmented_data: dict, user_info: Optional[dict] = None) -> dict:
    """
    استدعاء آمن لـ compliance_verifier.verify_contract.
    Args:
        segmented_data: dict مخرَج segment_contract_pdf (يحوي contract_metadata + clauses).
        user_info: dict اختياري يحوي user_role (الذي لا يُستخرَج من PDF).
    Returns:
        {
            "success": bool,
            "data": dict | None,  # {total_clauses, summary, clauses, non_compliant_clauses}
            "error": str | None,
        }
    """
    try:
        from compliance_verifier import verify_contract as _verify
        # 1. تجميع extracted_values من كلّ الـ clauses
        extracted_values = {}
        for clause in segmented_data.get("clauses", []):
            extracted_values.update(clause.get("extracted_values", {}))
        # 2. بناء contract_context من metadata + user_info
        metadata = segmented_data.get("contract_metadata", {})
        contract_context = {
            "gender": metadata.get("gender"),
            "nationality": metadata.get("nationality"),
            "sector": metadata.get("sector"),
            "contract_type": metadata.get("contract_type"),
            "service_years": metadata.get("service_years"),
        }
        # user_role لا يُستخرَج من PDF — يأتي من الـ UI
        if user_info and "user_role" in user_info:
            contract_context["user_role"] = user_info["user_role"]
        # 3. الاستدعاء
        result = _verify(extracted_values, contract_context)
        return {"success": True, "data": result, "error": None}
    except Exception as e:
        return {
            "success": False, "data": None,
            "error": f"{type(e).__name__}: {str(e)}",
        }# ============================================================
# 4. Contract Follow-up Chat
# ============================================================
def ask_contract_followup(
    question: str,
    contract_data: dict,
    verifier_report: dict,
    user_info: Optional[dict] = None,
    clause_focus: Optional[str] = None,
    history: Optional[list] = None,
) -> dict:
    """استدعاء آمن لـ pipeline.ask_contract_followup.
    Args:
        question: السؤال بالعربيّة.
        contract_data: العقد المُقطَّع (من segment_contract_pdf).
        verifier_report: تقرير المحرّك (من verify_contract).
        user_info: {"user_role": "عامل" | "صاحب عمل"}.
        clause_focus: اسم/رقم البند المُسأَل عنه (اختياري).
    Returns:
        dict موحَّد: {answer, sources, num_sources, mode,
                     verifier_reused, clause_focus, [error]}.
    """
    check_rate_limit()
    try:
        from src.rag.pipeline import ask_contract_followup as _pipeline_func
        result = _pipeline_func(
            question=question,
            contract_data=contract_data,
            verifier_report=verifier_report,
            clause_focus=clause_focus,
            user_info=user_info,
            history=history,
        )
        increment_rate_limit()
        return result
    except ImportError as e:
        return {
            "answer": "❌ تعذّر تحميل النظام (pipeline.py).",
            "sources": [], "num_sources": 0, "mode": "contract_followup",
            "verifier_reused": False, "clause_focus": clause_focus,
            "error": f"ImportError: {str(e)}",
        }
    except Exception as e:
        return {
            "answer": f"❌ خطأ غير متوقَّع: {type(e).__name__}",
            "sources": [], "num_sources": 0, "mode": "contract_followup",
            "verifier_reused": False, "clause_focus": clause_focus,
            "error": f"{type(e).__name__}: {str(e)}",
        }