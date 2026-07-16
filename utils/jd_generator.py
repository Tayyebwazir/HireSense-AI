"""
IntelliHire - Job Description Generator
Generates a structured Job Description using Claude when the HR
does not want to write one manually.
"""
from utils.llm_client import ask_claude_json

SYSTEM_PROMPT = (
    "You are an expert technical recruiter and HR content writer. "
    "You write clear, structured, professional job descriptions."
)


def generate_job_description(title: str, key_skills: str, experience_level: str, extra_notes: str = "") -> dict:
    prompt = f"""
Create a professional Job Description for the following role.

Job Title: {title}
Key Skills / Technologies: {key_skills}
Experience Level: {experience_level}
Additional Notes: {extra_notes or "None"}

Return JSON with this exact structure:
{{
  "title": "...",
  "summary": "2-3 sentence role summary",
  "responsibilities": ["...", "..."],
  "required_skills": ["...", "..."],
  "preferred_skills": ["...", "..."],
  "qualifications": ["...", "..."],
  "full_text": "the complete, formatted job description as plain text combining all sections above"
}}
"""
    return ask_claude_json(prompt, system=SYSTEM_PROMPT, max_tokens=1500)
