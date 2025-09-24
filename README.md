FinSight AI — AI-Based Accounting Assistant for SMEs

FinSight AI is a lightweight micro-SaaS prototype that converts scanned bills/receipts into structured transactions and delivers real-time finance insights for small & medium enterprises (SMEs). This repository contains the prototype backend (Flask) and a local AI pipeline (OCR + information extraction) so you are not dependent on third-party OCR API limits.

🔍 Quick summary

Input: Receipt / bill image or PDF

Output: Structured JSON (vendor, date, total, taxes, line-items, category) + stored transactions and reports

Local AI stack: EasyOCR (or DocTR) for text recognition + spaCy / transformer NER or LayoutLM for field extraction

Value: auto bookkeeping, GST-ready summaries, invoice tracking, forecasting-ready data

⭐ Key Features

Local OCR pipeline (no external OCR API required)

Named-entity extraction: total, date, vendor, GST/Tax, invoice number, line items

Auto categorization (Food, Travel, Rent, Marketing, Utilities, ...)

Transaction storage & basic reporting endpoints

Dashboard-ready JSON suitable for charts (expense breakdown, monthly trends, cash in/out)

Extensible: Fraud detection, cash-flow forecasting, GST summaries can be added on top

🏗 Architecture (high level)
Receipt image -> Preprocess (deskew / denoise) -> OCR (EasyOCR/DocTR)
         -> Text blocks -> NER/Parser (spaCy or LayoutLM) 
         -> Extracted fields -> Postprocess & normalize -> DB
         -> API endpoints -> Dashboard / Reports / Insights

🛠 Tech Stack

Python 3.8+

Flask (API)

EasyOCR or DocTR (local OCR)

spaCy / HuggingFace Transformers / LayoutLM (NER & document understanding)

SQLAlchemy + SQLite (local) — swap for Postgres/MySQL in production

Optional: pandas, matplotlib / frontend to render charts

⚡ Getting started (local dev)

Clone repository

git clone https://github.com/<your-username>/finsight-ai.git
cd finsight-ai


Create & activate virtual environment

PowerShell:

python -m venv env
.\env\Scripts\Activate.ps1


CMD:

python -m venv env
.\env\Scripts\activate.bat


Bash:

python3 -m venv env
source env/bin/activate


Install dependencies

pip install -r requirements.txt


Install / download NLP models

spaCy (English small model)

python -m spacy download en_core_web_sm


If you use transformer models (optional / heavy):

pip install transformers datasets


EasyOCR data is downloaded automatically on first run.

Set environment variables (optional)

set FLASK_APP=app.py         # Windows CMD / PowerShell slightly different
export FLASK_APP=app.py     # macOS / Linux


Run the app

python app.py


By default it should serve at http://127.0.0.1:5000/.

▶ Example usage (API)
Upload a receipt image (multipart/form-data)
curl -X POST "http://127.0.0.1:5000/api/upload" \
  -F "file=@/path/to/receipt.jpg"


Response (sample):

{
  "vendor": "Reliance Mart",
  "date": "2025-08-12",
  "total": 450.00,
  "gst": 50.00,
  "category": "Groceries",
  "line_items": [
    {"item": "Milk 1L", "price": 50},
    {"item": "Rice 5kg", "price": 400}
  ],
  "transaction_id": "txn_01234"
}

🧠 How the AI pipeline works (brief)

Preprocess image: convert to grayscale, denoise, deskew, crop regions.

OCR: run EasyOCR or DocTR to get text blocks + bounding boxes.

Layout-aware parsing: use block ordering and bounding boxes to preserve reading order.

NER / Field extraction: spaCy custom NER (or LayoutLM) tags TOTAL, DATE, VENDOR, GST, INVOICE_NO, etc.

Postprocess & normalize: convert numeric formats, currency, date normalization, fuzzy vendor matching.

Store: save structured record in DB and return JSON for frontend/dashboard.

✅ Notes & recommendations

Data & training: for high accuracy on receipts in local languages / formats, annotate a small dataset (CORD, SROIE, FUNSD are good starting points) and fine-tune a NER model.

Performance: transformer models (LayoutLM) give great results but are heavier. Use them for production batch jobs or cloud deployment. For hackathon/demo use EasyOCR + spaCy.

Language support: EasyOCR supports many scripts; for NER you may need to train multilingual models or add rule-based parsers.

Privacy: keep receipt data encrypted at rest and control access. Avoid uploading sensitive data to third-party OCR unless permitted.

🛣 Roadmap (sample)

Phase 1 (MVP): local OCR + NER, transaction storage, basic reports & dashboard

Phase 2: anomaly detection, invoice tracker, GST summary export, multi-language NER

Phase 3: cash-flow forecasting, benchmarking, bank integrations, micro-lending readiness score

Phase 4: scalable cloud deployment, SaaS billing, enterprise integrations

🤝 Contributing

Fork the repo

Create a feature branch: git checkout -b feat/ocr-improve

Commit your changes: git commit -m "Add improved parser"

Push: git push origin feat/ocr-improve

Open a PR and describe your changes

Please add tests for new code and document any large model additions.

📚 Useful datasets & references

CORD (receipt dataset)

SROIE (receipt OCR)

FUNSD (form understanding)

EasyOCR, DocTR, LayoutLM, spaCy docs

📞 Contact

Team Tech Tifosi — Arunprasad M
Email: arunprasadvanitha33@gmail.com

License

This project is released under the MIT License — see LICENSE for details.
