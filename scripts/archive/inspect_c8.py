import json
data = json.load(open('contracts/verified/verify_only_report_2026-05-15.json', encoding='utf-8'))

print(f"Top-level keys: {list(data.keys())}")
print(f"Total contracts: {len(data['contracts'])}\n")

# عرض كل contract_file لتحديد التسمية بدقة
for i, c in enumerate(data['contracts']):
    print(f"  [{i}] keys={list(c.keys())[:6]}")
    print(f"      contract_file={c.get('contract_file', 'MISSING')}")

print("\n" + "=" * 60)

# البحث عن العقد 8 بأي تسمية
for c in data['contracts']:
    cf = str(c.get('contract_file', ''))
    if '8' in cf:
        print(f"FOUND: {cf}")
        print(json.dumps(c, ensure_ascii=False, indent=2, default=str)[:4000])
        break