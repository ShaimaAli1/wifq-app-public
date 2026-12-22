<div align="center">

<img src="src/ui/assets/logo.png" alt="Wifq logo" width="190">

<h1>وِفق · Wifq</h1>

<h3>Statute-grounded Arabic legal AI for Saudi Labor Law</h3>

<p>Legal question answering &nbsp;·&nbsp; Clause-level contract compliance &nbsp;·&nbsp; Principled abstention</p>

<p>
  <a href="https://wifq-app.streamlit.app"><img src="https://img.shields.io/badge/%E2%96%B6%20Live%20Demo-Try%20Wifq-E69A1B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Live demo"></a>
  <img src="https://img.shields.io/badge/Python-3.x-1B6B2F?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Streamlit-App-1B6B2F?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit">
  <img src="https://img.shields.io/badge/RAG-Arabic%20NLP-B5A55A?style=for-the-badge" alt="RAG and Arabic NLP">
</p>

<p>
  <img src="https://img.shields.io/badge/Golden%20Set-9%2F9%20passed-1B6B2F?style=flat-square" alt="Golden set 9/9">
  <img src="https://img.shields.io/badge/Expert%20Review-0%20incorrect%20of%2045-1B6B2F?style=flat-square" alt="Expert review: 0 incorrect of 45">
  <img src="https://img.shields.io/badge/Reproducibility-65%2F65%20byte--identical-B5A55A?style=flat-square" alt="Reproducibility 65/65">
  <img src="https://img.shields.io/badge/Faithfulness-0.81-B5A55A?style=flat-square" alt="Faithfulness 0.81">
  <img src="https://img.shields.io/badge/Latency-17.5%20s-E69A1B?style=flat-square" alt="Latency 17.5 s">
  <img src="https://img.shields.io/badge/Cost-%240.032%20per%20query-E69A1B?style=flat-square" alt="Cost $0.032 per query">
</p>

<p>
  <a href="#features"><b>Features</b></a> &nbsp;·&nbsp;
  <a href="#try-it"><b>Try it</b></a> &nbsp;·&nbsp;
  <a href="#architecture"><b>Architecture</b></a> &nbsp;·&nbsp;
  <a href="#results"><b>Results</b></a> &nbsp;·&nbsp;
  <a href="#run-locally"><b>Run locally</b></a> &nbsp;·&nbsp;
  <a href="#author"><b>Author</b></a>
</p>

<h3><a href="https://wifq-app.streamlit.app">🚀 Open the platform · جرّب المنصة الآن</a></h3>

<img src="docs/images/evaluation-at-a-glance.png" alt="Evaluation at a glance: golden set 9/9, 0 incorrect expert verdicts, 100% reproducibility, 241 clauses extracted, faithfulness 0.81, 17.5 s per query, best model Claude Sonnet 4" width="820">

</div>

---

## ✨ What is Wifq?

**Wifq** is an Arabic legal information platform for the **Saudi Labor Law**. It combines retrieval-augmented generation (RAG) with a three-layer compliance engine to do two things:

- **Answer labor-law questions** with answers grounded in, and cited to, the actual articles of the Law, its Executive Regulations, and the ministerial appendices.
- **Check employment contracts clause by clause** and flag provisions that fall below the legal minimum.

When the knowledge base cannot support an answer, Wifq **refuses instead of guessing**.

<div dir="rtl">

**وِفق** منصّة عربية للمعلومات القانونية في **نظام العمل السعودي**. تجمع بين التوليد المعزَّز بالاسترجاع (RAG) ومحرّك امتثال من ثلاث طبقات لتحقيق أمرين: الإجابة عن أسئلة نظام العمل **بإسناد صريح إلى مواد النظام ولائحته التنفيذية وملاحقه**، وفحص **عقود العمل بندًا بندًا** لكشف ما يقلّ عن الحدّ النظامي. وحين لا يكفي السند تمتنع المنصة عن الإجابة بدل أن تخمّن.

</div>

---

<a id="features"></a>

## 🧩 Features

<table>
  <tr>
    <td align="center" width="33%">💬<br><b>Statute-grounded Q&amp;A</b><br><sub>إجابات مستندة إلى مواد النظام مع إسناد للمصدر</sub></td>
    <td align="center" width="33%">📄<br><b>Contract analysis</b><br><sub>ارفع عقدك ليُقسَّم ويُحلَّل بندًا بندًا</sub></td>
    <td align="center" width="33%">⚖️<br><b>Three-layer compliance</b><br><sub>تحقّق حتمي + مواءمة دلالية + استدلال لغوي</sub></td>
  </tr>
  <tr>
    <td align="center">📚<br><b>Source hierarchy</b><br><sub>نظام العمل ثم اللائحة ثم الملاحق</sub></td>
    <td align="center">🛡️<br><b>Principled abstention</b><br><sub>الامتناع عن الإجابة بدل الاختلاق</sub></td>
    <td align="center">🧮<br><b>End-of-service calculator</b><br><sub>حاسبة مكافأة نهاية الخدمة</sub></td>
  </tr>
</table>

---

<a id="try-it"></a>

## 🚀 Try it in 3 steps

1. 🌐 Open **[wifq-app.streamlit.app](https://wifq-app.streamlit.app)**
2. 🎛️ Choose a mode: **ask a legal question** or **analyze a contract**
3. 📎 Ask, or **upload your contract** and get a clause-by-clause review

<div dir="rtl">

1. 🌐 افتح رابط المنصة
2. 🎛️ اختر الوضع: سؤال قانوني أو تحليل عقد
3. 📎 اسأل، أو ارفع عقدك واحصل على مراجعة للبنود

</div>

> ⏱️ The public demo applies a fair-use daily limit so everyone can try it.

---

<a id="architecture"></a>

## 🧠 Architecture

<table>
  <tr>
    <td width="36%" align="center">
      <img src="docs/images/architecture.png" alt="Six-layer RAG pipeline: data, context enrichment, query expansion, retrieval, source-hierarchy ranking, generation" width="290">
    </td>
    <td>

**Six-layer RAG pipeline**

1. **Data** — 530 structured legal segments
2. **Context enrichment** — enriches the query before search
3. **Query expansion** — LLM variants and legal aliases
4. **Retrieval** — semantic (vector) and lexical (inverted index) search, fused
5. **Source-hierarchy ranking** — Labor Law › Regulations › Appendices
6. **Generation** — a cited legal response

Contracts take a second path: **segmentation → clause-to-article linking → three-layer compliance → unified report** (see below).

</td>
  </tr>
</table>

<details>
<summary><b>📥 Data extraction — from PDF to a structured knowledge base</b></summary>

<br>

<p align="center"><img src="docs/images/data-extraction.png" alt="Data extraction pipeline: PDF input, AI-Fahem OCR, character-level verification, manual correction, structured JSONL knowledge base" width="780"></p>

Legal PDFs are processed with AI-Fahem OCR, checked character by character against a reference text (producing a discrepancy report), then manually corrected before they become the structured JSONL knowledge base (`all_chunks.jsonl`).

</details>

<details>
<summary><b>🗂️ Knowledge base — 530 hierarchical, annotated chunks</b></summary>

<br>

<p align="center"><img src="docs/images/knowledge-base.png" alt="Knowledge base composition: Saudi Labor Law, Executive Regulations, Ministerial Appendices, sub-chunks" width="780"></p>

| Source | Chunks |
|:--|--:|
| Saudi Labor Law (245 articles + 4 *mukarrar* provisions) | 249 |
| Executive Regulations (37 articles + 5 *mukarrar* provisions) | 42 |
| Ministerial Appendices (including 4 contract templates) | 223 |
| Sub-chunks (long articles partitioned across tiers) | 16 |
| **Total** | **530** |

Each chunk carries five groups of metadata:

<p align="center"><img src="docs/images/metadata-schema.png" alt="Metadata schema: core identification, structural hierarchy, cross-reference and linking, search optimization, amendment tracking" width="640"></p>

</details>

<details>
<summary><b>🔎 Hybrid retrieval — semantic + lexical, fused and filtered</b></summary>

<br>

<p align="center"><img src="docs/images/hybrid-retrieval.png" alt="Hybrid retrieval: query expansion, semantic and lexical search, score fusion, strong-confidence filter, ranked evidence set" width="480"></p>

- **Semantic search:** cosine similarity over dense embeddings, threshold 0.3, up to 8 segments per query variant.
- **Lexical search:** full-text `tsvector` with a GIN inverted index, for exact terminology and proper nouns.
- **Score fusion:** +0.1 confidence boost when both agree (capped at 1.0); a 0.45 baseline for lexical-only matches.
- **Strong-confidence filter:** threshold 0.35, with a graceful fallback to the ranked set.

</details>

<details>
<summary><b>📄 Contract analysis pipeline</b></summary>

<br>

<p align="center"><img src="docs/images/contract-analysis.png" alt="Contract analysis pipeline: clause segmentation, clause-to-article linking, three-layer compliance verification, unified report" width="640"></p>

</details>

<details>
<summary><b>⚖️ Three-layer hybrid compliance — deterministic first, language model last</b></summary>

<br>

<p align="center"><img src="docs/images/three-layer-compliance.png" alt="Three-layer compliance: deterministic verification, semantic alignment, LLM-based reasoning, unified compliance report" width="600"></p>

- **Layer 1 — Deterministic:** numeric comparison against legislatively grounded thresholds. Verdicts: `COMPLIANT`, `NON_COMPLIANT`, `UNVERIFIABLE`.
- **Layer 2 — Semantic alignment:** dense retrieval of statutorily aligned articles; bridges the deterministic and generative regimes.
- **Layer 3 — LLM reasoning:** synthesis under non-assistive constraints, with an anti-overclaiming guard enforced via the prompt.
- **Coverage:** 27 thresholds across 15 articles. Clauses Layer 1 cannot verify are marked `UNVERIFIABLE` and handed down to Layer 2 (graded degradation).

</details>

---

<a id="results"></a>

## 📊 Results

### Golden-set evaluation

9 questions (6 binary tests and 3 complex scenarios) testing article retrieval, source hierarchy, personalization, numerical fidelity, and principled refusal.

| Metric | Result |
|:--|:--|
| Pass rate | **100%** (9/9) |
| Binary tests | **6 / 6** |
| Complex scenarios | **79.5%** · **84.2%** · **95.3%** |

### Expert legal validation

Five independent legal experts rated all 9 responses on a three-point scale.

| Expert | Correct | Partially correct | Incorrect |
|:--|:-:|:-:|:-:|
| Expert 1 | 5 | 4 | 0 |
| Expert 2 | 6 | 3 | 0 |
| Expert 3 | 9 | 0 | 0 |
| Expert 4 | 9 | 0 | 0 |
| Expert 5 | 5 | 4 | 0 |
| **Total (45 verdicts)** | **34 (75.6%)** | **11 (24.4%)** | **0 (0%)** |

Zero responses were judged incorrect, and four responses (Q1, Q2, Q5, Q6) were rated correct by all five experts.

### Which model generates the answers?

Identical retrieval for every model, so the generation model is the only variable.

| Model | Score (0–10) | |
|:--|:-:|:--|
| **Claude Sonnet 4** ✅ | **9.0** | `█████████░` |
| GPT-4o | 8.5 | `████████▌░` |
| Gemini 2.5 Flash | 5.7 | `██████░░░░` |

Claude Sonnet 4 was selected for production. GPT-4o and Gemini underperformed on numerical reasoning and on respecting the source hierarchy.

### Real-world contract compliance

| Measure | Value |
|:--|:--|
| Contracts | 9 Qiwa contracts |
| Clauses | 241 extracted · 147 evaluated |
| Compliant clauses | **79** (53.7%) |
| Violations detected | **2** |
| External validation | 13 contracts run through Wifq |

| Article | Violation detected |
|:--|:--|
| Article 151 | Maternity leave below the legal minimum (10 vs. 12 weeks) |
| Article 75 | Notice period below the legal minimum (30 vs. 60 days) |

### Reproducibility, quality, and cost

| Category | Measurement |
|:--|:--|
| 🔁 Determinism | SHA-256 byte-identical outputs · **65 / 65** tests passed (100%) |
| 🛡️ Abstention | **44.9%** abstention rate: principled refusal, no fabrication |
| ✅ Quality (RAGAS) | Faithfulness **0.81** (median 1.00) · Precision 0.40 · Recall 0.67 |
| ⚡ Latency | **17.5 s** mean · P95 20.1 s |
| 💰 Cost | **$0.032** per query (≈ 0.12 SAR) |

Raw outputs are reproducible from [`src/evaluation/outputs`](src/evaluation/outputs).

### Known limitations

- **Bounded compliance coverage:** Layer 1 covers 27 thresholds across 15 articles only.
- **No gold-standard verdict corpus:** full precision, recall, and F1 for contract compliance are not available.
- **Retrieval noise:** context precision is 0.40, because adjacent chunks are included.
- **Small evaluation scale:** 9 Qiwa contracts, so results are not statistically generalizable.
- **Commercial-model dependency:** cost and API risk; no open-source Arabic alternative was tested.

---

## 🛠️ Tech stack

| Layer | Choice |
|:--|:--|
| Language & UI | ![Python](https://img.shields.io/badge/Python-1B6B2F?style=flat-square&logo=python&logoColor=white) ![Streamlit](https://img.shields.io/badge/Streamlit-1B6B2F?style=flat-square&logo=streamlit&logoColor=white) |
| Retrieval | Hybrid semantic + lexical (`tsvector` / GIN), hierarchy-aware ranking |
| Generation | Claude Sonnet 4, chosen after a three-model comparison |
| Compliance | Deterministic thresholds + semantic alignment + LLM reasoning |
| Evaluation | RAGAS, golden set, expert review, SHA-256 reproducibility checks |

---

## 🗂️ Project structure

```text
src/
├── calc/                        End-of-service calculator
├── evaluation/                  RAGAS, abstention, latency and cost (outputs/ included)
├── prompts/                     System prompts
├── rag/                         Retrieval and generation pipelines
└── ui/                          Streamlit app, screens, components
all_chunks.jsonl                 Article-level knowledge base (530 chunks)
compliance_verifier.py           Compliance verification
clause_segmentation_pdf.py       Contract clause segmentation
clause_rag_linker.py             Clause-to-article linking
golden_set_runner.py             Golden-set evaluation
reproducibility_check.py         Reproducibility check
docs/images/                     Figures used in this README
```

---

<a id="run-locally"></a>
## ⚙️ Run locally
Wifq runs on a **Supabase** project and your own API keys. Set up the knowledge base once, then start the app.
**1. Install**
```bash
git clone https://github.com/ShaimaAli1/wifq-app-public.git
cd wifq-app-public
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```
**2. Add your keys**
Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill in your own values. The one-time upload scripts read the same names from a `.env` file. Neither file is ever committed.
**3. Build the knowledge base (once)**
1. Create the tables in the Supabase SQL editor using [`schema_reconstructed.sql`](schema_reconstructed.sql). It was reconstructed from the code rather than exported from the live database, so review it before use.
2. Run `python upload_v2.py`. It embeds the legal chunks from `all_chunks.jsonl` using OpenAI embeddings, and inserts them into the `law_chunks` table.
3. Compliance thresholds (27 across 15 articles) are published in [`db/thresholds_export.json`](db/thresholds_export.json). `scripts/migration/insert_thresholds_batch.py <file.json>` inserts a reviewed batch of thresholds; its header documents the usage.
**4. Start the app**
```bash
streamlit run src/ui/app.py
```
---<a id="author"></a>

## 👩‍💻 Author

<table>
  <tr>
    <td>

**Shaima Ali** · [@ShaimaAli1](https://github.com/ShaimaAli1)

The complete implementation of the platform was carried out by Shaima.

</td>
  </tr>
</table>

---

## ⚖️ Disclaimer

Wifq provides general informational guidance and is **not** a substitute for professional legal advice.

<div dir="rtl">

المنصة للإرشاد العام ولا تُغني عن استشارة قانونية متخصصة.

</div>

---

## 📄 Citation

Developed as a research project at the Faculty of Computing and Information, Al-Baha University, supervised by Dr. Abdulkareem Alzahrani:

*Automated Arabic Legal Information: An NLP- and LLM-based Platform for Saudi Labor Law and Contract Analysis.*

<div align="center">

**وِفق** · Built with 💚 for fairer workplaces

</div>
