import streamlit as st
from database import init_db, add_job, get_jobs
from utils.jd_generator import generate_job_description

st.set_page_config(page_title="Jobs — IntelliHire", page_icon="📋", layout="wide")
init_db()

st.title("📋 Job Postings")
st.caption("Create a job manually, or let AI generate a full Job Description for you.")

mode = st.radio("How would you like to create the job?",
                 ["✍️ Write it myself", "🤖 Generate with AI"], horizontal=True)

with st.form("job_form", clear_on_submit=False):
    if mode == "✍️ Write it myself":
        title = st.text_input("Job Title*", placeholder="e.g. Senior Backend Developer")
        required_skills = st.text_input("Key Required Skills (comma separated)",
                                         placeholder="Python, Django, PostgreSQL, AWS")
        description = st.text_area("Full Job Description*", height=250,
                                    placeholder="Paste or write the full JD here...")
        submitted = st.form_submit_button("💾 Save Job", use_container_width=True)

        if submitted:
            if not title or not description:
                st.error("Please fill in the Job Title and Description.")
            else:
                add_job(title, description, required_skills)
                st.success(f"✅ Job '{title}' created successfully!")
                st.rerun()

    else:
        title = st.text_input("Job Title*", placeholder="e.g. Data Analyst")
        key_skills = st.text_input("Key Skills / Technologies*", placeholder="SQL, Excel, Power BI, Python")
        experience_level = st.selectbox("Experience Level",
                                         ["Entry Level", "Mid Level", "Senior", "Lead / Manager"])
        extra_notes = st.text_area("Any extra notes for the AI (optional)", height=80)
        submitted = st.form_submit_button("✨ Generate Job Description", use_container_width=True)

        if submitted:
            if not title or not key_skills:
                st.error("Please fill in Job Title and Key Skills.")
            else:
                with st.spinner("Generating job description with Claude..."):
                    try:
                        jd = generate_job_description(title, key_skills, experience_level, extra_notes)
                        st.session_state["generated_jd"] = jd
                    except Exception as e:
                        st.error(f"Failed to generate JD: {e}")

# Preview + confirm save for AI-generated JD
if "generated_jd" in st.session_state:
    jd = st.session_state["generated_jd"]
    st.markdown("---")
    st.subheader("🔎 Preview Generated Job Description")
    st.markdown(f"### {jd.get('title')}")
    st.write(jd.get("summary"))
    st.write("**Responsibilities**")
    for r in jd.get("responsibilities", []):
        st.write(f"- {r}")
    st.write("**Required Skills**")
    st.write(", ".join(jd.get("required_skills", [])))
    st.write("**Preferred Skills**")
    st.write(", ".join(jd.get("preferred_skills", [])))
    st.write("**Qualifications**")
    for q in jd.get("qualifications", []):
        st.write(f"- {q}")

    if st.button("✅ Confirm & Save This Job", use_container_width=True):
        add_job(jd.get("title"), jd.get("full_text"), ", ".join(jd.get("required_skills", [])))
        del st.session_state["generated_jd"]
        st.success("Job saved successfully!")
        st.rerun()

st.markdown("---")
st.subheader("📂 Existing Jobs")
jobs = get_jobs()
if not jobs:
    st.info("No jobs created yet.")
else:
    for job in jobs:
        with st.expander(f"💼 {job['title']}  —  created {job['created_at'][:10]}"):
            st.write(f"**Required Skills:** {job['required_skills']}")
            st.write(job["description"])
