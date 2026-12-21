"""شاشة 6 — لوحة تقرير التحقّق من العقد.
متطابقة مع ثيم وِفق المعتمَد في login.py + mode_select.py + general_chat.py.
Backend logic لم يتغيّر — التحديث visual فقط.
"""
from utils.unit_translator import translate_unit
import streamlit as st
import urllib.parse
from session import (
    go_to_screen,
    UPLOAD, CONTRACT_CHAT, MODE_SELECT, LOGIN,
    reset_all, reset_chat,
)
from utils.clause_classification import (
    classify_clauses,
    is_contractual_for_non_saudi,
)
from components.step_progress import render_step_progress


# ════════════════════════════════════════════════════════════
# Lucide SVG icons → Markdown Images (للـ tabs + expanders)
# ════════════════════════════════════════════════════════════
def _icon_md(svg: str) -> str:
    """تحويل SVG إلى صورة Markdown قابلة للحقن في labels."""
    encoded = urllib.parse.quote(svg, safe="")
    return f"![](data:image/svg+xml;utf8,{encoded})"


_SVG_CHECK = '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#1B5E3E" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21.801 10A10 10 0 1 1 17 3.335"/><path d="m9 11 3 3L22 4"/></svg>'

_SVG_X = '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#DC2626" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="m15 9-6 6"/><path d="m9 9 6 6"/></svg>'

_SVG_CLIP = '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#D4AB43" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M13.234 20.252 21 12.3"/><path d="m16 6-8.414 8.586a2 2 0 0 0 0 2.828 2 2 0 0 0 2.828 0l8.414-8.586a4 4 0 0 0 0-5.656 4 4 0 0 0-5.656 0l-8.415 8.585a6 6 0 1 0 8.486 8.486"/></svg>'

_SVG_DOC = '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#6B7280" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/></svg>'

_SVG_CLIPBOARD = '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#1B5E3E" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="8" height="4" x="8" y="2" rx="1" ry="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M12 11h4"/><path d="M12 16h4"/></svg>'


VERDICT_ICONS = {
    "COMPLIANT": _icon_md(_SVG_CHECK),
    "NON_COMPLIANT": _icon_md(_SVG_X),
    "UNVERIFIABLE": _icon_md(_SVG_CLIP),
}


# ════════════════════════════════════════════════════════════
# Lucide Icons (inline SVG)
# ════════════════════════════════════════════════════════════
ICON_BAR_CHART = """
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
     stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"
     width="32" height="32" style="display:block;margin:auto;">
    <line x1="12" x2="12" y1="20" y2="10"/>
    <line x1="18" x2="18" y1="20" y2="4"/>
    <line x1="6" x2="6" y1="20" y2="16"/>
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

ICON_CHECK_CIRCLE = """
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
     stroke-width="2" stroke-linecap="round" stroke-linejoin="round"
     width="26" height="26" style="display:block;margin:auto;">
    <path d="M21.801 10A10 10 0 1 1 17 3.335"/>
    <path d="m9 11 3 3L22 4"/>
</svg>
"""

ICON_X_CIRCLE = """
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
     stroke-width="2" stroke-linecap="round" stroke-linejoin="round"
     width="26" height="26" style="display:block;margin:auto;">
    <circle cx="12" cy="12" r="10"/>
    <path d="m15 9-6 6"/>
    <path d="m9 9 6 6"/>
</svg>
"""

ICON_PAPERCLIP = """
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
     stroke-width="2" stroke-linecap="round" stroke-linejoin="round"
     width="26" height="26" style="display:block;margin:auto;">
    <path d="M13.234 20.252 21 12.3"/>
    <path d="m16 6-8.414 8.586a2 2 0 0 0 0 2.828 2 2 0 0 0 2.828 0l8.414-8.586a4 4 0 0 0 0-5.656 4 4 0 0 0-5.656 0l-8.415 8.585a6 6 0 1 0 8.486 8.486"/>
</svg>
"""

ICON_FILE_TEXT = """
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
     stroke-width="2" stroke-linecap="round" stroke-linejoin="round"
     width="26" height="26" style="display:block;margin:auto;">
    <path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/>
    <path d="M14 2v4a2 2 0 0 0 2 2h4"/>
    <path d="M10 9H8"/>
    <path d="M16 13H8"/>
    <path d="M16 17H8"/>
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


# ════════════════════════════════════════════════════════════
# CSS — Wifq light theme
# ════════════════════════════════════════════════════════════
DASHBOARD_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@300;400;500;700;800;900&display=swap');

.stApp { direction: rtl; }
* { font-family: 'Tajawal', sans-serif !important; }

.main .block-container {
    padding-top: 1.5rem;
    padding-bottom: 5rem;
    max-width: 1080px;
}

.stApp, .stApp input, .stApp textarea { color-scheme: light !important; }

/* ────────────────────────────────────────
   Hero header
   ──────────────────────────────────────── */
.dash-hero {
    text-align: center;
    margin: 0 0 1.25rem 0;
    direction: rtl;
}

.dash-icon-wrapper {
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

.dash-title {
    font-size: 1.7rem;
    font-weight: 800;
    color: #1B5E3E;
    margin: 0 0 0.4rem 0;
    line-height: 1.4;
    letter-spacing: -0.5px;
}

.dash-subtitle {
    font-size: 0.95rem;
    color: #6B7280;
    margin: 0;
}

.dash-divider {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.8rem;
    margin: 1.25rem auto 1.75rem auto;
    max-width: 320px;
}
.dash-divider::before,
.dash-divider::after {
    content: '';
    height: 1px;
    flex: 1;
    background: linear-gradient(90deg, transparent, #D4AB43, transparent);
}
.dash-divider-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #D4AB43;
}

/* ────────────────────────────────────────
   بطاقة بيانات العقد — مع شريط ذهبيّ علويّ
   ──────────────────────────────────────── */
.contract-info-card {
    background: #FFFFFF;
    border: 1.5px solid #E0DCC8;
    border-radius: 16px;
    padding: 1.5rem 1.75rem 1.4rem 1.75rem;
    margin: 0 0 1.75rem 0;
    direction: rtl;
    box-shadow: 0 4px 16px rgba(27, 94, 62, 0.06),
                0 1px 3px rgba(0, 0, 0, 0.04);
    position: relative;
    overflow: hidden;
    transition: all 0.3s ease;
}

.contract-info-card::before {
    content: '';
    position: absolute;
    top: 0; right: 0; left: 0;
    height: 3px;
    background: linear-gradient(90deg, #1B5E3E 0%, #D4AB43 50%, #1B5E3E 100%);
}

.contract-info-card:hover {
    border-color: #D4AB43;
    box-shadow: 0 8px 24px rgba(212, 171, 67, 0.15),
                0 2px 6px rgba(0, 0, 0, 0.05);
}

.contract-info-header {
    display: flex;
    align-items: center;
    gap: 0.55rem;
    margin-bottom: 0.35rem;
    color: #1B5E3E;
    font-weight: 800;
    font-size: 1.1rem;
}

.contract-info-header svg { color: #D4AB43; }

.contract-info-subtitle {
    color: #6B7280;
    font-size: 0.85rem;
    margin: 0 0 1.1rem 0;
    padding-bottom: 1rem;
    border-bottom: 1px dashed #E8E4D4;
}

.contract-info-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.7rem 2rem;
}

.contract-info-item {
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

.contract-info-item:hover {
    background: #F5F1E0;
    border-right-color: #1B5E3E;
}

.contract-info-label { color: #6B7280; font-weight: 600; }
.contract-info-value { color: #1B5E3E; font-weight: 800; }

/* ────────────────────────────────────────
   4 بطاقات الإحصاء (verdict cards)
   ──────────────────────────────────────── */
.metric-row {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 0.9rem;
    margin-bottom: 1.75rem;
    direction: rtl;
}

.metric-card {
    background: #FFFFFF;
    border: 1.5px solid #E5E7EB;
    border-right: 4px solid transparent;
    border-radius: 12px;
    padding: 1.1rem 1rem;
    text-align: center;
    transition: all 0.25s ease;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

.metric-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.06);
}

.metric-card--compliant      { border-right-color: #1B5E3E; }
.metric-card--non-compliant  { border-right-color: #DC2626; }
.metric-card--unverifiable   { border-right-color: #D4AB43; }
.metric-card--informational  { border-right-color: #6B7280; }

.metric-card--compliant:hover     { border-color: #1B5E3E; }
.metric-card--non-compliant:hover { border-color: #DC2626; }
.metric-card--unverifiable:hover  { border-color: #D4AB43; }
.metric-card--informational:hover { border-color: #6B7280; }

.metric-icon {
    margin-bottom: 0.35rem;
    display: flex;
    justify-content: center;
}

.metric-card--compliant .metric-icon      { color: #1B5E3E; }
.metric-card--non-compliant .metric-icon  { color: #DC2626; }
.metric-card--unverifiable .metric-icon   { color: #D4AB43; }
.metric-card--informational .metric-icon  { color: #6B7280; }

.metric-value {
    font-size: 2rem;
    font-weight: 800;
    color: #1B5E3E;
    line-height: 1.1;
    margin: 0;
}

.metric-card--non-compliant .metric-value { color: #DC2626; }

.metric-label {
    color: #6B7280;
    font-size: 0.88rem;
    font-weight: 700;
    margin-top: 0.3rem;
    direction: rtl;
}

/* ────────────────────────────────────────
   Tabs
   ──────────────────────────────────────── */
.stTabs [data-baseweb="tab-list"] {
    direction: rtl !important;
    gap: 0.4rem;
    border-bottom: 1.5px solid #E5E7EB;
    background: transparent;
}

.stTabs [data-baseweb="tab"] {
    font-family: 'Tajawal', sans-serif !important;
    font-weight: 700 !important;
    color: #6B7280 !important;
    background: transparent !important;
    padding: 0.65rem 1rem !important;
    border-radius: 8px 8px 0 0 !important;
    transition: all 0.2s ease;
    border-bottom: 2px solid transparent !important;
}

.stTabs [data-baseweb="tab"]:hover {
    color: #1B5E3E !important;
    background: #FAFAF5 !important;
}

.stTabs [aria-selected="true"] {
    color: #1B5E3E !important;
    background: transparent !important;
    border-bottom-color: #D4AB43 !important;
}

.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {
    background: #D4AB43 !important;
    height: 2.5px !important;
}



/* ────────────────────────────────────────
   Expanders (verdict cards)
   ──────────────────────────────────────── */
div[data-testid="stExpander"] {
    direction: rtl;
    text-align: right;
    border: 1.5px solid #E5E7EB !important;
    border-radius: 10px !important;
    margin-bottom: 0.6rem;
    background: #FFFFFF !important;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03);
    transition: all 0.2s ease;
    overflow: hidden;
}

div[data-testid="stExpander"]:hover {
    border-color: #D4AB43 !important;
    box-shadow: 0 4px 12px rgba(212, 171, 67, 0.1);
}

div[data-testid="stExpander"] summary {
    direction: rtl !important;
    text-align: right !important;
    color: #1F2937 !important;
    font-family: 'Tajawal', sans-serif !important;
    font-weight: 700 !important;
    font-size: 0.96rem !important;
    padding: 0.85rem 1.1rem !important;
    cursor: pointer;
}

div[data-testid="stExpander"] summary:hover {
    background: #FAFAF5 !important;
}

div[data-testid="stExpander"] [data-testid="stExpanderDetails"] {
    background: #FAFAF5 !important;
    padding: 1rem 1.25rem !important;
    border-top: 1px dashed #E8E4D4;
}

div[data-testid="stExpander"] [data-testid="stExpanderDetails"] p,
div[data-testid="stExpander"] [data-testid="stExpanderDetails"] li {
    color: #1F2937 !important;
    line-height: 1.85;
    direction: rtl;
    text-align: right;
}

div[data-testid="stExpander"] [data-testid="stExpanderDetails"] strong {
    color: #1B5E3E !important;
}

/* ────────────────────────────────────────
   Alerts (success/error/info/warning) — light theme
   ──────────────────────────────────────── */
[data-testid="stAlert"] {
    direction: rtl !important;
    text-align: right !important;
    border-radius: 10px !important;
    font-family: 'Tajawal', sans-serif !important;
    padding: 0.75rem 1rem !important;
}

[data-testid="stAlert"] [data-testid="stMarkdownContainer"] p {
    direction: rtl;
    text-align: right;
}

/* ────────────────────────────────────────
   Legal quote (collapsible)
   ──────────────────────────────────────── */
details.legal-quote {
    direction: rtl;
    margin-top: 0.8rem;
    border-top: 1px dashed #E8E4D4;
    padding-top: 0.6rem;
}

details.legal-quote summary {
    cursor: pointer;
    color: #6B7280;
    font-weight: 700;
    padding: 0.35rem 0;
    font-size: 0.88rem;
    font-family: 'Tajawal', sans-serif !important;
    transition: color 0.2s ease;
}

details.legal-quote summary:hover { color: #1B5E3E; }

details.legal-quote .legal-body {
    margin-top: 0.6rem;
    padding: 1rem 1.1rem;
    background: #FFFFFF;
    border: 1px solid #E8E4D4;
    border-right: 3px solid #D4AB43;
    border-radius: 8px;
    direction: rtl;
    text-align: right;
    line-height: 1.85;
    color: #1F2937;
    font-family: 'Tajawal', sans-serif !important;
}

/* ────────────────────────────────────────
   Informational clause card (st.container border)
   ──────────────────────────────────────── */
.info-clause-card {
    background: #FFFFFF;
    border: 1.5px solid #E5E7EB;
    border-right: 3px solid #6B7280;
    border-radius: 10px;
    padding: 0.85rem 1.1rem;
    margin-bottom: 0.6rem;
    direction: rtl;
    transition: all 0.2s ease;
}

.info-clause-card:hover {
    border-color: #6B7280;
    background: #FAFAF5;
}

.info-clause-label {
    color: #1B5E3E;
    font-weight: 700;
    font-size: 0.94rem;
    margin-left: 0.5rem;
}

.info-clause-value {
    color: #1F2937;
    font-weight: 500;
}

/* ────────────────────────────────────────
   Buttons — Wifq theme
   ──────────────────────────────────────── */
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

div.stButton > button:not([kind="primary"]) {
    background: #FFFFFF !important;
    color: #1B5E3E !important;
    border: 1.5px solid #E5E7EB !important;
    font-size: 0.9rem !important;
    padding: 0.6rem 1rem !important;
    font-weight: 600 !important;
    border-radius: 10px !important;
    transition: all 0.2s ease !important;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03);
}

div.stButton > button:not([kind="primary"]):hover {
    border-color: #D4AB43 !important;
    background: #FAFAF5 !important;
    transform: translateY(-1px);
    box-shadow: 0 4px 10px rgba(212, 171, 67, 0.15);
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

/* ────────────────────────────────────────
   Section sub-headers (above tabs etc.)
   ──────────────────────────────────────── */
.section-sub-header {
    color: #1B5E3E;
    font-weight: 800;
    font-size: 1.05rem;
    margin: 1.5rem 0 0.75rem 0;
    direction: rtl;
    text-align: right;
    display: flex;
    align-items: center;
    gap: 0.5rem;
}

.section-sub-header::before {
    content: '';
    display: inline-block;
    width: 4px;
    height: 1rem;
    background: linear-gradient(180deg, #D4AB43, #1B5E3E);
    border-radius: 2px;
}

/* تصحيح margin الشعار العلويّ من app.py */
.wifq-app-header { margin-top: -2rem !important; }


/* ════════════════════════════════════════
   Lucide Icons في tab labels و expander labels
   ════════════════════════════════════════ */
.stTabs [data-baseweb="tab"] img,
div[data-testid="stExpander"] summary img {
    display: inline-block !important;
    vertical-align: -4px !important;
    margin-left: 0.5rem !important;
    width: 18px !important;
    height: 18px !important;
}

/* تباعد قليل بين الأيقونة والنصّ */
.stTabs [data-baseweb="tab"] p img,
div[data-testid="stExpander"] summary p img {
    margin: 0 0 0 0.5rem !important;
}



</style>
"""


# ════════════════════════════════════════════════════════════
# Helpers
# ════════════════════════════════════════════════════════════
def _clean_label(label: str) -> str:
    """تنظيف الـ underscores من عناوين البنود (بدل_النقل → بدل النقل)."""
    return (label or "").replace("_", " ")


def _format_legal_requirement(threshold: dict) -> str:
    """صياغة المتطلّب القانونيّ بلغة بسيطة (بدون أكواد تقنية)."""
    op = threshold.get("operator", "") or ""
    val = threshold.get("value", "")
    unit = threshold.get("unit", "") or ""
    if val is None or val == "":
        return ""
    if isinstance(val, float) and val.is_integer():
        val_str = str(int(val))
    else:
        val_str = str(val)
    base = f"{val_str} {translate_unit(unit)}".strip()
    if op in ("max", "max_extended"):
        return f"حتى {base} كحدّ أقصى"
    elif op == "min":
        return f"{base} كحدّ أدنى"
    elif op == "min_x_monthly_wage":
        return f"{val_str}% من الأجر الشهري كحدّ أدنى"
    elif op == "exact":
        return f"{base} بالضبط"
    elif op == "ll84_rate_check":
        if val_str == "0.5":
            return "نصف شهر من الأجر عن كلّ سنة من السنوات الخمس الأولى"
        elif val_str in ("1.0", "1"):
            return "شهر كامل من الأجر عن كلّ سنة بعد الخمس الأولى"
        return f"{val_str} × الأجر الشهريّ"
    return base


# ════════════════════════════════════════════════════════════
# Renderers
# ════════════════════════════════════════════════════════════
def _has_contract_data() -> bool:
    return bool(
        st.session_state.get("contract_verified")
        and st.session_state.get("contract_segmented")
    )


def _render_hero():
    """Hero header — مطابق لـ general_chat."""
    st.markdown(
        f"""
        <div class="dash-hero">
            <div class="dash-icon-wrapper">{ICON_BAR_CHART}</div>
            <h2 class="dash-title">تقرير تحليل العقد</h2>
            <p class="dash-subtitle">مبنيّ على نظام العمل السعودي ولائحته التنفيذيّة</p>
            <div class="dash-divider"><div class="dash-divider-dot"></div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_no_data():
    """شاشة عدم وجود بيانات."""
    icon_clean = ICON_UPLOAD.replace("\n", "").strip()
    html = (
        '<div class="no-data-card">'
        f'<div class="no-data-icon">{icon_clean}</div>'
        '<h4 class="no-data-title">لا توجد بيانات عقد محمَّل</h4>'
        '<p class="no-data-text">ارفع عقداً للحصول على تقرير التحقّق من المطابقة لنظام العمل السعودي.</p>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        if st.button("رفع عقد", type="primary", use_container_width=True, key="btn_no_data_upload"):
            go_to_screen(UPLOAD)
    with col2:
        if st.button("العودة للرئيسيّة", use_container_width=True, key="btn_no_data_home"):
            go_to_screen(MODE_SELECT)


def _render_contract_info():
    """بطاقة بيانات العقد — نفس style بطاقة المستخدِم في general_chat."""
    metadata = st.session_state.contract_metadata or {}
    employer = metadata.get("employer_name") or "غير محدد"
    employee = metadata.get("employee_name") or "غير محدد"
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

    items = [
        ("صاحب العمل", employer),
        ("الموظَّف", employee),
        ("نوع العقد", contract_type),
        ("سنوات الخدمة", service_years_str),
        ("الجنس", gender),
        ("الجنسيّة", nationality),
        ("القطاع", sector),
    ]
    items_html = "".join(
        f'<div class="contract-info-item">'
        f'<span class="contract-info-label">{label}:</span>'
        f'<span class="contract-info-value">{value}</span>'
        f'</div>'
        for label, value in items
    )
    icon_clean = ICON_CLIPBOARD.replace("\n", "").strip()
    html = (
        '<div class="contract-info-card">'
        f'<div class="contract-info-header">{icon_clean}'
        '<span>بيانات العقد</span></div>'
        '<p class="contract-info-subtitle">'
        'البيانات المستخرَجة من العقد المرفوع — تُستخدم لتخصيص التحقّق</p>'
        f'<div class="contract-info-grid">{items_html}</div>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def _render_summary_cards():
    """4 بطاقات الإحصاء بألوان verdict — تستخدم classify_clauses."""
    metadata = st.session_state.get("contract_metadata") or {}
    clauses = st.session_state.contract_verified.get("clauses", [])
    counts = classify_clauses(clauses, metadata)

    cards = [
        ("compliant", ICON_CHECK_CIRCLE, len(counts["compliant"]), "متوافق"),
        ("non-compliant", ICON_X_CIRCLE, len(counts["non_compliant"]), "مخالف"),
        ("unverifiable", ICON_PAPERCLIP, len(counts["unverifiable"]), "يتطلب مراجعة"),
        ("informational", ICON_FILE_TEXT, len(counts["informational"]), "معلومات تعريفية"),
    ]
    cards_html = ""
    for verdict_class, icon_svg, value, label in cards:
        icon_clean = icon_svg.replace("\n", "").strip()
        cards_html += (
            f'<div class="metric-card metric-card--{verdict_class}">'
            f'<div class="metric-icon">{icon_clean}</div>'
            f'<div class="metric-value">{value}</div>'
            f'<div class="metric-label">{label}</div>'
            f'</div>'
        )
    st.markdown(f'<div class="metric-row">{cards_html}</div>', unsafe_allow_html=True)


def _render_verdicts_tabs():
    """5 تبويبات — تستخدم classify_clauses (نفس المصدر للبطاقات)."""
    metadata = st.session_state.get("contract_metadata") or {}
    clauses = st.session_state.contract_verified.get("clauses", [])
    if not clauses:
        st.info("لا توجد بنود قابلة للتحقّق في هذا العقد.")
        return

    counts = classify_clauses(clauses, metadata)
    compliant = counts["compliant"]
    non_compliant = counts["non_compliant"]
    unverifiable = counts["unverifiable"]
    informational = counts["informational"]
    legal_total = len(compliant) + len(non_compliant) + len(unverifiable)
    legal_clauses = compliant + non_compliant + unverifiable

    st.markdown(
        '<div class="section-sub-header">تفاصيل البنود</div>',
        unsafe_allow_html=True,
    )

    tabs = st.tabs([
        f"{_icon_md(_SVG_CLIPBOARD)} البنود القانونية ({legal_total})",
        f"{_icon_md(_SVG_X)} المخالفات ({len(non_compliant)})",
        f"{_icon_md(_SVG_CHECK)} المتوافقة ({len(compliant)})",
        f"{_icon_md(_SVG_CLIP)} يتطلب مراجعة ({len(unverifiable)})",
        f"{_icon_md(_SVG_DOC)} معلومات العقد ({len(informational)})",
    ])

    with tabs[0]:
        for c in legal_clauses:
            _render_verdict_card(c, metadata)

    with tabs[1]:
        if non_compliant:
            st.error(f"⚠️ توجد **{len(non_compliant)}** مخالفة قانونيّة تحتاج معالجة عاجلة.")
            for c in non_compliant:
                _render_verdict_card(c, metadata)
        else:
            st.success("🎉 لا توجد مخالفات. العقد متوافق مع نظام العمل.")

    with tabs[2]:
        if compliant:
            for c in compliant:
                _render_verdict_card(c, metadata)
        else:
            st.info("لا توجد بنود متوافقة بشكل مؤكَّد في هذا العقد.")

    with tabs[3]:
        if unverifiable:
            st.info(
                "💡 لا يمكن إصدار حكم نظامي نهائي على هذه البنود اعتمادًا على نص العقد فقط، "
                "لأن تقييمها يعتمد على ظروف العقد أو كيفية تطبيقه."
                )
            for c in unverifiable:
                _render_verdict_card(c, metadata)
        else:
            st.success("جميع البنود القانونية مُحلَّلة آلياً.")

    with tabs[4]:
        if informational:
            st.caption("📋 معلومات أساسية في العقد — لا تحتاج تقييماً قانونياً.")
            for c in informational:
                _render_informational_card(c)
        else:
            st.info("لا توجد معلومات تعريفية مستخرَجة.")


def _render_verdict_card(clause: dict, metadata: dict):
    """بطاقة بند قانوني — مع دعم 'متوافق تعاقدياً' للوافدين."""
    verdict = clause.get("verdict", "UNVERIFIABLE")
    is_contractual = (
        verdict == "UNVERIFIABLE"
        and is_contractual_for_non_saudi(clause, metadata)
    )
    icon = _icon_md(_SVG_CHECK) if is_contractual else VERDICT_ICONS.get(verdict, "•")
    arabic_label = _clean_label(
        clause.get("arabic_label") or clause.get("arabic_key") or "بند غير معنون"
    )

    arabic_value = clause.get("arabic_value") or "غير محدد"

    chunk_id_display = ""
    threshold = clause.get("threshold_applied")
    if threshold:
        chunk_id = threshold.get("chunk_id", "")
        if chunk_id.startswith("LL_"):
            chunk_id_display = chunk_id.replace("LL_", "المادة ")
        elif chunk_id:
            chunk_id_display = chunk_id

    if chunk_id_display:
        header = f"{icon}  {arabic_label}  —  {chunk_id_display}"
    else:
        header = f"{icon}  {arabic_label}"

    with st.expander(header):
        st.markdown(f"**📄 ما في عقدك:** {arabic_value}")

        if threshold and verdict in ("COMPLIANT", "NON_COMPLIANT"):
            legal_text = _format_legal_requirement(threshold)
            if legal_text:
                st.markdown(f"**📊 ما يتطلّبه النظام:** {legal_text}")

        if verdict == "COMPLIANT":
            st.success("✅ النتيجة: مطابق لنظام العمل")
        elif verdict == "NON_COMPLIANT":
            st.error("❌ النتيجة: مخالف لنظام العمل")
        elif is_contractual:
            st.success(
                "✅ النتيجة: متوافق تعاقدياً\n\n"
                "**ملاحظة:** هذا البند متَّفق عليه بين الطرفَين، "
                "ولا يخضع لحدّ قانوني إلزاميّ للوافدين."
            )
        elif verdict == "UNVERIFIABLE":
            st.info("💡 يعتمد تقييم هذا البند على ظروف العقد، وليس على نصه فقط.")

        if threshold and threshold.get("source_quote"):
            _src = threshold["source_quote"]
            st.markdown(
                f'<details class="legal-quote">'
                f'<summary>📜 النصّ القانوني</summary>'
                f'<div class="legal-body">{_src}</div>'
                f'</details>',
                unsafe_allow_html=True,
            )


def _render_informational_card(clause: dict):
    """عرض بسيط للبنود التعريفية — بدون تقييم."""
    label = _clean_label(
        clause.get("arabic_label") or clause.get("arabic_key") or "بند غير معنون"
    )
    value = clause.get("arabic_value") or "غير محدد"
    
    # نفس أيقونة file-text المستخدمة في metric card "معلومات تعريفية"
    icon_svg = (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
        'width="18" height="18" style="display:inline-block;vertical-align:-4px;color:#6B7280;">'
        '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/>'
        '<path d="M14 2v4a2 2 0 0 0 2 2h4"/>'
        '<path d="M10 9H8"/>'
        '<path d="M16 13H8"/>'
        '<path d="M16 17H8"/>'
        '</svg>'
    )
    
    html = (
        '<div class="info-clause-card">'
        f'<span class="info-clause-label">{icon_svg} {label}:</span>'
        f'<span class="info-clause-value">{value}</span>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def _render_footer():
    """4 أزرار سفليّة — primary واحد (محادثة) + 3 secondary."""
    st.markdown(
        '<div class="section-sub-header">الإجراءات</div>',
        unsafe_allow_html=True,
    )
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        if st.button(
            "محادثة حول العقد",
            type="primary",
            use_container_width=True,
            key="btn_dashboard_chat",
        ):
            go_to_screen(CONTRACT_CHAT)
    with col2:
        if st.button(
            "تحليل عقد آخر",
            use_container_width=True,
            key="btn_dashboard_new",
        ):
            st.session_state.contract_path = None
            st.session_state.contract_segmented = None
            st.session_state.contract_verified = None
            st.session_state.contract_metadata = None
            st.session_state.user_role_for_contract = None
            reset_chat("contract")
            go_to_screen(UPLOAD)
    with col3:
        if st.button(
            "الرئيسيّة",
            use_container_width=True,
            key="btn_dashboard_home",
        ):
            go_to_screen(MODE_SELECT)
    with col4:
        if st.button(
            "تسجيل الخروج",
            use_container_width=True,
            key="btn_dashboard_logout",
        ):
            reset_all()
            go_to_screen(LOGIN)


# ════════════════════════════════════════════════════════════
# Entry point
# ════════════════════════════════════════════════════════════
def render():
    """رسم لوحة التقرير."""
    st.markdown(DASHBOARD_CSS, unsafe_allow_html=True)
    if not _has_contract_data():
        _render_hero()
        _render_no_data()
        return

    # Step Progress — Contract mode، الخطوة 2 (التقرير)
    render_step_progress(current_step=2, mode="contract")

    _render_hero()
    _render_contract_info()
    _render_summary_cards()
    _render_verdicts_tabs()
    _render_footer()