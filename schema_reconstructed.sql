-- ============================================================
-- schema_reconstructed.sql
-- Wifq — إعادة بناء تقريبية لمخطط قاعدة البيانات (Supabase/Postgres)
--
-- ⚠️ ملاحظة مهمة جدًا:
-- هذا الملف لم يُستخرَج مباشرة من Supabase (لا توجد صلاحية وصول لقاعدة
-- بياناتك الفعلية من بيئة المراجعة). تمّ استنتاجه بالكامل من الأدلة
-- الموجودة في الكود المصدري:
--   - upload_v2.py (prepare_row) → أعمدة وأنواع بيانات law_chunks
--   - insert_thresholds.py / insert_thresholds_batch.py → أعمدة article_thresholds
--   - retriever.py + CLAUDE.md → أسماء دوال RPC والفهرسة
--   - compliance_verifier.py → طريقة قراءة قيمة العتبة (Decimal/NUMERIC)
--
-- قبل إرسال هذا الملف مع الحزمة: افتحي Supabase → Database → Tables،
-- وقارنيه بالمخطط الفعلي، أو صدّريه مباشرة عبر:
--   Supabase Dashboard → Database → Backups → Download schema
--   أو: pg_dump --schema-only --no-owner --no-privileges <connection_string> > schema_real.sql
-- وارفقي النسخة الحقيقية بدل هذه (أو معها كمرجع تقريبي فقط).
-- ============================================================

-- يتطلب امتداد pgvector للأعمدة من نوع vector
create extension if not exists vector;

-- ============================================================
-- جدول law_chunks — القاعدة القانونية (530 جزء)
-- ============================================================
create table if not exists law_chunks (
    id                       bigserial primary key,
    chunk_id                 text not null unique,          -- مثال: LL_98, ER_12, APP5_C1_CLAUSE_2
    doc_type                 text not null,                 -- نظام_العمل / لائحة_تنفيذية / ملحق_N
    status                   text not null,                 -- سارية / ملغاة ...
    text                     text not null,                 -- النص القانوني الكامل
    embedding_text           text not null,                 -- النص المُجهَّز للتضمين

    -- حقول نصية اختيارية
    article_number_display   text,
    article_name             text,
    bab                      text,
    fasl                     text,
    appendix_title           text,
    section_title            text,
    clause_title             text,
    contract_type            text,
    contract_type_display    text,
    parent_chunk_id          text,

    -- حقول رقمية اختيارية
    article_number           integer,
    mukarrar_sequence        integer,
    bab_number                integer,
    fasl_number              integer,
    appendix_number          integer,
    section_number           integer,
    clause_number             integer,
    sub_chunk_index           integer,
    total_sub_chunks          integer,

    -- حقول منطقية
    is_mukarrar               boolean,
    refers_to_regulation      boolean,

    -- حقول قوائم نصية
    regulation_ids            text[],
    implements_ll              text[],
    parent_ll_ids               text[],
    references_appendix          text[],
    internal_refs                 text[],
    article_refs                   text[],
    topics                          text[],
    parent_ll_id                     text[],   -- يُحوَّل دائمًا لقائمة عبر to_list() قبل الإدراج
    parent_reg_id                     text[],

    -- تاريخ التعديلات (كائن/قائمة JSON)
    amendment_history                  jsonb,

    -- متجه التضمين — text-embedding-3-small = 1536 بُعدًا
    embedding                           vector(1536),

    created_at                          timestamptz default now()
);

-- فهرسة HNSW على متجه التضمين (m=16, ef_construction=64 — راجع CLAUDE.md)
create index if not exists law_chunks_embedding_hnsw_idx
    on law_chunks using hnsw (embedding vector_cosine_ops)
    with (m = 16, ef_construction = 64);

-- فهرس نصي كامل (يدعم search_law_chunks_text)
create index if not exists law_chunks_text_fts_idx
    on law_chunks using gin (to_tsvector('arabic', coalesce(text, '') || ' ' || coalesce(embedding_text, '')));

-- RLS — بحسب CLAUDE.md مفعّلة وتعمل؛ فعّليها هنا بعد التأكد من السياسات الفعلية
alter table law_chunks enable row level security;
-- سياسة قراءة عامة (مثال — راجعي سياساتك الحقيقية في Supabase قبل الاعتماد عليها)
-- create policy "public read access" on law_chunks for select using (true);


-- ============================================================
-- جدول article_thresholds — العتبات القانونية العددية (27 عتبة)
-- ============================================================
create table if not exists article_thresholds (
    id                    bigserial primary key,
    chunk_id              text not null references law_chunks(chunk_id),
    canonical_field       text not null,                  -- مثال: probation_period_max
    operator              text not null                   -- min | max | max_extended | exact
                              check (operator in (
                                  'min', 'max', 'max_extended', 'exact',
                                  'min_x_monthly_wage', 'll84_rate_check'
                              )),
    value                 numeric not null,                -- يُقرأ كـ Decimal في compliance_verifier.py
    unit                  text not null
                              check (unit in ('days','hours','months','years','sar','percent')),
    source_quote          text not null,                   -- الاقتباس الحرفي من المادة
    applies_when          jsonb,                            -- شرط تطبيق اختياري (JSON)
    verified_by_human     boolean not null default false,   -- يجب true قبل الاستخدام
    created_at            timestamptz default now()
);

create index if not exists article_thresholds_chunk_id_idx
    on article_thresholds (chunk_id);

alter table article_thresholds enable row level security;


-- ============================================================
-- دوال RPC المُستخدَمة في retriever.py (تعريفها التقريبي فقط)
-- الأسماء والمُعطيات مؤكَّدة من الكود؛ التنفيذ الداخلي (الجسم) غير معروف
-- ولا يمكن استنتاجه — يجب تصديره من Supabase مباشرة.
-- ============================================================
-- search_law_chunks(query_embedding vector(1536), match_threshold float, match_count int)
--   → بحث دلالي (cosine similarity) في law_chunks.embedding
--
-- search_law_chunks_text(search_query text, match_count int)
--   → بحث نصّي كامل (full-text) في law_chunks.text / embedding_text
--
-- ⚠️ جسم الدالتين الفعلي غير مُستخرَج هنا — صدّريه من:
--   Supabase Dashboard → Database → Functions → (اختاري الدالة) → Show definition
