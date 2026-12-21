"""شاشة 7 — محادثة حول العقد المُحلَّل.
متطابقة بالكامل مع general_chat.py في:
- الثيم البصريّ (Wifq palette)
- Avatars (Lucide SVG data URL)
- Typography (Tajawal، أحجام الخطوط، الألوان)
- ترتيب الـ render (chat_input أوّلاً ثمّ history)
- زرّ الإرسال (38×38 ذهبيّ، SVG 20×20)

الفروقات المتعمَّدة (contract-specific):
- بطاقة "بيانات العقد" + badges النتائج (compliant/non-compliant/unverifiable)
- الأسئلة المقترحة بدل empty state العامّ
- زرّ "العودة للتقرير" (DASHBOARD) بدل "العودة للخدمات"
- Backend: ask_contract_followup بدل ask_legal_question

ملاحظة: لا step_progress في هذه النسخة (بناءً على طلب المستخدِم).
"""
import streamlit as st
import base64
from session import (
    go_to_screen,
    DASHBOARD, UPLOAD, MODE_SELECT, LOGIN,
    reset_all, reset_chat,
)
from utils.backend_bridge import ask_contract_followup
from utils.clause_classification import classify_clauses
from components.step_progress import render_step_progress


# ════════════════════════════════════════════════════════════
# Lucide Icons (inline SVG — يتوافق مع general_chat)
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

ICON_CLIPBOARD = """
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
     stroke-width="2" stroke-linecap="round" stroke-linejoin="round"
     width="18" height="18" style="display:inline-block;vertical-align:-4px;">
    <rect width="8" height="4" x="8" y="2" rx="1" ry="1"/>
    <path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/>
    <path d="M12 11h4"/>
    <path d="M12 16h4"/>
    <path d="M8 11h.01"/>
    <path d="M8 16h.01"/>
</svg>
"""

ICON_LIGHTBULB = """
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
     stroke-width="2" stroke-linecap="round" stroke-linejoin="round"
     width="18" height="18" style="display:inline-block;vertical-align:-4px;">
    <path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/>
    <path d="M9 18h6"/>
    <path d="M10 22h4"/>
</svg>
"""

ICON_UPLOAD = """
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
     stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"
     width="38" height="38" style="display:block;margin:auto;">
    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
    <polyline points="17 8 12 3 7 8"/>
    <line x1="12" x2="12" y1="3" y2="15"/>
</svg>
"""


def _badge_icon(paths: str) -> str:
    """SVG لـ badges النتائج (check/x/alert)."""
    return (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
        f'width="14" height="14" style="display:inline-block;vertical-align:-2px;">{paths}</svg>'
    )


ICON_CHECK = _badge_icon(
    '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>'
    '<polyline points="22 4 12 14.01 9 11.01"/>'
)

ICON_X = _badge_icon(
    '<circle cx="12" cy="12" r="10"/>'
    '<path d="m15 9-6 6"/><path d="m9 9 6 6"/>'
)

ICON_ALERT = _badge_icon(
    '<circle cx="12" cy="12" r="10"/>'
    '<line x1="12" x2="12" y1="8" y2="12"/>'
    '<line x1="12" x2="12.01" y1="16" y2="16"/>'
)


# ════════════════════════════════════════════════════════════
# Chat avatars — مطابقة تماماً لـ general_chat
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
# الأسئلة المقترحة
# ════════════════════════════════════════════════════════════
SAMPLE_QUESTIONS = [
    "هل عقدي يحوي مخالفات قانونيّة؟",
    "ما هي حقوقي عند إنهاء العقد؟",
    "ما هي إجازاتي السنويّة المستحقّة؟",
    "هل أجري متوافق مع نظام العمل؟",
]


# ════════════════════════════════════════════════════════════
# CSS — مطابق لثيم Wifq في general_chat.py
# ════════════════════════════════════════════════════════════
CONTRACT_CHAT_CSS = """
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
   Hero header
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

div.stButton > button[kind="primary"] {
    background: #D4AB43 !important;
    color: #FFFFFF !important;
    border: none !important;
    font-size: 0.95rem !important;
    padding: 0.7rem 1.5rem !important;
    font-weight: 700 !important;
    border-radius: 10px !important;
    transition: all 0.2s ease !important;
}

div.stButton > button[kind="primary"]:hover {
    background: #B8941A !important;
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(212, 171, 67, 0.4);
}

/* ────────────────────────────────────────
   بطاقة بيانات العقد — مطابقة لـ user-context-card في general_chat
   ──────────────────────────────────────── */
.cc-card {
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

.cc-card::before {
    content: '';
    position: absolute;
    top: 0; right: 0; left: 0;
    height: 3px;
    background: linear-gradient(90deg, #1B5E3E 0%, #D4AB43 50%, #1B5E3E 100%);
}

.cc-card:hover {
    border-color: #D4AB43;
    box-shadow: 0 8px 24px rgba(212, 171, 67, 0.15),
                0 2px 6px rgba(0, 0, 0, 0.05);
    transform: translateY(-1px);
}

.cc-card-header {
    display: flex;
    align-items: center;
    gap: 0.55rem;
    margin-bottom: 0.35rem;
    color: #1B5E3E;
    font-weight: 800;
    font-size: 1.05rem;
}

.cc-card-header svg { color: #D4AB43; }

.cc-card-subtitle {
    color: #6B7280;
    font-size: 0.85rem;
    margin: 0 0 1.1rem 0;
    padding-bottom: 1rem;
    border-bottom: 1px dashed #E8E4D4;
}

.cc-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.7rem 2rem;
}

.cc-item {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    font-size: 0.94rem;
    padding: 0.4rem 0.75rem;
    background: #FAFAF5;
    border-radius: 8px;
    border-right: 3px solid #D4AB43;
    transition: all 0.2s ease;
    min-width: 0;
}

.cc-item:hover {
    background: #F5F1E0;
    border-right-color: #1B5E3E;
}

.cc-item-label {
    color: #6B7280;
    font-weight: 600;
    flex-shrink: 0;
}

.cc-item-value {
    color: #1B5E3E;
    font-weight: 800;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    min-width: 0;
}

/* Results badges section داخل البطاقة */
.cc-results {
    margin-top: 1.1rem;
    padding-top: 1rem;
    border-top: 1px dashed #E8E4D4;
    display: flex;
    align-items: center;
    gap: 0.5rem;
    flex-wrap: wrap;
}

.cc-results-label {
    font-size: 0.88rem;
    font-weight: 700;
    color: #1B5E3E;
    margin-left: 0.4rem;
}

.cc-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.35rem 0.75rem;
    border-radius: 20px;
    font-size: 0.8rem;
    font-weight: 700;
}

.cc-badge--compliant {
    background: rgba(27, 94, 62, 0.08);
    color: #1B5E3E;
    border: 1px solid rgba(27, 94, 62, 0.25);
}

.cc-badge--non-compliant {
    background: rgba(220, 38, 38, 0.07);
    color: #B91C1C;
    border: 1px solid rgba(220, 38, 38, 0.25);
}

.cc-badge--unverifiable {
    background: rgba(212, 171, 67, 0.10);
    color: #92681D;
    border: 1px solid rgba(212, 171, 67, 0.30);
}

/* ────────────────────────────────────────
   Sample questions section
   ──────────────────────────────────────── */
.cc-suggest-label {
    display: flex;
    align-items: center;
    gap: 0.55rem;
    color: #1B5E3E;
    font-size: 1rem;
    font-weight: 800;
    margin: 1.5rem 0 0.85rem 0;
    direction: rtl;
}

.cc-suggest-label svg { color: #D4AB43; }

.cc-suggest-label::before {
    content: "";
    display: inline-block;
    width: 4px;
    height: 1em;
    background: linear-gradient(180deg, #D4AB43, #1B5E3E);
    border-radius: 2px;
    flex-shrink: 0;
}

.cc-suggest-hint {
    color: #6B7280;
    font-size: 0.85rem;
    margin: 0 0 1rem 0;
    direction: rtl;
}

/* أزرار الأسئلة المقترحة — تغطّى بـ secondary buttons CSS أعلاه + override للنصّ */
.cc-sample-questions div.stButton > button {
    text-align: right !important;
    direction: rtl !important;
    white-space: normal !important;
    line-height: 1.6 !important;
    padding: 0.85rem 1rem !important;
    min-height: 3.2rem;
}

/* ────────────────────────────────────────
   رسائل الـ Chat — مطابق لـ general_chat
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
    color: #1F2937 !important;
}

[data-testid="stChatMessageContent"] p:last-child {
    margin-bottom: 0;
}

[data-testid="stChatMessageContent"] strong {
    color: #1B5E3E;
    font-weight: 800;
}

/* عناوين markdown داخل الرسائل (إصلاح النصوص الباهتة) */
[data-testid="stChatMessageContent"] h1,
[data-testid="stChatMessageContent"] h2,
[data-testid="stChatMessageContent"] h3,
[data-testid="stChatMessageContent"] h4 {
    color: #1B5E3E !important;
    font-weight: 800 !important;
    margin: 1.1rem 0 0.5rem 0 !important;
    line-height: 1.4 !important;
}

[data-testid="stChatMessageContent"] h1 { font-size: 1.15rem !important; }
[data-testid="stChatMessageContent"] h2 { font-size: 1.08rem !important; }
[data-testid="stChatMessageContent"] h3 { font-size: 1.02rem !important; }
[data-testid="stChatMessageContent"] h4 { font-size: 0.98rem !important; }

[data-testid="stChatMessageContent"] ul,
[data-testid="stChatMessageContent"] ol {
    margin: 0.5rem 0 0.75rem 0;
    padding-right: 1.5rem;
    padding-left: 0;
}

[data-testid="stChatMessageContent"] li {
    color: #1F2937 !important;
    line-height: 1.85;
    margin-bottom: 0.35rem;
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
   Chat Input — مطابق تماماً لـ general_chat (بما فيه زرّ الإرسال 38×38)
   ════════════════════════════════════════════════════════════ */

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

/* زرّ الإرسال — 38×38 مربّع ذهبيّ + SVG 20×20 أبيض */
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
   Spinner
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
   No-data state
   ──────────────────────────────────────── */
.no-data-card {
    text-align: center;
    padding: 3rem 1.5rem;
    background: linear-gradient(135deg, #FAFAF5 0%, #FFFFFF 100%);
    border: 1px dashed #E8E4D4;
    border-radius: 14px;
    margin: 1.5rem 0;
    direction: rtl;
}

.no-data-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 64px;
    height: 64px;
    border-radius: 50%;
    background: linear-gradient(135deg, #F0E8C2 0%, #FAFAF5 100%);
    color: #D4AB43;
    margin: 0 auto 1.25rem auto;
    border: 1px solid #B5B677;
}

.no-data-title {
    color: #1B5E3E;
    font-weight: 800;
    font-size: 1.15rem;
    margin: 0 0 0.6rem 0;
}

.no-data-text {
    color: #6B7280;
    font-size: 0.95rem;
    margin: 0;
    line-height: 1.8;
}

/* تصحيح margin الشعار العلويّ */
.wifq-app-header { margin-top: -2rem !important; }


/* pseudo-elements محتمَلة */
[data-testid="stChatInput"] button::before,
[data-testid="stChatInput"] button::after {
    display: none !important;
    content: none !important;
    background: transparent !important;
}


</style>
"""


# ════════════════════════════════════════════════════════════
# Helpers
# ════════════════════════════════════════════════════════════
def _sources_summary_text(num_sources: int) -> str:
    """نصّ ملخّص المصادر (يُمرَّر إلى st.caption) — مطابق لـ general_chat."""
    if num_sources == 0:
        return ""
    if num_sources == 1:
        return "📚 مدعومة بمصدر قانوني واحد"
    if num_sources == 2:
        return "📚 مدعومة بمصدرَين قانونيَّين"
    return f"📚 مدعومة بـ {num_sources} مصادر قانونيّة"


def _has_contract_data() -> bool:
    return bool(
        st.session_state.get("contract_segmented")
        and st.session_state.get("contract_verified")
    )


# ════════════════════════════════════════════════════════════
# Renderers
# ════════════════════════════════════════════════════════════
def _render_hero():
    """Hero header — مطابق لـ general_chat."""
    st.markdown(
        f"""
        <div class="chat-hero">
            <div class="chat-icon-wrapper">{ICON_MESSAGE_CIRCLE}</div>
            <h2 class="chat-title">محادثة حول عقدك</h2>
            <p class="chat-subtitle">اطرح أسئلتك حول عقدك بناءً على بياناته ونظام العمل السعودي</p>
            <div class="chat-divider"><div class="chat-divider-dot"></div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_no_data():
    """شاشة عدم وجود بيانات عقد."""
    icon_clean = ICON_UPLOAD.replace("\n", "").strip()
    html = (
        '<div class="no-data-card">'
        f'<div class="no-data-icon">{icon_clean}</div>'
        '<h4 class="no-data-title">لا توجد بيانات عقد محمَّل</h4>'
        '<p class="no-data-text">ارفع عقداً أوّلاً للبدء بالمحادثة حوله.</p>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        if st.button("رفع عقد", type="primary", use_container_width=True, key="btn_cc_no_data_upload"):
            go_to_screen(UPLOAD)
    with col2:
        if st.button("العودة للرئيسيّة", use_container_width=True, key="btn_cc_no_data_home"):
            go_to_screen(MODE_SELECT)


def _render_context_card():
    """بطاقة بيانات العقد + badges النتائج."""
    metadata = st.session_state.get("contract_metadata") or {}
    clauses = (
        st.session_state.contract_verified.get("clauses", [])
        if st.session_state.contract_verified
        else []
    )

    # استخراج البيانات
    employer_raw = metadata.get("employer_name") or "غير محدد"
    employer = employer_raw if len(employer_raw) <= 26 else employer_raw[:23] + "..."

    employee_raw = metadata.get("employee_name") or "غير محدد"
    employee = employee_raw if len(employee_raw) <= 26 else employee_raw[:23] + "..."

    contract_type_raw = metadata.get("contract_type") or "غير محدد"
    contract_type = contract_type_raw.replace("_", " ")

    gender = metadata.get("gender") or "غير محدد"
    nationality = metadata.get("nationality") or "غير محدد"
    sector = metadata.get("sector") or "غير محدد"

    service_years = metadata.get("service_years")
    if isinstance(service_years, (int, float)):
        service_years_str = f"{service_years:.1f} سنة"
    else:
        service_years_str = "غير محدد"

    # النتائج
    counts = classify_clauses(clauses, metadata)
    compliant = len(counts["compliant"])
    non_compliant = len(counts["non_compliant"])
    unverifiable = len(counts["unverifiable"])

    items = [
        ("صاحب العمل", employer),
        ("القطاع", sector),
        ("الموظَّف", employee),
        ("نوع العقد", contract_type),
        ("الجنسيّة", nationality),
        ("الجنس", gender),
        ("مدّة الخدمة", service_years_str),
    ]

    items_html = "".join(
        (
            f'<div class="cc-item">'
            f'<span class="cc-item-label">{label}:</span>'
            f'<span class="cc-item-value" title="{value}">{value}</span>'
            f'</div>'
        )
        for label, value in items
    )

    icon_clean = ICON_CLIPBOARD.replace("\n", "").strip()
    check_clean = ICON_CHECK.replace("\n", "").strip()
    x_clean = ICON_X.replace("\n", "").strip()
    alert_clean = ICON_ALERT.replace("\n", "").strip()

    html = (
        '<div class="cc-card">'
        f'<div class="cc-card-header">{icon_clean}<span>بيانات العقد</span></div>'
        '<p class="cc-card-subtitle">'
        'معلومات العقد المُحلَّل تُستخدم لتخصيص الإجابات والتحقّق من المطابقة</p>'
        f'<div class="cc-grid">{items_html}</div>'
        '<div class="cc-results">'
        '<span class="cc-results-label">النتائج:</span>'
        f'<span class="cc-badge cc-badge--compliant">{check_clean}<span>{compliant} مطابق</span></span>'
        f'<span class="cc-badge cc-badge--non-compliant">{x_clean}<span>{non_compliant} مخالف</span></span>'
        f'<span class="cc-badge cc-badge--unverifiable">{alert_clean}<span>{unverifiable} بحاجة لتفصيل</span></span>'
        '</div>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def _render_sample_questions():
    """عرض الأسئلة المقترحة. يُعيد السؤال المُختار أو None."""
    lightbulb_clean = ICON_LIGHTBULB.replace("\n", "").strip()
    st.markdown(
        f'<div class="cc-suggest-label">{lightbulb_clean}'
        '<span>أسئلة مقترحة للبدء</span></div>'
        '<p class="cc-suggest-hint">اختر سؤالاً جاهزاً أو اكتب سؤالك في الأسفل</p>',
        unsafe_allow_html=True,
    )

    st.markdown('<div class="cc-sample-questions">', unsafe_allow_html=True)
    cols = st.columns(2, gap="small")
    clicked = None
    for i, question in enumerate(SAMPLE_QUESTIONS):
        with cols[i % 2]:
            if st.button(question, use_container_width=True, key=f"sample_q_{i}"):
                clicked = question
    st.markdown('</div>', unsafe_allow_html=True)
    return clicked


def _render_chat_history(has_incoming_question: bool = False):
    """عرض سجلّ المحادثة بـ avatars Wifq.

    has_incoming_question: True إن كان المستخدِم أرسل سؤالاً (يمنع ظهور
    الأسئلة المقترحة تحت السؤال الجديد).
    """
    history = st.session_state.get("contract_chat_history", [])
    for msg in history:
        avatar = USER_AVATAR if msg["role"] == "user" else ASSISTANT_AVATAR
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])
            num = msg.get("num_sources", 0)
            if msg["role"] == "assistant" and num > 0:
                st.caption(_sources_summary_text(num))


def _handle_user_question(question: str):
    """معالجة سؤال المستخدِم — استدعاء backend + عرض inline."""
    history = st.session_state.get("contract_chat_history", [])
    history_for_context = list(history[-6:])

    history.append({"role": "user", "content": question})
    st.session_state.contract_chat_history = history

    with st.chat_message("user", avatar=USER_AVATAR):
        st.markdown(question)

    with st.chat_message("assistant", avatar=ASSISTANT_AVATAR):
        with st.spinner(" جارٍ مطابقة بنود عقدك مع نظام العمل..."):
            user_role = st.session_state.get("user_role_for_contract")
            user_info = {"user_role": user_role} if user_role else None
            result = ask_contract_followup(
                question=question,
                contract_data=st.session_state.contract_segmented,
                verifier_report=st.session_state.contract_verified,
                user_info=user_info,
                history=history_for_context,
            )

        answer = result.get("answer", "تعذّر الحصول على إجابة.")
        st.markdown(answer)

        num_sources = result.get("num_sources", 0)
        if num_sources > 0:
            st.caption(_sources_summary_text(num_sources))

        if result.get("error"):
            with st.expander("⚠️ تفاصيل تقنيّة", expanded=False):
                st.code(result["error"], language="text")

    history.append({
        "role": "assistant",
        "content": answer,
        "num_sources": num_sources,
    })
    st.session_state.contract_chat_history = history


# ════════════════════════════════════════════════════════════
# Entry point
# ════════════════════════════════════════════════════════════
def render():
    """رسم شاشة Contract Chat."""
    st.markdown(CONTRACT_CHAT_CSS, unsafe_allow_html=True)

    if not _has_contract_data():
        _render_hero()
        _render_no_data()
        return

    # Step Progress — Contract mode، الخطوة 3 (المحادثة)
    render_step_progress(current_step=3, mode="contract")

    _render_hero()

    # شريط أزرار التحكّم — 3 أزرار
    col_back, col_new, col_logout = st.columns(3, gap="small")
    with col_back:
        if st.button("العودة للتقرير", key="btn_cc_back_dashboard", use_container_width=True):
            go_to_screen(DASHBOARD)
    with col_new:
        if st.button("محادثة جديدة", key="btn_cc_reset", use_container_width=True):
            reset_chat("contract")
            st.rerun()
    with col_logout:
        if st.button("تسجيل الخروج", key="btn_cc_logout", use_container_width=True):
            reset_all()
            go_to_screen(LOGIN)

    # بطاقة بيانات العقد
    _render_context_card()

    # 1) التقاط input المستخدِم (chat_input يبقى sticky)
    user_question = st.chat_input(" اطرح سؤالك حول العقد هنا... ")

    # 2) رسم سجلّ المحادثة (إن وُجد)
    _render_chat_history(has_incoming_question=bool(user_question))

    # 3) إذا كان السجلّ فارغاً ولا يوجد سؤال قادم — أظهر الأسئلة المقترحة
    history = st.session_state.get("contract_chat_history", [])
    if not history and not user_question:
        clicked = _render_sample_questions()
        if clicked:
            _handle_user_question(clicked)
            st.rerun()

    # 4) معالجة السؤال الجديد
    if user_question:
        _handle_user_question(user_question)