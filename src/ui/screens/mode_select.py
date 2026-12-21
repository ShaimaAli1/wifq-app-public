"""شاشة 1 — صفحة خدمات منصّة وِفق (Services Page).
3 خدمات فعّالة مع Smart Routing:
- الاستشارة القانونية (general mode)
- تحليل عقدك (contract mode)
- محادثة حول عقدك (contract mode - same path)
"""
import streamlit as st
from session import go_to_screen, LOGIN, USER_INFO, UPLOAD, GENERAL_CHAT
# ════════════════════════════════════════════
# Lucide Icons (inline SVG - احترافي)
# ════════════════════════════════════════════
ICON_SCALE = """
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" width="56" height="56" style="display:block;margin:auto;">
    <path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/>
    <path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/>
    <path d="M7 21h10"/>
    <path d="M12 3v18"/>
    <path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/>
</svg>
"""
ICON_FILE_CHECK = """
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" width="56" height="56" style="display:block;margin:auto;">
    <path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/>
    <polyline points="14 2 14 8 20 8"/>
    <path d="m9 15 2 2 4-4"/>
</svg>
"""
ICON_CHAT = """
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" width="56" height="56" style="display:block;margin:auto;">
    <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
    <path d="M13 8H7"/>
    <path d="M17 12H7"/>
</svg>
"""
SERVICES_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@300;400;500;700;800;900&display=swap');
.stApp { direction: rtl; }
* { font-family: 'Tajawal', sans-serif !important; }
.main .block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1200px;
}
.services-hero {
    text-align: center;
    margin: 0 0 1.5rem 0;
    direction: rtl;
}
.services-logo {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    margin-bottom: 0.5rem;
    padding-top: -8rem;
}
.services-logo-icon { font-size: 2rem; line-height: 1; }
.services-logo-name {
    font-size: 2.2rem;
    font-weight: 900;
    color: #1B5E3E;
    letter-spacing: -1px;
    padding-top: -8rem;
}
.services-tagline {
    font-size: 1rem;
    color: #1a3329;
    font-weight: 500;
    margin-bottom: 3rem;
}
.services-section-title {
    font-size: 1.6rem;
    color: #1B5E3E;
    font-weight: 800;
    margin: 0 0 0.5rem 0;
}
.services-section-subtitle {
    font-size: 0.95rem;
    color: #6B7280;
    margin: 0;
}
.services-divider {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.8rem;
    margin: 1.25rem auto 2.5rem auto;
    max-width: 320px;
}
.services-divider::before,
.services-divider::after {
    content: '';
    height: 1px;
    flex: 1;
    background: linear-gradient(90deg, transparent, #D4AB43, transparent);
}
.services-divider-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #D4AB43;
}
.service-card {
    background: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 16px;
    padding: 1.75rem 1.5rem;
    text-align: center;
    transition: all 0.3s ease;
    direction: rtl;
    height: 380px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 1rem;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
    margin-bottom: 1rem;
}
.service-card:hover {
    border-color: #D4AB43;
    transform: translateY(-4px);
    box-shadow: 0 12px 28px rgba(212, 171, 67, 0.18);
}
.service-icon-wrapper {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 88px;
    height: 88px;
    border-radius: 50%;
    background: linear-gradient(135deg, #F0E8C2 0%, #FAFAF5 100%);
    color: #1B5E3E;
    margin: 0 auto 1.25rem auto;
    border: 1px solid #B5B677;
}
.service-title {
    width: 100%;
    font-size: 1.3rem;
    font-weight: 800;
    color: #1B5E3E;
    margin: 0 0 0.75rem 0;
    line-height: 1.4;
    min-height: 5.4rem;
    display: block;
    text-align: center;
    padding-top: 0.5rem;
}
.service-description {
    width: 100%;
    font-size: 0.95rem;
    color: #4B5563;
    line-height: 1.7;
    margin-bottom: 0;
    flex-grow: 0;
    min-height: 3.6rem;
    display: block;
    text-align: center;
    padding-top: 0.25rem;
}
div.stButton > button[kind="primary"] {
    background: #D4AB43 !important;
    color: #FFFFFF !important;
    border: none !important;
    font-size: 1rem !important;
    padding: 0.7rem 1.5rem !important;
    font-weight: 700 !important;
    border-radius: 8px !important;
    width: 100%;
    transition: all 0.2s ease !important;
}
div.stButton > button[kind="primary"]:hover {
    background: #B8941A !important;
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(212, 171, 67, 0.4);
}

/* ─── Equal-height cards across columns ─── */
div[data-testid="stHorizontalBlock"] {
    align-items: stretch !important;
}

div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {
    display: flex;
    flex-direction: column;
}

div[data-testid="stHorizontalBlock"] > div[data-testid="column"] > div {
    display: flex;
    flex-direction: column;
    height: 100%;
}

.service-card {
    flex: 1;
}

.wifq-app-header {
    margin-top: -4rem !important;
}
</style>
"""
def _smart_navigate(mode):
    """Smart routing - يتخطّى الخطوات المكتملة.
    - General path: Login -> User Info -> General Chat
    - Contract path: Login -> Upload (البيانات تُستخرَج من العقد مباشرة)
    """
    st.session_state.selected_mode = mode
    # خطوة 1: تسجيل الدخول إن لم يكن مسجّلاً
    if not st.session_state.get("logged_in"):
        go_to_screen(LOGIN)
        return
    # Contract path: مباشرة لـ Upload (لا حاجة لـ User Info)
    if mode == "contract":
        go_to_screen(UPLOAD)
        return
    # General path: يحتاج User Info form
    user_info = st.session_state.get("user_info", {})
    if not user_info or not user_info.get("gender"):
        go_to_screen(USER_INFO)
        return
    go_to_screen(GENERAL_CHAT)
def render():
    """رسم صفحة خدمات وِفق."""
    st.markdown(SERVICES_CSS, unsafe_allow_html=True)
    # Hero
    st.markdown(
    '''
    <div class="services-hero">
        <div class="services-tagline">
            استشارتك و تحليل عقدك وفق نظام العمل السعودي
        </div>
            <h2 class="services-section-title">خدماتنا</h2>
            <p class="services-section-subtitle">اختر الخدمة المناسبة لاحتياجك</p>
            <div class="services-divider"><div class="services-divider-dot"></div></div>
        </div>
        ''',
        unsafe_allow_html=True,
    )
    # 3 Cards فعّالة
    col1, col2, col3 = st.columns(3, gap="medium")
    # ─── Card 1: الاستشارة القانونية ───
    with col1:
        st.markdown(
            f'''
            <div class="service-card">
                <div class="service-icon-wrapper">{ICON_SCALE}</div>
                <h3 class="service-title"> استشارة  قانونية    ذكية</h3>
                <p class="service-description">إجابات قانونية دقيقة مدعومة بالمراجع</p>
            </div>
            ''',
            unsafe_allow_html=True,
        )
        if st.button("ابدأ استشارتك", key="btn_general", type="primary"):
            _smart_navigate("general")
    # ─── Card 2: تحليل عقدك ───
    with col2:
        st.markdown(
            f'''
            <div class="service-card">
                <div class="service-icon-wrapper">{ICON_FILE_CHECK}</div>
                <h3 class="service-title">تحليل عقدك</h3>
                <p class="service-description">مراجعة قانونية فورية لعقد العمل</p>
            </div>
            ''',
            unsafe_allow_html=True,
        )
        if st.button("حلّل عقدك", key="btn_contract", type="primary"):
            _smart_navigate("contract")
    # ─── Card 3: محادثة حول عقدك (نفس مسار contract) ───
    with col3:
        st.markdown(
            f'''
            <div class="service-card">
                <div class="service-icon-wrapper">{ICON_CHAT}</div>
                <h3 class="service-title">محادثة حول عقدك</h3>
                <p class="service-description">مساعد قانوني يفهم عقدك</p>
            </div>
            ''',
            unsafe_allow_html=True,
        )
        if st.button("ابدأ المحادثة", key="btn_followup", type="primary"):
            _smart_navigate("contract")