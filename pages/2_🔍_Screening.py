"""
IntelliHire — Resume Screening Page
Upload resumes, score them, then trigger the autonomous shortlisting agent.
"""
import json
import streamlit as st
from pathlib import Path

from database import (
    init_db, get_jobs, get_job, add_candidate, update_candidate_score,
    update_candidate_status, get_candidates_by_job, get_agent_runs_for_job,
)
from utils.resume_parser import parse_resume
from utils.scorer import score_candidate
from utils.email_service import send_interview_invite
from utils.auto_agent import run_shortlist_agent
from config import RESUME_DIR, DEFAULT_SHORTLIST_THRESHOLD

st.set_page_config(page_title="Screening — IntelliHire", page_icon="🔍", layout="wide")
init_db()

# ── Styling ──────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .stApp { background-color: #0f0f14; }
    section[data-testid="stSidebar"] { background-color: #16161d; }

    .agent-card {
        background: linear-gradient(135deg, #1a1030 0%, #1e1040 100%);
        border: 1.5px solid #6d28d9;
        border-radius: 16px;
        padding: 24px 28px;
        margin: 20px 0;
    }
    .agent-card h3 { color: #c4b5fd !important; margin: 0 0 6px; }
    .agent-card p  { color: #a3a3c2 !important; margin: 0; }

    .log-line {
        background: #0f0f18;
        border-left: 3px solid #6d28d9;
        border-radius: 0 8px 8px 0;
        padding: 7px 14px;
        margin: 4px 0;
        font-family: monospace;
        font-size: 13px;
        color: #d4d4f0 !important;
    }
    .result-shortlisted {
        background: #052e16; border: 1px solid #16a34a;
        border-radius: 10px; padding: 10px 16px; margin: 4px 0;
    }
    .result-skipped {
        background: #1c0606; border: 1px solid #b91c1c;
        border-radius: 10px; padding: 10px 16px; margin: 4px 0;
    }
    h1,h2,h3,p,span,label { color: #f0f0f5 !important; }
    .stButton > button {
        border-radius: 10px; font-weight: 600;
        transition: opacity .2s;
    }
    .stButton > button:hover { opacity: 0.85; }
</style>
""", unsafe_allow_html=True)

st.title("🔍 Resume Screening")
st.caption("Upload resumes, score them against a job, then let the AI agent shortlist and invite the best candidates.")

jobs = get_jobs()
if not jobs:
    st.warning("Please create a job first in the **Jobs** page.")
    st.stop()

job_map = {f"{j['title']} (#{j['id']})": j["id"] for j in jobs}
selected_label = st.selectbox("Select Job to screen candidates against", list(job_map.keys()))
job_id = job_map[selected_label]
job = get_job(job_id)

with st.expander("📄 View selected Job Description"):
    st.write(f"**Required Skills:** {job['required_skills']}")
    st.write(job["description"])

# ── Upload & Score ────────────────────────────────────────────────────────────
st.markdown("---")
st.subheader("📤 Upload Resumes")
uploaded_files = st.file_uploader(
    "Upload one or more resumes (PDF or DOCX)",
    type=["pdf", "docx"], accept_multiple_files=True,
)

if uploaded_files and st.button("🚀 Parse & Score Resumes", use_container_width=True):
    progress = st.progress(0, text="Starting…")
    total = len(uploaded_files)
    for idx, file in enumerate(uploaded_files):
        progress.progress(idx / total, text=f"Processing {file.name}…")
        try:
            save_path = RESUME_DIR / f"job{job_id}_{file.name}"
            with open(save_path, "wb") as f:
                f.write(file.getbuffer())

            parsed = parse_resume(str(save_path))
            candidate_id, token = add_candidate(
                job_id=job_id,
                name=parsed.get("name"),
                email=parsed.get("email"),
                phone=parsed.get("phone"),
                resume_path=str(save_path),
                parsed_data=parsed,
            )

            score_result = score_candidate(parsed, job["description"], job["required_skills"])
            update_candidate_score(
                candidate_id,
                score_result.get("overall_score"),
                score_result,
                score_result.get("reason"),
            )
            st.success(
                f"✅ {parsed.get('name') or file.name} "
                f"— Score: **{score_result.get('overall_score')}/100** "
                f"({score_result.get('recommendation')})"
            )
        except Exception as e:
            st.error(f"❌ Failed to process {file.name}: {e}")

    progress.progress(1.0, text="Done!")
    st.rerun()

# ── Ranked Candidates ─────────────────────────────────────────────────────────
st.markdown("---")
st.subheader("🏆 Ranked Candidates")

candidates = get_candidates_by_job(job_id)
screened_candidates = [c for c in candidates if c["score"] is not None and c["status"] == "Screened"]

if not candidates:
    st.info("No candidates screened yet for this job.")
else:
    threshold = st.slider("Manual shortlist threshold (score ≥)", 0, 100, DEFAULT_SHORTLIST_THRESHOLD)

    for c in candidates:
        score = c["score"] or 0
        badge = "🟢" if score >= threshold else "🟡" if score >= 40 else "🔴"
        status_color = {
            "Invited": "🔵",
            "Interviewed": "🟣",
            "Skipped by Agent": "⛔",
        }.get(c["status"], "")

        with st.expander(
            f"{badge} {c['name'] or 'Unnamed'} — Score: {score:.0f}/100 "
            f"— {status_color} {c['status']}"
        ):
            col1, col2 = st.columns([2, 1])
            with col1:
                st.write(f"**Email:** {c['email']}")
                st.write(f"**Phone:** {c['phone']}")
                st.write("**Reason for Score:**")
                st.info(c["score_reason"])
            with col2:
                breakdown = json.loads(c["score_breakdown"]) if c["score_breakdown"] else {}
                st.metric("Skills Match",      f"{breakdown.get('skills_score', '-')} /100")
                st.metric("Experience Match",  f"{breakdown.get('experience_score', '-')} /100")
                st.metric("Education Match",   f"{breakdown.get('education_score', '-')} /100")

            if breakdown:
                st.write("**Matched Skills:**", ", ".join(breakdown.get("matched_skills", [])) or "—")
                st.write("**Missing Skills:**",  ", ".join(breakdown.get("missing_skills", [])) or "—")

            # Manual invite button — only for Screened candidates above threshold
            if c["status"] == "Screened" and score >= threshold:
                if st.button("📧 Manual — Shortlist & Send Invite", key=f"invite_{c['id']}"):
                    if not c["email"]:
                        st.error("No email found for this candidate.")
                    else:
                        ok, msg = send_interview_invite(
                            c["email"], c["name"] or "Candidate",
                            job["title"], c["interview_token"],
                        )
                        if ok:
                            update_candidate_status(c["id"], "Invited")
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
            elif c["status"] not in ("Screened",):
                st.write(f"Status: **{c['status']}**")


# ══════════════════════════════════════════════════════════════════════════════
# 🤖  AUTONOMOUS AGENT SECTION
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("---")

st.markdown("""
<div class="agent-card">
    <h3>🤖 Autonomous Shortlisting Agent</h3>
    <p>
        The agent will analyse all <b>Screened</b> candidates comparatively against
        the job description, select the best fits using AI reasoning, send interview
        invitation emails automatically, and log every decision with a reason.
    </p>
</div>
""", unsafe_allow_html=True)

agent_runs = get_agent_runs_for_job(job_id)
if agent_runs:
    last = agent_runs[0]
    st.caption(
        f"Last agent run: **{last['created_at'][:16].replace('T', ' ')}** — "
        f"{last['shortlisted_count']} shortlisted · {last['skipped_count']} skipped "
        f"· {last['total_candidates']} total  |  "
        f"[View full log →](Agent_Log)"
    )

eligible_count = len(screened_candidates)
if eligible_count == 0:
    st.warning(
        "No eligible candidates (status = 'Screened' with a score). "
        "Upload and score resumes first, or reset statuses."
    )
else:
    st.info(
        f"**{eligible_count}** candidate(s) with status *Screened* are ready for the agent. "
        "Previously invited/skipped candidates are excluded."
    )

    col_btn, col_info = st.columns([2, 3])
    with col_btn:
        run_agent = st.button(
            "🤖 Run Agent — Analyse & Auto-Invite Top Candidates",
            use_container_width=True,
            type="primary",
            disabled=(eligible_count == 0),
        )
    with col_info:
        st.caption(
            "The agent selects candidates *relative to each other*, not just by a fixed threshold. "
            "All decisions are logged with AI-generated reasons."
        )

    if run_agent:
        st.markdown("### 📡 Agent Live Log")
        log_container = st.container()
        result = None

        # Run the agent and stream its log messages
        gen = run_shortlist_agent(job_id)
        log_lines = []
        try:
            while True:
                msg = next(gen)
                log_lines.append(msg)
                with log_container:
                    for line in log_lines:
                        st.markdown(f'<div class="log-line">{line}</div>',
                                    unsafe_allow_html=True)
        except StopIteration as stop:
            result = stop.value

        # ── Final summary card ────────────────────────────────────────────
        if result:
            st.markdown("---")
            st.subheader("📊 Agent Run Summary")

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Total Analysed",  result.total)
            m2.metric("✅ Shortlisted",   result.shortlisted)
            m3.metric("⏭️ Skipped",       result.skipped)
            m4.metric("⚠️ Errors",        len(result.errors))

            st.write(f"**Agent Reasoning:** {result.llm_reasoning}")

            st.markdown("#### Per-Candidate Decisions")
            for d in result.decisions:
                if d["decision"] == "shortlisted":
                    st.markdown(
                        f'<div class="result-shortlisted">'
                        f'✅ <b>{d["name"]}</b> &nbsp;|&nbsp; Score: {d["score"]}/100 &nbsp;|&nbsp; '
                        f'{"📬 Email sent" if d["email_ok"] else "⚠️ Email failed"}<br/>'
                        f'<span style="font-size:13px;color:#86efac">{d["reason"]}</span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f'<div class="result-skipped">'
                        f'⏭️ <b>{d["name"]}</b> &nbsp;|&nbsp; Score: {d["score"]}/100<br/>'
                        f'<span style="font-size:13px;color:#fca5a5">{d["reason"]}</span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

            if result.errors:
                st.error("**Errors during this run:**")
                for err in result.errors:
                    st.write(f"• {err}")

            st.success(
                f"✅ Run saved as Run #{result.run_id}. "
                f"View full history on the **Agent Log** page."
            )
            st.rerun()
