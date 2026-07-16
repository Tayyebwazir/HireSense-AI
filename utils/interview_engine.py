"""
IntelliHire - AI Interview Engine
Handles adaptive technical question generation, voice transcription (STT),
text-to-speech (TTS) for the bot's questions, and final candidate evaluation.
"""
import io
import json

from utils.llm_client import ask_claude, ask_claude_json

SYSTEM_PROMPT = (
    "You are IntelliHire's AI Technical Interviewer. You conduct a focused, "
    "professional, and friendly technical interview. Ask one clear question "
    "at a time, based on the job description and the candidate's resume. "
    "Mix conceptual and practical questions. Keep questions concise (1-3 sentences). "
    "Do not reveal correct answers. Do not repeat a topic already covered."
)

TOTAL_QUESTIONS = 5


def generate_next_question(job_description: str, resume_data: dict, history: list) -> str:
    """
    history: list of {"question": str, "answer": str}
    Returns the next interview question as plain text.
    """
    asked = "\n".join(
        f"Q{i+1}: {h['question']}\nCandidate Answer: {h['answer']}" for i, h in enumerate(history)
    ) or "None yet — this is the first question."

    if len(history) == 0:
        prompt = f"""
Job Description:
\"\"\"{job_description}\"\"\"

Candidate Resume Summary:
Skills: {resume_data.get('skills')}
Experience: {resume_data.get('total_experience_years')} years
Work History: {resume_data.get('work_history')}

Ask a friendly opening technical question relevant to this role and the
candidate's background. Just output the question text, nothing else.
"""
    else:
        prompt = f"""
Job Description:
\"\"\"{job_description}\"\"\"

Candidate Resume Summary:
Skills: {resume_data.get('skills')}

Interview so far:
{asked}

Ask the next technical interview question (question {len(history)+1} of {TOTAL_QUESTIONS}).
Build on gaps or interesting points from previous answers where relevant.
Just output the question text, nothing else — no numbering, no preamble.
"""
    question = ask_claude(prompt, system=SYSTEM_PROMPT, max_tokens=200, temperature=0.5)
    return question.strip().strip('"')


def generate_final_evaluation(job_description: str, resume_data: dict, history: list) -> dict:
    transcript_text = "\n\n".join(
        f"Q{i+1}: {h['question']}\nA{i+1}: {h['answer']}" for i, h in enumerate(history)
    )
    prompt = f"""
Job Description:
\"\"\"{job_description}\"\"\"

Candidate Resume Summary: {json.dumps(resume_data)}

Full Interview Transcript:
\"\"\"{transcript_text}\"\"\"

Evaluate the candidate's interview performance. Return JSON with this exact structure:
{{
  "technical_score": number (0-100),
  "communication_score": number (0-100),
  "overall_score": number (0-100, weighted: 70% technical, 30% communication),
  "strengths": ["...", "..."],
  "weaknesses": ["...", "..."],
  "summary": "3-5 sentence overall summary of interview performance",
  "recommendation": "Strongly Recommend" | "Recommend" | "Maybe" | "Do Not Recommend"
}}
"""
    return ask_claude_json(prompt, system=SYSTEM_PROMPT, max_tokens=1200)


# ---------------- Voice: Text-to-Speech ----------------

def text_to_speech(text: str) -> bytes | None:
    """Convert text to speech audio bytes (mp3) using gTTS. Returns None on failure."""
    try:
        from gtts import gTTS
        buf = io.BytesIO()
        gTTS(text=text, lang="en").write_to_fp(buf)
        buf.seek(0)
        return buf.read()
    except Exception:
        return None


# ---------------- Voice: Speech-to-Text ----------------

def transcribe_audio(audio_bytes: bytes) -> str | None:
    """
    Transcribe recorded candidate audio (wav bytes) to text using
    SpeechRecognition (Google Web Speech API, free tier, requires internet).
    Returns None on failure so the caller can fall back to text input.
    """
    try:
        import speech_recognition as sr
        recognizer = sr.Recognizer()
        with sr.AudioFile(io.BytesIO(audio_bytes)) as source:
            audio = recognizer.record(source)
        return recognizer.recognize_google(audio)
    except Exception:
        return None
