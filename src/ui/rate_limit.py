"""
src/ui/rate_limit.py
=====================
حارس استهلاك يومي لنسخة الـ Demo العامة (بدون قاعدة بيانات — In-memory).

الفكرة:
- عدّاد "عام" واحد مشترك بين كل زوّار التطبيق (عبر st.cache_resource،
  يبقى في ذاكرة نفس الـ Streamlit process طالما لم يُعَد تشغيله).
- عدّاد "لكل جلسة" إضافي، يمنع شخص واحد من استهلاك كامل السقف العام لحاله.

⚠️ العدّاد العام يُصفَّر تلقائياً عند أي redeploy / restart للتطبيق على
Streamlit Cloud. هذا مقبول لغرض demo مؤقت.

ملف جديد بالكامل — لا يُستورَد إلا من backend_bridge.py، فلا يؤثر على
أي جزء آخر من المشروع.
"""
import streamlit as st
from datetime import date

# ============================================================
# الإعدادات — عدّليها حسب budget-ك اليومي المتوقّع
# ============================================================
GLOBAL_DAILY_LIMIT = 150   # إجمالي الاستعلامات المسموحة يومياً لكل الزوّار
PER_SESSION_LIMIT = 15     # سقف إضافي لكل زائر/جلسة


@st.cache_resource
def _global_counter() -> dict:
    """قاموس واحد فقط يُنشأ مرّة، ويبقى مشتركاً بين كل الجلسات
    (لأن Streamlit Cloud يشغّل التطبيق كـ process واحد)."""
    return {"date": None, "count": 0}


def _reset_if_new_day(counter: dict) -> None:
    today = str(date.today())
    if counter["date"] != today:
        counter["date"] = today
        counter["count"] = 0


def check_rate_limit() -> bool:
    """
    تُستدعى في بداية أي دالة تستهلك API مدفوع.
    ترجع True إذا مسموح بالمتابعة، وتوقف التنفيذ (st.stop) إذا تجاوز الحد.
    """
    today = str(date.today())

    # --- عدّاد الجلسة (لكل زائر) ---
    if st.session_state.get("_rl_date") != today:
        st.session_state["_rl_date"] = today
        st.session_state["_rl_count"] = 0

    if st.session_state["_rl_count"] >= PER_SESSION_LIMIT:
        st.warning(
            "⚠️ وصلتِ للحد الأقصى من الاستعلامات المجانية لهذه الجلسة اليوم "
            "(نسخة تجريبية محدودة). جرّبي غداً أو افتحي جلسة جديدة لاحقاً."
        )
        st.stop()

    # --- العدّاد العام (مشترك بين الجميع) ---
    counter = _global_counter()
    _reset_if_new_day(counter)

    if counter["count"] >= GLOBAL_DAILY_LIMIT:
        st.warning(
            "⚠️ وصلت منصّة وِفق للحد الأقصى من الاستعلامات المجانية لهذا اليوم "
            "(نسخة demo). حاولي مرّة أخرى غداً 🙏"
        )
        st.stop()

    return True


def increment_rate_limit() -> None:
    """تُستدعى بعد أي نداء API ناجح فقط (وليس عند الأخطاء) لتحديث العدّادين."""
    st.session_state["_rl_count"] = st.session_state.get("_rl_count", 0) + 1
    counter = _global_counter()
    _reset_if_new_day(counter)
    counter["count"] += 1