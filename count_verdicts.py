import glob
import json
FIELDS = ("compliant", "non_compliant", "unverifiable")
for f in sorted(glob.glob("contracts/verified/**/verify_only_report_*.json", recursive=True)):
    with open(f, encoding="utf-8") as fh:
        report = json.load(fh)
    contracts = report.get("contracts", [])
    ok = [c for c in contracts if c.get("status") == "success"]
    t = {k: sum(c.get(k, 0) for c in ok) for k in FIELDS}
    n = sum(t.values())
    pct = round(100 * t["compliant"] / n, 1) if n else 0.0
    print(f)
    print("  stage =", report.get("stage"), "| contracts ok =", len(ok), "/", len(contracts))
    print("  C/NC/U =", t["compliant"], "/", t["non_compliant"], "/", t["unverifiable"],
          "| sum =", n, "| compliant% =", pct)
