# Vision X V5 — Offline Teacher Workspace

## Included in this starter build
- Homepage with the approved 10 category cards and 5 feature areas per category.
- Prominent Intelligent Teacher Assistant.
- Intent classifier: TF-IDF + Logistic Regression (with keyword fallback).
- Python orchestration layer routing requests to database, question-bank and RAG tools.
- Local RAG retrieval over indexed PDFs and TXT files (TF-IDF ranking).
- SQLite database, starter question bank, student/attendance/assessment records, homework, events, resource uploads, backup/export.
- Starter questions are newly written from the concepts in the supplied teacher resource deck (Classes 4, 6 and 9) and Class 10 science topic list. The exemplar PDF is included as a local source document; the app indexes extracted text locally and does not redistribute its questions into the sample bank.

## Multi-agent assistant
- The coordinator runs an Intent Classifier Agent, Student Data Agent, Student Analytics Agent, Assessment Agent, Local Knowledge Agent (TF-IDF RAG), and Teaching Design Agent as needed. A Local Language Agent can optionally synthesize tool results.
- The intent classifier, specialist tools, SQLite access, and document retrieval work offline without Ollama.
- To enable local natural-language synthesis, install Ollama separately, download a model suitable for your computer, then open **Application Settings & Security** and enter the model name and `http://127.0.0.1:11434`.
- Vision X only accepts localhost Ollama endpoints. It uses Ollama's local model-list and generate endpoints; no cloud service or API key is used. The local generation request uses `stream: false`.
- Local model output is a draft based on tool results. Review it before sharing with students or families.
## Run in VS Code on Windows
1. Extract `vision_x_v5_cpu.zip`.
2. Open the extracted `vision_x_v5` folder in VS Code.
3. Open Terminal > New Terminal.
4. Create a virtual environment:
   ```powershell
   python -m venv .venv
   ```
5. Activate it:
   ```powershell
   .venv\Scripts\Activate.ps1
   ```
   If PowerShell blocks activation, run:
   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .venv\Scripts\Activate.ps1
   ```
6. Install dependencies:
   ```powershell
   python -m pip install -r requirements.txt
   ```
7. Start the app:
   ```powershell
   python -m streamlit run app.py
   ```

## Local documents / RAG
- The supplied PDF sources are in `resources/source_documents/`.
- On first launch, Vision X attempts to index these PDFs. To refresh or add documents, open **Resource Library** and click **Index / refresh local documents**.
- PDF extraction requires `pypdf`. Scanned/image-only PDFs may need OCR; OCR is not included in this CPU-only starter.
- Search results show source filename and page number. Retrieval is lexical TF-IDF, not a generative language model.
- You can add PDF/TXT files from the Resource Library. Documents remain on this computer.

## Important limitations
- The assistant currently classifies and routes tasks; it does not contain a generative LLM. It can retrieve local passages and show records, but it will not invent a free-form answer from them.
- The app also includes dedicated workflows for Teaching Aids & TLM, Examination Management and marks, rule-based Personalized Learning Recommendations, grade-wise activity creation, multigrade competency tracking and targets, certificate issuance with print-ready HTML export, and school profile / academic settings with an optional local PIN lock. Some of the remaining 50 feature areas are still navigation shells.
- Generated questions and plans are teacher drafts. Please review for syllabus fit and accuracy before classroom use.
- The Class 10 exemplar PDF is provided as a private local reference supplied by the user. Keep it for personal/local use and do not redistribute it.
- This is a separate V5 project. It does not overwrite V4. V4 data migration is not automatic in this starter; keep your V4 project and database unchanged until a tested migration is added.

## Data location
`data/vision_x_v5.db`

Back up this file regularly using the Backup & Restore Centre.

## Demo data mode
- Select **Demo data** in the sidebar to create and use a separate `data/vision_x_v5_demo.db` database.
- The demo database seeds itself with fictional students, attendance, assessments, practice questions, homework, events, reports and notes, timetable, inventory, teaching diary records, an indexed local water-cycle note, and example records for the seven additional workflows. Existing demo databases receive those workflow examples on their next launch.
- Select **Personal data** to return to `data/vision_x_v5.db`. The two databases are kept separate.
- Demo rows are labeled `DEMO` or use fictional names ending in `Demo`.


