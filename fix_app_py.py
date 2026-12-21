"""fix_app_py — إصلاح ترتيب set_page_config + نصّ Footer الأكاديميّ"""
from pathlib import Path
import shutil
import datetime

APP_PY = Path("src/ui/app.py")
LOGO_PATH = Path("src/ui/assets/logo.png")

# نسخة احتياطيّة
ts = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
backup = APP_PY.with_name(f"app.py.bak_pre_fix_{ts}")
shutil.copy2(APP_PY, backup)
print(f"Backup: {backup.name}")

new_content = '''"""
src/ui/app.py
=============
نقطة الدخول لـ Component 10 - منصة وفق.
"""
import sys
from pathlib import Path
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))

LOGO_PATH = Path(__file__).parent / "assets" / "logo.png"

# ════════════════════════════════════════════════════════════
# يجب أن يكون set_page_config الأمر الأول من Streamlit
# لا أي st.cache_data أو st.markdown قبله
# ════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="وِفق - Wifq",
    page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else "⚖️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ════════════════════════════════════════════════════════════
# CSS عالمي - إخفاء sidebar (الآن آمن لأن set_page_config تم)
# ════════════════════════════════════════════════════════════
st.markdown(
    """
    <style>
    [data-testid="stSidebar"] { display: none !important; }
    [data-testid="collapsedControl"] { display: none !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ════════════════════════════════════════════════════════════
# استيراد session والصفحات (بعد set_page_config)
# ════════════════════════════════════════════════════════════
from session import (
    init_session,
    LOGIN, MODE_SELECT, USER_INFO, GENERAL_CHAT,
    UPLOAD, DASHBOARD, CONTRACT_CHAT,
)
from pages import login as login_page
from pages import mode_select as mode_select_page
from pages import user_info as user_info_page
from pages import general_chat as general_chat_page
from pages import upload as upload_page
from pages import dashboard as dashboard_page
from pages import contract_chat as contract_chat_page

# ════════════════════════════════════════════════════════════
# تهيئة الحالة
# ════════════════════════════════════════════════════════════
init_session()

# ════════════════════════════════════════════════════════════
# الـ Router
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

current = st.session_state.current_screen
renderer = SCREEN_RENDERERS.get(current)

if renderer is None:
    st.error(f"شاشة غير معروفة: {current}")
    if st.button("العودة إلى تسجيل الدخول"):
        st.session_state.current_screen = LOGIN
        st.rerun()
else:
    renderer()

# ════════════════════════════════════════════════════════════
# Footer (يظهر بعد تسجيل الدخول) - النصّ الأكاديمي
# ════════════════════════════════════════════════════════════
if st.session_state.get("logged_in"):
    st.markdown(
        """
        <div style="margin-top: 3rem; padding: 1rem 0; 
                    border-top: 1px solid rgba(255, 255, 255, 0.06); 
                    text-align: center; color: #6b7280; 
                    font-size: 0.78rem; direction: rtl; line-height: 1.6;">
            ⚖️ منصّة <strong style="color: #d4a017;">وِفق</strong> · مشروع تخرّج في الذكاء الاصطناعي · 2026<br>
            <span style="font-size: 0.72rem; opacity: 0.85;">نظام تحليل قانوني مبني على RAG وعتبات قانونية موثّقة</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
'''

APP_PY.write_text(new_content, encoding="utf-8")
print(f"OK: app.py rewritten ({len(new_content)} chars)")
print()
print("Changes:")
print("  1. set_page_config now FIRST st command (fixes error)")
print("  2. CSS sidebar hide AFTER set_page_config (will now run)")
print("  3. Removed PIL/base64 (not needed, page_icon takes file path)")
print("  4. New footer text: academic version with RAG mention")
print()
print("Next: just SAVE in Cursor (or refresh browser) - runOnSave will reload")
