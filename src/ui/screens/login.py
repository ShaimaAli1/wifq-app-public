"""
src/ui/pages/login.py
======================
شاشة 1 — تسجيل الدخول لمنصّة وِفق.

تصميم مبسَّط ومتطابق مع شاشة Services (mode_select.py):
- بطاقة وسطيّة واحدة فقط.
- أيقونة درع في دائرة كريميّة.
- عنوان واحد قصير "مرحباً بكِ في وِفق".
- حقل إدخال + زرّ ذهبيّ.
- اللوقو + tagline + footer من app.py (لا تُكرَّر هنا).
"""
import streamlit as st
from session import go_to_screen, USER_INFO, UPLOAD


# ════════════════════════════════════════════════════════════
# Welcome icon — Lucide shield-check
# ════════════════════════════════════════════════════════════
ICON_SHIELD_CHECK = """
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
     stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"
     width="30" height="30" style="display:block;margin:auto;">
    <path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>
    <path d="m9 12 2 2 4-4"/>
</svg>
"""


LOGIN_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@300;400;500;700;800;900&display=swap');

.stApp { direction: rtl; }
* { font-family: 'Tajawal', sans-serif !important; }

.main .block-container {
    max-width: 1100px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* ────────────────────────────────────────
   Login card — يماثل تماماً .service-card
   ──────────────────────────────────────── */

/* الأعمدة الخارجيّة فارغة — تختفي. الوسطى = البطاقة */
div[data-testid="stHorizontalBlock"] > div[data-testid="column"]:nth-child(1),
div[data-testid="stHorizontalBlock"] > div[data-testid="column"]:nth-child(3) {
    display: none !important;
}

div[data-testid="stHorizontalBlock"] > div[data-testid="column"]:nth-child(2) {
    background: #FFFFFF !important;
    border: 1px solid #E5E7EB !important;
    border-radius: 16px !important;
    padding: 2.5rem 2rem 2rem 2rem !important;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
    width: 100% !important;
    max-width: 480px !important;
    flex: 1 1 100% !important;
    min-width: 100% !important;
    margin: 1.5rem auto 0 auto;
    transition: all 0.3s ease;
}

div[data-testid="stHorizontalBlock"] > div[data-testid="column"]:nth-child(2):hover {
    border-color: #D4AB43 !important;
    box-shadow: 0 12px 28px rgba(212, 171, 67, 0.18);
    transform: translateY(-2px);
}

.login-icon-wrapper {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 58px;
    height: 58px;
    border-radius: 50%;
    background: linear-gradient(135deg, #F0E8C2 0%, #FAFAF5 100%);
    color: #1B5E3E;
    margin: 0 auto 1.5rem auto;
    border: 1px solid #B5B677;
}

/* عنوان البطاقة — يماثل .service-title */
.login-heading {
    text-align: center;
    color: #1B5E3E;
    font-size: 1.3rem;
    font-weight: 800;
    margin: 0 0 1.75rem 0;
    line-height: 1.4;
}

/* ────────────────────────────────────────
   Input + Label
   ──────────────────────────────────────── */
.login-input-label {
    display: block;
    color: #1B5E3E;
    font-size: 0.9rem;
    font-weight: 700;
    margin: 0 0 0.5rem 0;
    direction: rtl;
    text-align: right;
}

.login-input-label::before {
    content: "";
    display: inline-block;
    width: 4px;
    height: 0.85em;
    margin-left: 0.45rem;
    vertical-align: -0.1em;
    background: linear-gradient(180deg, #D4AB43, #1B5E3E);
    border-radius: 2px;
}

/* إخفاء الـ label الافتراضيّ من st.text_input */
div[data-testid="stTextInput"] label,
div[data-testid="stTextInput"] [data-testid="stWidgetLabel"] {
    display: none !important;
}

/* تنسيق الحقل */
div[data-testid="stTextInput"] input {
    direction: rtl !important;
    text-align: right !important;
    background: #FFFFFF !important;
    border: 1.5px solid #E5E7EB !important;
    color: #1F2937 !important;
    font-size: 1rem !important;
    padding: 0.85rem 1rem !important;
    border-radius: 8px !important;
    transition: all 0.2s ease;
}

div[data-testid="stTextInput"] input:hover {
    border-color: #B5B677 !important;
}

div[data-testid="stTextInput"] input:focus {
    border-color: #D4AB43 !important;
    box-shadow: 0 0 0 3px rgba(212, 171, 67, 0.2) !important;
    outline: none !important;
}

div[data-testid="stTextInput"] input::placeholder {
    color: rgba(75, 85, 99, 0.5) !important;
}

/* ────────────────────────────────────────
   Primary button — يماثل تماماً Services (ذهبيّ)
   ──────────────────────────────────────── */
div.stButton > button[kind="primary"] {
    background: #D4AB43 !important;
    color: #FFFFFF !important;
    border: none !important;
    font-size: 1rem !important;
    padding: 0.8rem 1.5rem !important;
    font-weight: 700 !important;
    border-radius: 8px !important;
    width: 100%;
    margin-top: 0.75rem;
    transition: all 0.2s ease !important;
}

div.stButton > button[kind="primary"]:hover {
    background: #B8941A !important;
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(212, 171, 67, 0.4);
}

/* ────────────────────────────────────────
   Force light mode + fix autofill colors
   ──────────────────────────────────────── */

/* أجبري المتصفّح على استخدام light mode */
.stApp,
.stApp input,
.stApp textarea {
    color-scheme: light !important;
}

/* override أيّ background داكن من المتصفّح */
div[data-testid="stTextInput"] input,
div[data-testid="stTextInput"] input:focus,
div[data-testid="stTextInput"] input:hover,
div[data-testid="stTextInput"] input:active {
    background-color: #FFFFFF !important;
    color: #1F2937 !important;
    -webkit-text-fill-color: #1F2937 !important;
}

/* تثبيت لون الـ autofill (Chrome/Edge) */
div[data-testid="stTextInput"] input:-webkit-autofill,
div[data-testid="stTextInput"] input:-webkit-autofill:hover,
div[data-testid="stTextInput"] input:-webkit-autofill:focus,
div[data-testid="stTextInput"] input:-webkit-autofill:active {
    -webkit-text-fill-color: #1F2937 !important;
    -webkit-box-shadow: 0 0 0 30px #FFFFFF inset !important;
    box-shadow: 0 0 0 30px #FFFFFF inset !important;
    caret-color: #1F2937 !important;
    transition: background-color 5000s ease-in-out 0s;
}

</style>
"""


def render():
    st.markdown(LOGIN_CSS, unsafe_allow_html=True)

    # ── 3 أعمدة: الجوانب مخفيّة، الوسط = البطاقة
    _, c_card, _ = st.columns([1, 2, 1])

    with c_card:
        # أيقونة + عنوان واحد فقط (بدون subtitle طويل)
        st.markdown(
            f"""
            <div class="login-icon-wrapper">{ICON_SHIELD_CHECK}</div>
            <h3 class="login-heading">مرحباً بك في وِفق</h3>
            <label class="login-input-label">اسمكِ للبدء</label>
            """,
            unsafe_allow_html=True,
        )

        user_name = st.text_input(
            "اسم المستخدم",
            placeholder="اكتب اسمك هنا...",
            label_visibility="collapsed",
            key="login_name_input",
        )

        if st.button(
            "دخول إلى المنصّة",
            type="primary",
            use_container_width=True,
            key="btn_login",
        ):
            if user_name and user_name.strip():
                st.session_state.user_name = user_name.strip()
                st.session_state.logged_in = True
                # Smart routing
                if st.session_state.get("selected_mode") == "contract":
                    go_to_screen(UPLOAD)
                else:
                    go_to_screen(USER_INFO)
            else:
                st.warning("⚠️ الرجاء إدخال اسمك للمتابعة")

            # إيقاف اقتراحات autofill من المتصفّح
st.markdown(
    """
    <script>
    setTimeout(() => {
        const inputs = window.parent.document.querySelectorAll('input[type="text"]');
        inputs.forEach(i => {
            i.setAttribute('autocomplete', 'off');
            i.setAttribute('autocorrect', 'off');
            i.setAttribute('spellcheck', 'false');
        });
    }, 300);
    </script>
    """,
    unsafe_allow_html=True,
)