"""
IntelliHire - Resume Parser
Extracts raw text from PDF/DOCX resumes, then uses Claude to convert
the unstructured text into structured candidate data.
"""
from pathlib import Path
from pypdf import PdfReader
import docx

from utils.llm_client import ask_claude_json

SYSTEM_PROMPT = (
    "You are an expert resume parser used inside an ATS (Applicant Tracking System). "
    "You extract accurate, structured information from resumes. "
    "If a field is not present in the resume, use null or an empty list — never invent data."
)


def extract_text(file_path: str) -> str:
    path = Path(file_path)
    if path.suffix.lower() == ".pdf":
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    elif path.suffix.lower() in (".docx", ".doc"):
        d = docx.Document(str(path))
        return "\n".join(p.text for p in d.paragraphs)
    else:
        return path.read_text(errors="ignore")


def parse_resume(file_path: str) -> dict:
    """Extract text then ask Claude to structure it."""
    raw_text = extract_text(file_path)
    if not raw_text.strip():
        raise ValueError("Could not extract any text from this resume file.")

    prompt = f"""
Extract structured information from the following resume text.

RESUME TEXT:
\"\"\"
{raw_text[:12000]}
\"\"\"

Return JSON with this exact structure:
{{
  "name": "candidate full name",
  "email": "email address or null",
  "phone": "phone number or null",
  "total_experience_years": number (estimate total years of relevant professional experience),
  "skills": ["skill1", "skill2", ...],
  "education": [
    {{"degree": "...", "institution": "...", "year": "..."}}
  ],
  "work_history": [
    {{"company": "...", "role": "...", "duration": "...", "highlights": "brief summary"}}
  ],
  "certifications": ["...", "..."],
  "projects": ["short project title/description", "..."],
  "raw_text_snippet": "first 500 characters of the resume for reference"
}}
"""
    parsed = ask_claude_json(prompt, system=SYSTEM_PROMPT, max_tokens=2000)
    parsed["raw_text_snippet"] = raw_text[:500]
    return parsed
