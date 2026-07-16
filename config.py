"""
IntelliHire - Central configuration
Loads settings from environment variables / .env file
"""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "intellihire.db"
RESUME_DIR = DATA_DIR / "resumes"
REPORT_DIR = DATA_DIR / "reports"

for d in [DATA_DIR, RESUME_DIR, REPORT_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ---- LLM (Groq) ----
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# All available Groq models (used in Settings page for live switching)
GROQ_AVAILABLE_MODELS = [
    # ── Llama 3.3 ─────────────────────────────────────────────────────────
    ("llama-3.3-70b-versatile",       "Llama 3.3 70B Versatile  ✦ Recommended"),
    ("llama-3.3-70b-specdec",         "Llama 3.3 70B SpecDec    ✦ Fast output"),
    # ── Llama 3.1 ─────────────────────────────────────────────────────────
    ("llama-3.1-8b-instant",          "Llama 3.1 8B Instant     ✦ Ultra fast"),
    ("llama-3.1-70b-versatile",       "Llama 3.1 70B Versatile"),
    # ── Llama 3 ───────────────────────────────────────────────────────────
    ("llama3-8b-8192",                "Llama 3 8B (8 192 ctx)"),
    ("llama3-70b-8192",              "Llama 3 70B (8 192 ctx)"),
    # ── Mixtral ───────────────────────────────────────────────────────────
    ("mixtral-8x7b-32768",           "Mixtral 8×7B (32 768 ctx)"),
    # ── Gemma ─────────────────────────────────────────────────────────────
    ("gemma2-9b-it",                 "Gemma 2 9B IT"),
    ("gemma-7b-it",                  "Gemma 7B IT"),
    # ── DeepSeek ──────────────────────────────────────────────────────────
    ("deepseek-r1-distill-llama-70b", "DeepSeek R1 Distill Llama 70B"),
    # ── Qwen ──────────────────────────────────────────────────────────────
    ("qwen-qwq-32b",                 "Qwen QwQ 32B"),
]

# Default model (can be overridden by GROQ_MODEL env var or live via Settings)
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

# ---- Email (SMTP) ----
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "").strip().replace(" ", "")
SENDER_NAME = os.getenv("SENDER_NAME", "IntelliHire Recruitment")

# ---- App ----
APP_BASE_URL = (os.getenv("APP_BASE_URL", "http://localhost:8501") or "http://localhost:8501").strip().rstrip("/")

# Candidate shortlist threshold (score out of 100) shown as default in UI
DEFAULT_SHORTLIST_THRESHOLD = 60
