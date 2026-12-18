# 🩺 Medical Report Summarizer (GenAI)

Upload a lab report / discharge summary / prescription (PDF, image or text) and get a
plain-language summary with abnormal values, medications, follow-ups and questions for your doctor.

## Features
- PDF text extraction (pypdf) and image OCR (Tesseract, optional)
- LLM summarization with Claude, strict JSON output
- Rule-based lab range checker (works offline, cross-checks the LLM)
- PII masking (phone, email, ID numbers, names) before text leaves your machine
- Output in English, Telugu, Hindi, Tamil, Kannada; simple or clinical reading level
- Offline fallback mode if no API key is set
- Download summary as Markdown

## Setup in VS Code
```bash
cd medical-report-summarizer
python -m venv .venv
# Windows: .venv\Scripts\activate     Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env  -> add your ANTHROPIC_API_KEY
streamlit run app.py
```
Or press **F5** in VS Code and pick "Streamlit: app.py". Select the `.venv` interpreter first
(Ctrl+Shift+P -> "Python: Select Interpreter").

Try it with `sample_data/sample_report.txt` (paste into the text box).

## Optional: OCR for images
Install the Tesseract engine: Windows - https://github.com/UB-Mannheim/tesseract/wiki (add to PATH);
Ubuntu - `sudo apt install tesseract-ocr`; macOS - `brew install tesseract`.

## Tests
```bash
pytest -v
```

## Structure
```
app.py                 Streamlit UI
src/extractor.py       PDF / image / text extraction
src/redact.py          PII masking
src/lab_checker.py     Reference-range checks
src/prompts.py         System + user prompts
src/summarizer.py      Claude call, JSON parsing, offline fallback
tests/                 Unit tests
```

## Ideas to extend
RAG over medical guidelines, trend charts across multiple reports, voice output,
FastAPI backend + React frontend, evaluation set with ROUGE / clinician review.

**Disclaimer:** Educational project. Output is AI-generated and may contain errors. Not medical advice.
