from openai import OpenAI
from anthropic import Anthropic
from supabase import create_client
from src.config import (
    SUPABASE_URL, SUPABASE_KEY,
    OPENAI_API_KEY, EMBEDDING_MODEL,
    ANTHROPIC_API_KEY,
    SIMILARITY_THRESHOLD, MAX_CHUNKS
)

openai_client = OpenAI(api_key=OPENAI_API_KEY)
claude_client = Anthropic(api_key=ANTHROPIC_API_KEY)
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Legal aliases for critical terms
LEGAL_ALIASES = {
    # "المادة 80": ["المادة الثمانون", "حالات الفصل المشروع"],
    # "المادة 77": ["المادة السابعة والسبعون", "التعويض عن الفصل"],
    # "نقل الكفالة": ["نقل الخدمات", "تغيير صاحب العمل"],
    # "محدد المدة": ["العقد المحدد", "عقد محدد المدة"],
    # "غير محدد المدة": ["العقد غير المحدد", "عقد مفتوح"],
}


def get_embedding(text: str) -> list:
    """Convert text to embedding vector."""
    response = openai_client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=text
    )
    return response.data[0].embedding


def expand_query_llm(query: str) -> list:
    """Use Claude to generate constrained query expansions."""
    try:
        response = claude_client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=200,
            system="أنت مساعد متخصص في نظام العمل السعودي. مهمتك فقط: أعد صياغة السؤال بـ 3 صيغ مختلفة للبحث. القواعد: لا تضف أحكاماً قانونية. لا تذكر أرقام مواد غير موجودة في السؤال. اكتب فقط مرادفات ومصطلحات نظامية قريبة. اكتب كل صيغة في سطر منفصل بدون ترقيم.",
            messages=[{"role": "user", "content": query}]
        )
        expansions = response.content[0].text.strip().split("\n")
        expansions = [e.strip() for e in expansions if e.strip()]
        return [query] + expansions[:3]
    except Exception:
        return [query]


def expand_query_aliases(query: str) -> list:
    """Add legal aliases for known terms."""
    extra = []
    for term, aliases in LEGAL_ALIASES.items():
        if term in query:
            extra.extend(aliases)
    return extra


def search_semantic(query_embedding: list, threshold: float, max_results: int) -> list:
    """Dense search using embeddings."""
    response = supabase.rpc(
        "search_law_chunks",
        {
            "query_embedding": query_embedding,
            "match_threshold": threshold,
            "match_count": max_results
        }
    ).execute()
    return response.data


def search_text(query: str, max_results: int = 5) -> list:
    """Text search using full-text search."""
    try:
        # Extract key terms for text search
        response = supabase.rpc(
            "search_law_chunks_text",
            {
                "search_query": query,
                "match_count": max_results
            }
        ).execute()
        return response.data
    except Exception:
        return []


def merge_results(semantic_results: dict, text_results: list) -> dict:
    """Merge text search results into semantic results."""
    for r in text_results:
        chunk_id = r.get("chunk_id", "")
        if chunk_id not in semantic_results:
            # Add text results with a base similarity score
            r["similarity"] = 0.45
            semantic_results[chunk_id] = r
        else:
            # Boost existing results found by both methods
            current = semantic_results[chunk_id].get("similarity", 0)
            semantic_results[chunk_id]["similarity"] = min(current + 0.1, 1.0)
    return semantic_results


def retrieve_chunks(
    query: str,
    threshold: float = SIMILARITY_THRESHOLD,
    max_results: int = MAX_CHUNKS
) -> list:
    """Hybrid retrieval: LLM expansion + legal aliases + semantic + text search."""

    # Step 1: Get all query variants
    llm_queries = expand_query_llm(query)
    alias_queries = expand_query_aliases(query)
    all_queries = llm_queries + alias_queries

    # Step 2: Semantic search with all variants
    all_results = {}
    for q in all_queries:
        embedding = get_embedding(q)
        results = search_semantic(embedding, threshold, max_results)
        for r in results:
            chunk_id = r.get("chunk_id", "")
            if chunk_id not in all_results:
                all_results[chunk_id] = r
            else:
                if r.get("similarity", 0) > all_results[chunk_id].get("similarity", 0):
                    all_results[chunk_id] = r

    # Step 3: Text search (BM25-style)
    text_results = search_text(query)
    all_results = merge_results(all_results, text_results)

# Step 3.5: Source Hierarchy Boost
    # LL_* (نظام العمل) > ER_* (اللائحة) > APP_* (الملاحق)
    # يُطبَّق على similarity مباشرةً ليؤثّر على Sort + Filter معاً
    for chunk_id, chunk in all_results.items():
        original_sim = chunk.get("similarity", 0)
        if chunk_id.startswith("LL_"):
            chunk["similarity"] = min(original_sim + 0.15, 1.0)
        elif chunk_id.startswith("ER_"):
            chunk["similarity"] = min(original_sim + 0.10, 1.0)
        # APP_* لا تتغيّر
        
    # Step 4: Sort by similarity
    sorted_results = sorted(
        all_results.values(),
        key=lambda x: x.get("similarity", 0),
        reverse=True
    )

    # Step 5: Filter strong results
    strong = [r for r in sorted_results if r.get("similarity", 0) > 0.35]

    if not strong:
        return sorted_results[:max_results]

    return strong[:max_results]