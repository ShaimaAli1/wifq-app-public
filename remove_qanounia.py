"""حذف 'القانونية' من 'استشارتك القانونية و تحليل عقدك'"""
from pathlib import Path
import shutil
import datetime

target_old = "استشارتك القانونية و تحليل عقدك"
target_new = "استشارتك و تحليل عقدك"

ui_dir = Path("src/ui")
matches_found = []

# البحث
for py_file in ui_dir.rglob("*.py"):
    if "__pycache__" in str(py_file) or ".bak" in py_file.name:
        continue
    try:
        content = py_file.read_text(encoding="utf-8")
        if target_old in content:
            count = content.count(target_old)
            matches_found.append((py_file, count))
            print(f"FOUND in: {py_file} ({count} occurrence(s))")
    except Exception as e:
        print(f"Error reading {py_file}: {e}")

if not matches_found:
    print()
    print("النصّ غير موجود في أيّ ملفّ. لا تغيير.")
    raise SystemExit(0)

print()
print(f"Total: {len(matches_found)} file(s) contain the target text.")
print()
print("=" * 60)
print("Applying replacement...")
print("=" * 60)

# التطبيق
ts = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
for py_file, count in matches_found:
    backup = py_file.with_name(f"{py_file.stem}.py.bak_qanounia_{ts}")
    shutil.copy2(py_file, backup)
    
    content = py_file.read_text(encoding="utf-8")
    new_content = content.replace(target_old, target_new)
    py_file.write_text(new_content, encoding="utf-8")
    
    print(f"  OK {py_file.name}: {count} replacement(s) applied")
    print(f"     Backup: {backup.name}")

print()
print("DONE. النصّ الجديد: 'استشارتك و تحليل عقدك وفق نظام العمل السعودي'")
print("احفظي أيّ ملفّ في Cursor ليُفعّل runOnSave ويُحدّث المتصفّح.")
