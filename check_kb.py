import collections, glob, json, re
def norm(s):
    s = re.sub(r"[\u064B-\u0652\u0640]", "", s or "")
    s = re.sub("[أإآ]", "ا", s).replace("ى", "ي")
    s = re.sub(r"[^\w\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()
rows = []
for f in glob.glob("**/*.jsonl", recursive=True):
    for line in open(f, encoding="utf-8"):
        if line.strip():
            r = json.loads(line); r["_file"] = f; rows.append(r)
if not rows:
    raise SystemExit("no jsonl found")
print("files:", sorted({r["_file"] for r in rows}), "| rows:", len(rows))
print("fields:", sorted(rows[0]))
idk = next(k for k in ("chunk_id", "id") if k in rows[0])
print("id prefixes:", collections.Counter(str(r[idk]).split("_")[0] for r in rows))
for k in ("doc_type", "status"):
    if k in rows[0]:
        print(k, collections.Counter(r[k] for r in rows))
by_id = {str(r[idk]): r for r in rows}
th = json.load(open("thresholds_export.json", encoding="utf-8"))["thresholds"]
for t in th:
    if str(t["id"]) not in ("26", "28", "32", "34"):
        continue
    print("\n== threshold", t["id"], t["chunk_id"], t["canonical_field"], t["operator"], t["value"])
    src = by_id.get(t["chunk_id"])
    if not src:
        print("chunk not found"); continue
    text = src.get("embedding_text") or src.get("text") or ""
    n = norm(text)
    for frag in re.split(r"\.\.\.|…|[.؛]", t["source_quote"]):
        if norm(frag):
            print("  found  " if norm(frag) in n else "  MISSING", "|", frag.strip())
    print("SOURCE:", text[:1500])
