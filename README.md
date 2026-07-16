# IntelliHire — AI Powered Recruitment System

A Streamlit-based, end-to-end AI recruitment platform built for a final year project.

## Features
1. **Job Description creation** — write manually or auto-generate with Claude.
2. **Resume Parsing & Screening** — bulk upload PDF/DOCX resumes, extract structured
   data (skills, education, experience), and score each candidate against the JD
   with a detailed, AI-written explanation.
3. **Shortlisting & Email Invite** — one click sends an interview invitation email
   with a unique interview link to the candidate.
4. **AI Interview Chatbot (Voice + Text)** — candidates answer technical questions
   generated live by Claude, either by recording their voice or typing.
5. **Evaluation Report** — after the interview, a PDF report is generated combining
   resume score + interview performance, downloadable from the HR dashboard.
6. **Unified HR Dashboard** — Home, Jobs, Screening, Candidates, Reports, Settings.

## Project Structure
```
IntelliHire/
├── app.py                     # Home dashboard (run this)
├── config.py                  # Loads settings from .env
├── database.py                # SQLite persistence layer
├── requirements.txt
├── .env.example                # Copy to .env and fill in your keys
├── utils/
│   ├── llm_client.py           # Claude API wrapper
│   ├── jd_generator.py         # AI Job Description generator
│   ├── resume_parser.py        # PDF/DOCX text extraction + AI structuring
│   ├── scorer.py                # AI resume-vs-JD scoring engine
│   ├── email_service.py        # SMTP interview invite emails
│   ├── interview_engine.py     # AI question generation, TTS, STT, evaluation
│   └── report_generator.py     # PDF report builder (reportlab)
└── pages/
    ├── 1_📋_Jobs.py
    ├── 2_🔍_Screening.py
    ├── 3_👥_Candidates.py
    ├── 4_🎙️_Interview.py        # Candidate-facing page (opened via emailed link)
    ├── 5_📊_Reports.py           # HR dashboard for evaluation reports
    └── 6_⚙️_Settings.py
```

## Setup

1. **Install Python 3.10+** and create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables:**
   ```bash
   cp .env.example .env
   ```
   Then edit `.env`:
   - `ANTHROPIC_API_KEY` — get one from https://console.anthropic.com
   - `SMTP_USER` / `SMTP_PASSWORD` — for Gmail, enable 2FA and create an
     "App Password" (Google Account → Security → App Passwords). Do NOT use
     your normal Gmail password.

4. **Run the app:**
   ```bash
   streamlit run app.py
   ```
   Open the URL shown (usually `http://localhost:8501`).

## How the workflow works (matches your project objective)

1. Go to **Jobs** → create a job manually or generate one with AI.
2. Go to **Screening** → select the job → upload multiple resumes → click
   **Parse & Score Resumes**. Each resume is parsed and scored 0–100 with a
   written explanation (skills/education/experience breakdown).
3. Set the shortlist threshold slider, and for qualifying candidates click
   **Shortlist & Send Interview Invite** — this emails them a unique interview link.
4. The candidate opens the link (routes to the **Interview** page with their
   token), and the AI chatbot asks ~5 technical questions. The candidate can
   answer by **recording voice** (auto-transcribed) or **typing text**.
5. After the last question, Claude evaluates the full transcript and a
   **PDF report** is generated automatically.
6. HR opens the **Reports** page to view scores/strengths/weaknesses and
   **download the PDF** for each candidate.

## Notes on Voice Interview
- Text-to-Speech uses `gTTS` (Google Text-to-Speech) — requires internet.
- Speech-to-Text uses `SpeechRecognition` with the free Google Web Speech API —
  requires internet and works best with clear audio.
- If transcription fails for any reason, the candidate can always fall back
  to the **Answer by Text** tab — the interview never gets stuck.

## Notes on the LLM
- This project uses the **Groq API** (`groq` Python SDK, OpenAI-compatible chat
  completions) for: JD generation, resume parsing, candidate scoring, interview
  question generation, and interview evaluation.
- Default model is `openai/gpt-oss-120b` — fast, strong general-purpose model
  with a generous free tier on Groq. You can change it in `.env` via `GROQ_MODEL`
  (alternatives: `openai/gpt-oss-20b` for a smaller/faster model, or
  `llama-3.1-8b-instant` for very fast simple tasks).
- Get a **free API key** at https://console.groq.com (no credit card needed
  for the free tier; generous daily request/token quotas are enough for a
  final year project demo).
- All prompts request strict JSON output which is parsed by `utils/llm_client.py`.

## Database
Uses a local SQLite file (`data/intellihire.db`) — no external DB server
required, perfect for a demo/final-year-project setup. Resumes are stored in
`data/resumes/` and generated PDF reports in `data/reports/`.

## Deploying so email links work
When you deploy (e.g., Streamlit Community Cloud), set `APP_BASE_URL` in
`.env` to your deployed app's public URL so the interview links in emails
point to the live app instead of `localhost`.

For local testing, `http://localhost:8501` is fine, but candidates will only be
able to open the link from the same machine unless you change `APP_BASE_URL`
to a reachable public address.
