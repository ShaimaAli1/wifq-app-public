"""Make logo transparent + update app.py footer"""
from PIL import Image
from pathlib import Path
import shutil
import datetime

LOGO_PATH = Path("src/ui/assets/logo.png")
APP_PY = Path("src/ui/app.py")

# ════════════════════════════════════════════════════════════
# Part 1: شفّافيّة الشعار
# ════════════════════════════════════════════════════════════
print("=" * 60)
print("Part 1: Make logo transparent")
print("=" * 60)

if not LOGO_PATH.exists():
    raise SystemExit(f"FAIL: {LOGO_PATH} not found")

# Backup الأصل (الخلفيّة السوداء)
backup_logo = LOGO_PATH.with_suffix(".png.bak_black_bg")
shutil.copy2(LOGO_PATH, backup_logo)
print(f"Backup logo: {backup_logo.name}")

img = Image.open(LOGO_PATH).convert("RGBA")
print(f"Size: {img.size[0]}x{img.size[1]}")

data = img.getdata()
threshold_low = 30
threshold_high = 80

new_data = []
transparent_count = 0
semi_count = 0

for r, g, b, a in data:
    brightness = max(r, g, b)
    if brightness < threshold_low:
        # خلفيّة سوداء → شفّاف تماماً
        new_data.append((r, g, b, 0))
        transparent_count += 1
    elif brightness < threshold_high:
        # حافّة ملتبسة → شفّافيّة جزئيّة لتنعيم الحوافّ
        alpha = int(255 * (brightness - threshold_low) / (threshold_high - threshold_low))
        new_data.append((r, g, b, alpha))
        semi_count += 1
    else:
        # عناصر الشعار → معتم تماماً
        new_data.append((r, g, b, 255))

img.putdata(new_data)
img.save(LOGO_PATH, "PNG")

total = len(data)
print(f"Transparent:  {transparent_count:>8,} / {total:>8,} ({100*transparent_count/total:5.1f}%)")
print(f"Semi-trans:   {semi_count:>8,} / {total:>8,} ({100*semi_count/total:5.1f}%)")
print(f"Opaque:       {total-transparent_count-semi_count:>8,} / {total:>8,}")

# ════════════════════════════════════════════════════════════
# Part 2: تحديث footer في app.py لاستخدام صورة الشعار
# ════════════════════════════════════════════════════════════
print()
print("=" * 60)
print("Part 2: Update app.py footer to embed logo image")
print("=" * 60)

ts = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
backup_app = APP_PY.with_name(f"app.py.bak_pre_logo_footer_{ts}")
shutil.copy2(APP_PY, backup_app)
print(f"Backup app.py: {backup_app.name}")

new_content = '''"""
src/ui/app.py
=============
نقطة الدخول لـ Component 10 - منصة وفق.
"""
import sys
import base64
from pathlib import Path
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))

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
# CSS - إخفاء الشريط الجانبيّ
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
# استيراد session والصفحات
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
# تحميل الشعار كـ base64 (آمن بعد set_page_config)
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
# Footer - شعار شفّاف + نصّ أكاديميّ
# ════════════════════════════════════════════════════════════
if st.session_state.get("logged_in"):
    logo_img = (
        f'<img src="data:image/png;base64,{_LOGO_B64}" '
        f'style="height: 2.2rem; vertical-align: middle; margin: 0 0.4rem;" '
        f'alt="وِفق" />'
        if _LOGO_B64 else '⚖️ منصّة <strong style="color: #d4a017;">وِفق</strong>'
    )
    st.markdown(
        f"""
        <div style="margin-top: 3rem; padding: 1rem 0; 
                    border-top: 1px solid rgba(255, 255, 255, 0.06); 
                    text-align: center; color: #6b7280; 
                    font-size: 0.78rem; direction: rtl; line-height: 1.8;">
            {logo_img} · مشروع تخرّج في الذكاء الاصطناعي · 2026<br>
            <span style="font-size: 0.72rem; opacity: 0.85;">نظام تحليل قانوني مبني على RAG وعتبات قانونية موثّقة</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
'''

APP_PY.write_text(new_content, encoding="utf-8")
print(f"OK: app.py rewritten ({len(new_content)} chars)")
print()
print("=" * 60)
print("DONE. احفظي في Cursor وستظهر:")
print("=" * 60)
print("  1. Favicon: شعار شفّاف (يندمج مع تبويب المتصفّح)")
print("  2. Footer: صورة الشعار بدل النصّ + التاريخ والوصف")
print()
print("التالي: ارفعي pages/mode_select.py لتحديث الـ header الكبير")
