import json
from pathlib import Path
import streamlit as st

from database import init_db, get_all_interviews

st.set_page_config(page_title="Reports — IntelliHire", page_icon="📊", layout="wide")
init_db()

st.title("📊 Interview Reports Dashboard")
st.caption("Review AI interview evaluations and download candidate reports.")

interviews = get_all_interviews()

if not interviews:
    st.info("No interviews conducted yet.")
    st.stop()

status_filter = st.selectbox("Filter by status", ["All", "Completed", "In Progress"])

for i in interviews:
    if status_filter != "All" and i["status"] != status_filter:
        continue

    with st.expander(f"🧑‍💼 {i['candidate_name']} — {i['job_title']} — {i['status']}"):
        if i["evaluation"]:
            ev = json.loads(i["evaluation"])
            col1, col2, col3 = st.columns(3)
            col1.metric("Technical Score", f"{ev.get('technical_score', '-')}/100")
            col2.metric("Communication Score", f"{ev.get('communication_score', '-')}/100")
            col3.metric("Overall Score", f"{ev.get('overall_score', '-')}/100")

            st.write(f"**Recommendation:** {ev.get('recommendation')}")
            st.write(f"**Summary:** {ev.get('summary')}")

            c1, c2 = st.columns(2)
            with c1:
                st.write("**Strengths**")
                for s in ev.get("strengths", []):
                    st.write(f"- {s}")
            with c2:
                st.write("**Weaknesses**")
                for w in ev.get("weaknesses", []):
                    st.write(f"- {w}")

            if i["report_path"] and Path(i["report_path"]).exists():
                with open(i["report_path"], "rb") as f:
                    st.download_button(
                        "⬇️ Download Full Evaluation Report (PDF)",
                        data=f.read(),
                        file_name=Path(i["report_path"]).name,
                        mime="application/pdf",
                        key=f"dl_{i['id']}",
                    )
        else:
            st.write("Interview still in progress — no evaluation yet.")
