#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cleanup_aliases.py — حذف legacy aliases من canonical_fields.py
Step 2.2 — Phase 2 (cleanup)

يحذف 10 aliases:
  - LL_154 (3): مدة_فترة_الرضاعة_اليومية، مدة_فترات_الرضاعة، مدة_فترة_الرضاعة
  - LL_113 (7): إجازة_زواج_العامل، إجازة_وفاة_الزوج، إجازة_وفاة_أحد_الأصول،
                إجازة_وفاة_أحد_الفروع، إجازة_وفاة_الأخ، إجازة_وفاة_الأخت،
                إجازة_الأبوة

سمات السلامة:
  1. ينشئ backup إضافي قبل التعديل
  2. لا يحفظ إلا إذا اكتمل الحذف لجميع الـ10
  3. يتحقّق من Python syntax بعد التعديل
  4. يعرض diff واضح لكل ما حدث

الاستخدام:
  cd C:\\labor-chatbot
  python cleanup_aliases.py
"""

from pathlib import Path
import re
import ast
import sys
from datetime import datetime

ALIASES_TO_REMOVE = [
    # LL_154 — استراحة الرضاعة
    "مدة_فترة_الرضاعة_اليومية",
    "مدة_فترات_الرضاعة",
    "مدة_فترة_الرضاعة",
    # LL_113 — الإجازات الخاصة
    "إجازة_زواج_العامل",
    "إجازة_وفاة_الزوج",
    "إجازة_وفاة_أحد_الأصول",
    "إجازة_وفاة_أحد_الفروع",
    "إجازة_وفاة_الأخ",
    "إجازة_وفاة_الأخت",
    "إجازة_الأبوة",
]

def main():
    file_path = Path("canonical_fields.py")
    if not file_path.exists():
        print(f"❌ الملف غير موجود: {file_path.resolve()}")
        sys.exit(1)

    content_original = file_path.read_text(encoding="utf-8")

    # عدّ المفاتيح قبل التعديل
    keys_before = re.findall(r'    "([^"]+)":\s*\{', content_original)
    print("=" * 60)
    print(f"📊 المفاتيح قبل التعديل: {len(keys_before)}")
    print("=" * 60)

    # نسخة احتياطية إضافية احتياطًا
    ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    backup_path = file_path.parent / f"canonical_fields.py.bak_phase2_{ts}"
    backup_path.write_text(content_original, encoding="utf-8")
    print(f"💾 backup: {backup_path.name}")
    print()

    # الحذف
    content = content_original
    removed = []
    not_found = []

    for alias in ALIASES_TO_REMOVE:
        start_marker = f'    "{alias}":'
        idx = content.find(start_marker)
        if idx == -1:
            not_found.append(alias)
            print(f"  ⚠️ لم يُعثر: {alias}")
            continue

        # ابحث عن "    },\n" التالي بعد البداية
        end_idx = content.find('    },\n', idx)
        if end_idx == -1:
            not_found.append(f"{alias} (closing brace غير موجود)")
            print(f"  ⚠️ closing غير موجود: {alias}")
            continue

        end_idx += len('    },\n')

        # تتبّع بداية السطر للحذف النظيف
        line_start = content.rfind('\n', 0, idx) + 1

        content = content[:line_start] + content[end_idx:]
        removed.append(alias)
        print(f"  ✅ حُذف: {alias}")

    # عدّ المفاتيح بعد التعديل
    keys_after = re.findall(r'    "([^"]+)":\s*\{', content)

    print()
    print("=" * 60)
    print(f"📊 المفاتيح بعد التعديل: {len(keys_after)}")
    print(f"   المُحذَف فعلياً: {len(removed)} من {len(ALIASES_TO_REMOVE)}")
    print(f"   الفرق: {len(keys_before)} - {len(keys_after)} = "
          f"{len(keys_before) - len(keys_after)}")
    print("=" * 60)

    # اختبار syntax
    try:
        ast.parse(content)
        print("✅ Python syntax سليم")
    except SyntaxError as e:
        print(f"❌ خطأ syntax: {e}")
        print("⚠️ لم يُحفَظ. استعيدي من backup إذا لزم.")
        sys.exit(1)

    # الحفظ النهائي
    if len(removed) == len(ALIASES_TO_REMOVE):
        file_path.write_text(content, encoding="utf-8")
        print(f"\n✅ تم حفظ {file_path.name}")
        print(f"   المفاتيح canonical المتبقية: {len(keys_after)}")
        if len(keys_after) == 24:
            print("   ✅ مطابق للتوقَّع (24 مفتاح)")
        else:
            print(f"   ⚠️ المتوقَّع 24، الفعلي {len(keys_after)} — راجعي")
    else:
        print(f"\n⚠️ لم يُحفَظ — {len(not_found)} aliases لم تُحذف:")
        for a in not_found:
            print(f"   - {a}")
        print("   استعيدي backup إذا لزم.")
        sys.exit(1)


if __name__ == "__main__":
    main()
