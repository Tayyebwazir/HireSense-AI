"""
IntelliHire — Agent Run History Dashboard
Shows every autonomous agent run, the AI's overall reasoning, and each
per-candidate shortlist / skip decision with its LLM-generated reason.
"""
import streamlit as st

from database import init_db, get_all_agent_runs, get_decisions_for_run, get_job

st.set_page_config(page_title="Agent Log — IntelliHire", page_icon="🤖", layout="wide")
init_db()

# ── Styling ───────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .stApp { background-color: #0f0f14; }
    section[data-testid="stSidebar"] { background-color: #16161d; }

    .run-header {
        background: linear-gradient(135deg, #1a1030 0%, #1e1a40 100%);
        border: 1.5px solid #6d28d9;
        border-radius: 14px;
        padding: 18px 24px;
        margin-bottom: 8px;
    }
    .run-header h3 { color: #c4b5fd !important; margin: 0 0 4px; }
    .run-header p  { color: #a3a3c2 !important; margin: 2px 0; font-size: 14px; }

    .decision-shortlisted {
        background: #052e16;
        border: 1px solid #16a34a;
        border-radius: 10px;
        padding: 12px 18px;
        margin: 5px 0;
    }
    .decision-skipped {
        background: #1c0606;
        border: 1px solid #b91c1c;
        border-radius: 10px;
        padding: 12px 18px;
        margin: 5px 0;
    }
    .reasoning-box {
        background: #12121c;
        border-left: 4px solid #7c3aed;
        border-radius: 0 10px 10px 0;
        padding: 12px 18px;
        margin: 10px 0 16px;
        color: #c4b5fd !important;
        font-style: italic;
    }
    .stat-pill {
        display: inline-block;
        background: #1e1e2e;
        border: 1px solid #2a2a3e;
        border-radius: 999px;
        padding: 3px 14px;
        font-size: 13px;
        color: #d4d4f0 !important;
        margin: 2px 4px;
    }
    h1,h2,h3,p,span,label { color: #f0f0f5 !important; }
</style>
""", unsafe_allow_html=True)

st.title("🤖 Agent Run History")
st.caption(
    "Every autonomous shortlisting run — see the AI's reasoning and per-candidate "
    "decisions across all jobs."
)

runs = get_all_agent_runs()

if not runs:
    st.info(
        "No agent runs yet. Go to the **Screening** page, upload & score some resumes, "
        "then click **🤖 Run Agent**."
    )
    st.stop()

# ── Global stats banner ───────────────────────────────────────────────────────
total_runs = len(runs)
total_shortlisted = sum(r["shortlisted_count"] for r in runs)
total_skipped = sum(r["skipped_count"] for r in runs)
total_processed = sum(r["total_candidates"] for r in runs)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Agent Runs",   total_runs)
col2.metric("Total Processed",    total_processed)
col3.metric("✅ Total Shortlisted", total_shortlisted)
col4.metric("⏭️ Total Skipped",    total_skipped)

st.markdown("---")

# ── Filter ───────────────────────────────────────────────────────────────────
job_titles = sorted({r["job_title"] for r in runs})
job_filter = st.multiselect("Filter by Job", job_titles, default=[])

filtered_runs = [r for r in runs if not job_filter or r["job_title"] in job_filter]
st.caption(f"Showing **{len(filtered_runs)}** run(s)")

# ── Run cards ────────────────────────────────────────────────────────────────
for run in filtered_runs:
    run_date = run["created_at"][:16].replace("T", " at ")

    # Header
    st.markdown(f"""
    <div class="run-header">
        <h3>💼 {run['job_title']}</h3>
        <p>
            🕐 {run_date} &nbsp;·&nbsp;
            <span class="stat-pill">📋 {run['total_candidates']} candidates</span>
            <span class="stat-pill">✅ {run['shortlisted_count']} shortlisted</span>
            <span class="stat-pill">⏭️ {run['skipped_count']} skipped</span>
            &nbsp;·&nbsp; Run #{run['id']}
        </p>
    </div>
    """, unsafe_allow_html=True)

    # AI reasoning
    if run["llm_reasoning"]:
        st.markdown(
            f'<div class="reasoning-box">🧠 <b>Agent Reasoning:</b> {run["llm_reasoning"]}</div>',
            unsafe_allow_html=True,
        )

    # Per-candidate decisions
    decisions = get_decisions_for_run(run["id"])
    if decisions:
        col_left, col_right = st.columns(2)

        shortlisted_d = [d for d in decisions if d["decision"] == "shortlisted"]
        skipped_d     = [d for d in decisions if d["decision"] != "shortlisted"]

        with col_left:
            st.markdown(f"**✅ Shortlisted ({len(shortlisted_d)})**")
            if shortlisted_d:
                for d in shortlisted_d:
                    email_badge = "📬" if d["email_sent"] else "⚠️ No email"
                    st.markdown(
                        f'<div class="decision-shortlisted">'
                        f'<b>{d["candidate_name"] or "Unknown"}</b> &nbsp; '
                        f'<span style="color:#86efac">Score: {d["score"] or "—":.0f}/100</span> '
                        f'&nbsp;{email_badge}<br/>'
                        f'<span style="font-size:12px;color:#a7f3d0">{d["reason"] or ""}</span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
            else:
                st.write("None shortlisted in this run.")

        with col_right:
            st.markdown(f"**⏭️ Skipped ({len(skipped_d)})**")
            if skipped_d:
                for d in skipped_d:
                    st.markdown(
                        f'<div class="decision-skipped">'
                        f'<b>{d["candidate_name"] or "Unknown"}</b> &nbsp; '
                        f'<span style="color:#fca5a5">Score: {d["score"] or "—":.0f}/100</span><br/>'
                        f'<span style="font-size:12px;color:#fecaca">{d["reason"] or ""}</span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
            else:
                st.write("No candidates skipped.")
    else:
        st.write("No decision details for this run.")

    st.markdown("<hr style='border-color:#1e1e2e;margin:24px 0'>", unsafe_allow_html=True)
