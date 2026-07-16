import streamlit as st
import pandas as pd

from database import init_db, get_all_candidates

st.set_page_config(page_title="Candidates — IntelliHire", page_icon="👥", layout="wide")
init_db()

st.title("👥 All Candidates")
st.caption("A unified view of every candidate across all job postings.")

candidates = get_all_candidates()
if not candidates:
    st.info("No candidates yet. Upload resumes in the **Screening** page.")
    st.stop()

df = pd.DataFrame([{
    "Name": c["name"],
    "Email": c["email"],
    "Job": c["job_title"],
    "Score": c["score"],
    "Status": c["status"],
    "Applied On": c["created_at"][:10],
} for c in candidates])

col1, col2, col3 = st.columns(3)
with col1:
    job_filter = st.multiselect("Filter by Job", options=sorted(df["Job"].unique()))
with col2:
    status_filter = st.multiselect("Filter by Status", options=sorted(df["Status"].unique()))
with col3:
    search = st.text_input("Search by name or email")

filtered = df.copy()
if job_filter:
    filtered = filtered[filtered["Job"].isin(job_filter)]
if status_filter:
    filtered = filtered[filtered["Status"].isin(status_filter)]
if search:
    mask = filtered["Name"].str.contains(search, case=False, na=False) | \
           filtered["Email"].str.contains(search, case=False, na=False)
    filtered = filtered[mask]

st.dataframe(
    filtered.sort_values("Score", ascending=False, na_position="last"),
    use_container_width=True, hide_index=True,
)

st.caption(f"Showing {len(filtered)} of {len(df)} candidates.")
