# """
# src/ui/auth_gate.py
# ====================
# بوّابة كلمة سرّ تحمي منصّة وِفق من الوصول غير المصرّح به.
# تُستخدَم قبل تحميل أيّ شاشة من شاشات التطبيق.

# كلمة السرّ تُقرأ من st.secrets["APP_PASSWORD"]:
# - محلّيّاً: من .streamlit/secrets.toml
# - في الإنتاج: من Streamlit Cloud Secrets dashboard
# """
# import streamlit as st


# _AUTH_GATE_CSS = """
# <style>
# @import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;700;800&display=swap');

# .auth-gate-wrapper {
#     max-width: 480px;
#     margin: 3rem auto 1.5rem auto;
#     text-align: center;
#     padding: 2.5rem 2rem 2rem 2rem;
#     background: #FFFFFF;
#     border: 1px solid #E5E7EB;
#     border-radius: 16px;
#     box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
#     direction: rtl;
# }

# .auth-gate-icon {
#     display: inline-flex;
#     align-items: center;
#     justify-content: center;
#     width: 58px;
#     height: 58px;
#     border-radius: 50%;
#     background: linear-gradient(135deg, #F0E8C2 0%, #FAFAF5 100%);
#     color: #1B5E3E;
#     margin: 0 auto 1.25rem auto;
#     border: 1px solid #B5B677;
# }

# .auth-gate-title {
#     color: #1B5E3E;
#     font-family: 'Tajawal', sans-serif !important;
#     font-weight: 800;
#     font-size: 1.5rem;
#     margin: 0 0 0.5rem 0;
# }

# .auth-gate-subtitle {
#     color: #6B7280;
#     font-family: 'Tajawal', sans-serif !important;
#     font-size: 0.95rem;
#     margin: 0 0 0.5rem 0;
#     line-height: 1.6;
# }
# </style>
# """


# _LOCK_ICON = """
# <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
#      stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"
#      width="30" height="30" style="display:block;margin:auto;">
#     <rect width="18" height="11" x="3" y="11" rx="2" ry="2"/>
#     <path d="M7 11V7a5 5 0 0 1 10 0v4"/>
# </svg>
# """


# def check_password() -> bool:
#     """ترجع True فقط إذا أدخل المستخدم كلمة السرّ الصحيحة."""
#     # تمّ التحقّق سابقاً في نفس الجلسة
#     if st.session_state.get("_password_correct"):
#         return True

#     # شاشة طلب كلمة السرّ
#     st.markdown(_AUTH_GATE_CSS, unsafe_allow_html=True)
#     st.markdown(
#         f"""
#         <div class="auth-gate-wrapper">
#             <div class="auth-gate-icon">{_LOCK_ICON}</div>
#             <h2 class="auth-gate-title">منصّة وِفق</h2>
#             <p class="auth-gate-subtitle">
#                 هذه المنصّة محميّة بكلمة مرور.<br>
#                 الرجاء إدخالها للوصول إلى الخدمات.
#             </p>
#         </div>
#         """,
#         unsafe_allow_html=True,
#     )

#     # حقل الإدخال — في عمود متوسّط للمحاذاة
#     _, col_mid, _ = st.columns([1, 2, 1])
#     with col_mid:
#         pwd = st.text_input(
#             "كلمة المرور:",
#             type="password",
#             key="_pwd_gate_input",
#             placeholder="أدخل كلمة المرور هنا...",
#             label_visibility="collapsed",
#         )

#     if pwd:
#         expected = st.secrets.get("APP_PASSWORD", "")
#         if expected and pwd == expected:
#             st.session_state["_password_correct"] = True
#             st.rerun()
#         elif not expected:
#             st.error("⚠️ كلمة المرور غير مُعدّة في إعدادات السيرفر.")
#         else:
#             st.error("❌ كلمة مرور غير صحيحة. حاولي مرّة أخرى.")

#     return False



"""
src/ui/auth_gate.py
====================
بانر ترحيبي رفيع لنسخة الـ demo العامة من منصّة وِفق.

تمّ استبدال بوّابة كلمة المرور ببانر تنبيه رفيع (شريط علوي) — الوصول
أصبح مفتوحاً للجميع (لغرض العرض على LinkedIn)، مع توضيح أنها نسخة
تجريبية محدودة الاستعلامات (الحماية الفعلية من الاستهلاك عبر rate_limit.py).
"""
import streamlit as st


_DEMO_BANNER_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;700;800&display=swap');

.demo-banner-wrapper {
    position: fixed;
    top: 0;
    left: 50%;
    transform: translateX(-50%);
    z-index: 9999;
    width: min(640px, calc(100vw - 2rem));

    max-width: 640px;
    margin: 0;
    direction: rtl;
    display: flex;
    align-items: center;
    gap: 10px;
    background: #FAF8F3;
    border-bottom: 2px solid #C5A059;
    border-radius: 10px;
    padding: 0.6rem 1.1rem;
}

.demo-banner-icon {
    width: 26px;
    height: 26px;
    min-width: 26px;
    border-radius: 50%;
    background: #1A4332;
    display: flex;
    align-items: center;
    justify-content: center;
}

.demo-banner-text {
    color: #1A2D24;
    font-family: 'Tajawal', sans-serif !important;
    font-weight: 500;
    font-size: 0.86rem;
    margin: 0;
    line-height: 1.5;
}
</style>
"""


_INFO_ICON = """
<svg viewBox="0 0 24 24" fill="none" stroke="#FAF8F3" stroke-width="2"
     stroke-linecap="round" stroke-linejoin="round" width="14" height="14">
    <circle cx="12" cy="12" r="10"/>
    <path d="M12 8v4M12 16h.01"/>
</svg>
"""


def show_demo_banner() -> None:
    """يعرض شريط تنبيه رفيع أعلى الصفحة يوضّح أن هذي نسخة تجريبية محدودة الاستخدام.
    لا توقف التنفيذ أبداً (بعكس check_password القديمة) — الدخول مفتوح للجميع.
    """
    st.markdown(_DEMO_BANNER_CSS, unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="demo-banner-wrapper">
            <span class="demo-banner-icon">{_INFO_ICON}</span>
            <p class="demo-banner-text">
               نسخة تجريبية من منصّة وِفق — عدد الاستعلامات اليومية محدود لضمان استمرارية الخدمة للجميع.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )