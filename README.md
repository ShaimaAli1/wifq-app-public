# منصّة وِفق — استشارة قانونيّة بنظام العمل السعودي
# Wifq — Saudi Labor Law Legal Assistant
[![Live Demo](https://img.shields.io/badge/Live%20Demo-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://wifq-app.streamlit.app)
**🔗 Try it now / جرّب المنصة الآن:** https://wifq-app.streamlit.app
Wifq is an Arabic legal assistant built on Retrieval-Augmented Generation (RAG) and LLMs. It answers questions grounded in the Saudi Labor Law and supports contract analysis.
وِفق منصّة عربية تعتمد على توليد معزَّز بالاسترجاع (RAG) ونماذج لغوية كبيرة (LLMs) للإجابة عن أسئلة نظام العمل السعودي مع الاستناد إلى مواد النظام، وتحليل العقود.
## How to use / طريقة الاستخدام
1. Open the live demo link above. / افتح رابط التجربة.
2. Ask a question about the Saudi Labor Law. / اطرح سؤالك عن نظام العمل.
3. (Optional) Upload a contract for analysis. / (اختياري) ارفع عقدًا لتحليله.
## Privacy / الخصوصية
- Do **not** upload real contracts containing personal data. Use anonymized or sample contracts. / لا ترفع عقودًا حقيقية تحتوي بيانات شخصية.
- This repository contains **no** API keys, user data, or real contracts. / لا يحتوي المستودع على مفاتيح أو بيانات مستخدمين أو عقود حقيقية.
## Disclaimer / إخلاء مسؤولية
Wifq provides general informational guidance and is **not** a substitute for professional legal advice. / المنصة للإرشاد العام ولا تُغني عن استشارة قانونية متخصصة.
## Run locally / التشغيل محليًا
```bash
git clone https://github.com/ShaimaAli1/wifq-app-public.git
cd wifq-app-public
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .streamlit\secrets.toml.example .streamlit\secrets.toml
streamlit run app.py
```
## Citation / الاستشهاد
Thesis: *Automated Arabic Legal Information: An NLP- and LLM-Based Platform for Saudi Labor Law and Contract Analysis* — Al-Baha University.