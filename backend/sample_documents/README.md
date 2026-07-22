# Sample Documents

Fabricated example complaint sources for demo purposes only (per assignment
instructions, production-grade OCR/parsing is not required):

- `complaint_email_sample1.txt` — plain-text email, upload via
  `POST /api/complaints/upload` to see AI extraction + risk classification.
- `complaint_email_sample2.txt` — a critical-risk example (particulate
  contamination) to demonstrate the AI Risk Classification bonus feature.

To try a PDF, save either sample as a PDF (e.g. via `Print to PDF`) and
upload it — the backend uses `pypdf` to extract text.
