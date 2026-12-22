<div align="center">

<img src="src/ui/assets/logo.png" alt="Wifq logo" width="200">

<h1>وِفق · Wifq</h1>

<h3>Arabic Legal AI for Saudi Labor Law &amp; Contract Analysis</h3>

<p>
  <a href="https://wifq-app.streamlit.app"><img src="https://img.shields.io/badge/%E2%96%B6%20Live%20Demo-Try%20Wifq-E69A1B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Live Demo"></a>
  <img src="https://img.shields.io/badge/Python-3.x-1B6B2F?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Streamlit-App-1B6B2F?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit">
  <img src="https://img.shields.io/badge/RAG-Arabic%20NLP-B5A55A?style=for-the-badge" alt="RAG">
</p>

<h3><a href="https://wifq-app.streamlit.app">🚀 Try it now · جرّب المنصة الآن</a></h3>

</div>

---

## ✨ What is Wifq?

**Wifq** is an Arabic legal assistant built on Retrieval-Augmented Generation (RAG) and Large Language Models (LLMs). It answers questions grounded in the **Saudi Labor Law**, its **Implementing Regulations**, and annexes, and it analyzes employment contracts clause by clause.

<div dir="rtl">

**وِفق** منصّة عربية تعتمد على توليد معزَّز بالاسترجاع (RAG) ونماذج لغوية كبيرة (LLMs) للإجابة عن أسئلة **نظام العمل السعودي** ولائحته التنفيذية وملاحقه بالاستناد إلى مواده، وتحليل **عقود العمل** بندًا بندًا.

</div>

---

## 🧩 Features

<table>
  <tr>
    <td align="center" width="33%">💬<br><b>Legal Q&amp;A</b><br><sub>أسئلة وأجوبة قانونية مستندة إلى مواد النظام</sub></td>
    <td align="center" width="33%">📄<br><b>Contract Analysis</b><br><sub>ارفع عقدك وحلّله بندًا بندًا</sub></td>
    <td align="center" width="33%">✅<br><b>Compliance Verdicts</b><br><sub>أحكام توافق لكل بند مع النظام</sub></td>
  </tr>
  <tr>
    <td align="center">🧮<br><b>End-of-Service Calculator</b><br><sub>حاسبة مكافأة نهاية الخدمة</sub></td>
    <td align="center">📚<br><b>Grounded Citations</b><br><sub>إسناد الإجابات إلى المواد النظامية</sub></td>
    <td align="center">🛡️<br><b>Abstention Awareness</b><br><sub>الامتناع عن الإجابة عند غياب السند</sub></td>
  </tr>
</table>

---

## 🚀 Try it in 3 steps

1. 🌐 Open **[wifq-app.streamlit.app](https://wifq-app.streamlit.app)**
2. 🎛️ Choose a mode: **ask a legal question** or **analyze a contract**
3. 📎 Ask, or **upload your contract** and get a clause-by-clause review

<div dir="rtl">

١. 🌐 افتح رابط المنصة · ٢. 🎛️ اختر الوضع: سؤال قانوني أو تحليل عقد · ٣. 📎 اسأل أو ارفع عقدك واحصل على مراجعة للبنود

</div>

> ⏱️ The public demo applies a fair-use daily limit so everyone can try it.

---

## 🧠 How it works

```mermaid
flowchart LR
    A([Question or Contract]) --> B[Clause Segmentation]
    B --> C[Retrieval over Saudi Labor Law]
    C --> D[LLM Reasoning]
    D --> E[Compliance Verifier]
    E --> F([Cited Answer / Verdicts])

    classDef green fill:#1B6B2F,stroke:#1B6B2F,color:#fff
    classDef gold fill:#B5A55A,stroke:#B5A55A,color:#fff
    classDef orange fill:#E69A1B,stroke:#E69A1B,color:#fff
    class A,F orange
    class B,C green
    class D,E gold
```

**Knowledge base:** Saudi Labor Law, Implementing Regulations, and Annexes 1–5, chunked per article for precise retrieval.

---

## 🛠️ Tech Stack

<p>
  <img src="https://img.shields.io/badge/Python-1B6B2F?style=flat-square&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Streamlit-1B6B2F?style=flat-square&logo=streamlit&logoColor=white" alt="Streamlit">
  <img src="https://img.shields.io/badge/RAG-B5A55A?style=flat-square" alt="RAG">
  <img src="https://img.shields.io/badge/LLMs-B5A55A?style=flat-square" alt="LLMs">
  <img src="https://img.shields.io/badge/Arabic%20NLP-E69A1B?style=flat-square" alt="Arabic NLP">
  <img src="https://img.shields.io/badge/RAGAS%20Evaluation-E69A1B?style=flat-square" alt="RAGAS">
</p>

---

## 📊 Evaluation

The platform is evaluated on answer quality (**RAGAS**), **abstention behavior**, and **latency and cost**. Reproducible outputs are in [`src/evaluation/outputs`](src/evaluation/outputs).

---

## 🗂️ Project Structure

```text
src/
├── calc/          End-of-service calculator
├── evaluation/    RAGAS, abstention, latency and cost
├── prompts/       System prompts
├── rag/           Retrieval and generation pipelines
└── ui/            Streamlit app, screens, components
all_chunks.jsonl   Article-level knowledge base
```

---

## ⚙️ Run locally

```bash
git clone https://github.com/ShaimaAli1/wifq-app-public.git
cd wifq-app-public
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .streamlit\secrets.toml.example .streamlit\secrets.toml
streamlit run src/ui/app.py
```

Add your own API keys in `.streamlit/secrets.toml`.

---

## 👩‍💻 Author

Designed, built, and deployed by **Shaima Ali** ([@ShaimaAli1](https://github.com/ShaimaAli1)). The complete implementation of the platform was carried out by Shaima.

---

## ⚖️ Disclaimer

Wifq provides general informational guidance and is **not** a substitute for professional legal advice.

<div dir="rtl">

المنصة للإرشاد العام ولا تُغني عن استشارة قانونية متخصصة.

</div>

---

## 📄 Citation

Developed within the M.Sc. research project at Al-Baha University:
*Automated Arabic Legal Information: An NLP- and LLM-Based Platform for Saudi Labor Law and Contract Analysis.*

<div align="center">

**وِفق** · Built with 💚 for fairer workplaces

</div>
