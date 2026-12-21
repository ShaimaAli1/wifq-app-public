"""شاشة 3 — User Info Form (الوضع العامّ فقط).

تجمع الـ 6 متغيّرات الأساسيّة لتخصيص الإجابات عبر Rule 9 في الـ backend:
gender + user_role + nationality + sector + contract_type + service_years

التصميم متطابق مع شاشة Services + Login.
ترتيب الحقول صفّاً-بصفّ لضمان المحاذاة في كلّ الحالات.
"""
import streamlit as st
from session import go_to_screen, GENERAL_CHAT, MODE_SELECT
from components.step_progress import render_step_progress
from utils.constants import (
    GENDER_OPTIONS, USER_ROLE_OPTIONS, NATIONALITY_OPTIONS,
    SECTOR_OPTIONS, CONTRACT_TYPE_OPTIONS,
    SERVICE_YEARS_MIN, SERVICE_YEARS_MAX, SERVICE_YEARS_STEP,
    SERVICE_YEARS_DEFAULT,
)


# ════════════════════════════════════════════════════════════
# Icon — Lucide user-check
# ════════════════════════════════════════════════════════════
ICON_USER_CHECK = """
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
     stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"
     width="40" height="40" style="display:block;margin:auto;">
    <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>
    <circle cx="9" cy="7" r="4"/>
    <polyline points="16 11 18 13 22 9"/>
</svg>
"""


USER_INFO_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@300;400;500;700;800;900&display=swap');

.stApp { direction: rtl; }
* { font-family: 'Tajawal', sans-serif !important; }

.main .block-container {
    max-width: 900px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* ────────────────────────────────────────
   Section heading — نفس نمط Services
   ──────────────────────────────────────── */
.userinfo-hero {
    text-align: center;
    margin: 0 0 2rem 0;
    direction: rtl;
}

.userinfo-icon-wrapper {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 64px;
    height: 64px;
    border-radius: 50%;
    background: linear-gradient(135deg, #F0E8C2 0%, #FAFAF5 100%);
    color: #1B5E3E;
    margin: 0 auto 1rem auto;
    border: 1px solid #B5B677;
}

.userinfo-section-title {
    font-size: 1.6rem;
    color: #1B5E3E;
    font-weight: 800;
    margin: 0 0 0.5rem 0;
}

.userinfo-section-subtitle {
    font-size: 0.95rem;
    color: #6B7280;
    line-height: 1.7;
    max-width: 36rem;
    margin: 0 auto !important;
    text-align: center !important;
    direction: rtl;
}

/* صفّ خاصّ للأيقونة فوق الحقول */
.userinfo-icon-below {
    display: flex;
    justify-content: center;
    align-items: center;
    margin: 0 0 1.75rem 0;
}

.userinfo-divider {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.8rem;
    margin: 1.25rem auto 2.5rem auto;
    max-width: 320px;
}

.userinfo-divider::before,
.userinfo-divider::after {
    content: '';
    height: 1px;
    flex: 1;
    background: linear-gradient(90deg, transparent, #D4AB43, transparent);
}

.userinfo-divider-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #D4AB43;
}

/* ────────────────────────────────────────
   تقليل المسافة بين صفوف الحقول
   ──────────────────────────────────────── */
div[data-testid="stHorizontalBlock"] {
    margin-bottom: 0.4rem !important;
}

/* ────────────────────────────────────────
   Labels — لون أخضر + وزن 700
   ──────────────────────────────────────── */
div[data-testid="stSelectbox"] label,
div[data-testid="stNumberInput"] label {
    direction: rtl !important;
    text-align: right !important;
    color: #1B5E3E !important;
    font-size: 0.9rem !important;
    font-weight: 700 !important;
    padding-bottom: 0.4rem !important;
}

div[data-testid="stSelectbox"] label p,
div[data-testid="stNumberInput"] label p {
    color: #1B5E3E !important;
    font-weight: 700 !important;
}

/* ────────────────────────────────────────
   Selectbox + Number input styling
   ──────────────────────────────────────── */
.stApp,
.stApp input,
.stApp select {
    color-scheme: light !important;
}

div[data-testid="stSelectbox"] > div > div,
div[data-testid="stNumberInput"] input {
    background-color: #FFFFFF !important;
    border: 1.5px solid #E5E7EB !important;
    border-radius: 8px !important;
    color: #1F2937 !important;
    font-size: 1rem !important;
    direction: rtl !important;
    text-align: right !important;
    min-height: 2.85rem;
    transition: all 0.2s ease;
}

div[data-testid="stSelectbox"] > div > div:hover,
div[data-testid="stNumberInput"] input:hover {
    border-color: #B5B677 !important;
}

div[data-testid="stSelectbox"] > div > div:focus-within,
div[data-testid="stNumberInput"] input:focus {
    border-color: #D4AB43 !important;
    box-shadow: 0 0 0 3px rgba(212, 171, 67, 0.2) !important;
    outline: none !important;
}

div[data-testid="stSelectbox"] div[role="combobox"] {
    color: #1F2937 !important;
    background: transparent !important;
}

/* placeholder "اختر..." يصبح أوضح */
div[data-testid="stSelectbox"] div[role="combobox"] > div:first-child {
    color: #9CA3AF !important;
}

/* ────────────────────────────────────────
   إصلاح القائمة المنسدلة (الخلفيّة السوداء)
   ──────────────────────────────────────── */
ul[data-baseweb="menu"],
div[data-baseweb="popover"] ul {
    background: #FFFFFF !important;
    border: 1px solid #E5E7EB !important;
    border-radius: 8px !important;
    box-shadow: 0 12px 28px rgba(26, 67, 50, 0.10) !important;
}

ul[data-baseweb="menu"] li,
div[data-baseweb="popover"] li,
li[role="option"],
ul[role="listbox"] li {
    background: #FFFFFF !important;
    color: #1F2937 !important;
    direction: rtl !important;
    text-align: right !important;
    padding: 0.35rem 0.9rem !important;
    font-size: 0.88rem !important;
    min-height: unset !important;
    height: auto !important;
    line-height: 1.4 !important;
    transition: all 0.15s ease;
}

/* تجاوز أيّ container داخليّ يفرض ارتفاعاً */
ul[data-baseweb="menu"] li > *,
div[data-baseweb="popover"] li > * {
    min-height: unset !important;
    padding: 0 !important;
    margin: 0 !important;
}

ul[data-baseweb="menu"] li:hover,
div[data-baseweb="popover"] li:hover,
ul[data-baseweb="menu"] li[aria-selected="true"] {
    background: linear-gradient(135deg, #F0E8C2 0%, #FAFAF5 100%) !important;
    color: #1B5E3E !important;
}

div[data-testid="stSelectbox"] svg {
    color: #1B5E3E !important;
}

/* ────────────────────────────────────────
   ملاحظة معلوماتيّة بديلاً عن حقل مدّة الخدمة
   ──────────────────────────────────────── */
.userinfo-empty-note {
    background: rgba(255, 252, 245, 0.6);
    border: 1px dashed rgba(212, 171, 67, 0.35);
    border-radius: 8px;
    padding: 0.9rem 1rem;
    color: #6B7280;
    font-size: 0.85rem;
    text-align: center;
    margin-top: 1.75rem;
    line-height: 1.6;
}

/* ────────────────────────────────────────
   حاوية الأزرار — قريبة من الحقول
   ──────────────────────────────────────── */
.userinfo-buttons-spacer { height: 1.2rem; }

/* ────────────────────────────────────────
   Primary button — ذهبيّ (يماثل Services)
   ──────────────────────────────────────── */
div.stButton > button[kind="primary"] {
    background: #D4AB43 !important;
    color: #FFFFFF !important;
    border: none !important;
    font-size: 1rem !important;
    padding: 0.75rem 1.5rem !important;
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

/* ────────────────────────────────────────
   Secondary button (رجوع) — أبيض outlined
   ──────────────────────────────────────── */
div.stButton > button[kind="secondary"],
div.stButton > button:not([kind="primary"]) {
    background: #FFFFFF !important;
    color: #1B5E3E !important;
    border: 1.5px solid #D4CFB8 !important;
    font-size: 1rem !important;
    padding: 0.75rem 1.5rem !important;
    font-weight: 600 !important;
    border-radius: 8px !important;
    width: 100%;
    transition: all 0.2s ease !important;
}

div.stButton > button[kind="secondary"]:hover,
div.stButton > button:not([kind="primary"]):hover {
    border-color: #1B5E3E !important;
    background: #FAF8F3 !important;
}

/* ────────────────────────────────────────
   Alert (st.error)
   ──────────────────────────────────────── */
[data-testid="stAlert"] {
    direction: rtl !important;
    text-align: right !important;
    border-radius: 8px !important;
    border: 1px solid rgba(197, 160, 89, 0.35) !important;
    background: rgba(255, 252, 245, 0.95) !important;
}

/* ────────────────────────────────────────
   أزرار +/− في حقل number_input
   ──────────────────────────────────────── */
div[data-testid="stNumberInput"] button,
div[data-testid="stNumberInputStepUp"],
div[data-testid="stNumberInputStepDown"] {
    background-color: #FFFFFF !important;
    color: #1B5E3E !important;
    border: 1.5px solid #E5E7EB !important;
    border-radius: 6px !important;
    transition: all 0.2s ease !important;
}

div[data-testid="stNumberInput"] button:hover,
div[data-testid="stNumberInputStepUp"]:hover,
div[data-testid="stNumberInputStepDown"]:hover {
    background-color: #FAF8F3 !important;
    border-color: #D4AB43 !important;
    color: #B8941A !important;
}

/* أيقونات +/− داخل الأزرار */
div[data-testid="stNumberInput"] button svg,
div[data-testid="stNumberInputStepUp"] svg,
div[data-testid="stNumberInputStepDown"] svg {
    color: #1B5E3E !important;
    fill: #1B5E3E !important;
}

/* تعطيل خلفيّة الـ container الأسود الذي يلفّ الأزرار */
div[data-testid="stNumberInput"] > div {
    background: transparent !important;
}
</style>
"""


def render():
    """رسم فورم معلومات المستخدم بترتيب صفّاً-بصفّ لضمان المحاذاة."""
    st.markdown(USER_INFO_CSS, unsafe_allow_html=True)

    # Step Progress — General mode، الخطوة 1 (بياناتك)
    render_step_progress(current_step=1, mode="general")

    # ── Section heading + icon + divider
    st.markdown(
        f"""
        <div class="userinfo-hero">
            <h2 class="userinfo-section-title">معلومات أوّليّة</h2>
            <p class="userinfo-section-subtitle">
                نحتاج بعض المعلومات لتخصيص الإجابات بناءً على وضعك القانونيّ
            </p>
            <div class="userinfo-divider">
                <div class="userinfo-divider-dot"></div>
            </div>
        </div>
        <div class="userinfo-icon-below">
            <div class="userinfo-icon-wrapper">{ICON_USER_CHECK}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ════════════════════════════════════════════════════════
    # ترتيب صفّاً-بصفّ — كلّ صفّ = عمودان متساويان
    # في RTL: العمود الأوّل يظهر على اليمين، الثاني على اليسار
    # ════════════════════════════════════════════════════════

    # ─── Row 1: الجنس (يمين) — الجنسيّة (يسار)
    c1, c2 = st.columns(2, gap="large")
    with c1:
        gender_label = st.selectbox(
            "الجنس",
            options=list(GENDER_OPTIONS.keys()),
            index=None,
            placeholder="اختر...",
            key="gender_select",
        )
    with c2:
        nationality_label = st.selectbox(
            "الجنسيّة",
            options=list(NATIONALITY_OPTIONS.keys()),
            index=None,
            placeholder="اختر...",
            key="nationality_select",
        )

    # ─── Row 2: الصفة (يمين) — القطاع (يسار)
    c3, c4 = st.columns(2, gap="large")
    with c3:
        user_role_label = st.selectbox(
            "الصفة",
            options=list(USER_ROLE_OPTIONS.keys()),
            index=None,
            placeholder="اختر...",
            key="user_role_select",
        )
    with c4:
        sector_label = st.selectbox(
            "القطاع",
            options=list(SECTOR_OPTIONS.keys()),
            index=None,
            placeholder="اختر...",
            key="sector_select",
        )

    # ─── Row 3: نوع العقد (يمين) — مدّة الخدمة (يسار، شرطيّ)
    c5, c6 = st.columns(2, gap="large")
    with c5:
        contract_type_label = st.selectbox(
            "نوع العقد",
            options=list(CONTRACT_TYPE_OPTIONS.keys()),
            index=None,
            placeholder="اختر...",
            key="contract_type_select",
        )
    with c6:
        if user_role_label == "عامل":
            service_years = st.number_input(
                "مدّة الخدمة بالسنوات (مثلاً: 3.5)",
                min_value=SERVICE_YEARS_MIN,
                max_value=SERVICE_YEARS_MAX,
                step=SERVICE_YEARS_STEP,
                value=SERVICE_YEARS_DEFAULT,
                format="%.1f",
                help="أدخل عدد السنوات الفعليّ. يقبل الكسور (0.5 لستّة أشهر).",
                key="service_years_input",
            )
        else:
            # حافظ على التوازن البصريّ — ملاحظة بدل خانة فارغة
            st.markdown(
                '<div class="userinfo-empty-note">'
                'حقل "مدّة الخدمة" يظهر بعد اختيار <b>الصفة = عامل</b>'
                '</div>',
                unsafe_allow_html=True,
            )
            service_years = SERVICE_YEARS_DEFAULT

    # ════════════════════════════════════════════════════════
    # أزرار التنقّل — متجاورة بدون فجوة كبيرة
    # ════════════════════════════════════════════════════════
    st.markdown('<div class="userinfo-buttons-spacer"></div>', unsafe_allow_html=True)

    # [padding-right, back-btn, continue-btn, padding-left]
    # في RTL: الترتيب من اليمين لليسار → padding، رجوع، متابعة، padding
    _, col_back, col_continue, _ = st.columns([1, 2, 2, 1])

    with col_back:
        if st.button("→ العوده", key="btn_back_userinfo"):
            go_to_screen(MODE_SELECT)

    with col_continue:
        if st.button(" متابعة ←", key="btn_continue_userinfo", type="primary"):
            # Validation
            missing = []
            if not gender_label:
                missing.append("الجنس")
            if not user_role_label:
                missing.append("الصفة")
            if not nationality_label:
                missing.append("الجنسيّة")
            if not sector_label:
                missing.append("القطاع")
            if not contract_type_label:
                missing.append("نوع العقد")

            if missing:
                st.error(f"الرجاء إكمال: {', '.join(missing)}")
                return

            # حفظ في session_state بصيغة الـ backend
            st.session_state.user_info = {
                "gender": GENDER_OPTIONS[gender_label],
                "user_role": USER_ROLE_OPTIONS[user_role_label],
                "nationality": NATIONALITY_OPTIONS[nationality_label],
                "sector": SECTOR_OPTIONS[sector_label],
                "contract_type": CONTRACT_TYPE_OPTIONS[contract_type_label],
                "service_years": service_years,
            }
            go_to_screen(GENERAL_CHAT)