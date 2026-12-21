# """
# src/ui/app.py
# =============
# نقطة الدخول لـ Component 10 - منصة وفق.
# """
# import sys
# import base64
# from pathlib import Path
# import streamlit as st

# sys.path.insert(0, str(Path(__file__).parent))
# from theme import inject_global_theme

# LOGO_PATH = Path(__file__).parent / "assets" / "logo.png"

# # ════════════════════════════════════════════════════════════
# # set_page_config أوّل أمر من Streamlit
# # ════════════════════════════════════════════════════════════
# st.set_page_config(
#     page_title="وِفق - Wifq",
#     page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else "⚖️",
#     layout="centered",
#     initial_sidebar_state="collapsed",
# )

# # ════════════════════════════════════════════════════════════
# # 🎨 Inject unified Wifq theme (theme.py)
# # ════════════════════════════════════════════════════════════
# inject_global_theme()


# # ════════════════════════════════════════════════════════════
# # Global Zoom Fix — تعويض تصميم 75% للعرض على 100%
# #
# # ملاحظة مهمّة: Streamlit/BaseWeb يُنشئ الـ popovers (قوائم selectbox،
# # modals، tooltips) كـ portals خارج .stApp مباشرة في <body>.
# # لذلك يجب تطبيق نفس zoom عليها، وإلّا تبدو أكبر بنسبة 1/0.75.
# #
# # الحلّ الموحَّد (2026-05-26): تطبيق نفس آليّة `zoom` على الـ popover
# # بدل `transform: scale + translateX` السحريّ. السبب:
# #   - `zoom` و `transform: scale` لا يُنتجان نفس البكسلات (rounding مختلف).
# #   - `translateX(-38px)` قيمة hardcoded تنزاح على عروض الشاشات المختلفة.
# # توحيد الـ zoom يضمن تطابقاً بكسليّاً تامّاً بين الـ combobox والقائمة
# # المنسدلة في الحجم والموقع على الجوّال واللابتوب.
# # ════════════════════════════════════════════════════════════
# st.markdown("""
# <style>
# .stApp {
#     zoom: 0.75;
# }

# /* تطبيق نفس zoom على الـ popover (المُنشَأ كـ portal خارج .stApp)
#    لضمان تطابق بكسليّ تامّ مع الـ combobox في الحجم والموقع. */
# div[data-baseweb="popover"] {
#     zoom: 0.75 !important;
# }
# </style>
# """, unsafe_allow_html=True)

# # ════════════════════════════════════════════════════════════
# # استيراد session والصفحات
# # ════════════════════════════════════════════════════════════
# from session import (
#     init_session,
#     LOGIN, MODE_SELECT, USER_INFO, GENERAL_CHAT,
#     UPLOAD, DASHBOARD, CONTRACT_CHAT,
# )

# from screens import login as login_page
# from screens import mode_select as mode_select_page
# from screens import user_info as user_info_page
# from screens import general_chat as general_chat_page
# from screens import upload as upload_page
# from screens import dashboard as dashboard_page
# from screens import contract_chat as contract_chat_page

# # ════════════════════════════════════════════════════════════
# # تحميل الشعار كـ base64
# # ════════════════════════════════════════════════════════════
# @st.cache_data
# def _load_logo_b64() -> str:
#     if LOGO_PATH.exists():
#         return base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
#     return ""

# _LOGO_B64 = _load_logo_b64()

# # ════════════════════════════════════════════════════════════
# # تهيئة الحالة
# # ════════════════════════════════════════════════════════════
# init_session()

# # ════════════════════════════════════════════════════════════
# # 🔐 Password Gate — حماية المنصّة من الوصول غير المصرّح به
# # ════════════════════════════════════════════════════════════
# from auth_gate import check_password
# if not check_password():
#     st.stop()

# current = st.session_state.current_screen

# # ════════════════════════════════════════════════════════════
# # شعار أعلى الشاشات
# # ════════════════════════════════════════════════════════════
# if _LOGO_B64:
#     _is_login = current == LOGIN
#     _header_pad = "-1rem 0 0.5rem" if _is_login else "-2rem 0 0.2rem"
#     _logo_height = "10rem"
#     _header_cls = "wifq-app-header wifq-app-header--compact" if _is_login else "wifq-app-header"
#     st.markdown(
#         f"""
#         <div class="{_header_cls}" style="text-align: center; padding: {_header_pad};">
#             <img src="data:image/png;base64,{_LOGO_B64}"
#                  class="wifq-app-logo"
#                  style="height: {_logo_height};
#                         max-width: 360px;
#                         object-fit: contain;
#                         mix-blend-mode: multiply;"
#                  alt="وِفق" />
#         </div>
#         """,
#         unsafe_allow_html=True,
#     )

# # ════════════════════════════════════════════════════════════
# # Router
# # ════════════════════════════════════════════════════════════
# SCREEN_RENDERERS = {
#     LOGIN: login_page.render,
#     MODE_SELECT: mode_select_page.render,
#     USER_INFO: user_info_page.render,
#     GENERAL_CHAT: general_chat_page.render,
#     UPLOAD: upload_page.render,
#     DASHBOARD: dashboard_page.render,
#     CONTRACT_CHAT: contract_chat_page.render,
# }

# renderer = SCREEN_RENDERERS.get(current)

# if renderer is None:
#     st.error(f"شاشة غير معروفة: {current}")
#     if st.button("العودة إلى تسجيل الدخول"):
#         st.session_state.current_screen = LOGIN
#         st.rerun()
# else:
#     renderer()

# # ════════════════════════════════════════════════════════════
# # Footer — مُخفى في شاشات الـ chat (chat_input sticky يتعارض معه)
# # ════════════════════════════════════════════════════════════
# _HIDE_FOOTER_ON = {CONTRACT_CHAT, GENERAL_CHAT}
# if current not in _HIDE_FOOTER_ON:
#     logo_img = (
#         f'<img src="data:image/png;base64,{_LOGO_B64}" '
#         f'style="height: 2.2rem; vertical-align: middle; margin: 0 0.4rem; '
#         f'mix-blend-mode: multiply;" '
#         f'alt="وِفق" />'
#         if _LOGO_B64 else '⚖️ منصّة <strong style="color: #1a4332;">وِفق</strong>'
#     )
#     st.markdown(
#         f"""
#         <div style="margin-top: 3rem; padding: 1.25rem 0 0.75rem 0;
#                     border-top: 1px solid #e8e4d4;
#                     text-align: center; color: #5c6b62;
#                     font-size: 0.9rem; direction: rtl; line-height: 1.9;">
#             {logo_img} نبسّط الوصول للمعلومة القانونية بثقة وموثوقيّة<br>
#             <span style="font-size: 0.78rem; opacity: 0.9; color: #6b7c5c;">
#                 بمرجعيّة نظام العمل السعودي
#             </span>
#         </div>
#         """,
#         unsafe_allow_html=True,
#     )



"""
src/ui/app.py
=============
نقطة الدخول لـ Component 10 - منصة وفق.
"""
import sys
import base64
from pathlib import Path
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))
from theme import inject_global_theme

LOGO_PATH = Path(__file__).parent / "assets" / "logo.png"

# ════════════════════════════════════════════════════════════
# set_page_config أوّل أمر من Streamlit
# ════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="وِفق - Wifq",
    page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else "⚖️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ════════════════════════════════════════════════════════════
# 🎨 Inject unified Wifq theme (theme.py)
# ════════════════════════════════════════════════════════════
inject_global_theme()


# ════════════════════════════════════════════════════════════
# Global Zoom Fix — تعويض تصميم 75% للعرض على 100%
#
# ملاحظة مهمّة: Streamlit/BaseWeb يُنشئ الـ popovers (قوائم selectbox،
# modals، tooltips) كـ portals خارج .stApp مباشرة في <body>.
# لذلك يجب تطبيق نفس zoom عليها، وإلّا تبدو أكبر بنسبة 1/0.75.
#
# الحلّ الموحَّد (2026-05-26): تطبيق نفس آليّة `zoom` على الـ popover
# بدل `transform: scale + translateX` السحريّ. السبب:
#   - `zoom` و `transform: scale` لا يُنتجان نفس البكسلات (rounding مختلف).
#   - `translateX(-38px)` قيمة hardcoded تنزاح على عروض الشاشات المختلفة.
# توحيد الـ zoom يضمن تطابقاً بكسليّاً تامّاً بين الـ combobox والقائمة
# المنسدلة في الحجم والموقع على الجوّال واللابتوب.
# ════════════════════════════════════════════════════════════
st.markdown("""
<style>
.stApp {
    zoom: 0.75;
}

/* تطبيق نفس zoom على الـ popover (المُنشَأ كـ portal خارج .stApp)
   لضمان تطابق بكسليّ تامّ مع الـ combobox في الحجم والموقع. */
div[data-baseweb="popover"] {
    zoom: 0.75 !important;
}
</style>
""", unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════
# استيراد session والصفحات
# ════════════════════════════════════════════════════════════
from session import (
    init_session,
    LOGIN, MODE_SELECT, USER_INFO, GENERAL_CHAT,
    UPLOAD, DASHBOARD, CONTRACT_CHAT,
)

from screens import login as login_page
from screens import mode_select as mode_select_page
from screens import user_info as user_info_page
from screens import general_chat as general_chat_page
from screens import upload as upload_page
from screens import dashboard as dashboard_page
from screens import contract_chat as contract_chat_page

# ════════════════════════════════════════════════════════════
# تحميل الشعار كـ base64
# ════════════════════════════════════════════════════════════
@st.cache_data
def _load_logo_b64() -> str:
    if LOGO_PATH.exists():
        return base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
    return ""

_LOGO_B64 = _load_logo_b64()

# ════════════════════════════════════════════════════════════
# تهيئة الحالة
# ════════════════════════════════════════════════════════════
init_session()

# ════════════════════════════════════════════════════════════
# 🧪 Demo Banner — نسخة تجريبية عامة (بدون كلمة مرور)
# ════════════════════════════════════════════════════════════
from auth_gate import show_demo_banner
show_demo_banner()

current = st.session_state.current_screen

# ════════════════════════════════════════════════════════════
# شعار أعلى الشاشات
# ════════════════════════════════════════════════════════════
if _LOGO_B64:
    _is_login = current == LOGIN
    _header_pad = "-1rem 0 0.5rem" if _is_login else "-2rem 0 0.2rem"
    _logo_height = "10rem"
    _header_cls = "wifq-app-header wifq-app-header--compact" if _is_login else "wifq-app-header"
    st.markdown(
        f"""
        <div class="{_header_cls}" style="text-align: center; padding: {_header_pad};">
            <img src="data:image/png;base64,{_LOGO_B64}"
                 class="wifq-app-logo"
                 style="height: {_logo_height};
                        max-width: 360px;
                        object-fit: contain;
                        mix-blend-mode: multiply;"
                 alt="وِفق" />
        </div>
        """,
        unsafe_allow_html=True,
    )

# ════════════════════════════════════════════════════════════
# Router
# ════════════════════════════════════════════════════════════
SCREEN_RENDERERS = {
    LOGIN: login_page.render,
    MODE_SELECT: mode_select_page.render,
    USER_INFO: user_info_page.render,
    GENERAL_CHAT: general_chat_page.render,
    UPLOAD: upload_page.render,
    DASHBOARD: dashboard_page.render,
    CONTRACT_CHAT: contract_chat_page.render,
}

renderer = SCREEN_RENDERERS.get(current)

if renderer is None:
    st.error(f"شاشة غير معروفة: {current}")
    if st.button("العودة إلى تسجيل الدخول"):
        st.session_state.current_screen = LOGIN
        st.rerun()
else:
    renderer()

# ════════════════════════════════════════════════════════════
# Footer — مُخفى في شاشات الـ chat (chat_input sticky يتعارض معه)
# ════════════════════════════════════════════════════════════
_HIDE_FOOTER_ON = {CONTRACT_CHAT, GENERAL_CHAT}
if current not in _HIDE_FOOTER_ON:
    logo_img = (
        f'<img src="data:image/png;base64,{_LOGO_B64}" '
        f'style="height: 2.2rem; vertical-align: middle; margin: 0 0.4rem; '
        f'mix-blend-mode: multiply;" '
        f'alt="وِفق" />'
        if _LOGO_B64 else '⚖️ منصّة <strong style="color: #1a4332;">وِفق</strong>'
    )
    st.markdown(
        f"""
        <div style="margin-top: 3rem; padding: 1.25rem 0 0.75rem 0;
                    border-top: 1px solid #e8e4d4;
                    text-align: center; color: #5c6b62;
                    font-size: 0.9rem; direction: rtl; line-height: 1.9;">
            {logo_img} نبسّط الوصول للمعلومة القانونية بثقة وموثوقيّة<br>
            <span style="font-size: 0.78rem; opacity: 0.9; color: #6b7c5c;">
                بمرجعيّة نظام العمل السعودي
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )