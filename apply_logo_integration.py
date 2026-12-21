"""apply_logo_integration.py — Step app.py logo integration"""
from pathlib import Path
import shutil
import datetime

APP_PY = Path("src/ui/app.py")
LOGO_PATH = Path("src/ui/assets/logo.png")
CONFIG_TOML = Path(".streamlit/config.toml")

# --------------------------------------------------------------
# Part 1: إصلاح config.toml (إزالة BOM)
# --------------------------------------------------------------
print("=" * 60)
print("Part 1: Fix config.toml (remove BOM)")
print("=" * 60)
config_content = """[server]
runOnSave = true
headless = false

[browser]
gatherUsageStats = false
"""
CONFIG_TOML.parent.mkdir(parents=True, exist_ok=True)
CONFIG_TOML.write_text(config_content, encoding="utf-8")
print(f"OK: {CONFIG_TOML} rewritten without BOM ({len(config_content)} chars)")

# --------------------------------------------------------------
# Part 2: backup + rewrite app.py
# --------------------------------------------------------------
print()
print("=" * 60)
print("Part 2: app.py logo integration")
print("=" * 60)

for p in [APP_PY, LOGO_PATH]:
    if not p.exists():
        print(f"FAIL: {p} not found")
        raise SystemExit(1)

ts = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
backup = APP_PY.with_name(f"app.py.bak_pre_logo_{ts}")
shutil.copy2(APP_PY, backup)
print(f"Backup: {backup.name}")

new_content = '''"""
src/ui/app.py
=============
نقطة الدخول لـ Component 10 - منصة وفق.
"""
import sys
import base64
from pathlib import Path
import streamlit as st
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))

LOGO_PATH = Path(__file__).parent / "assets" / "logo.png"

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

@st.cache_data
def _load_logo_b64() -> str:
    if LOGO_PATH.exists():
        return base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
    return ""

_LOGO_B64 = _load_logo_b64()

st.set_page_config(
    page_title="وِفق - Wifq",
    page_icon=Image.open(LOGO_PATH) if LOGO_PATH.exists() else "⚖️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    [data-testid="stSidebar"] { display: none !important; }
    [data-testid="collapsedControl"] { display: none !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

init_session()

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

if st.session_state.get("logged_in"):
    logo_html = (
        f'<img src="data:image/png;base64,{_LOGO_B64}" '
        f'style="height: 1.8rem; vertical-align: middle; margin-left: 0.5rem;" '
        f'alt="وِفق" />'
        if _LOGO_B64 else "⚖️"
    )
    st.markdown(
        f"""
        <div style="margin-top: 3rem; padding: 1rem 0; 
                    border-top: 1px solid rgba(255, 255, 255, 0.06); 
                    text-align: center; color: #6b7280; 
                    font-size: 0.78rem; direction: rtl;">
            {logo_html}
            استشارتك القانونية و تحليل عقدك وفق نظام العمل السعودي
        </div>
        """,
        unsafe_allow_html=True,
    )
'''

APP_PY.write_text(new_content, encoding="utf-8")
print(f"OK: app.py rewritten ({len(new_content)} chars)")
print()
print("Done. Steps to see changes:")
print("  1. Stop streamlit (Ctrl+C in the terminal where it is running)")
print("  2. Restart: .\\run_ui.ps1")
print("  3. Look at browser tab icon + scroll to bottom of page for footer")
