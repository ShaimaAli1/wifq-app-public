from openai import OpenAI
from src.config import OPENAI_API_KEY, OPENAI_CHAT_MODEL
from src.rag.retriever import retrieve_chunks
from src.prompts.system_prompt import SYSTEM_PROMPT

client = OpenAI(api_key=OPENAI_API_KEY)

# Priority order for document types
DOC_TYPE_PRIORITY = {
    "نظام العمل": 1,
    "labor_law": 1,
    "اللائحة التنفيذية": 2,
    "executive_regulations": 2,
    "ملحق": 3,
    "appendix": 3,
}


def sort_by_source_priority(chunks: list) -> list:
    """Sort chunks: نظام العمل first, then اللائحة, then ملحق."""
    def get_priority(chunk):
        doc_type = chunk.get("doc_type", "").lower()
        for key, priority in DOC_TYPE_PRIORITY.items():
            if key in doc_type or doc_type in key:
                return priority
        return 4
    return sorted(chunks, key=lambda c: (get_priority(c), -c.get("similarity", 0)))


def format_context(chunks: list) -> str:
    """Format retrieved chunks as context for the prompt."""
    context_parts = []
    for i, chunk in enumerate(chunks, 1):
        article = chunk.get("article_number_display", "")
        article_name = chunk.get("article_name", "")
        doc_type = chunk.get("doc_type", "")
        text = chunk.get("embedding_text", "")
        similarity = chunk.get("similarity", 0)
        part = (
            f"--- المصدر {i} (تطابق: {similarity:.2f}) ---\n"
            f"المادة: {article}\n"
            f"عنوان المادة: {article_name}\n"
            f"المصدر: {doc_type}\n"
            f"النص:\n{text}"
        )
        context_parts.append(part)
    return "\n\n".join(context_parts)


def ask_legal_question_gpt(
    question: str,
    user_info: dict = None
) -> dict:
    """Full RAG pipeline using GPT: retrieve -> sort -> format -> generate."""

    try:
        # Step 1: Retrieve relevant chunks
        chunks = retrieve_chunks(question)

        if not chunks:
            return {
                "answer": "لم أجد مواد قانونية مرتبطة بسؤالك. يرجى إعادة صياغة السؤال.",
                "sources": [],
                "num_sources": 0
            }

        # Step 2: Sort by source priority
        chunks = sort_by_source_priority(chunks)

        # Step 3: Format context
        context = format_context(chunks)

        # Step 4: Build system prompt with user info
        info = user_info or {}
        system = SYSTEM_PROMPT.format(
            gender=info.get("gender", "غير محدد"),
            user_role=info.get("role", "غير محدد"),
            nationality=info.get("nationality", "غير محدد"),
            sector=info.get("sector", "غير محدد"),
            contract_type=info.get("contract_type", "غير محدد"),
            service_duration=info.get("service_duration", "غير محدد"),
            context=context
        )

        # Step 5: Generate answer via GPT
        response = client.chat.completions.create(
            model=OPENAI_CHAT_MODEL,
            max_tokens=2000,
            temperature=0.3,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": question}
            ]
        )

        return {
            "answer": response.choices[0].message.content,
            "sources": chunks,
            "num_sources": len(chunks)
        }

    except Exception as e:
        return {
            "answer": f"حدث خطأ أثناء معالجة سؤالك: {str(e)}",
            "sources": [],
            "num_sources": 0
        }