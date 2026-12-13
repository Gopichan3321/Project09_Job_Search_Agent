"""
app.py - Streamlit UI for the Job Search Assistant agent.

  pip install streamlit
  streamlit run src/app.py

Shows the chat, the agent's step-by-step trace (which tool, which arguments,
success or failure), and asks for approval before the tracker is changed.
"""
import json, sys
from pathlib import Path
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))
import config
from agent import get_agent
from tools import list_applications, PROFILE

st.set_page_config(page_title="Job Search Agent", page_icon="🧭", layout="wide")
st.session_state.setdefault("messages", [])
st.session_state.setdefault("approve_writes", False)


def confirm(tool, args):
    return st.session_state.approve_writes


if "agent" not in st.session_state:
    st.session_state.agent = get_agent(confirm=confirm)
agent = st.session_state.agent

with st.sidebar:
    st.header("🧭 Job Search Agent")
    st.caption(f"Mode: **{agent.name}**")
    st.write(f"**Candidate:** {PROFILE['name']} · {PROFILE['current_title']} · {PROFILE['years_experience']} yrs")
    st.write("**Prefers:** " + ", ".join(PROFILE["preferences"]["cities"]) + f" · ≥ {PROFILE['preferences']['min_salary_lpa']} LPA")
    st.session_state.approve_writes = st.toggle("Allow the agent to update my tracker", value=st.session_state.approve_writes,
                                                help="Human-in-the-loop: when off, any change to the tracker is declined.")
    st.subheader("Application tracker")
    st.dataframe(pd.DataFrame(list_applications()["applications"])[["job_id", "company", "status"]], hide_index=True, use_container_width=True)
    for e in ["Find data analyst jobs in Hyderabad or Bengaluru", "Is the second one a good fit?", "Write a cover letter for the first one",
              "Save the first one as Applied", "Salary for Data Analyst in Bengaluru?", "Skills to learn for Data Scientist?"]:
        if st.button(e, use_container_width=True):
            st.session_state.pending = e

st.title("Your AI job-search assistant")
for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m.get("trace"):
            with st.expander(f"Agent steps ({len(m['trace'])})"):
                st.dataframe(pd.DataFrame([{"step": s["step"], "tool": s["tool"], "input": json.dumps(s["input"]), "ok": s["ok"], "ms": s["ms"]}
                                           for s in m["trace"]]), hide_index=True, use_container_width=True)

q = st.chat_input("Ask me to find jobs, check fit, write a cover letter ...") or st.session_state.pop("pending", None)
if q:
    st.session_state.messages.append({"role": "user", "content": q})
    with st.spinner("Thinking and using tools ..."):
        out = agent.run(q)
    st.session_state.messages.append({"role": "assistant", "content": out["answer"], "trace": out["trace"]})
    st.rerun()
