"""
src/ui/session.py
=================
إدارة st.session_state للـ Component 10.
تركيز كل الحالة (الشاشة الحالية + معلومات المستخدم + بيانات العقد + الـ chat history)
في وحدة واحدة → مصدر حقيقة وحيد (single source of truth) لجميع الشاشات الـ 7.
"""
import streamlit as st
from typing import Literal
# ============================================================
# معرّفات الشاشات الـ 7 — مستخدَمة من app.py router
# ============================================================
LOGIN = "login"
MODE_SELECT = "mode_select"
USER_INFO = "user_info"
GENERAL_CHAT = "general_chat"
UPLOAD = "upload"
DASHBOARD = "dashboard"
CONTRACT_CHAT = "contract_chat"
# ============================================================
# قيم الحالة الافتراضيّة
# ============================================================
DEFAULT_STATE = {
    # ---- التنقّل ----
    "current_screen": MODE_SELECT,
    "logged_in": False,
    # ---- اختيار الوضع (شاشة 2) ----
    # القيم الممكنة: "general" | "contract" | None
    "mode": None,
    # ---- معلومات المستخدم (شاشة 3 — فورم الوضع العامّ) ----
    "user_info": {
        "gender": None,            # "ذكر" | "أنثى"
        "user_role": None,         # "عامل" | "صاحب عمل"
        "nationality": None,       # "سعودي" | "غير سعودي"
        "sector": None,            # "خاص" | "غير ربحي" | "منزلي" | "غير محدد"
        "contract_type": None,     # "محدد_المدة" | "غير_محدد_المدة" (صيغة الـ backend)
        "service_years": 0.0,      # float ضمن [0.0, 50.0]
    },
    # ---- وضع تحليل العقد ----
    "user_role_for_contract": None,
    "contract_path": None,
    "contract_segmented": None,
    "contract_verified": None,
    "contract_metadata": None,
    # ---- سجلّات المحادثة (منفصلة لكلّ وضع) ----
    # الصيغة: [{"role": "user"|"assistant", "content": str}, ...]
    "general_chat_history": [],
    "contract_chat_history": [],
}
# ============================================================
# الـ API العامّ
# ============================================================
def init_session() -> None:
    """تهيئة st.session_state بالقيم الافتراضيّة لكلّ مفتاح مفقود.
    آمن للاستدعاء على كل شاشة (idempotent).
    """
    for key, value in DEFAULT_STATE.items():
        if key not in st.session_state:
            st.session_state[key] = value
def go_to_screen(screen: str) -> None:
    """الانتقال إلى شاشة + إعادة تشغيل الواجهة."""
    st.session_state.current_screen = screen
    st.rerun()
def reset_all() -> None:
    """مسح كلّ الحالة وإعادة التهيئة. يُستخدَم لتسجيل الخروج / إعادة البدء."""
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    init_session()
def reset_chat(mode: Literal["general", "contract"]) -> None:
    """مسح سجلّ المحادثة لوضع محدّد."""
    key = f"{mode}_chat_history"
    st.session_state[key] = []
# ============================================================
# دوال التحقّق
# ============================================================
def is_user_info_complete() -> bool:
    """True إن كانت كلّ الحقول المطلوبة في user_info مُملّاة (الوضع العامّ)."""
    info = st.session_state.get("user_info", {})
    required_text_fields = ["gender", "user_role", "nationality", "sector", "contract_type"]
    if not all(info.get(field) for field in required_text_fields):
        return False
    if info.get("service_years") is None:
        return False
    return True
def is_contract_ready_for_chat() -> bool:
    """True إن كان العقد مرفوعاً ومُحلَّلاً ومتحقّقاً منه."""
    return (
        st.session_state.get("contract_path") is not None
        and st.session_state.get("contract_segmented") is not None
        and st.session_state.get("contract_verified") is not None
    )