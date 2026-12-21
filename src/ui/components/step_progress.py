"""src/ui/components/step_progress.py
=====================================
Step Progress Indicator (النمط أ — Stepper بأرقام وعناوين).
يُعرَض أعلى الشاشات ضمن مسار المستخدِم (general أو contract).
يُخفى تلقائيّاً في LOGIN و MODE_SELECT (مسار غير مُحدَّد بعد).

الاستخدام:
    from components.step_progress import render_step_progress
    render_step_progress(current_step=2, mode="contract")
"""
import streamlit as st


GENERAL_STEPS = ["بياناتك", "الاستشارة"]
CONTRACT_STEPS = ["رفع العقد", "التقرير", "المحادثة"]


_STEP_PROGRESS_CSS = """
<style>
.step-progress-wrapper {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    direction: rtl;
    margin: 0 auto 1.5rem auto;
    max-width: 720px;
    background: #FAFAF5;
    border: 1px solid #E8E4D4;
    border-radius: 12px;
    padding: 1.25rem 2rem;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03);
}

.step-item {
    display: flex;
    flex-direction: column;
    align-items: center;
    flex: 0 0 auto;
    position: relative;
    z-index: 2;
}

.step-circle {
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 14px;
    font-weight: 500;
    transition: all 0.25s ease;
    font-family: 'Tajawal', sans-serif;
}

.step-circle--done {
    width: 36px;
    height: 36px;
    background: #1B5E3E;
    color: #FFFFFF;
}

.step-circle--current {
    width: 40px;
    height: 40px;
    background: #D4AB43;
    color: #FFFFFF;
    font-size: 15px;
}

.step-circle--future {
    width: 36px;
    height: 36px;
    background: #FFFFFF;
    border: 1.5px solid #E5E7EB;
    color: #6B7280;
}

.step-label {
    margin-top: 8px;
    font-size: 12px;
    font-weight: 500;
    text-align: center;
    white-space: nowrap;
    font-family: 'Tajawal', sans-serif;
}

.step-label--done,
.step-label--current {
    color: #1B5E3E;
}

.step-label--future {
    color: #6B7280;
}

.step-connector {
    flex: 1 1 auto;
    height: 2px;
    margin-top: 17px;
    margin-right: -2px;
    margin-left: -2px;
    transition: background 0.25s ease;
    min-width: 30px;
}

.step-connector--done {
    background: #1B5E3E;
}

.step-connector--future {
    background: #E5E7EB;
}

@media (max-width: 640px) {
    .step-progress-wrapper { padding: 1rem 1rem; }
    .step-label { font-size: 11px; }
    .step-circle--done,
    .step-circle--future { width: 32px; height: 32px; font-size: 13px; }
    .step-circle--current { width: 36px; height: 36px; font-size: 14px; }
    .step-connector { margin-top: 15px; }
}
</style>
"""


_CHECK_SVG = (
    '<svg viewBox="0 0 24 24" width="18" height="18" '
    'fill="none" stroke="currentColor" stroke-width="3" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<path d="m5 12 5 5L20 7"/>'
    '</svg>'
)


def render_step_progress(current_step: int, mode: str) -> None:
    """رسم Step Progress Indicator.

    Args:
        current_step: موضع الخطوة الحاليّة (1-indexed).
        mode: "general" (2 خطوات) أو "contract" (3 خطوات).
              أيّ قيمة أخرى → لا يُرسم شيء.

    Mappings:
        general:  1. بياناتك → 2. الاستشارة
        contract: 1. رفع العقد → 2. التقرير → 3. المحادثة
    """
    if mode == "general":
        steps = GENERAL_STEPS
    elif mode == "contract":
        steps = CONTRACT_STEPS
    else:
        return

    current_step = max(1, min(current_step, len(steps)))

    parts = ['<div class="step-progress-wrapper">']
    for i, label in enumerate(steps, start=1):
        if i < current_step:
            state = "done"
            content = _CHECK_SVG
        elif i == current_step:
            state = "current"
            content = str(i)
        else:
            state = "future"
            content = str(i)

        parts.append(
            f'<div class="step-item">'
            f'<div class="step-circle step-circle--{state}">{content}</div>'
            f'<div class="step-label step-label--{state}">{label}</div>'
            f'</div>'
        )

        if i < len(steps):
            conn_state = "done" if i < current_step else "future"
            parts.append(
                f'<div class="step-connector step-connector--{conn_state}"></div>'
            )

    parts.append('</div>')
    html = "".join(parts)

    st.markdown(_STEP_PROGRESS_CSS, unsafe_allow_html=True)
    st.markdown(html, unsafe_allow_html=True)
