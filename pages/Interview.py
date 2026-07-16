"""
IntelliHire — AI Interview Page (Candidate-facing)
Served at: /Interview?token=<candidate_token>

This file is intentionally named 'Interview.py' (no emoji, no number prefix)
so Streamlit routes it to the clean path /Interview — matching the link
sent in the invitation email.
"""
import json
import streamlit as st

from database import (
    init_db, get_candidate_by_token, get_job,
    create_interview, complete_interview, update_candidate_status,
    get_existing_interview,
)
from utils.interview_engine import (
    generate_next_question, generate_final_evaluation, text_to_speech, transcribe_audio,
    TOTAL_QUESTIONS,
)
from utils.report_generator import generate_candidate_report
from utils.interview_session import should_auto_start_interview

# ──────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Interview — IntelliHire",
    page_icon="🎙️",
    layout="centered",
)
init_db()

# ──────────────────────── Dark theme override ─────────────────────────────────
st.markdown("""
<style>
    .stApp { background-color: #0f0f14; }
    section[data-testid="stSidebar"] { display: none; }

    .welcome-card {
        background: linear-gradient(135deg, #1e1e2e 0%, #2a1a4e 100%);
        border: 1px solid #4b2fd4;
        border-radius: 20px;
        padding: 36px 40px;
        margin-bottom: 24px;
    }
    .welcome-card h2 { color: #c4b5fd !important; margin-bottom: 6px; }
    .welcome-card p  { color: #a3a3c2 !important; margin: 4px 0; }

    .step-box {
        background: #16161d;
        border: 1px solid #2a2a38;
        border-radius: 12px;
        padding: 14px 18px;
        margin: 8px 0;
        color: #d4d4f0 !important;
    }

    .q-bubble {
        background: linear-gradient(135deg, #312e81, #4338ca);
        border-radius: 0 16px 16px 16px;
        padding: 16px 20px;
        color: #e0e7ff !important;
        margin-bottom: 8px;
        line-height: 1.6;
    }

    .progress-bar-bg {
        background: #1e1e2e;
        border-radius: 999px;
        height: 8px;
        margin: 12px 0 20px;
    }
    .progress-bar-fill {
        background: linear-gradient(90deg, #4b2fd4, #a95cf0);
        border-radius: 999px;
        height: 8px;
    }

    h1, h2, h3, p, span, label { color: #f0f0f5 !important; }
    .stButton > button {
        background: linear-gradient(135deg, #4b2fd4, #7b3fe4);
        color: white !important;
        border: none;
        border-radius: 10px;
        padding: 10px 22px;
        font-weight: 600;
        transition: opacity .2s;
    }
    .stButton > button:hover { opacity: 0.85; }
</style>
""", unsafe_allow_html=True)

# ──────────────────────── Validate token ─────────────────────────────────────
token = st.query_params.get("token")

if not token:
    st.error("⛔ Invalid or missing interview link. Please use the exact link sent to your email.")
    st.stop()

candidate = get_candidate_by_token(token)
if not candidate:
    st.error("⛔ This interview link is invalid or has already been used.")
    st.stop()

job = get_job(candidate["job_id"])
if not job:
    st.error("⛔ Could not find the job associated with this interview. Please contact HR.")
    st.stop()

resume_data = json.loads(candidate["parsed_data"]) if candidate["parsed_data"] else {}

# ──────────────────────── Session state setup ─────────────────────────────────
if "interview_started" not in st.session_state:
    st.session_state.interview_started = False
if "interview_history" not in st.session_state:
    st.session_state.interview_history = []
if "interview_id" not in st.session_state:
    st.session_state.interview_id = None
if "current_question" not in st.session_state:
    st.session_state.current_question = None
if "interview_done" not in st.session_state:
    st.session_state.interview_done = False

# ──────────────────────── Already completed? ─────────────────────────────────
existing = get_existing_interview(candidate["id"])
if existing and existing["status"] == "Completed":
    st.balloons()
    st.success("✅ You have already completed this interview. Thank you!")
    st.info("The HR team will review your responses and be in touch soon.")
    st.stop()

# ──────────────────────── WELCOME SCREEN ─────────────────────────────────────
if not st.session_state.interview_started:
    if should_auto_start_interview(st.session_state.interview_started, existing):
        if existing and existing["status"] == "In Progress":
            st.session_state.interview_id = existing["id"]
        else:
            st.session_state.interview_id = create_interview(candidate["id"])

        with st.spinner("Preparing your first question…"):
            st.session_state.current_question = generate_next_question(
                job["description"], resume_data, []
            )
        st.session_state.interview_started = True
        st.rerun()

    candidate_name = candidate["name"] or "Candidate"
    st.markdown(f"""
    <div class="welcome-card">
        <h2>👋 Welcome, {candidate_name}!</h2>
        <p>You have been shortlisted for the <strong style="color:#c4b5fd">{job['title']}</strong> role.</p>
        <p>This AI-powered interview will take approximately <strong style="color:#c4b5fd">15–20 minutes</strong>.</p>
    </div>
    """, unsafe_allow_html=True)

    st.subheader("📋 Before You Begin")
    for step in [
        "🎤  You can answer by **voice recording** or by **typing** — your choice for each question.",
        f"❓  There are **{TOTAL_QUESTIONS} questions** in total. Answer each one to the best of your ability.",
        "🔇  Find a **quiet place** with a working microphone if you plan to use voice.",
        "⏳  Take your time — there is no strict per-question time limit.",
        "🚫  Do **not** refresh the page mid-interview; your progress may be lost.",
    ]:
        st.markdown(f'<div class="step-box">{step}</div>', unsafe_allow_html=True)

    st.write("")
    if st.button("🚀 Start Interview", use_container_width=True):
        if existing and existing["status"] == "In Progress":
            st.session_state.interview_id = existing["id"]
        else:
            st.session_state.interview_id = create_interview(candidate["id"])

        with st.spinner("Preparing your first question…"):
            st.session_state.current_question = generate_next_question(
                job["description"], resume_data, []
            )
        st.session_state.interview_started = True
        st.rerun()

    st.stop()

# ──────────────────────── INTERVIEW IN PROGRESS ───────────────────────────────
q_done = len(st.session_state.interview_history)
pct = int((q_done / TOTAL_QUESTIONS) * 100)

st.markdown(f"**Question {q_done + 1} of {TOTAL_QUESTIONS}**")
st.markdown(f"""
<div class="progress-bar-bg">
  <div class="progress-bar-fill" style="width:{pct}%"></div>
</div>
""", unsafe_allow_html=True)

# Show conversation history
for h in st.session_state.interview_history:
    with st.chat_message("assistant"):
        st.write(h["question"])
    with st.chat_message("user"):
        st.write(h["answer"])

if not st.session_state.interview_done:
    # Show current question
    with st.chat_message("assistant"):
        st.markdown(f'<div class="q-bubble">{st.session_state.current_question}</div>',
                    unsafe_allow_html=True)
        audio_bytes = text_to_speech(st.session_state.current_question)
        if audio_bytes:
            st.audio(audio_bytes, format="audio/mp3")

    st.markdown("### Your Answer")
    tab_voice, tab_text = st.tabs(["🎤 Voice Answer", "⌨️ Text Answer"])
    answer_text = None

    with tab_voice:
        recorded = st.audio_input("Click the microphone to record your answer")
        if recorded is not None:
            with st.spinner("Transcribing…"):
                transcript = transcribe_audio(recorded.getvalue())
            if transcript:
                st.info(f"**Transcribed:** {transcript}")
                if st.button("✅ Submit Voice Answer", key="submit_voice"):
                    answer_text = transcript
            else:
                st.warning("Could not transcribe — please try again or switch to text.")

    with tab_text:
        typed = st.text_area(
            "Type your answer here",
            key=f"typed_{q_done}",
            height=140,
            placeholder="Write your answer here…",
        )
        if st.button("✅ Submit Text Answer", key="submit_text"):
            if typed.strip():
                answer_text = typed.strip()
            else:
                st.warning("Please write something before submitting.")

    # Process the submitted answer
    if answer_text:
        st.session_state.interview_history.append({
            "question": st.session_state.current_question,
            "answer": answer_text,
        })

        if len(st.session_state.interview_history) >= TOTAL_QUESTIONS:
            st.session_state.interview_done = True
        else:
            with st.spinner("Generating next question…"):
                st.session_state.current_question = generate_next_question(
                    job["description"], resume_data, st.session_state.interview_history
                )
        st.rerun()

# ──────────────────────── INTERVIEW COMPLETE ─────────────────────────────────
else:
    st.balloons()
    st.markdown("## 🎉 Interview Complete!")
    st.write("Thank you for completing all questions. Generating your evaluation report…")

    with st.spinner("Our AI is evaluating your responses — this may take 20–30 seconds…"):
        try:
            evaluation = generate_final_evaluation(
                job["description"], resume_data, st.session_state.interview_history
            )

            from database import get_conn
            import json as _json
            with get_conn() as conn:
                row = conn.execute(
                    "SELECT score_breakdown FROM candidates WHERE id = ?",
                    (candidate["id"],),
                ).fetchone()
            score_data = _json.loads(row["score_breakdown"]) if row and row["score_breakdown"] else {}

            candidate_full = dict(candidate)
            candidate_full["job_title"] = job["title"]
            report_path = generate_candidate_report(
                candidate_full, resume_data, score_data, evaluation
            )

            complete_interview(
                st.session_state.interview_id,
                st.session_state.interview_history,
                evaluation,
                report_path,
            )
            update_candidate_status(candidate["id"], "Interviewed")

            # ── Results summary ──
            st.success("✅ Your responses have been recorded. The HR team will be in touch!")
            col1, col2, col3 = st.columns(3)
            col1.metric("Technical Score",     f"{evaluation.get('technical_score', '—')}/100")
            col2.metric("Communication Score", f"{evaluation.get('communication_score', '—')}/100")
            col3.metric("Overall Score",       f"{evaluation.get('overall_score', '—')}/100")

            st.write(f"**Recommendation:** {evaluation.get('recommendation')}")
            st.write(f"**Summary:** {evaluation.get('summary')}")

        except Exception as e:
            st.error(f"⚠️ Evaluation failed: {e}")
            st.info("Don't worry — your answers have been saved. HR will review them manually.")
