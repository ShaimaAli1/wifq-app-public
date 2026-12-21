from google import genai
from src.config import GEMINI_API_KEY, GEMINI_MODEL
from src.rag.retriever import retrieve_chunks
from src.prompts.system_prompt import SYSTEM_PROMPT

# Initialize Gemini client
gemini_client = genai.Client(api_key=GEMINI_API_KEY)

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
    def get_priority(chunk):
        doc_type = chunk.get("doc_type", "").lower()
        for key, priority in DOC_TYPE_PRIORITY.items():
            if key in doc_type or doc_type in key:
                return priority
        return 4
    return sorted(chunks, key=lambda c: (get_priority(c), -c.get("similarity", 0)))


def format_context(chunks: list) -> str:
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


def ask_legal_question_gemini(
    question: str,
    user_info: dict = None
) -> dict:
    try:
        chunks = retrieve_chunks(question)

        if not chunks:
            return {
                "answer": "لم أجد مواد قانونية مرتبطة بسؤالك. يرجى إعادة صياغة السؤال.",
                "sources": [],
                "num_sources": 0
            }

        chunks = sort_by_source_priority(chunks)
        context = format_context(chunks)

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

        response = gemini_client.models.generate_content(
            model=GEMINI_MODEL,
            contents=question,
            config=genai.types.GenerateContentConfig(
                system_instruction=system,
                max_output_tokens=2000,
                temperature=0.3,
            ),
        )

        return {
            "answer": response.text,
            "sources": chunks,
            "num_sources": len(chunks)
        }

    except Exception as e:
        return {
            "answer": f"حدث خطأ أثناء معالجة سؤالك: {str(e)}",
            "sources": [],
            "num_sources": 0
        }