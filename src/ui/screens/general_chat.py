"""شاشة 4 — المحادثة العامّة (General Q&A Chat).
متطابقة مع ثيم وِفق المعتمَد في login.py و mode_select.py.
Backend logic لم يتغيّر — التحديث visual فقط.
"""
import streamlit as st
import base64
from session import go_to_screen, reset_chat, reset_all, MODE_SELECT, LOGIN
from utils.backend_bridge import ask_legal_question
from components.step_progress import render_step_progress


# ════════════════════════════════════════════════════════════
# Lucide Icons (inline SVG — يتوافق مع login + mode_select)
# ════════════════════════════════════════════════════════════
ICON_MESSAGE_CIRCLE = """
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
     stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"
     width="32" height="32" style="display:block;margin:auto;">
    <path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>
    <path d="M8 12h.01"/>
    <path d="M12 12h.01"/>
    <path d="M16 12h.01"/>
</svg>
"""

ICON_USER = """
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
     stroke-width="2" stroke-linecap="round" stroke-linejoin="round"
     width="18" height="18" style="display:inline-block;vertical-align:-4px;">
    <path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/>
    <circle cx="12" cy="7" r="4"/>
</svg>
"""

ICON_SPARKLES = """
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
     stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"
     width="38" height="38" style="display:block;margin:auto;">
    <path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z"/>
    <path d="M20 3v4"/>
    <path d="M22 5h-4"/>
    <path d="M4 17v2"/>
    <path d="M5 18H3"/>
</svg>
"""


# ════════════════════════════════════════════════════════════
# Chat avatars — Lucide SVG → data URL (modern + neutral)
# - المستخدِم: user-round (محايد بدون تحديد جنس)
# - المساعد: scale (ميزان العدل — يناسب السياق القانونيّ)
# ════════════════════════════════════════════════════════════
USER_AVATAR_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
    'width="32" height="32" fill="none" stroke="#1B5E3E" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<circle cx="12" cy="8" r="5"/>'
    '<path d="M20 21a8 8 0 0 0-16 0"/>'
    '</svg>'
)

ASSISTANT_AVATAR_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
    'width="32" height="32" fill="none" stroke="#D4AB43" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/>'
    '<path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/>'
    '<path d="M7 21h10"/>'
    '<path d="M12 3v18"/>'
    '<path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/>'
    '</svg>'
)


def _svg_to_data_url(svg: str) -> str:
    """تحويل SVG inline لـ data URL — يُستخدَم في st.chat_message(avatar=...)."""
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


USER_AVATAR = _svg_to_data_url(USER_AVATAR_SVG)
ASSISTANT_AVATAR = _svg_to_data_url(ASSISTANT_AVATAR_SVG)


# ════════════════════════════════════════════════════════════
# CSS — مطابق لثيم وِفق (login.py + mode_select.py)
# ════════════════════════════════════════════════════════════
GENERAL_CHAT_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@300;400;500;700;800;900&display=swap');

.stApp { direction: rtl; }
* { font-family: 'Tajawal', sans-serif !important; }

.main .block-container {
    padding-top: 1.5rem;
    padding-bottom: 7rem;
    max-width: 920px;
}

.stApp, .stApp input, .stApp textarea { color-scheme: light !important; }

/* ────────────────────────────────────────
   Hero header (مطابق لـ mode_select)
   ──────────────────────────────────────── */
.chat-hero {
    text-align: center;
    margin: 0 0 1.5rem 0;
    direction: rtl;
}

.chat-icon-wrapper {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 68px;
    height: 68px;
    border-radius: 50%;
    background: linear-gradient(135deg, #F0E8C2 0%, #FAFAF5 100%);
    color: #1B5E3E;
    margin: 0 auto 1rem auto;
    border: 1px solid #B5B677;
}

.chat-title {
    font-size: 1.65rem;
    font-weight: 800;
    color: #1B5E3E;
    margin: 0 0 0.4rem 0;
    line-height: 1.4;
    letter-spacing: -0.5px;
}

.chat-subtitle {
    font-size: 0.95rem;
    color: #6B7280;
    margin: 0;
}

.chat-divider {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.8rem;
    margin: 1.25rem auto 1.5rem auto;
    max-width: 320px;
}
.chat-divider::before,
.chat-divider::after {
    content: '';
    height: 1px;
    flex: 1;
    background: linear-gradient(90deg, transparent, #D4AB43, transparent);
}
.chat-divider-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #D4AB43;
}

/* ────────────────────────────────────────
   أزرار التحكّم (secondary)
   ──────────────────────────────────────── */
div.stButton > button:not([kind="primary"]) {
    background: #FFFFFF !important;
    color: #1B5E3E !important;
    border: 1.5px solid #E5E7EB !important;
    font-size: 0.9rem !important;
    padding: 0.6rem 1rem !important;
    font-weight: 600 !important;
    border-radius: 10px !important;
    transition: all 0.2s ease !important;
    width: 100%;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03);
}

div.stButton > button:not([kind="primary"]):hover {
    border-color: #D4AB43 !important;
    color: #1B5E3E !important;
    background: #FAFAF5 !important;
    transform: translateY(-1px);
    box-shadow: 0 4px 10px rgba(212, 171, 67, 0.15);
}

div.stButton > button:not([kind="primary"]):active {
    transform: translateY(0);
}

/* ────────────────────────────────────────
   بطاقة بيانات المستخدِم — مربّع واضح
   ──────────────────────────────────────── */
.user-context-card {
    background: #FFFFFF;
    border: 1.5px solid #E0DCC8;
    border-radius: 16px;
    padding: 1.5rem 1.75rem 1.4rem 1.75rem;
    margin: 1.5rem 0;
    direction: rtl;
    box-shadow: 0 4px 16px rgba(27, 94, 62, 0.06),
                0 1px 3px rgba(0, 0, 0, 0.04);
    position: relative;
    overflow: hidden;
    transition: all 0.3s ease;
}

/* شريط ذهبيّ علويّ كـ accent */
.user-context-card::before {
    content: '';
    position: absolute;
    top: 0;
    right: 0;
    left: 0;
    height: 3px;
    background: linear-gradient(90deg, #1B5E3E 0%, #D4AB43 50%, #1B5E3E 100%);
}

.user-context-card:hover {
    border-color: #D4AB43;
    box-shadow: 0 8px 24px rgba(212, 171, 67, 0.15),
                0 2px 6px rgba(0, 0, 0, 0.05);
    transform: translateY(-1px);
}

.user-context-header {
    display: flex;
    align-items: center;
    gap: 0.55rem;
    margin-bottom: 0.35rem;
    color: #1B5E3E;
    font-weight: 800;
    font-size: 1.05rem;
}

.user-context-header svg {
    color: #D4AB43;
}

.user-context-subtitle {
    color: #6B7280;
    font-size: 0.85rem;
    margin: 0 0 1.1rem 0;
    padding-bottom: 1rem;
    border-bottom: 1px dashed #E8E4D4;
}

.user-context-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.7rem 2rem;
}

.user-context-item {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    font-size: 0.94rem;
    padding: 0.4rem 0.75rem;
    background: #FAFAF5;
    border-radius: 8px;
    border-right: 3px solid #D4AB43;
    transition: all 0.2s ease;
}

.user-context-item:hover {
    background: #F5F1E0;
    border-right-color: #1B5E3E;
}

.user-context-label {
    color: #6B7280;
    font-weight: 600;
}

.user-context-value {
    color: #1B5E3E;
    font-weight: 800;
}

/* ────────────────────────────────────────
   Empty state — يظهر قبل أوّل سؤال
   ──────────────────────────────────────── */
.chat-empty-state {
    text-align: center;
    padding: 2.5rem 1.5rem;
    background: linear-gradient(135deg, #FAFAF5 0%, #FFFFFF 100%);
    border: 1px dashed #E8E4D4;
    border-radius: 14px;
    margin: 1.25rem 0 0.5rem 0;
    direction: rtl;
}

.chat-empty-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 60px;
    height: 60px;
    border-radius: 50%;
    background: linear-gradient(135deg, #F0E8C2 0%, #FAFAF5 100%);
    color: #D4AB43;
    margin: 0 auto 1rem auto;
    border: 1px solid #B5B677;
}

.chat-empty-title {
    color: #1B5E3E;
    font-weight: 800;
    font-size: 1.1rem;
    margin: 0 0 0.5rem 0;
}

.chat-empty-text {
    color: #6B7280;
    font-size: 0.92rem;
    margin: 0;
    line-height: 1.8;
}

/* ────────────────────────────────────────
   رسائل الـ Chat
   ──────────────────────────────────────── */
[data-testid="stChatMessage"] {
    direction: rtl;
    text-align: right;
    border-radius: 14px !important;
    padding: 1.1rem 1.35rem !important;
    margin-bottom: 0.9rem !important;
    border: 1px solid #E5E7EB;
    background: #FFFFFF !important;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03);
    transition: box-shadow 0.2s ease;
}

[data-testid="stChatMessage"]:hover {
    box-shadow: 0 4px 10px rgba(0, 0, 0, 0.04);
}

/* رسالة المستخدِم بلون كريميّ */
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]),
[data-testid="stChatMessage"]:has(svg[data-testid="chatAvatarIcon-user"]) {
    background: linear-gradient(135deg, #FBF8E8 0%, #FFFFFF 100%) !important;
    border-color: #E8E4D4 !important;
}

/* Avatar circle — خلفيّة بيضاء + حدود ذهبيّة خفيفة */
[data-testid="stChatMessage"] img,
[data-testid="stChatMessageAvatarUser"],
[data-testid="stChatMessageAvatarAssistant"] {
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    border: 1.5px solid #E0DCC8 !important;
    border-radius: 50% !important;
    padding: 2px !important;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06) !important;
}

[data-testid="stChatMessageContent"] {
    direction: rtl;
    text-align: right;
    color: #1F2937;
    line-height: 1.85;
    font-size: 0.97rem;
}

[data-testid="stChatMessageContent"] p {
    margin: 0 0 0.55rem 0;
}

[data-testid="stChatMessageContent"] p:last-child {
    margin-bottom: 0;
}

[data-testid="stChatMessageContent"] strong {
    color: #1B5E3E;
    font-weight: 800;
}

/* Caption: ملخّص المصادر */
[data-testid="stChatMessage"] [data-testid="stCaptionContainer"],
[data-testid="stChatMessage"] .stCaption {
    direction: rtl !important;
    text-align: right !important;
    color: #1B5E3E !important;
    font-weight: 600 !important;
    font-size: 0.82rem !important;
    margin-top: 0.7rem !important;
    padding: 0.45rem 0.9rem !important;
    background: rgba(212, 171, 67, 0.10) !important;
    border-right: 3px solid #D4AB43;
    border-radius: 6px !important;
    display: inline-block !important;
}

/* ════════════════════════════════════════════════════════════
   Chat Input — إصلاح كامل لكلّ الطبقات (sticky bottom)
   ════════════════════════════════════════════════════════════ */

/* 1) الـ wrappers الخارجيّة — شفّافة + موضع وعرض صحيحَين */
[data-testid="stBottom"],
[data-testid="stBottom"] > div,
[data-testid="stBottomBlockContainer"],
.stBottom,
.stBottomBlockContainer {
    background: transparent !important;
    background-color: transparent !important;
}

[data-testid="stBottom"] {
    width: 100% !important;
    left: 0 !important;
    right: 0 !important;
}

[data-testid="stBottomBlockContainer"] {
    max-width: 920px !important;
    margin-left: auto !important;
    margin-right: auto !important;
    padding: 0.75rem 1.5rem 1rem 1.5rem !important;
    box-sizing: border-box !important;
    width: 100% !important;
}

/* 2) البطاقة الخارجيّة للحقل */
[data-testid="stChatInput"] {
    width: 100% !important;
    max-width: 100% !important;
    box-sizing: border-box !important;
    margin: 0 !important;
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    border: 1.5px solid #E5E7EB !important;
    border-radius: 12px !important;
    padding: 5px !important;
    box-shadow: 0 -2px 12px rgba(27, 94, 62, 0.05),
                0 4px 14px rgba(0, 0, 0, 0.04);
    transition: all 0.2s ease;
    overflow: visible;
}

[data-testid="stChatInput"]:focus-within {
    border-color: #D4AB43 !important;
    box-shadow: 0 0 0 3px rgba(212, 171, 67, 0.18),
                0 4px 16px rgba(212, 171, 67, 0.12);
}

/* 3) كل الـ inner wrappers (BaseWeb) — هذي اللي كانت سودا */
[data-testid="stChatInput"] > div,
[data-testid="stChatInput"] > div > div,
[data-testid="stChatInput"] > div > div > div,
[data-testid="stChatInput"] [data-baseweb="textarea"],
[data-testid="stChatInput"] [data-baseweb="base-input"],
[data-testid="stChatInput"] [data-baseweb="input"] {
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    border: none !important;
    border-color: transparent !important;
    box-shadow: none !important;
}

/* 4) الـ textarea نفسها */
[data-testid="stChatInput"] textarea {
    direction: rtl !important;
    text-align: right !important;
    font-family: 'Tajawal', sans-serif !important;
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    border: none !important;
    color: #1F2937 !important;
    padding: 0.75rem 56px 0.75rem 1rem !important;
    font-size: 1rem !important;
    box-shadow: none !important;
    -webkit-text-fill-color: #1F2937 !important;
    caret-color: #1B5E3E !important;
}

[data-testid="stChatInput"] textarea:focus {
    border: none !important;
    box-shadow: none !important;
    outline: none !important;
}

[data-testid="stChatInput"] textarea::placeholder {
    color: rgba(75, 85, 99, 0.5) !important;
    -webkit-text-fill-color: rgba(75, 85, 99, 0.5) !important;
}

/* 5) زرّ الإرسال — أبعاد ثابتة + توسيط + SVG واضح */
[data-testid="stChatInput"] button {
    width: 38px !important;
    height: 38px !important;
    min-width: 38px !important;
    min-height: 38px !important;
    max-width: 38px !important;
    max-height: 38px !important;
    flex-shrink: 0 !important;
    background: #D4AB43 !important;
    background-color: #D4AB43 !important;
    color: #FFFFFF !important;
    border-radius: 9px !important;
    border: none !important;
    padding: 0 !important;
    margin: 0 !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    cursor: pointer;
    transition: background-color 0.2s ease;
    box-shadow: 0 1px 3px rgba(212, 171, 67, 0.25);
}

[data-testid="stChatInput"] button:hover {
    background: #B8941A !important;
    background-color: #B8941A !important;
    box-shadow: 0 2px 8px rgba(212, 171, 67, 0.4);
}

[data-testid="stChatInput"] button:active {
    transform: scale(0.96);
}

[data-testid="stChatInput"] button svg {
    width: 20px !important;
    height: 20px !important;
    color: #FFFFFF !important;
    fill: #FFFFFF !important;
    stroke: #FFFFFF !important;
}

/* ────────────────────────────────────────
   Spinner — لون الثيم
   ──────────────────────────────────────── */
.stSpinner > div {
    border-top-color: #D4AB43 !important;
}

/* ────────────────────────────────────────
   Expander (تفاصيل تقنيّة)
   ──────────────────────────────────────── */
div[data-testid="stExpander"] {
    direction: rtl;
    text-align: right;
    border: 1px solid #E5E7EB !important;
    border-radius: 8px !important;
    margin-top: 0.75rem;
    background: #FAFAF5 !important;
}

div[data-testid="stExpander"] summary {
    color: #6B7280 !important;
    font-size: 0.85rem !important;
    font-weight: 600 !important;
}

div[data-testid="stExpander"] summary:hover {
    color: #1B5E3E !important;
}

/* ────────────────────────────────────────
   تصحيح margin الشعار العلويّ من app.py
   ──────────────────────────────────────── */
.wifq-app-header {
    margin-top: -2rem !important;
}

/* نقل زرّ الإرسال من اليمين إلى اليسار في RTL */
div[data-testid="stChatInput"] > div {
    flex-direction: row-reverse !important;
}

div[data-testid="stChatInput"] button[data-testid="stChatInputSubmitButton"] {
    right: auto !important;
    left: 0.5rem !important;
}


}
</style>
"""


# ════════════════════════════════════════════════════════════
# Helpers
# ════════════════════════════════════════════════════════════
def _sources_summary_text(num_sources: int) -> str:
    """نصّ ملخّص المصادر (يُمرَّر إلى st.caption)."""
    if num_sources == 0:
        return ""
    if num_sources == 1:
        return "📚 مدعومة بمصدر قانوني واحد"
    if num_sources == 2:
        return "📚 مدعومة بمصدرَين قانونيَّين"
    return f"📚 مدعومة بـ {num_sources} مصادر قانونيّة"


def _render_hero():
    """Hero header — أيقونة دائريّة + عنوان + subtitle + divider."""
    st.markdown(
        f"""
        <div class="chat-hero">
            <div class="chat-icon-wrapper">{ICON_MESSAGE_CIRCLE}</div>
            <h2 class="chat-title">الاستشارة القانونيّة العامّة</h2>
            <p class="chat-subtitle">اطرح أسئلتك واحصل على إجابات موثَّقة من نظام العمل السعوديّ</p>
            <div class="chat-divider"><div class="chat-divider-dot"></div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_user_context_panel():
    """بطاقة بيانات المستخدِم — تُعرَض بشكل دائم لتذكّر التخصيص.

    ملاحظة: HTML مبنيّ بدون indentation داخليّ لتجنّب تفسير markdown
    للأسطر ذات 4+ مسافات كـ code block.
    """
    info = st.session_state.get("user_info", {})
    if not info or not info.get("gender"):
        return

    contract_type = info.get("contract_type", "—")
    display_ct = contract_type.replace("_", " ") if contract_type else "—"

    items = [
        ("الجنس", info.get("gender", "—")),
        ("القطاع", info.get("sector", "—")),
        ("الصفة", info.get("user_role", "—")),
        ("نوع العقد", display_ct),
        ("الجنسيّة", info.get("nationality", "—")),
    ]
    if info.get("user_role") == "عامل":
        items.append(("مدّة الخدمة", f"{info.get('service_years', 0)} سنة"))

    # سطر واحد لكلّ item — بدون newlines داخليّة
    items_html = "".join(
        f'<div class="user-context-item">'
        f'<span class="user-context-label">{label}:</span>'
        f'<span class="user-context-value">{value}</span>'
        f'</div>'
        for label, value in items
    )

    # تركيب الكلّ على سطر واحد (Python implicit string concatenation)
    icon_user_clean = ICON_USER.replace("\n", "").strip()
    html = (
        '<div class="user-context-card">'
        f'<div class="user-context-header">{icon_user_clean}'
        '<span>بياناتك الشخصيّة</span></div>'
        '<p class="user-context-subtitle">'
        'تُستخدم لتخصيص الإجابات حسب حالتك القانونيّة</p>'
        f'<div class="user-context-grid">{items_html}</div>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def _render_empty_state():
    """يظهر قبل طرح أوّل سؤال."""
    icon_clean = ICON_SPARKLES.replace("\n", "").strip()
    html = (
        '<div class="chat-empty-state">'
        f'<div class="chat-empty-icon">{icon_clean}</div>'
        '<h4 class="chat-empty-title">ابدأ استشارتك القانونيّة</h4>'
        '<p class="chat-empty-text">'
        'اطرح أيّ سؤال يتعلّق بنظام العمل السعودي<br>'
        'الإجازات، الأجور، نهاية الخدمة، ساعات العمل، أو أيّ موضوع آخر.'
        '</p>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def _render_chat_history(has_incoming_question: bool = False):
    """عرض سجلّ المحادثة من session_state (أو empty state).

    has_incoming_question: True إن كان المستخدِم أرسل سؤالاً جديداً في هذا الـ run
    — يمنع ظهور empty state تحت السؤال الجديد.
    """
    history = st.session_state.general_chat_history
    if not history and not has_incoming_question:
        _render_empty_state()
        return
    for msg in history:
        avatar = USER_AVATAR if msg["role"] == "user" else ASSISTANT_AVATAR
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])
            num = msg.get("num_sources", 0)
            if msg["role"] == "assistant" and num > 0:
                st.caption(_sources_summary_text(num))


def _handle_user_question(user_question: str):
    """معالجة سؤال جديد: استدعاء الـ backend + تحديث السجلّ."""
    # 1. التقاط آخر 6 رسائل قبل إضافة السؤال الحاليّ
    history_for_context = list(st.session_state.general_chat_history[-6:])

    # 2. إضافة سؤال المستخدِم للسجلّ
    st.session_state.general_chat_history.append({
        "role": "user",
        "content": user_question,
    })

    # 3. عرض سؤال المستخدِم فوراً
    with st.chat_message("user", avatar=USER_AVATAR):
        st.markdown(user_question)

    # 4. توليد الإجابة مع spinner
    with st.chat_message("assistant", avatar=ASSISTANT_AVATAR):
        with st.spinner(" جاري البحث في نظام العمل..."):
            user_info = st.session_state.get("user_info", {})
            result = ask_legal_question(
                user_question,
                user_info=user_info,
                history=history_for_context,
            )

        st.markdown(result["answer"])

        num_sources = result.get("num_sources", 0)
        if num_sources > 0:
            st.caption(_sources_summary_text(num_sources))

        if result.get("error"):
            with st.expander("⚠️ تفاصيل تقنيّة", expanded=False):
                st.code(result["error"], language="text")

    # 5. حفظ الإجابة في السجلّ
    st.session_state.general_chat_history.append({
        "role": "assistant",
        "content": result["answer"],
        "num_sources": num_sources,
        "error": result.get("error"),
    })


# ════════════════════════════════════════════════════════════
# Entry point
# ════════════════════════════════════════════════════════════
def render():
    """رسم شاشة المحادثة العامّة."""
    st.markdown(GENERAL_CHAT_CSS, unsafe_allow_html=True)

    # Step Progress — General mode، الخطوة 2 (الاستشارة)
    render_step_progress(current_step=2, mode="general")

    # Hero
    _render_hero()

    # شريط أزرار التحكّم — 3 أزرار بنفس style الـ secondary buttons
    col_new, col_back, col_logout = st.columns(3, gap="small")
    with col_new:
        if st.button("محادثة جديدة", key="btn_new_chat", use_container_width=True):
            reset_chat("general")
            st.rerun()
    with col_back:
        if st.button("العودة للخدمات", key="btn_back_to_mode", use_container_width=True):
            go_to_screen(MODE_SELECT)
    with col_logout:
        if st.button("تسجيل الخروج", key="btn_logout_chat", use_container_width=True):
            reset_all()
            go_to_screen(LOGIN)

    # بطاقة بيانات المستخدِم
    _render_user_context_panel()

    # 1) التقاط input المستخدِم (chat_input يبقى sticky في موضعه البصريّ)
    user_question = st.chat_input(" اطرح سؤالك حول العقد هنا... ")

    # 2) رسم السجلّ — يُخفي empty state إن كان هناك سؤال جديد
    _render_chat_history(has_incoming_question=bool(user_question))

    # 3) معالجة السؤال الجديد (إن وُجد)
    if user_question:
        _handle_user_question(user_question)