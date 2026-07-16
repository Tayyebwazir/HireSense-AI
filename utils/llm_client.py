"""
IntelliHire - LLM Client
Thin wrapper around the Groq API (OpenAI-compatible chat completions) used
across the app (JD generation, resume parsing, scoring, interview Q&A, evaluation).

Groq hosts fast, free-tier-friendly open models (e.g. openai/gpt-oss-120b,
llama-3.3-70b-versatile). Get a free API key at https://console.groq.com
"""
import json
import re
from groq import Groq

from config import GROQ_API_KEY, GROQ_MODEL


def _client():
    if not GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY is not set. Add it to your .env file or environment variables. "
            "Get a free key at https://console.groq.com"
        )
    return Groq(api_key=GROQ_API_KEY)


def ask_claude(prompt: str, system: str = None, max_tokens: int = 1500, temperature: float = 0.3) -> str:
    """
    Send a prompt to the Groq-hosted LLM and return the raw text response.
    (Function name kept as `ask_claude` so the rest of the app's code doesn't
    need to change if you swap providers again later.)
    """
    client = _client()
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=messages,
        max_tokens=max_tokens,
        temperature=temperature,
    )
    return response.choices[0].message.content


def ask_claude_json(prompt: str, system: str = None, max_tokens: int = 1500) -> dict:
    """
    Ask the LLM for a response and parse it as JSON.
    Strips markdown code fences if the model wraps the JSON in ```json ... ```.
    """
    full_system = (system or "") + (
        "\n\nIMPORTANT: Respond with ONLY valid JSON. No preamble, no explanation, "
        "no markdown code fences, just the raw JSON object."
    )
    raw = ask_claude(prompt, system=full_system, max_tokens=max_tokens, temperature=0.2)

    cleaned = raw.strip()
    cleaned = re.sub(r"^```(json)?", "", cleaned).strip()
    cleaned = re.sub(r"```$", "", cleaned).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise ValueError(f"Could not parse JSON from LLM response:\n{raw}")
