"""
benchmark_latency_cost.py — Production-Faithful Edition
========================================================

Latency + Cost per Query benchmark for the Claude-based legal QA pipeline.
This edition exercises the EXACT production code path by invoking
`src.rag.pipeline.ask_legal_question` and intercepting its internal
`_call_claude` helper via a monkey-patch.

Why monkey-patch instead of rebuilding the prompt manually?
----------------------------------------------------------
The production pipeline assembles a personalised system prompt from
`system_prompt_general.py` + shared modules + `_build_user_info` logic.
Re-implementing that assembly outside the pipeline risks subtle mismatches
in input_tokens / latency / cost — undermining the benchmark's defensibility.
By replacing only the final `_call_claude` function (in memory, at runtime),
every other step — retrieval, sorting, formatting, prompt assembly,
user_info handling — runs exactly as in production.

Budget-Safe Configuration
-------------------------
N_WARMUP = 0       : Cold-start bias is mitigated by aggregating across
                     9 questions x 2 measured runs = 18 samples. Documented
                     as a Limitation due to API credit constraints.
N_RUNS   = 2       : 2 measured runs per question = 18 total calls.
BUDGET_CAP_USD = 0.90 : Hard stop. Saves partial results if approached.

Methodology Notes for Thesis
----------------------------
- Generation latency: captured inside the patched `_call_claude` between
  `time.perf_counter()` pre/post `client.messages.create(...)`.
- Retrieval latency: derived as (total_latency - generation_latency); this
  captures everything in `ask_legal_question` except the final Claude call
  (retrieval, sorting, formatting, prompt assembly).
- Input/output tokens: extracted from `response.usage` (authoritative).
- Embedding cost: estimated (text-embedding-3-small at $0.02 per 1M tokens
  is negligible -- well under 0.05% of total).

Outputs
-------
    outputs/latency_cost_per_run.csv    : one row per (question, run)
    outputs/latency_cost_summary.csv    : aggregated single-row summary
    outputs/latency_cost_metrics.json   : full dump
    Console: formatted summary table + per-question progress

Pricing (verified 2026-05-17)
-----------------------------
Claude Sonnet 4 (claude-sonnet-4-20250514, deprecated but operational):
    $3.00 / 1M input tokens, $15.00 / 1M output tokens.
text-embedding-3-small: $0.02 / 1M tokens (input only).

Change Control
--------------
No source files modified on disk. The monkey-patch lives only in this
process's memory and is restored on `main()` exit.

Author : Shaima -- Master's thesis project (Labor-Chatbot)
Date   : 2026-05-17
Python : 3.12 (standard library + anthropic SDK only)
"""

from __future__ import annotations

import csv
import json
import statistics
import sys
import time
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
from src.config import CLAUDE_MODEL                  # noqa: E402
import src.rag.pipeline as _pipe                     # noqa: E402
from src.rag.pipeline import ask_legal_question      # noqa: E402

from anthropic import Anthropic                      # noqa: E402


# ============================================================
# Configuration
# ============================================================
GOLDEN_SET_PATH: Path = Path(r"C:\labor-chatbot\golden_baseline_2026-05-16_v2.0.json")
OUTPUT_DIR:      Path = Path(r"C:\labor-chatbot\src\evaluation\outputs")

CSV_PER_RUN_PATH: Path = OUTPUT_DIR / "latency_cost_per_run.csv"
CSV_SUMMARY_PATH: Path = OUTPUT_DIR / "latency_cost_summary.csv"
JSON_PATH:        Path = OUTPUT_DIR / "latency_cost_metrics.json"

N_WARMUP: int = 0   # Skipped to fit $1 budget
N_RUNS:   int = 2   # 9 questions x 2 = 18 measured calls

BUDGET_CAP_USD: float = 0.90  # Hard stop before approaching $1 credit limit

# Pricing verified 2026-05-17 (USD per 1,000,000 tokens)
PRICE_CLAUDE_INPUT_PER_1M:    float = 3.00
PRICE_CLAUDE_OUTPUT_PER_1M:   float = 15.00
PRICE_EMBEDDING_INPUT_PER_1M: float = 0.02

MAX_OUTPUT_TOKENS: int = 2000
TEMPERATURE:       float = 0.3


# ============================================================
# Monkey-patch infrastructure
# ============================================================
_call_log: list[dict] = []
_original_call_claude = _pipe._call_claude  # save original for restore

# Dedicated Anthropic client for the benchmark.
# Decouples us from how pipeline.py instantiates its client.
_bench_client = Anthropic()


def _instrumented_call_claude(system: str, question: str) -> str:
    """
    Drop-in replacement for src.rag.pipeline._call_claude.

    Same signature, same parameters, same return value.
    Side effect: appends to _call_log with timing and usage.
    """
    t0 = time.perf_counter()
    resp = _bench_client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=MAX_OUTPUT_TOKENS,
        temperature=TEMPERATURE,
        system=system,
        messages=[{"role": "user", "content": question}],
    )
    t1 = time.perf_counter()
    _call_log.append({
        "input_tokens":          resp.usage.input_tokens,
        "output_tokens":         resp.usage.output_tokens,
        "generation_latency_ms": (t1 - t0) * 1000.0,
        "system_chars":          len(system),
        "question_chars":        len(question),
    })
    return resp.content[0].text


def install_patch() -> None:
    _pipe._call_claude = _instrumented_call_claude


def restore_patch() -> None:
    _pipe._call_claude = _original_call_claude


# ============================================================
# Golden Set helpers
# ============================================================
def load_golden_set(path: Path) -> list[dict]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        questions = (data.get("questions")
                     or data.get("items")
                     or data.get("entries")
                     or data.get("results"))
        if questions is None:
            raise ValueError(f"Could not find a question array in {path.name}. "
                             f"Top-level keys: {list(data.keys())}")
    elif isinstance(data, list):
        questions = data
    else:
        raise ValueError(f"Unexpected Golden Set structure: {type(data).__name__}")
    if not questions:
        raise ValueError(f"Golden Set is empty: {path}")
    return questions


def extract_question_text(obj: dict) -> str:
    for key in ("question", "text", "q", "query", "prompt"):
        v = obj.get(key)
        if isinstance(v, str) and v.strip():
            return v.strip()
    raise ValueError(f"No question text field found in entry: {list(obj.keys())}")


def extract_user_info(obj: dict) -> Optional[dict]:
    """
    Returns the user_info dict if present, otherwise None.
    Production `ask_legal_question` handles None internally via
    `_build_user_info`, so we forward None when nothing is available.
    """
    nested = obj.get("user_info")
    if isinstance(nested, dict) and nested:
        return nested
    candidate_keys = ("gender", "role", "nationality", "sector",
                      "contract_type", "service_duration")
    flat = {k: obj[k] for k in candidate_keys if k in obj}
    return flat if flat else None


# ============================================================
# Cost helpers
# ============================================================
def estimate_embedding_tokens(text: str) -> int:
    """Rough estimate for text-embedding-3-small (~3 chars per token)."""
    return max(1, len(text) // 3)


def compute_costs(input_tokens: int, output_tokens: int, embedding_tokens: int) -> dict:
    gen = (input_tokens  * PRICE_CLAUDE_INPUT_PER_1M
         + output_tokens * PRICE_CLAUDE_OUTPUT_PER_1M) / 1_000_000.0
    ret = embedding_tokens * PRICE_EMBEDDING_INPUT_PER_1M / 1_000_000.0
    return {
        "generation_cost_usd": gen,
        "retrieval_cost_usd":  ret,
        "total_cost_usd":      gen + ret,
    }


# ============================================================
# Per-Question Benchmark
# ============================================================
def benchmark_one_question(q_idx: int, q_obj: dict, n_runs: int) -> dict:
    """
    Invokes production `ask_legal_question` n_runs times.
    Generation metrics captured by the active monkey-patch.
    Retrieval latency = total - generation.
    """
    question = extract_question_text(q_obj)
    user_info = extract_user_info(q_obj)

    runs: list[dict] = []
    for r in range(n_runs):
        before = len(_call_log)

        t0 = time.perf_counter()
        try:
            result: dict[str, Any] = ask_legal_question(question, user_info)
        except Exception as e:
            print(f"  [ERR] Q{q_idx} run {r+1}/{n_runs} failed: {e}", file=sys.stderr)
            runs.append({"run_idx": r, "error": str(e)})
            continue
        t1 = time.perf_counter()

        total_latency_ms = (t1 - t0) * 1000.0
        new_entries = _call_log[before:]

        if not new_entries:
            runs.append({"run_idx": r, "error": "no _call_claude invocation captured"})
            continue

        captured = new_entries[-1]
        gen_lat = captured["generation_latency_ms"]
        ret_lat = max(0.0, total_latency_ms - gen_lat)

        embed_tokens = estimate_embedding_tokens(question)
        costs = compute_costs(
            captured["input_tokens"],
            captured["output_tokens"],
            embed_tokens,
        )

        runs.append({
            "run_idx":               r,
            "retrieval_latency_ms":  ret_lat,
            "generation_latency_ms": gen_lat,
            "total_latency_ms":      total_latency_ms,
            "input_tokens":          captured["input_tokens"],
            "output_tokens":         captured["output_tokens"],
            "embedding_tokens":      embed_tokens,
            "system_chars":          captured["system_chars"],
            "num_sources":           int(result.get("num_sources", 0)) if isinstance(result, dict) else 0,
            **costs,
        })

    return {
        "q_idx":            q_idx,
        "question_preview": (question[:80] + "...") if len(question) > 80 else question,
        "runs":             runs,
    }


# ============================================================
# Aggregation
# ============================================================
def _stats(values: list[float]) -> dict:
    valid = [v for v in values if isinstance(v, (int, float))]
    n = len(valid)
    if n == 0:
        return {"mean": 0.0, "median": 0.0, "p90": 0.0, "p95": 0.0, "max": 0.0, "n": 0}
    s = sorted(valid)
    return {
        "mean":   statistics.mean(valid),
        "median": statistics.median(valid),
        "p90":    s[min(n - 1, int(round(0.90 * (n - 1))))],
        "p95":    s[min(n - 1, int(round(0.95 * (n - 1))))],
        "max":    s[-1],
        "n":      n,
    }


def aggregate(per_question: list[dict]) -> dict:
    all_runs = [r for q in per_question for r in q.get("runs", []) if "error" not in r]
    return {
        "n_questions":             len(per_question),
        "n_runs_total":            len(all_runs),
        "model":                   CLAUDE_MODEL,
        "retrieval_latency_ms":    _stats([r["retrieval_latency_ms"]  for r in all_runs]),
        "generation_latency_ms":   _stats([r["generation_latency_ms"] for r in all_runs]),
        "total_latency_ms":        _stats([r["total_latency_ms"]      for r in all_runs]),
        "cost_per_query_usd":      _stats([r["total_cost_usd"]        for r in all_runs]),
        "input_tokens_per_query":  _stats([r["input_tokens"]          for r in all_runs]),
        "output_tokens_per_query": _stats([r["output_tokens"]         for r in all_runs]),
        "system_chars_per_call":   _stats([r["system_chars"]          for r in all_runs]),
        "totals": {
            "total_input_tokens":        sum(r["input_tokens"]         for r in all_runs),
            "total_output_tokens":       sum(r["output_tokens"]        for r in all_runs),
            "total_embedding_tokens":    sum(r["embedding_tokens"]     for r in all_runs),
            "total_generation_cost_usd": sum(r["generation_cost_usd"]  for r in all_runs),
            "total_retrieval_cost_usd":  sum(r["retrieval_cost_usd"]   for r in all_runs),
            "total_cost_usd":            sum(r["total_cost_usd"]       for r in all_runs),
        },
        "config": {
            "edition":                       "production-faithful (monkey-patch)",
            "n_warmup_per_question":         N_WARMUP,
            "n_runs_per_question":           N_RUNS,
            "budget_cap_usd":                BUDGET_CAP_USD,
            "max_output_tokens":             MAX_OUTPUT_TOKENS,
            "temperature":                   TEMPERATURE,
            "price_claude_input_per_1M":     PRICE_CLAUDE_INPUT_PER_1M,
            "price_claude_output_per_1M":    PRICE_CLAUDE_OUTPUT_PER_1M,
            "price_embedding_input_per_1M":  PRICE_EMBEDDING_INPUT_PER_1M,
        },
    }


# ============================================================
# Output
# ============================================================
PER_RUN_COLUMNS = [
    "q_idx", "run_idx", "question_preview", "num_sources", "system_chars",
    "retrieval_latency_ms", "generation_latency_ms", "total_latency_ms",
    "input_tokens", "output_tokens", "embedding_tokens",
    "generation_cost_usd", "retrieval_cost_usd", "total_cost_usd",
]


def _fmt(v):
    if isinstance(v, float):
        return f"{v:.4f}"
    return v


def write_csv_per_run(per_question: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=PER_RUN_COLUMNS, extrasaction="ignore")
        w.writeheader()
        for q in per_question:
            for r in q.get("runs", []):
                if "error" in r:
                    continue
                row = {
                    "q_idx":            q["q_idx"],
                    "question_preview": q["question_preview"],
                    **r,
                }
                w.writerow({k: _fmt(row.get(k)) for k in PER_RUN_COLUMNS})


SUMMARY_COLUMNS = ["metric", "mean", "median", "p90", "p95", "max", "n"]


def write_csv_summary(agg: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for metric in ("retrieval_latency_ms", "generation_latency_ms",
                   "total_latency_ms", "cost_per_query_usd",
                   "input_tokens_per_query", "output_tokens_per_query",
                   "system_chars_per_call"):
        s = agg[metric]
        rows.append({
            "metric": metric,
            "mean":   _fmt(s["mean"]),
            "median": _fmt(s["median"]),
            "p90":    _fmt(s["p90"]),
            "p95":    _fmt(s["p95"]),
            "max":    _fmt(s["max"]),
            "n":      s["n"],
        })
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SUMMARY_COLUMNS)
        w.writeheader()
        for row in rows:
            w.writerow(row)


def write_json(per_question: list[dict], agg: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"aggregate": agg, "per_question": per_question}, f,
                  ensure_ascii=False, indent=2)


def print_summary(agg: dict) -> None:
    print()
    print("=" * 96)
    print(f"Latency + Cost per Query -- Claude only (production-faithful)")
    print(f"Model: {agg['model']}")
    print(f"Questions: {agg['n_questions']}  |  Measured runs: {agg['n_runs_total']}  "
          f"|  Warmups: {agg['config']['n_warmup_per_question']}/question")
    print("=" * 96)
    print(f"{'Metric':<28}{'Mean':>12}{'Median':>12}{'P90':>12}{'P95':>12}{'Max':>12}")
    print("-" * 96)

    def _row(label, s, fmt="{:>11.1f}"):
        print(f"{label:<28}"
              f"{fmt.format(s['mean']):>12}"
              f"{fmt.format(s['median']):>12}"
              f"{fmt.format(s['p90']):>12}"
              f"{fmt.format(s['p95']):>12}"
              f"{fmt.format(s['max']):>12}")

    _row("retrieval_latency_ms",   agg["retrieval_latency_ms"])
    _row("generation_latency_ms",  agg["generation_latency_ms"])
    _row("total_latency_ms",       agg["total_latency_ms"])
    _row("cost_per_query_usd",     agg["cost_per_query_usd"], fmt="{:>11.5f}")
    _row("input_tokens_per_query", agg["input_tokens_per_query"],  fmt="{:>11.0f}")
    _row("output_tokens_per_query",agg["output_tokens_per_query"], fmt="{:>11.0f}")
    _row("system_chars_per_call",  agg["system_chars_per_call"],   fmt="{:>11.0f}")
    print("=" * 96)
    t = agg["totals"]
    print(f"Totals  |  input_tokens={t['total_input_tokens']:,}  "
          f"output_tokens={t['total_output_tokens']:,}  "
          f"embedding_tokens={t['total_embedding_tokens']:,}")
    print(f"        |  generation_cost=${t['total_generation_cost_usd']:.4f}  "
          f"retrieval_cost=${t['total_retrieval_cost_usd']:.4f}  "
          f"total_cost=${t['total_cost_usd']:.4f}")


# ============================================================
# Main with budget cap + partial-save guarantee
# ============================================================
def _save_all(per_question: list[dict]) -> None:
    if not per_question:
        print("[INFO] No data to save.")
        return
    agg = aggregate(per_question)
    write_csv_per_run(per_question, CSV_PER_RUN_PATH)
    write_csv_summary(agg, CSV_SUMMARY_PATH)
    write_json(per_question, agg, JSON_PATH)
    print_summary(agg)
    print()
    print(f"[OK] Per-run CSV: {CSV_PER_RUN_PATH}")
    print(f"[OK] Summary CSV: {CSV_SUMMARY_PATH}")
    print(f"[OK] Full JSON  : {JSON_PATH}")


def main() -> None:
    print(f"Edition    : production-faithful (monkey-patch on _call_claude)")
    print(f"Golden Set : {GOLDEN_SET_PATH}")
    print(f"Model      : {CLAUDE_MODEL}")
    print(f"Config     : {N_WARMUP} warmup + {N_RUNS} measured per question  "
          f"|  Budget cap: ${BUDGET_CAP_USD:.2f}")

    questions = load_golden_set(GOLDEN_SET_PATH)
    print(f"Loaded {len(questions)} questions.")
    expected_calls = len(questions) * (N_WARMUP + N_RUNS)
    print(f"Expected total API calls: {expected_calls}")
    print()

    install_patch()
    per_question: list[dict] = []
    running_cost = 0.0
    budget_hit = False

    try:
        for i, q in enumerate(questions, start=1):
            print(f"  [{i}/{len(questions)}] running...", end="", flush=True)
            rec = benchmark_one_question(i, q, N_RUNS)
            per_question.append(rec)

            ok_runs = [r for r in rec["runs"] if "error" not in r]
            this_q_cost = sum(r["total_cost_usd"] for r in ok_runs)
            running_cost += this_q_cost

            print(f" {len(ok_runs)}/{N_RUNS} runs ok  "
                  f"|  this_q=${this_q_cost:.4f}  running=${running_cost:.4f}")

            # ---- After first question: project total cost ----
            if i == 1 and ok_runs:
                avg_per_call = this_q_cost / len(ok_runs)
                projected_total = avg_per_call * expected_calls
                print(f"       -> first-call avg = ${avg_per_call:.4f}  "
                      f"=> projected total ~= ${projected_total:.2f}")
                if projected_total > BUDGET_CAP_USD:
                    print(f"       [WARN] Projected total exceeds budget cap "
                          f"(${BUDGET_CAP_USD:.2f}). Proceeding with caution.")

            # ---- Hard budget cap ----
            if running_cost >= BUDGET_CAP_USD:
                print(f"\n[BUDGET] Hard cap ${BUDGET_CAP_USD:.2f} reached "
                      f"(running=${running_cost:.4f}). Stopping early.")
                budget_hit = True
                break

    except KeyboardInterrupt:
        print("\n[INFO] Interrupted by user. Saving partial results...")
    except Exception as e:
        print(f"\n[ERROR] {type(e).__name__}: {e}. Saving partial results...", file=sys.stderr)
    finally:
        restore_patch()
        _save_all(per_question)
        if budget_hit:
            print(f"\n[INFO] Run stopped at budget cap. "
                  f"Completed {len(per_question)}/{len(questions)} questions.")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass
    main()
