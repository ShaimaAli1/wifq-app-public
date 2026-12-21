"""
src/ui/theme.py
===============
Wifq Design System — Single source of truth for visual design.

Unified theme module for all 7 screens of منصّة وِفق (Wifq platform).
Centralizes design tokens (colors, typography, spacing, shadows, transitions)
as CSS custom properties to enable cross-screen consistency.

Usage
-----
In app.py (once, after st.set_page_config()):
    from theme import inject_global_theme
    inject_global_theme()

In any page (login.py, mode_select.py, etc.):
    # Use CSS variables directly inside <style> blocks:
    # background: var(--wifq-green-700);
    # padding: var(--space-6);
    # border-radius: var(--radius-lg);
    # box-shadow: var(--shadow-md);

Design philosophy
-----------------
- Light theme (cream + deep forest green + restrained gold).
- 8px spacing grid for predictable rhythm.
- 3 shadow levels only — no visual noise.
- Gold used sparingly (accent only — never as base color).
- Tajawal as the only font family across all screens.

Author : Wifq team — Component 10
Created: 2026-05-24
"""
import streamlit as st


# ════════════════════════════════════════════════════════════════════
# 1) DESIGN TOKENS  (Python dicts — accessible from any module)
# ════════════════════════════════════════════════════════════════════

COLORS = {
    # ─── Primary Green Scale (deep forest → sage) ───
    "green_900": "#1a3329",   # darkest — strong text, deepest accents
    "green_700": "#1a4332",   # primary — buttons, icons, branding
    "green_500": "#2d5a47",   # hover state for green elements
    "green_300": "#6b7c5c",   # secondary text, subtle borders

    # ─── Accent Gold (use sparingly — accent ONLY) ───
    "gold_500": "#c5a059",    # call-to-action emphasis, focus rings
    "gold_300": "#d4b76a",    # gold hover state

    # ─── Cream / Backgrounds ───
    "cream_50":  "#faf8f3",   # primary page background
    "cream_100": "#f7f4ee",   # alternate / hover surface background
    "white":     "#ffffff",   # cards / elevated surfaces

    # ─── Borders ───
    "border":        "#e8e4d4",  # soft khaki — default borders
    "border_strong": "#d4cfb8",  # emphasis borders

    # ─── Text ───
    "text":       "#1a2d24",  # primary body text — near-black w/ green tint
    "text_muted": "#5c6b62",  # secondary / supporting text

    # ─── Status Colors (alerts only — distinct from brand colors) ───
    "success": "#15803d",
    "warning": "#b45309",
    "danger":  "#b91c1c",
    "info":    "#1e6091",
}

TYPOGRAPHY = {
    "font_family": "'Tajawal', sans-serif",

    # Type scale (rem)
    "font_size_xs":   "0.75rem",   # 12px
    "font_size_sm":   "0.875rem",  # 14px
    "font_size_base": "1rem",      # 16px
    "font_size_md":   "1.125rem",  # 18px
    "font_size_lg":   "1.25rem",   # 20px
    "font_size_xl":   "1.5rem",    # 24px
    "font_size_2xl":  "1.875rem",  # 30px
    "font_size_3xl":  "2.25rem",   # 36px
    "font_size_4xl":  "3rem",      # 48px

    # Weights (only those bundled with Tajawal)
    "font_weight_regular":  "400",
    "font_weight_medium":   "500",
    "font_weight_semibold": "600",
    "font_weight_bold":     "700",
    "font_weight_black":    "900",

    # Line heights
    "line_height_tight":   "1.25",
    "line_height_base":    "1.5",
    "line_height_relaxed": "1.75",
}

SPACING = {
    # 8px grid system
    "1":  "0.25rem",   # 4px
    "2":  "0.5rem",    # 8px
    "3":  "0.75rem",   # 12px
    "4":  "1rem",      # 16px
    "6":  "1.5rem",    # 24px
    "8":  "2rem",      # 32px
    "12": "3rem",      # 48px
    "16": "4rem",      # 64px
}

RADIUS = {
    "sm":   "6px",     # small inputs, badges
    "md":   "10px",    # buttons
    "lg":   "14px",    # cards
    "xl":   "20px",    # large containers, modals
    "full": "9999px",  # pills, avatars
}

SHADOWS = {
    "sm":          "0 1px 3px rgba(26, 67, 50, 0.06)",
    "md":          "0 4px 12px rgba(26, 67, 50, 0.08)",
    "lg":          "0 8px 24px rgba(26, 67, 50, 0.10)",
    "focus_gold":  "0 0 0 3px rgba(197, 160, 89, 0.22)",
    "focus_green": "0 0 0 3px rgba(26, 67, 50, 0.18)",
}

TRANSITIONS = {
    "fast": "150ms ease",
    "base": "250ms ease",
    "slow": "400ms ease",
}


# ════════════════════════════════════════════════════════════════════
# 2) CSS VARIABLE BUILDER  (auto-generates :root from tokens above)
# ════════════════════════════════════════════════════════════════════

def _build_css_variables() -> str:
    """Build the :root { ... } block from all design-token dicts."""
    lines = [":root {"]

    # Colors
    for key, value in COLORS.items():
        lines.append(f"    --wifq-{key.replace('_', '-')}: {value};")

    # Typography — font family
    lines.append(f"    --wifq-font-family: {TYPOGRAPHY['font_family']};")

    # Typography — sizes
    for size_key in ["xs", "sm", "base", "md", "lg", "xl", "2xl", "3xl", "4xl"]:
        lines.append(
            f"    --wifq-text-{size_key}: {TYPOGRAPHY[f'font_size_{size_key}']};"
        )

    # Typography — weights
    for weight_key in ["regular", "medium", "semibold", "bold", "black"]:
        lines.append(
            f"    --wifq-weight-{weight_key}: {TYPOGRAPHY[f'font_weight_{weight_key}']};"
        )

    # Typography — line heights
    for lh_key in ["tight", "base", "relaxed"]:
        lines.append(
            f"    --wifq-leading-{lh_key}: {TYPOGRAPHY[f'line_height_{lh_key}']};"
        )

    # Spacing
    for key, value in SPACING.items():
        lines.append(f"    --space-{key}: {value};")

    # Radius
    for key, value in RADIUS.items():
        lines.append(f"    --radius-{key}: {value};")

    # Shadows
    for key, value in SHADOWS.items():
        lines.append(f"    --shadow-{key.replace('_', '-')}: {value};")

    # Transitions
    for key, value in TRANSITIONS.items():
        lines.append(f"    --transition-{key}: {value};")

    lines.append("}")
    return "\n".join(lines)


# ════════════════════════════════════════════════════════════════════
# 3) GLOBAL BASE CSS  (applied to every screen)
# ════════════════════════════════════════════════════════════════════

GLOBAL_BASE_CSS = """
/* ─── Google Fonts (Tajawal) ─── */
@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@300;400;500;700;800;900&display=swap');

/* ─── App-wide font + direction ─── */
* {
    font-family: var(--wifq-font-family) !important;
}

.stApp {
    direction: rtl;
    background-color: #faf8f3 !important;
    background-image: repeating-linear-gradient(
        45deg,
        transparent,
        transparent 24px,
        rgba(197, 160, 89, 0.18) 24px,
        rgba(197, 160, 89, 0.18) 25px
    ) !important;
    color: var(--wifq-text);
}

/* الحاويات الداخليّة شفّافة لإظهار الـ gradient */
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMainBlockContainer"],
section.main,
.main,
.block-container {
    background: transparent !important;
    background-color: transparent !important;
}
.main .block-container {
    padding-top: 0 !important;;
    padding-bottom: var(--space-12);
    max-width: 1100px;
}

/* ─── Typography defaults ─── */
h1, h2, h3, h4, h5, h6 {
    color: #374151;
    line-height: var(--wifq-leading-tight);
    font-weight: var(--wifq-weight-bold);
}

p {
    color: var(--wifq-text-muted);
    line-height: var(--wifq-leading-base);
}

/* ─── Hide Streamlit chrome (consistent across screens) ─── */
[data-testid="stSidebar"]         { display: none !important; }
[data-testid="collapsedControl"]  { display: none !important; }
[data-testid="InputInstructions"],
[data-testid="stWidgetInstructions"] { display: none !important; }
#MainMenu                          { visibility: hidden; }
header[data-testid="stHeader"]    { display: none; }
footer                             { visibility: hidden; }

/* ─── RTL alerts ─── */
[data-testid="stAlert"] {
    direction: rtl;
    text-align: right;
    border-radius: var(--radius-md);
    border: 1px solid var(--wifq-border);
}
"""


# ════════════════════════════════════════════════════════════════════
# 4) COMPONENT CSS  (reusable widget styles)
# ════════════════════════════════════════════════════════════════════

BUTTON_STYLES = """
/* ─── Primary button (deep green) ─── */
div.stButton > button[kind="primary"] {
    background: var(--wifq-green-700) !important;
    color: var(--wifq-white) !important;
    border: 1px solid var(--wifq-green-700) !important;
    font-size: var(--wifq-text-base) !important;
    font-weight: var(--wifq-weight-bold) !important;
    padding: 0.75rem 1.75rem !important;
    border-radius: var(--radius-md) !important;
    box-shadow: var(--shadow-sm);
    transition:
        background var(--transition-base),
        transform var(--transition-base),
        box-shadow var(--transition-base);
}

div.stButton > button[kind="primary"]:hover {
    background: var(--wifq-green-500) !important;
    transform: translateY(-1px);
    box-shadow: var(--shadow-md);
}

div.stButton > button[kind="primary"]:active {
    transform: translateY(0);
    box-shadow: var(--shadow-sm);
}

div.stButton > button[kind="primary"]:focus-visible {
    outline: 2px solid var(--wifq-gold-500) !important;
    outline-offset: 2px;
}

/* ─── Secondary button (outlined) ─── */
div.stButton > button[kind="secondary"] {
    background: var(--wifq-white) !important;
    color: var(--wifq-green-700) !important;
    border: 1.5px solid var(--wifq-border-strong) !important;
    font-size: var(--wifq-text-base) !important;
    font-weight: var(--wifq-weight-semibold) !important;
    padding: 0.75rem 1.75rem !important;
    border-radius: var(--radius-md) !important;
    transition: all var(--transition-base);
}

div.stButton > button[kind="secondary"]:hover {
    border-color: var(--wifq-green-500) !important;
    background: var(--wifq-cream-100) !important;
}
"""

INPUT_STYLES = """
/* ─── Text input & textarea ─── */
div[data-testid="stTextInput"] input,
div[data-testid="stTextArea"] textarea {
    direction: rtl;
    text-align: right;
    background: var(--wifq-white) !important;
    border: 1.5px solid var(--wifq-border) !important;
    color: var(--wifq-text) !important;
    font-size: var(--wifq-text-base);
    padding: 0.75rem 1rem !important;
    border-radius: var(--radius-md) !important;
    transition:
        border-color var(--transition-base),
        box-shadow var(--transition-base);
}

div[data-testid="stTextInput"] input::placeholder,
div[data-testid="stTextArea"] textarea::placeholder {
    color: var(--wifq-text-muted) !important;
    opacity: 0.55;
}

div[data-testid="stTextInput"] input:hover,
div[data-testid="stTextArea"] textarea:hover {
    border-color: var(--wifq-green-300) !important;
}

div[data-testid="stTextInput"] input:focus,
div[data-testid="stTextArea"] textarea:focus {
    border-color: var(--wifq-gold-500) !important;
    box-shadow: var(--shadow-focus-gold) !important;
    outline: none !important;
}

/* ─── Selectbox ─── */
div[data-testid="stSelectbox"] > div > div {
    background: var(--wifq-white) !important;
    border: 1.5px solid var(--wifq-border) !important;
    border-radius: var(--radius-md) !important;
}

/* ─── Number input ─── */
div[data-testid="stNumberInput"] input {
    background: var(--wifq-white) !important;
    border: 1.5px solid var(--wifq-border) !important;
    border-radius: var(--radius-md) !important;
    color: var(--wifq-text) !important;
}
"""

CARD_STYLES = """
/* ─── Reusable card (use as: <div class="wifq-card">) ─── */
.wifq-card {
    background: var(--wifq-white);
    border: 1px solid var(--wifq-border);
    border-radius: var(--radius-lg);
    padding: var(--space-6);
    box-shadow: var(--shadow-sm);
    transition: all var(--transition-base);
}

.wifq-card:hover {
    box-shadow: var(--shadow-md);
    border-color: var(--wifq-border-strong);
}

/* ─── Card with gold accent top border ─── */
.wifq-card-accent {
    border-top: 3px solid var(--wifq-gold-500);
}

/* ─── Section heading ─── */
.wifq-section-title {
    font-size: var(--wifq-text-2xl);
    font-weight: var(--wifq-weight-black);
    color: var(--wifq-green-900);
    margin: 0 0 var(--space-2) 0;
    letter-spacing: -0.01em;
}

.wifq-section-subtitle {
    font-size: var(--wifq-text-base);
    color: var(--wifq-text-muted);
    margin: 0 0 var(--space-6) 0;
    font-weight: var(--wifq-weight-regular);
}

/* ─── Subtle divider line ─── */
.wifq-divider {
    height: 1px;
    background: var(--wifq-border);
    margin: var(--space-6) 0;
    border: none;
}
"""

FILE_UPLOADER_STYLES = """
/* ─── File uploader ─── */
[data-testid="stFileUploader"] section {
    background: var(--wifq-cream-100);
    border: 1.5px dashed var(--wifq-green-300);
    border-radius: var(--radius-lg);
    padding: var(--space-6);
    transition: all var(--transition-base);
}

[data-testid="stFileUploader"] section:hover {
    border-color: var(--wifq-green-700);
    background: var(--wifq-cream-50);
}

[data-testid="stFileUploader"] button {
    background: var(--wifq-green-700) !important;
    color: var(--wifq-white) !important;
    border: none !important;
    border-radius: var(--radius-md) !important;
    font-weight: var(--wifq-weight-semibold);
}

[data-testid="stFileUploader"] button:hover {
    background: var(--wifq-green-500) !important;
}
"""


# ════════════════════════════════════════════════════════════════════
# 5) PUBLIC API  (single function to inject the unified theme)
# ════════════════════════════════════════════════════════════════════

def inject_global_theme() -> None:
    """
    Inject the unified Wifq theme into the current Streamlit page.

    Must be called ONCE in app.py — AFTER ``st.set_page_config()`` and
    BEFORE any page renderer. Individual pages must NOT re-inject this CSS;
    each page should only add its own page-specific overrides on top.
    """
    css_variables = _build_css_variables()

    full_css = f"""
    <style>
    {css_variables}

    {GLOBAL_BASE_CSS}

    {BUTTON_STYLES}

    {INPUT_STYLES}

    {CARD_STYLES}

    {FILE_UPLOADER_STYLES}
    </style>
    """

    st.markdown(full_css, unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════════
# 6) PYTHON-LEVEL HELPERS  (optional — for non-CSS contexts)
# ════════════════════════════════════════════════════════════════════

def get_color(name: str) -> str:
    """
    Get a hex color value by token name.

    Example
    -------
    >>> get_color("green_700")
    '#1a4332'
    """
    return COLORS.get(name, "")


def get_token_summary() -> dict:
    """
    Return counts of all design tokens — useful for thesis documentation.

    Example
    -------
    >>> get_token_summary()
    {'colors': 13, 'typography_sizes': 9, 'spacing_units': 8, ...}
    """
    return {
        "colors":             len(COLORS),
        "typography_sizes":   9,
        "typography_weights": 5,
        "spacing_units":      len(SPACING),
        "radius_options":     len(RADIUS),
        "shadows":            len(SHADOWS),
        "transitions":        len(TRANSITIONS),
    }
