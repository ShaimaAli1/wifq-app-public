"""
ragas_evaluation.py — RAGAS Metrics for Saudi Labor Law RAG
=============================================================

Computes three RAGAS-style metrics for the Claude-based legal QA pipeline:

    1. Faithfulness         (LLM-based, Haiku judge)
       For each question, the judge verifies whether the claims in the
       stored answer (from Golden Set v2.0) are supported by the retrieved
       chunks. Returns a 0.0–1.0 score per question.

    2. Context Precision    (LLM-based, Haiku judge)
       For each retrieved chunk, the judge labels it 1 (relevant to the
       question) or 0 (not relevant). The chunk-level scores are averaged
       to a 0.0–1.0 precision score per question.

    3. Context Recall       (Rule-based, $0 cost)
       Required terms are extracted from `criteria_description` and
       `evaluation.checks` (article numbers, key numerical values, and
       string fragments). The fraction of required terms found inside
       the retrieved chunks gives the recall score.

Why Haiku 4.5 as judge?
-----------------------
$1 / $5 per 1M tokens (vs Sonnet at $3 / $15) — 3× cheaper, with strong
Arabic capability sufficient for binary relevance and JSON extraction
tasks. Judge calls run at temperature=0.0 for reproducibility.

Methodology Note for the Thesis
-------------------------------
- Stored answers (Golden Set v2.0) are used; answers are NOT regenerated.
  Chunks are re-retrieved at evaluation time. Because retrieval is
  near-deterministic (only Haiku-based query expansion contributes a
  small stochastic component), the chunks evaluated are expected to
  overlap heavily with those that originally produced each stored answer.
  Any residual mismatch is documented as a Limitation.
- Faithfulness uses an LLM-as-judge approach (Haiku 4.5, temperature=0),
  adapted from RAGAS (Es et al., 2024). The judging prompts are written
  in Arabic to maximise accuracy on Arabic legal text.
- Context Recall is rule-based to ensure reproducibility ($0 cost,
  deterministic) — the recall measure here is operationalised as
  "fraction of expected-answer key elements present in retrieved chunks".

Resumability
------------
Each question is saved to `outputs/ragas_metrics.json` immediately after
evaluation. On startup, the script reads this file and skips any q_idx
that has already been processed. To process the next batch, simply
re-run the script — it will pick up where it left off.

Budget Safety
-------------
A hard cap (`BUDGET_CAP_USD`) interrupts the run if the cumulative
Haiku cost approaches the limit. Partial results are always saved.

Outputs
-------
    outputs/ragas_metrics.json       : full state (also acts as resume file)
    outputs/ragas_per_question.csv   : one row per question
    outputs/ragas_summary.csv        : aggregated mean/median/min/max

Author : Shaima — Master's thesis project (Labor-Chatbot)
Date   : 2026-05-17
Python : 3.12 (standard library + anthropic SDK only)
"""

from __future__ import annotations

import csv
import json
import re
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Optional


# ============================================================
# Project root bootstrap
# ============================================================
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))


# ============================================================
# Project imports (read-only)
# ============================================================
from src.rag.retriever import retrieve_chunks                # noqa: E402
from src.rag.pipeline import sort_by_source_priority         # noqa: E402

from anthropic import Anthropic                              # noqa: E402


# ============================================================
# Configuration
# ============================================================
GOLDEN_SET_PATH: Path = Path(r"C:\labor-chatbot\golden_baseline_2026-05-16_v2.0.json")
OUTPUT_DIR:      Path = Path(r"C:\labor-chatbot\src\evaluation\outputs")

JSON_PATH:           Path = OUTPUT_DIR / "ragas_metrics.json"        # state + final
CSV_PER_QUESTION:    Path = OUTPUT_DIR / "ragas_per_question.csv"
CSV_SUMMARY:         Path = OUTPUT_DIR / "ragas_summary.csv"

# ---- Per-run controls ----
MAX_NEW_QUESTIONS_PER_RUN: int   = 5      # << adjust between runs as needed
BUDGET_CAP_USD:            float = 0.20   # hard stop (per-run, in addition to global $1)
# Note: this cap is per-invocation. Running the script twice can spend
# up to 2*BUDGET_CAP_USD if the user re-invokes — the user is responsible
# for monitoring cumulative spend.

# ---- Judge model ----
HAIKU_MODEL:  str = "claude-haiku-4-5"   # latest Haiku 4.5 alias

# Haiku 4.5 pricing (verified 2026-05-17)
PRICE_HAIKU_INPUT_PER_1M:  float = 1.00
PRICE_HAIKU_OUTPUT_PER_1M: float = 5.00

# ---- Judge parameters ----
JUDGE_MAX_TOKENS: int   = 600
JUDGE_TEMPERATURE: float = 0.0  # deterministic judging


# ============================================================
# Judge Prompts (Arabic for legal precision)
# ============================================================
FAITHFULNESS_PROMPT = """أنت مُقيِّم خبير في الأنظمة القانونية السعودية. مهمّتك تقييم إخلاص الإجابة للمصادر.

السؤال:
{question}

الإجابة المُولَّدة:
{answer}

المصادر المُسترجَعة:
{chunks_text}

التعليمات:
1. حدّد كل ادعاء قانوني (claim) في الإجابة (أرقام مواد، قيم رقمية، قواعد، استثناءات).
2. لكل ادعاء، حدّد إن كان مدعوماً نصّاً من المصادر أم لا.
3. احسب: claims_supported / claims_total كـ score من 0.0 إلى 1.0.

أجب بـ JSON صالح فقط (بلا أيّ نصّ آخر، بلا code fences):
{{"score": 0.0-1.0, "claims_total": <int>, "claims_supported": <int>, "reason": "<شرح موجز>"}}
"""

PRECISION_PROMPT = """أنت مُقيِّم خبير. مهمّتك تحديد المصادر ذات الصلة بسؤال قانوني.

السؤال:
{question}

المصادر المُسترجَعة (مُرقَّمة من 1 إلى {n}):
{chunks_numbered}

التعليمات:
لكل مصدر، حدّد:
- 1 إذا كان يحتوي معلومة تساعد فعلاً في الإجابة على السؤال (relevant).
- 0 إذا لم يكن ذا صلة مباشرة (not relevant).

أجب بـ JSON صالح فقط (بلا أيّ نصّ آخر، بلا code fences):
{{"scores": [<{n} عناصر، كل واحد إما 0 أو 1>]}}

مهم: عدد العناصر في "scores" يجب أن يساوي {n} بالضبط.
"""


# ============================================================
# Anthropic client + cost tracking
# ============================================================
_client = Anthropic()
_cumulative_cost_usd: float = 0.0


def _call_haiku_judge(prompt: str) -> tuple[str, int, int, float]:
    """
    Send a single judging prompt to Haiku 4.5.

    Returns
    -------
    (text, input_tokens, output_tokens, cost_usd)
    """
    global _cumulative_cost_usd
    resp = _client.messages.create(
        model=HAIKU_MODEL,
        max_tokens=JUDGE_MAX_TOKENS,
        temperature=JUDGE_TEMPERATURE,
        messages=[{"role": "user", "content": prompt}],
    )
    text = resp.content[0].text
    in_tok = resp.usage.input_tokens
    out_tok = resp.usage.output_tokens
    cost = (in_tok * PRICE_HAIKU_INPUT_PER_1M
            + out_tok * PRICE_HAIKU_OUTPUT_PER_1M) / 1_000_000.0
    _cumulative_cost_usd += cost
    return text, in_tok, out_tok, cost


# ============================================================
# JSON parsing (tolerant)
# ============================================================
def _parse_judge_json(text: str) -> Optional[dict]:
    """Extract JSON from a judge response. Tolerant of code fences / wrappers."""
    text = text.strip()

    # 1) Try whole text
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # 2) Strip code fences if present
    cleaned = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```\s*$", "", cleaned)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # 3) Find first balanced { ... } block (best-effort)
    depth = 0
    start = None
    for i, c in enumerate(text):
        if c == "{":
            if depth == 0:
                start = i
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0 and start is not None:
                candidate = text[start:i + 1]
                try:
                    return json.loads(candidate)
                except json.JSONDecodeError:
                    start = None
    return None


# ============================================================
# Chunk formatting for prompts
# ============================================================
def _format_chunks_for_prompt(chunks: list[dict]) -> tuple[str, str]:
    """
    Returns (chunks_text_block, chunks_numbered_block) suitable for the
    Faithfulness and Precision prompts respectively.
    """
    text_parts = []
    numbered_parts = []
    for i, c in enumerate(chunks, start=1):
        article = str(c.get("article_number_display", "—"))
        article_name = str(c.get("article_name", ""))
        doc_type = str(c.get("doc_type", ""))
        text = str(c.get("embedding_text", ""))
        sim = float(c.get("similarity", 0.0) or 0.0)

        # Full block (for Faithfulness)
        text_parts.append(
            f"--- المصدر {i} (تطابق: {sim:.2f}) ---\n"
            f"المادة: {article}\n"
            f"عنوان المادة: {article_name}\n"
            f"المصدر: {doc_type}\n"
            f"النص:\n{text}"
        )
        # Compact block (for Precision)
        numbered_parts.append(
            f"[{i}] المادة {article} ({doc_type}): {text}"
        )

    return "\n\n".join(text_parts), "\n\n".join(numbered_parts)


# ============================================================
# Required-terms extraction (for rule-based Context Recall)
# ============================================================
def extract_required_terms(q: dict) -> list[str]:
    """
    Extract required search terms from criteria_description + evaluation.checks.

    Strategy
    --------
    - Article numbers (e.g., "المادة 53" → "المادة 53")
    - Bare numbers ≥ 2 digits, excluding those already inside article refs
    - String literals inside `must_contain '<X>'` checks
    - The article-number lists inside `must_contain_any` descriptions

    De-duplicated, returned sorted.
    """
    terms: set[str] = set()

    desc = q.get("criteria_description", "") or ""

    # Article references like "المادة 53"
    for m in re.finditer(r"المادة\s+(\d+)", desc):
        terms.add(f"المادة {m.group(1)}")

    # Stand-alone numbers in the criteria (excluding article-bound ones)
    desc_no_articles = re.sub(r"المادة\s+\d+", " ", desc)
    for m in re.finditer(r"\b\d+\b", desc_no_articles):
        n = m.group(0)
        if len(n) >= 2:  # skip single digits to reduce noise
            terms.add(n)

    # evaluation.checks: parse must_contain '<X>' patterns
    for chk in (q.get("evaluation") or {}).get("checks") or []:
        if not isinstance(chk, (list, tuple)) or len(chk) < 1:
            continue
        check_type = chk[0] if isinstance(chk[0], str) else ""

        # "must_contain 'X'" pattern (case-insensitive)
        m = re.search(r"must_contain\s+['\"]([^'\"]+)['\"]", check_type)
        if m:
            terms.add(m.group(1).strip())

        # "must_contain_any" — look for article tokens in the third element
        if "must_contain_any" in check_type and len(chk) >= 3 and isinstance(chk[2], str):
            for mm in re.finditer(r"المادة\s+(\d+)", chk[2]):
                terms.add(f"المادة {mm.group(1)}")

    return sorted(terms)


# ============================================================
# Metric: Context Recall (rule-based)
# ============================================================
def compute_context_recall(chunks: list[dict], required_terms: list[str]) -> dict:
    """
    For each required term, check presence in the concatenated chunk text.
    """
    haystack = " | ".join(
        (str(c.get("embedding_text", "")) + " || "
         + str(c.get("article_number_display", "")) + " || "
         + str(c.get("article_name", "")))
        for c in chunks
    )

    found: list[str] = []
    missing: list[str] = []
    for term in required_terms:
        if term and term in haystack:
            found.append(term)
        else:
            missing.append(term)

    n = len(required_terms)
    score = (len(found) / n) if n > 0 else 1.0
    return {
        "score":      score,
        "n_required": n,
        "n_found":    len(found),
        "found":      found,
        "missing":    missing,
    }


# ============================================================
# Metric: Faithfulness (LLM-based)
# ============================================================
def compute_faithfulness(question: str, answer: str, chunks: list[dict]) -> dict:
    chunks_text, _ = _format_chunks_for_prompt(chunks)
    prompt = FAITHFULNESS_PROMPT.format(
        question=question.strip(),
        answer=answer.strip(),
        chunks_text=chunks_text,
    )
    text, in_tok, out_tok, cost = _call_haiku_judge(prompt)
    parsed = _parse_judge_json(text)
    if parsed is None:
        return {
            "score": None,
            "raw":   text,
            "error": "judge JSON parse failed",
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "cost_usd": cost,
        }
    score = parsed.get("score")
    try:
        score = float(score)
        score = max(0.0, min(1.0, score))  # clamp
    except (TypeError, ValueError):
        score = None
    return {
        "score":            score,
        "claims_total":     parsed.get("claims_total"),
        "claims_supported": parsed.get("claims_supported"),
        "reason":           parsed.get("reason"),
        "input_tokens":     in_tok,
        "output_tokens":    out_tok,
        "cost_usd":         cost,
    }


# ============================================================
# Metric: Context Precision (LLM-based, batch)
# ============================================================
def compute_context_precision(question: str, chunks: list[dict]) -> dict:
    _, chunks_numbered = _format_chunks_for_prompt(chunks)
    n = len(chunks)
    prompt = PRECISION_PROMPT.format(
        question=question.strip(),
        chunks_numbered=chunks_numbered,
        n=n,
    )
    text, in_tok, out_tok, cost = _call_haiku_judge(prompt)
    parsed = _parse_judge_json(text)
    if parsed is None:
        return {
            "score": None,
            "per_chunk_scores": None,
            "raw":  text,
            "error": "judge JSON parse failed",
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "cost_usd": cost,
        }
    scores = parsed.get("scores", [])
    if not isinstance(scores, list) or len(scores) != n:
        return {
            "score": None,
            "per_chunk_scores": scores,
            "error": f"expected {n} scores, got {len(scores) if isinstance(scores, list) else type(scores).__name__}",
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "cost_usd": cost,
        }
    # Normalise: anything truthy/=='1'/>=1 → 1, else 0
    norm = []
    for s in scores:
        try:
            v = int(s)
            norm.append(1 if v >= 1 else 0)
        except (TypeError, ValueError):
            norm.append(1 if bool(s) else 0)
    precision = sum(norm) / n if n > 0 else 0.0
    return {
        "score":            precision,
        "per_chunk_scores": norm,
        "input_tokens":     in_tok,
        "output_tokens":    out_tok,
        "cost_usd":         cost,
    }


# ============================================================
# Golden Set loading
# ============================================================
def load_golden_set(path: Path) -> list[dict]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        questions = (data.get("questions") or data.get("items")
                     or data.get("entries") or data.get("results"))
    else:
        questions = data
    if not questions:
        raise ValueError(f"Empty / unrecognised Golden Set: {path}")
    return questions


# ============================================================
# Per-question evaluation
# ============================================================
def evaluate_one_question(q_idx: int, q: dict) -> dict:
    """
    Evaluate one question:
      1) Re-run retrieval to get fresh chunks
      2) Compute Faithfulness (Haiku)
      3) Compute Context Precision (Haiku)
      4) Compute Context Recall (rule-based)
    """
    question = q.get("question", "").strip()
    answer = q.get("answer", "").strip()
    criteria_desc = q.get("criteria_description", "")

    # ---- Retrieve fresh chunks ----
    chunks = retrieve_chunks(question)
    if chunks:
        chunks = sort_by_source_priority(chunks)
    n_chunks = len(chunks)

    # ---- Context Recall (rule-based) ----
    required = extract_required_terms(q)
    recall = compute_context_recall(chunks, required)

    # ---- Faithfulness ----
    if not chunks:
        faithfulness = {"score": None, "error": "no chunks retrieved"}
    elif not answer:
        faithfulness = {"score": None, "error": "no answer in golden set"}
    else:
        faithfulness = compute_faithfulness(question, answer, chunks)

    # ---- Context Precision ----
    if not chunks:
        precision = {"score": None, "error": "no chunks retrieved"}
    else:
        precision = compute_context_precision(question, chunks)

    # ---- Compact chunk reference (for audit) ----
    chunk_refs = [
        {
            "id":         c.get("article_number_display"),
            "doc_type":   c.get("doc_type"),
            "similarity": round(float(c.get("similarity", 0.0) or 0.0), 4),
        }
        for c in chunks
    ]

    # ---- Cost roll-up for this question ----
    q_cost = sum(
        m.get("cost_usd", 0.0) or 0.0
        for m in (faithfulness, precision)
    )

    return {
        "q_idx":             q_idx,
        "q_id":              q.get("id"),
        "question_preview":  (question[:80] + "...") if len(question) > 80 else question,
        "criteria_description": criteria_desc,
        "n_chunks_retrieved": n_chunks,
        "chunk_refs":        chunk_refs,
        "required_terms":    required,
        "faithfulness":      faithfulness,
        "context_precision": precision,
        "context_recall":    recall,
        "this_q_cost_usd":   q_cost,
        "evaluated_at":      datetime.now().isoformat(timespec="seconds"),
    }


# ============================================================
# Aggregation
# ============================================================
def _stats(values: list[float]) -> dict:
    valid = [v for v in values if isinstance(v, (int, float))]
    n = len(valid)
    if n == 0:
        return {"mean": None, "median": None, "min": None, "max": None, "n": 0}
    s = sorted(valid)
    return {
        "mean":   statistics.mean(valid),
        "median": statistics.median(valid),
        "min":    s[0],
        "max":    s[-1],
        "n":      n,
    }


def aggregate_all(per_q: list[dict]) -> dict:
    faith = [r["faithfulness"].get("score") for r in per_q if r["faithfulness"].get("score") is not None]
    prec  = [r["context_precision"].get("score") for r in per_q if r["context_precision"].get("score") is not None]
    rec   = [r["context_recall"].get("score") for r in per_q if r["context_recall"].get("score") is not None]
    return {
        "n_questions":       len(per_q),
        "faithfulness":      _stats(faith),
        "context_precision": _stats(prec),
        "context_recall":    _stats(rec),
        "total_judge_cost_usd": sum(r.get("this_q_cost_usd", 0.0) for r in per_q),
    }


# ============================================================
# Resume state I/O
# ============================================================
def load_existing_state() -> dict:
    if not JSON_PATH.exists():
        return {"per_question": [], "aggregate": {}, "config": {}}
    try:
        with open(JSON_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        print(f"[WARN] Existing {JSON_PATH.name} unreadable; starting fresh.", file=sys.stderr)
        return {"per_question": [], "aggregate": {}, "config": {}}


def save_state(per_question: list[dict]) -> None:
    per_question_sorted = sorted(per_question, key=lambda x: x["q_idx"])
    payload = {
        "version":       "ragas-1.0",
        "judge_model":   HAIKU_MODEL,
        "pricing": {
            "input_per_1M":  PRICE_HAIKU_INPUT_PER_1M,
            "output_per_1M": PRICE_HAIKU_OUTPUT_PER_1M,
        },
        "answers_source": "golden_set_v2.0_stored",
        "per_question":   per_question_sorted,
        "aggregate":      aggregate_all(per_question_sorted),
        "last_updated":   datetime.now().isoformat(timespec="seconds"),
    }
    JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


# ============================================================
# CSV writers
# ============================================================
PER_Q_COLUMNS = [
    "q_idx", "q_id", "question_preview",
    "n_chunks_retrieved", "n_required_terms",
    "faithfulness_score", "claims_total", "claims_supported",
    "context_precision_score", "n_relevant_chunks",
    "context_recall_score", "n_recall_found", "n_recall_required",
    "this_q_cost_usd",
]


def write_csv_per_q(per_q: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=PER_Q_COLUMNS, extrasaction="ignore")
        w.writeheader()
        for r in sorted(per_q, key=lambda x: x["q_idx"]):
            faith = r.get("faithfulness", {}) or {}
            prec  = r.get("context_precision", {}) or {}
            rec   = r.get("context_recall", {}) or {}
            row = {
                "q_idx":                 r.get("q_idx"),
                "q_id":                  r.get("q_id"),
                "question_preview":      r.get("question_preview"),
                "n_chunks_retrieved":    r.get("n_chunks_retrieved"),
                "n_required_terms":      len(r.get("required_terms") or []),
                "faithfulness_score":    _fmt(faith.get("score")),
                "claims_total":          faith.get("claims_total"),
                "claims_supported":      faith.get("claims_supported"),
                "context_precision_score": _fmt(prec.get("score")),
                "n_relevant_chunks":     sum(prec.get("per_chunk_scores") or []) if prec.get("per_chunk_scores") else None,
                "context_recall_score":  _fmt(rec.get("score")),
                "n_recall_found":        rec.get("n_found"),
                "n_recall_required":     rec.get("n_required"),
                "this_q_cost_usd":       _fmt(r.get("this_q_cost_usd")),
            }
            w.writerow(row)


SUMMARY_COLUMNS = ["metric", "mean", "median", "min", "max", "n"]


def write_csv_summary(agg: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SUMMARY_COLUMNS)
        w.writeheader()
        for metric in ("faithfulness", "context_precision", "context_recall"):
            s = agg.get(metric) or {}
            w.writerow({
                "metric": metric,
                "mean":   _fmt(s.get("mean")),
                "median": _fmt(s.get("median")),
                "min":    _fmt(s.get("min")),
                "max":    _fmt(s.get("max")),
                "n":      s.get("n", 0),
            })


def _fmt(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:.4f}"
    return str(v)


# ============================================================
# Console summary
# ============================================================
def print_summary(per_q: list[dict], agg: dict) -> None:
    print()
    print("=" * 88)
    print(f"RAGAS Evaluation Summary")
    print(f"Judge: {HAIKU_MODEL}  |  Answers source: golden_set_v2.0_stored")
    print(f"Questions evaluated: {agg['n_questions']}")
    print("=" * 88)
    print(f"{'Metric':<24}{'Mean':>12}{'Median':>12}{'Min':>12}{'Max':>12}{'N':>6}")
    print("-" * 88)
    for label, key in [
        ("Faithfulness",      "faithfulness"),
        ("Context Precision", "context_precision"),
        ("Context Recall",    "context_recall"),
    ]:
        s = agg.get(key) or {}
        if s.get("n", 0) > 0:
            print(f"{label:<24}"
                  f"{s.get('mean', 0):>11.3f}"
                  f"{s.get('median', 0):>12.3f}"
                  f"{s.get('min', 0):>12.3f}"
                  f"{s.get('max', 0):>12.3f}"
                  f"{s.get('n', 0):>6}")
        else:
            print(f"{label:<24}{'—':>12}{'—':>12}{'—':>12}{'—':>12}{0:>6}")
    print("=" * 88)
    print(f"Total judge cost this state: ${agg.get('total_judge_cost_usd', 0.0):.4f}")


# ============================================================
# Main
# ============================================================
def main() -> None:
    print(f"Edition           : RAGAS evaluation (production-faithful retrieval)")
    print(f"Golden Set        : {GOLDEN_SET_PATH}")
    print(f"Judge model       : {HAIKU_MODEL}")
    print(f"Per-run budget cap: ${BUDGET_CAP_USD:.2f}")
    print(f"Max new this run  : {MAX_NEW_QUESTIONS_PER_RUN}")

    # Load Golden Set + existing state
    questions = load_golden_set(GOLDEN_SET_PATH)
    state = load_existing_state()
    existing = state.get("per_question", [])
    done_ids = {r["q_idx"] for r in existing}

    print(f"Loaded {len(questions)} questions from Golden Set.")
    if done_ids:
        print(f"Resuming: {len(done_ids)} questions already evaluated "
              f"({sorted(done_ids)}). Will skip them.")
    else:
        print(f"Fresh start (no prior state).")
    print()

    all_results: list[dict] = list(existing)  # accumulator
    new_count = 0
    budget_hit = False

    try:
        for i, q in enumerate(questions, start=1):
            if i in done_ids:
                continue
            if new_count >= MAX_NEW_QUESTIONS_PER_RUN:
                print(f"  [{i}/{len(questions)}] reached MAX_NEW_QUESTIONS_PER_RUN="
                      f"{MAX_NEW_QUESTIONS_PER_RUN}; stopping.")
                break

            print(f"  [{i}/{len(questions)}] evaluating...", end="", flush=True)
            t0 = time.perf_counter()
            try:
                rec = evaluate_one_question(i, q)
            except Exception as e:
                print(f" [ERR] {type(e).__name__}: {e}", file=sys.stderr)
                continue
            t1 = time.perf_counter()

            all_results.append(rec)
            new_count += 1

            faith_s = rec["faithfulness"].get("score")
            prec_s = rec["context_precision"].get("score")
            rec_s = rec["context_recall"].get("score")
            print(f" F={_score(faith_s)} P={_score(prec_s)} R={_score(rec_s)} "
                  f"| chunks={rec['n_chunks_retrieved']} "
                  f"| this_q=${rec['this_q_cost_usd']:.4f} "
                  f"| cum=${_cumulative_cost_usd:.4f} "
                  f"({t1 - t0:.1f}s)")

            # ---- Save state immediately (resumability) ----
            save_state(all_results)

            # ---- After first new question: project total ----
            if new_count == 1:
                avg_per_q = rec["this_q_cost_usd"]
                projected = avg_per_q * MAX_NEW_QUESTIONS_PER_RUN
                print(f"       -> first-question cost = ${avg_per_q:.4f}  "
                      f"=> projected total this run ~= ${projected:.2f}")
                if projected > BUDGET_CAP_USD:
                    print(f"       [WARN] Projected exceeds cap (${BUDGET_CAP_USD:.2f}). Caution.")

            # ---- Hard budget cap ----
            if _cumulative_cost_usd >= BUDGET_CAP_USD:
                print(f"\n[BUDGET] Per-run cap ${BUDGET_CAP_USD:.2f} reached "
                      f"(cumulative=${_cumulative_cost_usd:.4f}). Stopping early.")
                budget_hit = True
                break

    except KeyboardInterrupt:
        print("\n[INFO] Interrupted by user. Saving partial state...")
    except Exception as e:
        print(f"\n[ERROR] {type(e).__name__}: {e}. Saving partial state...", file=sys.stderr)
    finally:
        if new_count > 0 or existing:
            save_state(all_results)
            write_csv_per_q(all_results, CSV_PER_QUESTION)
            agg = aggregate_all(all_results)
            write_csv_summary(agg, CSV_SUMMARY)
            print_summary(all_results, agg)

            total_done = len(all_results)
            remaining = len(questions) - total_done
            print()
            print(f"[OK] State JSON   : {JSON_PATH}")
            print(f"[OK] Per-Q CSV    : {CSV_PER_QUESTION}")
            print(f"[OK] Summary CSV  : {CSV_SUMMARY}")
            print(f"Progress: {total_done}/{len(questions)} questions evaluated  "
                  f"(remaining: {remaining})")
            if remaining > 0:
                print(f"To continue: re-run this script "
                      f"(or adjust MAX_NEW_QUESTIONS_PER_RUN).")
            if budget_hit:
                print(f"[INFO] Stopped at per-run budget cap.")
        else:
            print("[INFO] No new questions evaluated; nothing to save.")


def _score(s) -> str:
    if s is None:
        return "  —  "
    try:
        return f"{float(s):.2f}"
    except (TypeError, ValueError):
        return "  ?  "


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass
    main()
