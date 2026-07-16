"""
IntelliHire - AI Powered Recruitment System
Main entry point / Home Dashboard
Run with: streamlit run app.py
"""
import streamlit as st
from database import init_db, get_dashboard_stats, get_all_candidates, get_all_interviews

st.set_page_config(
    page_title="IntelliHire — AI Recruitment System",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()

# ---------------- Global Styling (dark purple theme) ----------------
st.markdown("""
<style>
    .stApp { background-color: #0f0f14; }
    section[data-testid="stSidebar"] { background-color: #16161d; }

    .hero-banner {
        background: linear-gradient(90deg, #4b2fd4 0%, #7b3fe4 50%, #a95cf0 100%);
        padding: 40px; border-radius: 16px; margin-bottom: 24px;
    }
    .hero-banner h1 { color: white; margin: 0; font-size: 32px; }
    .hero-banner p { color: #e5d9ff; margin-top: 6px; }

    .metric-card {
        background-color: #1a1a24; border: 1px solid #2a2a38;
        border-radius: 14px; padding: 20px 22px; text-align: left;
    }
    .metric-card .label { color: #9d9dab; font-size: 14px; }
    .metric-card .value { color: white; font-size: 34px; font-weight: 700; margin-top: 6px; }

    .section-card {
        background-color: #1a1a24; border: 1px solid #2a2a38;
        border-radius: 14px; padding: 20px 22px; margin-top: 10px;
    }
    h1, h2, h3, p, span, label { color: #f0f0f5 !important; }
</style>
""", unsafe_allow_html=True)

# ---------------- Sidebar brand ----------------
with st.sidebar:
    st.markdown("### ⚡ IntelliHire")
    st.caption("AI Recruitment System")
    st.divider()
    st.caption("Navigate using the pages above:\n\n"
               "📋 Jobs · 🔍 Screening · 👥 Candidates · 🎙️ Interview (candidate link) · "
               "📊 Reports · ⚙️ Settings")

# ---------------- Hero ----------------
st.markdown("""
<div class="hero-banner">
    <h1>Welcome to IntelliHire 👋</h1>
    <p>Your AI-powered, end-to-end recruitment workflow — from resume screening to interview evaluation.</p>
</div>
""", unsafe_allow_html=True)

# ---------------- Stats ----------------
stats = get_dashboard_stats()
c1, c2, c3, c4 = st.columns(4)
for col, label, value, icon in [
    (c1, "Active Jobs", stats["active_jobs"], "💼"),
    (c2, "Total Candidates", stats["total_candidates"], "👥"),
    (c3, "Interviews Scheduled", stats["interviews_scheduled"], "🎙️"),
    (c4, "Screening Rate", f"{stats['screening_rate']}%", "📈"),
]:
    with col:
        st.markdown(f"""
        <div class="metric-card">
            <div class="label">{icon} {label}</div>
            <div class="value">{value}</div>
        </div>
        """, unsafe_allow_html=True)

st.write("")

# ---------------- Recent Activity ----------------
st.markdown('<div class="section-card">', unsafe_allow_html=True)
st.subheader("Recent Activity")

candidates = get_all_candidates()
interviews = get_all_interviews()

if not candidates and not interviews:
    st.info("No recent activity yet. Go to **Jobs** to create your first job posting, "
            "then head to **Screening** to upload resumes.")
else:
    if candidates:
        st.write("**Recently Screened Candidates**")
        for c in candidates[:5]:
            score_txt = f"{c['score']:.0f}/100" if c["score"] is not None else "Not scored"
            st.write(f"- {c['name'] or 'Unnamed'} — *{c['job_title']}* — Score: **{score_txt}** — Status: {c['status']}")
    if interviews:
        st.write("**Recent Interviews**")
        for i in interviews[:5]:
            st.write(f"- {i['candidate_name']} — *{i['job_title']}* — {i['status']}")

st.markdown('</div>', unsafe_allow_html=True)
