"""إخفاء 'Press Enter to apply' من كلّ حقول الإدخال"""
from pathlib import Path
import shutil
import datetime

APP_PY = Path("src/ui/app.py")
ts = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
backup = APP_PY.with_name(f"app.py.bak_pre_hide_enter_{ts}")
shutil.copy2(APP_PY, backup)
print(f"Backup: {backup.name}")

content = APP_PY.read_text(encoding="utf-8")

old_css = '''[data-testid="stSidebar"] { display: none !important; }
    [data-testid="collapsedControl"] { display: none !important; }'''

new_css = '''[data-testid="stSidebar"] { display: none !important; }
    [data-testid="collapsedControl"] { display: none !important; }
    /* إخفاء "Press Enter to apply" من حقول الإدخال */
    [data-testid="InputInstructions"],
    [data-testid="stWidgetInstructions"] { display: none !important; }'''

if old_css in content:
    new_content = content.replace(old_css, new_css)
    APP_PY.write_text(new_content, encoding="utf-8")
    print("OK: تمّ إضافة قاعدة CSS لإخفاء رسالة Press Enter to apply.")
    print("احفظي في Cursor وستختفي من كلّ الشاشات تلقائيّاً.")
else:
    print("WARN: لم أجد كتلة CSS المتوقّعة. ربّما تمّ تعديل app.py يدويّاً.")
    print("أرسلي محتوى app.py وأُصلحها يدويّاً.")
