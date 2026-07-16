"""
IntelliHire - Candidate Scoring Engine
Compares parsed resume data against a Job Description and produces
a 0-100 score, a breakdown by category, and a human-readable explanation.
"""
import json
from utils.llm_client import ask_claude_json

SYSTEM_PROMPT = (
    "You are an unbiased, detail-oriented technical recruiter. "
    "You score candidates fairly based only on evidence in their resume "
    "compared against the job requirements. You never discriminate based on "
    "name, gender, age, or any protected characteristic — you only judge skills, "
    "education, and experience relevance."
)


def score_candidate(parsed_resume: dict, job_description: str, required_skills: str = "") -> dict:
    prompt = f"""
Evaluate how well this candidate matches the job below.

JOB DESCRIPTION:
\"\"\"
{job_description}
\"\"\"

KEY REQUIRED SKILLS: {required_skills or "See job description above"}

CANDIDATE RESUME DATA (structured JSON):
\"\"\"
{json.dumps(parsed_resume, indent=2)}
\"\"\"

Score the candidate out of 100 using this weighting:
- Skills match: 50%
- Experience relevance: 30%
- Education relevance: 20%

Return JSON with this exact structure:
{{
  "overall_score": number (0-100),
  "skills_score": number (0-100),
  "experience_score": number (0-100),
  "education_score": number (0-100),
  "matched_skills": ["...", "..."],
  "missing_skills": ["...", "..."],
  "reason": "A clear 3-5 sentence explanation of why the candidate received this score, referencing specific skills, experience and education matched or missing.",
  "recommendation": "Strong Match" | "Good Match" | "Partial Match" | "Not a Match"
}}
"""
    result = ask_claude_json(prompt, system=SYSTEM_PROMPT, max_tokens=1200)
    return result
