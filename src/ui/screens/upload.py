"""شاشة 5 — رفع العقد + تحليله + التحقّق من الامتثال.

التصميم متطابق مع: Services + Login + User Info.
صياغة محايدة (غير مؤنّثة) في كلّ النصوص.
تنبيه دائم — لا يوجد كشف تلقائيّ. مسؤوليّة المستخدم.
"""
import os
import tempfile
import streamlit as st

from session import go_to_screen, MODE_SELECT, DASHBOARD, LOGIN, reset_all
from utils.backend_bridge import segment_contract_pdf, verify_contract
from components.step_progress import render_step_progress


# ════════════════════════════════════════════════════════════
# Lucide Icons
# ════════════════════════════════════════════════════════════
ICON_FILE_TEXT = """
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
     stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"
     width="40" height="40" style="display:block;margin:auto;">
    <path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/>
    <path d="M14 2v4a2 2 0 0 0 2 2h4"/>
    <path d="M10 9H8"/>
    <path d="M16 13H8"/>
    <path d="M16 17H8"/>
</svg>
"""

ICON_USER = """
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
     stroke-width="2" stroke-linecap="round" stroke-linejoin="round"
     width="18" height="18" style="display:inline-block;vertical-align:-0.25em;">
    <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
    <circle cx="12" cy="7" r="4"/>
</svg>
"""

ICON_UPLOAD = """
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
     stroke-width="2" stroke-linecap="round" stroke-linejoin="round"
     width="18" height="18" style="display:inline-block;vertical-align:-0.25em;">
    <path d="M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242"/>
    <path d="M12 12v9"/>
    <path d="m16 16-4-4-4 4"/>
</svg>
"""

# info-circle — للتنبيه
ICON_INFO = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
    'width="20" height="20" style="flex-shrink:0;margin-top:1px;">'
    '<circle cx="12" cy="12" r="10"/>'
    '<path d="M12 16v-4"/>'
    '<path d="M12 8h.01"/>'
    '</svg>'
)


UPLOAD_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@300;400;500;700;800;900&display=swap');

.stApp { direction: rtl; }
* { font-family: 'Tajawal', sans-serif !important; }

.main .block-container {
    max-width: 900px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

.stApp,
.stApp input,
.stApp textarea,
.stApp select {
    color-scheme: light !important;
}

/* Section heading */
.upload-hero {
    text-align: center;
    margin: 0 0 2rem 0;
    direction: rtl;
}

.upload-section-title {
    font-size: 1.6rem;
    color: #1B5E3E;
    font-weight: 800;
    margin: 0 0 0.5rem 0;
    text-align: center;
}

.upload-section-subtitle {
    font-size: 0.95rem;
    color: #6B7280;
    line-height: 1.7;
    max-width: 36rem;
    margin: 0 auto !important;
    text-align: center !important;
    direction: rtl;
}

.upload-divider {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.8rem;
    margin: 1.25rem auto 2rem auto;
    max-width: 320px;
}

.upload-divider::before,
.upload-divider::after {
    content: '';
    height: 1px;
    flex: 1;
    background: linear-gradient(90deg, transparent, #D4AB43, transparent);
}

.upload-divider-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #D4AB43;
}

/* Icon below divider */
.upload-icon-below {
    display: flex;
    justify-content: center;
    margin: 0 0 2rem 0;
}

.upload-icon-wrapper {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 64px;
    height: 64px;
    border-radius: 50%;
    background: linear-gradient(135deg, #F0E8C2 0%, #FAFAF5 100%);
    color: #1B5E3E;
    border: 1px solid #B5B677;
}

/* Section label */
.upload-card-label {
    display: flex;
    align-items: center;
    gap: 0.55rem;
    color: #1B5E3E;
    font-size: 1rem;
    font-weight: 700;
    margin: 0 0 0.85rem 0;
    direction: rtl;
}

.upload-card-label::before {
    content: "";
    display: inline-block;
    width: 4px;
    height: 1.05em;
    background: linear-gradient(180deg, #D4AB43, #1B5E3E);
    border-radius: 2px;
    flex-shrink: 0;
}

/* ════════════════════════════════════════
   Qiwa Notice — تنبيه دائم (مطلوب رفع عقد Qiwa)
   ════════════════════════════════════════ */
.upload-qiwa-notice {
    background: linear-gradient(135deg, rgba(255, 252, 240, 0.85) 0%, rgba(255, 255, 255, 0.6) 100%);
    border: 1.5px solid rgba(212, 171, 67, 0.45);
    border-right: 4px solid #D4AB43;
    border-radius: 12px;
    padding: 0.9rem 1.1rem;
    margin: 0 0 1rem 0;
    direction: rtl;
    display: flex;
    align-items: flex-start;
    gap: 0.65rem;
}

.upload-qiwa-notice svg {
    color: #B45309;
    flex-shrink: 0;
    margin-top: 1px;
}

.upload-qiwa-notice-text {
    flex: 1;
}

.upload-qiwa-notice-title {
    color: #B45309;
    font-weight: 800;
    font-size: 0.95rem;
    margin-bottom: 0.2rem;
}

.upload-qiwa-notice-body {
    color: #57534E;
    font-size: 0.88rem;
    line-height: 1.7;
    margin: 0;
}

/* ════════════════════════════════════════
   Radio chips (عامل / صاحب عمل)
   ════════════════════════════════════════ */
div[data-testid="stRadio"] {
    direction: rtl;
}

div[data-testid="stRadio"] label[data-testid="stWidgetLabel"],
div[data-testid="stRadio"] > label {
    display: none !important;
}

div[data-testid="stRadio"] > div[role="radiogroup"] {
    direction: rtl !important;
    gap: 0.75rem !important;
    flex-wrap: wrap;
}

div[data-testid="stRadio"] label[data-baseweb="radio"] {
    background: #FFFFFF !important;
    border: 1.5px solid #E5E7EB !important;
    border-radius: 10px !important;
    padding: 0.7rem 1.6rem !important;
    margin: 0 !important;
    cursor: pointer;
    transition: all 0.2s ease;
    direction: rtl !important;
    min-width: 8.5rem;
    text-align: center;
}

div[data-testid="stRadio"] label[data-baseweb="radio"] > div:first-child {
    display: none !important;
}

div[data-testid="stRadio"] label[data-baseweb="radio"] input {
    position: absolute !important;
    opacity: 0 !important;
    pointer-events: none !important;
}

div[data-testid="stRadio"] label[data-baseweb="radio"]:hover {
    border-color: #B5B677 !important;
    background: #FAF8F3 !important;
    transform: translateY(-1px);
}

div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) {
    background: linear-gradient(135deg, #F0E8C2 0%, #FAFAF5 100%) !important;
    border-color: #D4AB43 !important;
    box-shadow: 0 4px 12px rgba(212, 171, 67, 0.22);
}

div[data-testid="stRadio"] label[data-baseweb="radio"] p {
    color: #1F2937 !important;
    font-weight: 600 !important;
    font-size: 0.95rem !important;
    margin: 0 !important;
}

div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) p {
    color: #1B5E3E !important;
    font-weight: 700 !important;
}

/* ════════════════════════════════════════
   File uploader (نفس النمط السابق)
   ════════════════════════════════════════ */
div[data-testid="stFileUploader"] { direction: rtl; }

div[data-testid="stFileUploader"] label,
div[data-testid="stFileUploader"] [data-testid="stWidgetLabel"] {
    display: none !important;
}

[data-testid="stFileUploader"] section,
[data-testid="stFileUploaderDropzone"] {
    background: linear-gradient(135deg, #FAFAF5 0%, #FFFFFF 100%) !important;
    border: 2px dashed #B5B677 !important;
    border-radius: 14px !important;
    padding: 2.25rem 1.5rem !important;
    transition: all 0.2s ease;
    direction: rtl !important;
    display: flex !important;
    flex-direction: column !important;
    align-items: center !important;
    justify-content: center !important;
    text-align: center !important;
    gap: 0.65rem !important;
    min-height: 200px;
}

[data-testid="stFileUploader"] section:hover,
[data-testid="stFileUploaderDropzone"]:hover {
    border-color: #D4AB43 !important;
    background: linear-gradient(135deg, #FFFCF5 0%, #FFFFFF 100%) !important;
}

[data-testid="stFileUploader"] section > div,
[data-testid="stFileUploaderDropzone"] > div {
    display: flex !important;
    flex-direction: column !important;
    align-items: center !important;
    justify-content: center !important;
    gap: 0.55rem !important;
    width: 100%;
    background: transparent !important;
    border: none !important;
    padding: 0 !important;
}

/* إخفاء أيقونة Streamlit الافتراضيّة + استبدالها بـ ::before */
[data-testid="stFileUploader"] section svg,
[data-testid="stFileUploaderDropzone"] svg {
    display: none !important;
}

[data-testid="stFileUploaderDropzone"]::before {
    content: "";
    display: block;
    width: 48px;
    height: 48px;
    background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%231B5E3E' stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'><path d='M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242'/><path d='M12 12v9'/><path d='m16 16-4-4-4 4'/></svg>");
    background-repeat: no-repeat;
    background-position: center;
    background-size: contain;
    order: -10;
    margin-bottom: 0.4rem;
}

/* إخفاء النصّ الإنجليزيّ */
[data-testid="stFileUploaderDropzone"] span,
[data-testid="stFileUploaderDropzone"] small,
[data-testid="stFileUploaderDropzone"] span *,
[data-testid="stFileUploaderDropzone"] small * {
    font-size: 0 !important;
    line-height: 0 !important;
    color: transparent !important;
}

/* النصّ الرئيسيّ */
[data-testid="stFileUploaderDropzone"] > div > span::before,
[data-testid="stFileUploaderDropzone"] section > div > span::before {
    content: "ارفع عقد العمل من منصّة قوى";
    font-size: 1rem !important;
    color: #1F2937 !important;
    font-weight: 700 !important;
    font-family: 'Tajawal', sans-serif !important;
    display: block;
    direction: rtl !important;
    line-height: 1.6;
}

/* النصّ الصغير */
[data-testid="stFileUploaderDropzone"] small::before {
    content: "PDF فقط • اسحب الملفّ هنا أو اضغط للاختيار";
    font-size: 0.85rem !important;
    color: #6B7280 !important;
    font-family: 'Tajawal', sans-serif !important;
    display: block;
    direction: rtl !important;
    line-height: 1.5;
}

/* زرّ "Browse files" */
[data-testid="stFileUploader"] button,
[data-testid="stFileUploaderDropzone"] button {
    background: #1B5E3E !important;
    border: none !important;
    border-radius: 10px !important;
    padding: 0 !important;
    transition: all 0.2s ease !important;
    margin-top: 0.75rem !important;
    font-size: 0 !important;
    color: transparent !important;
    overflow: hidden;
}

[data-testid="stFileUploader"] button::before,
[data-testid="stFileUploaderDropzone"] button::before {
    content: "اختيار ملفّ PDF";
    display: inline-block;
    padding: 0.7rem 1.75rem;
    font-size: 0.95rem !important;
    color: #FFFFFF !important;
    font-weight: 700 !important;
    font-family: 'Tajawal', sans-serif !important;
    line-height: 1.4;
}

[data-testid="stFileUploader"] button:hover,
[data-testid="stFileUploaderDropzone"] button:hover {
    background: #144A30 !important;
    transform: translateY(-1px);
    box-shadow: 0 6px 14px rgba(27, 94, 62, 0.28);
}

/* ════════════════════════════════════════
   بطاقة الملفّ المرفوع
   ════════════════════════════════════════ */
[data-testid="stFileUploaderFile"] {
    background: #FFFFFF !important;
    border: 1px solid #E5E7EB !important;
    border-radius: 10px !important;
    padding: 0.75rem 1rem !important;
    direction: rtl !important;
    margin-top: 0.85rem !important;
}

[data-testid="stFileUploaderFile"] svg {
    color: #1B5E3E !important;
    display: inline-block !important;
}

[data-testid="stFileUploaderFile"] button {
    background: transparent !important;
    color: #B8941A !important;
    border: 1.5px solid transparent !important;
    width: auto !important;
    padding: 0.3rem !important;
    font-size: inherit !important;
}

[data-testid="stFileUploaderFile"] button::before {
    content: none !important;
}

[data-testid="stFileUploaderFile"] button:hover {
    background: rgba(212, 171, 67, 0.1) !important;
    color: #1B5E3E !important;
    transform: none !important;
    box-shadow: none !important;
}

/* ════════════════════════════════════════
   Buttons (primary + secondary)
   ════════════════════════════════════════ */
div.stButton > button[kind="primary"] {
    background: #D4AB43 !important;
    color: #FFFFFF !important;
    border: none !important;
    font-size: 1rem !important;
    padding: 0.85rem 1.5rem !important;
    font-weight: 700 !important;
    border-radius: 8px !important;
    width: 100%;
    transition: all 0.2s ease !important;
    box-shadow: 0 4px 12px rgba(212, 171, 67, 0.22);
}

div.stButton > button[kind="primary"]:hover {
    background: #B8941A !important;
    transform: translateY(-1px);
    box-shadow: 0 6px 16px rgba(212, 171, 67, 0.4);
}

div.stButton > button[kind="secondary"],
div.stButton > button:not([kind="primary"]) {
    background: #FFFFFF !important;
    color: #1B5E3E !important;
    border: 1.5px solid #D4CFB8 !important;
    font-size: 0.95rem !important;
    padding: 0.7rem 1.25rem !important;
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

/* Alerts */
[data-testid="stAlert"] {
    direction: rtl !important;
    text-align: right !important;
    border-radius: 10px !important;
}

[data-testid="stAlert"] svg {
    color: #1B5E3E !important;
}

/* st.status */
div[data-testid="stStatusWidget"],
[data-testid="stStatus"],
details[data-testid="stExpander"] {
    background: #FFFFFF !important;
    border: 1px solid #E5E7EB !important;
    border-radius: 12px !important;
    direction: rtl !important;
    margin-top: 0.85rem !important;
}

details[data-testid="stExpander"] summary {
    direction: rtl !important;
    padding: 0.85rem 1rem !important;
    color: #1B5E3E !important;
    font-weight: 700 !important;
}

details[data-testid="stExpander"] svg {
    color: #1B5E3E !important;
}

/* Spacers */
.upload-spacer-sm { height: 0.5rem; }
.upload-spacer-md { height: 1.25rem; }
.upload-spacer-lg { height: 1.75rem; }
.upload-spacer-xl { height: 2.25rem; }
</style>
"""


def render():
    """رسم شاشة رفع العقد."""
    st.markdown(UPLOAD_CSS, unsafe_allow_html=True)

    # Step Progress — Contract mode، الخطوة 1 (رفع العقد)
    render_step_progress(current_step=1, mode="contract")

    # ── Section heading
    st.markdown(
        """
        <div class="upload-hero">
            <h2 class="upload-section-title">تحليل عقدك</h2>
            <p class="upload-section-subtitle">
                ارفع عقدك من منصّة قوى للحصول على تقرير امتثال مفصَّل
            </p>
            <div class="upload-divider">
                <div class="upload-divider-dot"></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── Icon below divider
    st.markdown(
        f"""
        <div class="upload-icon-below">
            <div class="upload-icon-wrapper">{ICON_FILE_TEXT}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── القسم 1: صفة المستخدم
    st.markdown(
        f'<div class="upload-card-label">{ICON_USER}<span>صفتك في هذا العقد</span></div>',
        unsafe_allow_html=True,
    )

    user_role = st.radio(
        "صفتك في العقد",
        options=["عامل", "صاحب عمل"],
        horizontal=True,
        key="user_role_radio",
        label_visibility="collapsed",
    )

    st.markdown('<div class="upload-spacer-lg"></div>', unsafe_allow_html=True)

    # ── القسم 2: ملفّ العقد
    st.markdown(
        f'<div class="upload-card-label">{ICON_UPLOAD}<span>ملفّ العقد</span></div>',
        unsafe_allow_html=True,
    )

    # ── تنبيه دائم — يُرجى رفع عقد Qiwa للدقّة
    st.markdown(
        f'<div class="upload-qiwa-notice">'
        f'{ICON_INFO}'
        f'<div class="upload-qiwa-notice-text">'
        f'<div class="upload-qiwa-notice-title">يُرجى رفع عقد العمل من منصّة قوى الرسميّة</div>'
        f'<p class="upload-qiwa-notice-body">'
        f'النظام مُعَايَر على عقود قوى. العقود من مصادر أخرى قد تُعطي نتائج غير دقيقة أو ناقصة.'
        f'</p>'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    uploaded_file = st.file_uploader(
        "اسحب ملفّ PDF هنا أو اضغط للاختيار",
        type=["pdf"],
        accept_multiple_files=False,
        key="contract_pdf_uploader",
        label_visibility="collapsed",
    )

    # ════════════════════════════════════════════════════════
    # بعد رفع الملفّ — مباشرة زرّ التحليل (بدون كشف)
    # ════════════════════════════════════════════════════════
    if uploaded_file is not None:
        file_size_kb = len(uploaded_file.getvalue()) / 1024

        st.markdown('<div class="upload-spacer-sm"></div>', unsafe_allow_html=True)
        st.success(f"تمّ رفع الملفّ: {uploaded_file.name} ({file_size_kb:.1f} KB)")

        st.markdown('<div class="upload-spacer-sm"></div>', unsafe_allow_html=True)

        if st.button(
            "تحليل العقد",
            type="primary",
            use_container_width=True,
            key="btn_analyze_contract",
        ):
            _process_contract(uploaded_file, user_role)

    # ── أزرار التنقّل
    st.markdown('<div class="upload-spacer-xl"></div>', unsafe_allow_html=True)

    _, col_back, col_logout, _ = st.columns([1, 2, 2, 1])

    with col_back:
        if st.button("← العودة", key="btn_back_upload"):
            go_to_screen(MODE_SELECT)

    with col_logout:
        if st.button("تسجيل الخروج", key="btn_logout_upload"):
            reset_all()
            go_to_screen(LOGIN)


def _process_contract(uploaded_file, user_role):
    """معالجة العقد عبر مرحلتَين."""
    tmp_file = tempfile.NamedTemporaryFile(
        delete=False, suffix=".pdf", prefix="contract_"
    )
    tmp_file.write(uploaded_file.getvalue())
    tmp_file.close()
    tmp_path = tmp_file.name

    try:
        st.session_state.user_role_for_contract = user_role

        with st.status("جاري معالجة العقد...", expanded=True) as status:
            st.write("**1.** استخراج بنود العقد...")
            seg_result = segment_contract_pdf(tmp_path)
            if not seg_result["success"]:
                status.update(label="فشل الاستخراج", state="error")
                st.error(f"خطأ: {seg_result['error']}")
                return
            segmented_data = seg_result["data"]
            num_clauses = len(segmented_data.get("clauses", []))
            st.write(f"تمّ استخراج **{num_clauses}** بند")

            st.write("**2.** مطابقة كلّ بند مع نظام العمل...")
            user_info = {"user_role": user_role}
            ver_result = verify_contract(segmented_data, user_info)
            if not ver_result["success"]:
                status.update(label="فشل التحقّق", state="error")
                st.error(f"خطأ: {ver_result['error']}")
                return
            verified_data = ver_result["data"]
            summary = verified_data.get("summary", {})
            compliant = summary.get("compliant", 0)
            non_compliant = summary.get("non_compliant", 0)
            unverifiable = summary.get("unverifiable", 0)
            total = compliant + non_compliant + unverifiable
            if total > 0:
                pct = ((compliant + non_compliant) / total) * 100
                st.write(
                    f"النتيجة: **{compliant}** متوافق، "
                    f"**{non_compliant}** مخالف، "
                    f"**{unverifiable}** بحاجة لمراجعة "
                    f"(نسبة البنود المُقَيَّمة: **{pct:.1f}%**)"
                )
            else:
                st.write("تمّ التحقّق")

            st.write("**3.** تجهيز تقرير الامتثال...")
            st.session_state.contract_path = tmp_path
            st.session_state.contract_segmented = segmented_data
            st.session_state.contract_verified = verified_data
            st.session_state.contract_metadata = segmented_data.get(
                "contract_metadata", {}
            )
            status.update(label="اكتمل التحليل!", state="complete")

        st.success("جارٍ الانتقال إلى لوحة التقرير...")
        go_to_screen(DASHBOARD)

    except Exception as e:
        st.error(f"خطأ غير متوقَّع: {type(e).__name__}: {str(e)}")
        try:
            os.unlink(tmp_path)
        except Exception:
            pass