"""
IntelliHire - Email Service
Sends interview invitation emails to shortlisted candidates via SMTP.
"""
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from config import SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SENDER_NAME, APP_BASE_URL


def build_interview_link(token: str) -> str:
    base_url = (APP_BASE_URL or "http://localhost:8501").strip().rstrip("/")
    return f"{base_url}/Interview?token={token}"


def _is_localhost_url(url: str) -> bool:
    normalized = (url or "").strip().lower()
    return normalized.startswith(("http://localhost", "http://127.0.0.1", "https://localhost", "https://127.0.0.1"))


def send_interview_invite(to_email: str, candidate_name: str, job_title: str, token: str) -> tuple[bool, str]:
    """Send the interview invite email. Returns (success, message)."""
    if not SMTP_USER or not SMTP_PASSWORD:
        return False, "SMTP credentials are not configured. Set SMTP_USER and SMTP_PASSWORD in .env"

    link = build_interview_link(token)
    subject = f"Interview Invitation - {job_title} at IntelliHire"
    link_note = ""
    if _is_localhost_url(APP_BASE_URL):
        link_note = "\nNote: this app is currently using a localhost URL, so the interview link will only work on this machine. Update APP_BASE_URL in .env to your public URL when deploying."

    body = f"""Hi {candidate_name},

Congratulations! Based on your resume screening, we would like to invite you
to the next stage for the role of {job_title}.

Please click the link below to begin your AI-powered interview
(you may answer using voice or text):

{link}

The interview should take about 15-20 minutes. Please ensure you are in a
quiet place with a working microphone before starting.{link_note}

Best of luck!

{SENDER_NAME}
"""
    msg = MIMEMultipart()
    msg["From"] = f"{SENDER_NAME} <{SMTP_USER}>"
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_USER, to_email, msg.as_string())
        if _is_localhost_url(APP_BASE_URL):
            return True, "Invitation email sent successfully. The link uses localhost, so update APP_BASE_URL in .env for public access."
        return True, "Invitation email sent successfully."
    except Exception as e:
        return False, f"Failed to send email: {e}"
