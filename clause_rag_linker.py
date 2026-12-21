"""
الخطوة 7: ربط بنود العقد بالمواد القانونية عبر article_refs + البحث الدلالي
Step 7: Link Contract Clauses to Legal Articles via article_refs + RAG

النسخة: article_refs + دعم الأقواس القانونية )المادة )X((
"""
import re
import json
import os
import sys
from openai import OpenAI
from supabase import create_client

from dotenv import load_dotenv

load_dotenv()
# ============================================================
# إعدادات API
# ============================================================
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY not found in .env file")
if not SUPABASE_URL:
    raise ValueError("SUPABASE_URL not found in .env file")
if not SUPABASE_KEY:
    raise ValueError("SUPABASE_KEY not found in .env file")

openai_client = OpenAI(api_key=OPENAI_API_KEY)
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

EMBEDDING_MODEL = "text-embedding-3-small"
TOP_K = 10
SIMILARITY_THRESHOLD = 0.3
FINAL_RESULTS = 5

ARABIC_INDIC = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")

# نمط: المادة )X( أو المادة (X) — يدعم الأقواس المقلوبة من PDF
ARTICLE_PAREN_RE = re.compile(
    r'(?:لل|بال|فال|و|)(?:ال)?م(?:ادة|واد)\s*'
    r'[\(\)]'
    r'([^\(\)]+?)'
    r'[\)\(]',
    re.UNICODE
)


# ============================================================
# Cache
# ============================================================
_SAFE_REFS_CACHE = None
_FULL_REFS_CACHE = None


def _is_safe_ref(ref):
    if "مادة" in ref or "ماده" in ref:
        return True
    words = ref.split()
    if len(words) >= 2 and len(ref) >= 8:
        return True
    return False


def _build_pattern(normalized_ref):
    if normalized_ref.startswith("ال"):
        return r'(?:لل|بال|فال|و|)(?:ال)?' + re.escape(normalized_ref[2:])
    return r'(?:و|)' + re.escape(normalized_ref)


def _load_safe_refs():
    global _SAFE_REFS_CACHE, _FULL_REFS_CACHE
    if _SAFE_REFS_CACHE is not None:
        return _SAFE_REFS_CACHE

    print("  📥 تحميل article_refs من Supabase ...")
    result = supabase.table("law_chunks").select(
        "chunk_id, article_refs"
    ).execute()

    entries = []
    total_refs = 0
    full_lookup = {}
    for row in result.data or []:
        chunk_id = row["chunk_id"]
        refs = row.get("article_refs") or []
        for ref in refs:
            total_refs += 1
            normalized = ref.translate(ARABIC_INDIC)
            key = normalized.strip()
            if key and key not in full_lookup:
                full_lookup[key] = chunk_id
            if _is_safe_ref(ref):
                pattern = _build_pattern(normalized)
                entries.append((normalized, chunk_id, pattern))

    entries.sort(key=lambda x: -len(x[0]))
    _SAFE_REFS_CACHE = entries
    _FULL_REFS_CACHE = full_lookup

    print(f"     ✓ تم تحميل {total_refs} ref إجمالي، {len(entries)} آمن، {len(full_lookup)} في القاموس الكامل")
    return entries


def find_parenthetical_refs(text):
    """يلتقط المواد داخل أقواس بعد 'المادة' — سياق قانوني مؤكد."""
    _load_safe_refs()
    lookup = _FULL_REFS_CACHE or {}
    matched = []
    seen = set()

    for m in ARTICLE_PAREN_RE.finditer(text):
        content = m.group(1).translate(ARABIC_INDIC)
        items = re.split(r'[،,]', content)
        for item in items:
            item = item.strip()
            if not item:
                continue
            if item in lookup:
                cid = lookup[item]
                if cid not in seen:
                    matched.append(cid)
                    seen.add(cid)
                continue
            candidate = f"المادة {item}"
            if candidate in lookup:
                cid = lookup[candidate]
                if cid not in seen:
                    matched.append(cid)
                    seen.add(cid)
    return matched


def find_explicit_chunks(text):
    safe_refs = _load_safe_refs()
    working = text.translate(ARABIC_INDIC)
    matched = []
    seen = set()

    for _ref_text, chunk_id, pattern in safe_refs:
        m = re.search(pattern, working)
        if m:
            if chunk_id not in seen:
                matched.append(chunk_id)
                seen.add(chunk_id)
            working = (
                working[:m.start()]
                + ' ' * (m.end() - m.start())
                + working[m.end():]
            )
    return matched


def fetch_chunks_by_ids(chunk_ids):
    if not chunk_ids:
        return []
    result = supabase.table("law_chunks").select("*").in_(
        "chunk_id", chunk_ids
    ).execute()
    return result.data or []


# ============================================================
# Semantic Search
# ============================================================
def get_embedding(text):
    response = openai_client.embeddings.create(
        model=EMBEDDING_MODEL, input=text
    )
    return response.data[0].embedding


def search_semantic(clause_text, clause_category, top_k=TOP_K):
    search_text = f"{clause_category}: {clause_text}"
    embedding = get_embedding(search_text)
    result = supabase.rpc("search_law_chunks", {
        "query_embedding": embedding,
        "match_threshold": SIMILARITY_THRESHOLD,
        "match_count": top_k
    }).execute()
    return result.data if result.data else []


# ============================================================
# Ranking
# ============================================================
def filter_and_rank(articles, direct_articles):
    priority = {
        "نظام_العمل": 1,
        "لائحة_تنفيذية": 2,
        "ملحق_1": 3, "ملحق_2": 3, "ملحق_3": 3, "ملحق_4": 3,
        "ملحق_5": 99,
    }
    direct_ids = set()
    ranked = []
    for article in direct_articles:
        chunk_id = article.get("chunk_id", "")
        direct_ids.add(chunk_id)
        ranked.append({**article, "match_type": "مباشر", "similarity": 1.0, "priority": 0})
    for article in articles:
        chunk_id = article.get("chunk_id", "")
        doc_type = article.get("doc_type", "")
        if doc_type == "ملحق_5":
            continue
        if chunk_id in direct_ids:
            continue
        p = priority.get(doc_type, 50)
        ranked.append({**article, "match_type": "دلالي", "priority": p})
    ranked.sort(key=lambda x: (x.get("priority", 50), -x.get("similarity", 0)))
    return ranked[:FINAL_RESULTS]


# ============================================================
# Main linker
# ============================================================
def link_clauses_to_articles(clauses_file):
    with open(clauses_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    clauses = data.get("clauses", [])
    metadata = data.get("contract_metadata", {})
    print(f"\n{'=' * 60}")
    print(f"  ربط بنود العقد — article_refs + الأقواس القانونية")
    print(f"{'=' * 60}")
    print(f"  العقد: {metadata.get('contract_id', 'غير محدد')}")
    print(f"  العامل: {metadata.get('employee_name', 'غير محدد')}")
    print(f"  عدد البنود: {len(clauses)}")
    print(f"{'=' * 60}")
    print(f"  التحسينات المفعّلة:")
    print(f"    1. استبعاد الملحق الخامس (APP5)")
    print(f"    2. البحث المباشر عبر article_refs (longest-match-first)")
    print(f"    3. دعم السوابق والأرقام العربية-الهندية")
    print(f"    4. دعم الأعداد المكتوبة بالحروف")
    print(f"    5. دعم المواد داخل الأقواس: المادة )X( أو (X)")
    print(f"    6. ترتيب الأولويات (LL > REG > APP)")
    print(f"{'=' * 60}")

    _load_safe_refs()

    skip_categories = ["بيانات_الأطراف"]
    results = []

    for clause in clauses:
        num = clause.get("clause_number", "?")
        title = clause.get("clause_title", "")
        category = clause.get("clause_category", "")
        text = clause.get("clause_text", "")

        if category in skip_categories:
            print(f"\n  ⏭️  بند {num}: {title} — تم تخطيه")
            results.append({**clause, "related_articles": [], "skipped": True})
            continue

        print(f"\n  🔍 بند {num}: {title}")
        print(f"     الفئة: {category}")

        try:
            paren_ids = find_parenthetical_refs(text)
            explicit_ids = find_explicit_chunks(text)
            explicit_chunk_ids = []
            for cid in paren_ids + explicit_ids:
                if cid not in explicit_chunk_ids:
                    explicit_chunk_ids.append(cid)

            direct_articles = []
            if explicit_chunk_ids:
                print(f"     📌 مواد مذكورة صراحة: {', '.join(explicit_chunk_ids)}")
                direct_articles = fetch_chunks_by_ids(explicit_chunk_ids)

            semantic_articles = search_semantic(text, category)
            ranked_articles = filter_and_rank(semantic_articles, direct_articles)

            related = []
            for i, article in enumerate(ranked_articles, 1):
                chunk_id = article.get("chunk_id", "")
                doc_type = article.get("doc_type", "")
                article_number = article.get("article_number_display", "")
                similarity = article.get("similarity", 0)
                match_type = article.get("match_type", "دلالي")
                article_text = article.get("text", "")[:150]

                related.append({
                    "chunk_id": chunk_id,
                    "doc_type": doc_type,
                    "article_number": article_number,
                    "similarity": round(similarity, 4) if similarity else 0,
                    "match_type": match_type,
                    "text_preview": article_text
                })

                icon = "📌" if match_type == "مباشر" else "🔗"
                sim_text = "ربط مباشر" if match_type == "مباشر" else f"تشابه: {similarity:.0%}"
                print(f"     {icon} {i}. [{chunk_id}] المادة {article_number} ({doc_type}) — {sim_text}")

            results.append({
                **clause,
                "related_articles": related,
                "explicit_chunk_ids": explicit_chunk_ids,
                "skipped": False
            })

        except Exception as e:
            print(f"     ❌ خطأ: {e}")
            results.append({
                **clause, "related_articles": [], "explicit_chunk_ids": [],
                "skipped": False, "error": str(e)
            })

    data["clauses"] = results
    return data


def save_linked_results(data, original_file):
    base_name = os.path.splitext(os.path.basename(original_file))[0]
    base_name = base_name.replace("_clauses", "")
    filename = f"{base_name}_linked.json"
    filepath = os.path.join(os.path.dirname(os.path.abspath(original_file)), filename)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"\n✅ تم حفظ النتائج في: {filepath}")
    return filepath


def display_summary(data):
    clauses = data.get("clauses", [])
    linked = [c for c in clauses if not c.get("skipped") and c.get("related_articles")]
    skipped = [c for c in clauses if c.get("skipped")]
    explicit_count = sum(1 for c in clauses if c.get("explicit_chunk_ids"))

    print(f"\n{'=' * 60}")
    print(f"  ملخص الربط")
    print(f"{'=' * 60}")
    print(f"  إجمالي البنود: {len(clauses)}")
    print(f"  بنود تم ربطها: {len(linked)}")
    print(f"  بنود تم تخطيها: {len(skipped)}")
    print(f"  بنود فيها مواد مذكورة صراحة: {explicit_count}")

    print(f"\n  أقوى مادة مرتبطة لكل بند:")
    print(f"  {'─' * 55}")

    for clause in clauses:
        if clause.get("skipped"):
            continue
        num = clause.get("clause_number", "?")
        title = clause.get("clause_title", "")[:30]
        articles = clause.get("related_articles", [])

        if articles:
            best = articles[0]
            chunk_id = best.get("chunk_id", "")
            match_type = best.get("match_type", "")
            similarity = best.get("similarity", 0)
            icon = "📌" if match_type == "مباشر" else "🔗"
            sim_text = "مباشر" if match_type == "مباشر" else f"{similarity:.0%}"
            print(f"  {icon} بند {num:2d}: {title:30s} <- {chunk_id} ({sim_text})")
        else:
            print(f"  ❌ بند {num:2d}: {title:30s} <- لا توجد مواد")

    print(f"{'=' * 60}")


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  ربط بنود العقد — article_refs + أقواس")
    print("=" * 60)

    if len(sys.argv) > 1:
        clauses_file = sys.argv[1]
    else:
        json_files = [f for f in os.listdir(".") if f.endswith("_clauses.json")]
        if not json_files:
            print("\n❌ لا توجد ملفات بنود مقطّعة")
            sys.exit(1)
        print(f"\n  ملفات البنود الموجودة:")
        for i, f in enumerate(json_files, 1):
            print(f"    {i}. {f}")
        choice = input(f"\n  اختاري رقم الملف (1-{len(json_files)}): ").strip()
        try:
            clauses_file = json_files[int(choice) - 1]
        except (ValueError, IndexError):
            print("❌ اختيار غير صحيح")
            sys.exit(1)

    if not os.path.exists(clauses_file):
        print(f"\n❌ الملف غير موجود: {clauses_file}")
        sys.exit(1)

    print(f"\n  ملف البنود: {clauses_file}")

    linked_data = link_clauses_to_articles(clauses_file)
    display_summary(linked_data)
    saved_path = save_linked_results(linked_data, clauses_file)

    print(f"\n  ✅ تم ربط البنود بالمواد القانونية بنجاح!")
    print(f"  ملف النتائج: {saved_path}")
    print(f"{'=' * 60}")