"""Fix stray comma on line 717 in compliance_verifier.py."""
from pathlib import Path
import shutil
from datetime import datetime
import py_compile

ROOT = Path(r"C:\labor-chatbot")
VERIFIER = ROOT / "compliance_verifier.py"

ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
shutil.copy(VERIFIER, ROOT / f"compliance_verifier.py.bak_pre_fix717_{ts}")
print("OK Backup\n")

content = VERIFIER.read_text(encoding="utf-8")

OLD = "        threshold=threshold,\n    , contract_context=contract_context)"
NEW = "        threshold=threshold,\n        contract_context=contract_context,\n    )"

if OLD not in content:
    raise RuntimeError("broken pattern not found — manual fix needed")

content = content.replace(OLD, NEW, 1)
VERIFIER.write_text(content, encoding="utf-8")
print("OK Line 717 fixed\n")

try:
    py_compile.compile(str(VERIFIER), doraise=True)
    print("OK syntax check passed")
except py_compile.PyCompileError as e:
    print(f"FAIL: {e}")
    raise