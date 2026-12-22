import os
import json
import time
from dotenv import load_dotenv
from openai import OpenAI
from supabase import create_client

load_dotenv()
JSONL_FILE = "all_chunks.jsonl"

# =========== بيانات الاتصال ===========
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# فحص أن المتغيّرات مُحمّلة
if not SUPABASE_URL or not SUPABASE_KEY or not OPENAI_API_KEY:
    raise EnvironmentError(
        "❌ أحد المتغيّرات الأساسية غير محمّل من .env "
        "(SUPABASE_URL / SUPABASE_KEY / OPENAI_API_KEY)"
    )
openai_client = OpenAI(api_key=OPENAI_API_KEY)
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)


def get_embedding(text):
    """توليد embedding لنص واحد"""
    response = openai_client.embeddings.create(
        input=text,
        model="text-embedding-3-small"
    )
    return response.data[0].embedding


def to_list(value):
    """تحويل القيمة إلى قائمة دائماً (لأن بعض الحقول أحياناً str وأحياناً list)"""
    if value is None:
        return None
    if isinstance(value, list):
        return value if len(value) > 0 else None
    return [value]


def prepare_row(chunk):
    """تحويل chunk من JSONL إلى صف جاهز للرفع - متوافق 100% مع الجدول"""

    # الحقول المطلوبة (NOT NULL)
    row = {
        "chunk_id": chunk["chunk_id"],
        "doc_type": chunk["doc_type"],
        "text": chunk["text"],
        "embedding_text": chunk["embedding_text"],
        "status": chunk["status"],
    }

    # حقول نصية اختيارية (TEXT)
    text_fields = [
        "article_number_display", "article_name",
        "bab", "fasl", "appendix_title", "section_title",
        "clause_title", "contract_type", "contract_type_display",
        "parent_chunk_id"
    ]
    for key in text_fields:
        if key in chunk and chunk[key] is not None:
            row[key] = str(chunk[key])

    # حقول رقمية (INTEGER)
    int_fields = [
        "article_number", "mukarrar_sequence", "bab_number",
        "fasl_number", "appendix_number", "section_number",
        "clause_number", "sub_chunk_index", "total_sub_chunks"
    ]
    for key in int_fields:
        if key in chunk and chunk[key] is not None:
            row[key] = int(chunk[key])

    # حقول منطقية (BOOLEAN)
    bool_fields = ["is_mukarrar", "refers_to_regulation"]
    for key in bool_fields:
        if key in chunk and isinstance(chunk[key], bool):
            row[key] = chunk[key]

    # حقول قوائم نصية (TEXT[]) - دائماً list[str]
    array_fields = [
        "regulation_ids", "implements_ll", "parent_ll_ids",
        "references_appendix", "internal_refs", "article_refs", "topics"
    ]
    for key in array_fields:
        if key in chunk and isinstance(chunk[key], list) and len(chunk[key]) > 0:
            row[key] = chunk[key]

    # حقول مختلطة (أحياناً str وأحياناً list) → نحولها دائماً لـ TEXT[]
    mixed_fields = ["parent_ll_id", "parent_reg_id"]
    for key in mixed_fields:
        if key in chunk and chunk[key] is not None:
            val = to_list(chunk[key])
            if val:
                row[key] = val

    # تاريخ التعديلات (JSONB) - قائمة كائنات
    if "amendment_history" in chunk and isinstance(chunk["amendment_history"], list) and len(chunk["amendment_history"]) > 0:
        row["amendment_history"] = json.dumps(chunk["amendment_history"], ensure_ascii=False)

    return row


def main():
    # قراءة الملف
    print("جاري قراءة الملف...")
    with open(JSONL_FILE, "r", encoding="utf-8") as f:
        chunks = [json.loads(line) for line in f]

    print(f"عدد القطع: {len(chunks)}")

    success = 0
    errors = []
    batch_size = 10

    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        batch_num = (i // batch_size) + 1
        total_batches = (len(chunks) + batch_size - 1) // batch_size

        print(f"\nدفعة {batch_num}/{total_batches} ({i+1}-{min(i+batch_size, len(chunks))})")

        rows = []
        for chunk in batch:
            try:
                embedding = get_embedding(chunk["embedding_text"])
                row = prepare_row(chunk)
                row["embedding"] = embedding
                rows.append(row)
                print(f"  ✓ {chunk['chunk_id']}")
            except Exception as e:
                print(f"  ✗ {chunk['chunk_id']}: {e}")
                errors.append(chunk["chunk_id"])

        if rows:
            try:
                supabase.table("law_chunks").insert(rows).execute()
                success += len(rows)
            except Exception as e:
                print(f"  خطأ في رفع الدفعة: {e}")
                for row in rows:
                    try:
                        supabase.table("law_chunks").insert(row).execute()
                        success += 1
                    except Exception as e2:
                        print(f"  ✗ فشل رفع {row['chunk_id']}: {e2}")
                        errors.append(row["chunk_id"])

        time.sleep(1)

    # النتيجة النهائية
    print("\n" + "=" * 50)
    print(f"تم رفع: {success}/{len(chunks)} قطعة")
    if errors:
        print(f"أخطاء ({len(errors)}): {errors}")
    else:
        print("لا يوجد أخطاء! الرفع تم بنجاح")
    print("=" * 50)


if __name__ == "__main__":
    main()
