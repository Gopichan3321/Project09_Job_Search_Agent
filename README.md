# 🧭 Job Search Assistant: Python + Agentic AI (Claude tool use)

**Project 9 of 10 · Data Analytics Portfolio**

An AI **agent** that does the job hunt with you. It searches postings, scores them against your resume, checks salary benchmarks, finds skill gaps, writes tailored cover letters and keeps your application tracker up to date. It decides which tools to use, reads the results, and asks your permission before changing anything.

| | |
|---|---|
| **Tools** | Python · Anthropic Claude API (tool use) · SQLite · pandas · matplotlib/seaborn · Streamlit |
| **Data** | 320 fictional job postings (8 roles, 8 Indian cities, 20 companies) · a fictional candidate profile · application tracker |
| **Agent** | 8 tools · agent loop with step budget · conversation memory · human approval for writes · full step trace |
| **Outputs** | Executed notebook · terminal chat · Streamlit app · cover letters · 10-slide deck |

> ### ⚠️ Two run modes
> * **Claude mode:** paste your key in **`src/config.py`** → `API_KEY = "sk-ant-..."`. Claude decides which tools to call.
> * **Demo mode:** with no key, a rule-based planner picks the tools. Everything else is identical (tools, database, approval gate, trace).
>
> **The traces and scenario results saved here come from DEMO MODE**, because the build environment could not reach the Claude API. The Claude agent loop (tool_use → tool_result messages, error results, declined writes, step budget, memory trimming) was tested against a mocked API client, not the live service. The job-market analysis is real analysis of the database.
>
> 🔑 **Delete your key from `config.py` before pushing to GitHub or sharing.**

---

## 1. Problem
Job hunting is a chain of small tasks: search, read, compare with your resume, check pay, write a letter, track the application. A chatbot can only *talk* about it. An **agent** can *do* it, by calling real tools on live data in a loop until the task is done.

## 2. Data
`src/generate_data.py` creates `data/jobs.db` (SQLite):
* **jobs:** 320 postings. Roles: Data Analyst, Business Analyst, Data Scientist, ML Engineer, GenAI Engineer, Data Engineer, BI Developer, Product Analyst. Cities: Hyderabad, Bengaluru, Pune, Chennai, Mumbai, Gurugram, Noida, Kochi. Each posting has experience range, salary range (LPA), skills, work mode and date.
* **applications:** the tracker, seeded with 3 entries.
* `data/candidate_profile.json`: a fictional Data Analyst with 2 years' experience. Skills, achievements, preferences (Hyderabad/Bengaluru, remote OK, ≥ 7 LPA).

All companies, people and numbers are invented.

## 3. Actions taken: agent design
**Tools** (`src/tools.py`), each a Python function with a JSON schema:

| Tool | Does | Side effects |
|---|---|---|
| `search_jobs` | keyword/city/mode/salary/experience/recency filters | read |
| `get_job_details` | full posting | read |
| `match_resume` | match score 0-100, matched and missing skills, experience/salary/location fit | read |
| `salary_insights` | P25 / median / P75 by role, city, experience | read |
| `skill_gap_report` | most-demanded skills vs your resume | read |
| `list_applications` | tracker contents | read |
| `draft_cover_letter` | tailored letter from real achievements (writer sub-model in Claude mode) | writes a file |
| `track_application` | add or update the tracker | **writes, requires your approval** |

**Agent loop** (`src/agent.py → ClaudeAgent.run`): Claude gets the system prompt (role, profile, rules), the tool schemas and the conversation. While `stop_reason == "tool_use"`, Python runs the requested tools and returns results, **including errors**, as `tool_result` messages. The loop ends when Claude answers or the **8-call budget** is reached.

**Guardrails:** human approval before writes · step budget · tool errors fed back for self-correction · schema enums · "never invent job ids or salaries" · full trace (tool, arguments, ok, ms) · short-term memory trimmed to control tokens.

## 4. Results / project outcomes
**Job market (real analysis of the database)**
* Median salary mid-points: GenAI Engineer **18.3 LPA** > ML Engineer 13.8 > Product Analyst 13.3 > Data Scientist 13.0 > Data Engineer 12.4 > Business Analyst 11.4 > BI Developer 9.5 > Data Analyst **9.1**.
* Skills that set candidates apart beyond the must-haves: Tableau and Statistics (analysts), scikit-learn and Deep Learning (data scientists), AWS and FastAPI (GenAI engineers).

**Agent session (demo mode)**
* *"Find data analyst jobs in Hyderabad or Bengaluru"* → 1 search + 7 resume matches → ranked list (top: J0103, Bluepeak Analytics, 8-10.2 LPA, match 100/100).
* *"Is the second one a good fit?"* → memory resolves "second one" → `match_resume(J0305)`.
* *"Save the first one as Applied"* → approval requested → tracker updated. When approval is declined, nothing is written (tested).
* Bad inputs (unknown job id, invalid status) come back as readable errors, not crashes.

**Scenario evaluation:** 10 tasks, each checking the right tool(s) **and** the right facts in the answer. **100% pass in demo mode, avg 3.0 tool calls.** This is expected, because the demo planner was written for these request types. It shows the harness and tools work. Run it with Claude for the real measurement, then add open-ended tasks.

## 5. Recommendations / next steps
1. **Run on Claude and stress-test** with open-ended goals ("I'd relocate to Pune for 12+ LPA: best options and what should I learn first?").
2. **Plug in real job sources** (job-board APIs) behind the same `search_jobs` schema.
3. **Add actions behind the same approval gate:** email drafts, follow-up reminders.
4. **Split into specialist agents:** researcher, writer and skills coach under an orchestrator (Project 10 explores multi-agent design).

## 6. How to run
```bash
pip install -r requirements.txt
python src/generate_data.py          # (re)create the database and a clean tracker
# optional: API_KEY = "sk-ant-..." in src/config.py

python src/chat.py --trace           # terminal chat, shows every tool call
streamlit run src/app.py             # web app with trace and an approval toggle
jupyter notebook notebooks/job_search_agent.ipynb
```
Try: *Find data analyst jobs in Hyderabad or Bengaluru* → *Is the second one a good fit?* → *Write a cover letter for the first one* → *Save the first one as Applied* → *Show my application tracker*.

**Make it yours:** edit `data/candidate_profile.json` with your own skills and preferences.

## 7. Project structure
```
Project09_Job_Search_Agent/
├── README.md · requirements.txt
├── src/
│   ├── config.py          ← API key + agent settings (the only file to edit)
│   ├── tools.py           ← 8 tools + JSON schemas
│   ├── agent.py           ← ClaudeAgent (tool-use loop) + DemoAgent (rule-based planner)
│   ├── chat.py · app.py   ← terminal and Streamlit interfaces
│   ├── generate_data.py   ← job DB + candidate profile
│   └── build_notebook.py · build_ppt.js
├── data/jobs.db · data/candidate_profile.json · data/key_results.json
├── notebooks/job_search_agent.ipynb   ← executed (demo mode)
├── outputs/cover_letter_J0103.md      ← example generated letter
├── images/ (market overview, skill demand, agent trace)
└── presentation/Job_Search_Agent_Presentation.pptx
```

## 8. Limitations
* Fictional postings; a real deployment needs real job sources and up-to-date data.
* The demo planner only understands a fixed set of request types; the LLM agent is what handles open-ended goals.
* Resume matching is skill-keyword based; for richer matching, reuse the evidence-based screener from Project 7.

## 9. Resume bullet
> Built a tool-using AI agent on the Claude API that searches 320 job postings, scores fit against a resume, benchmarks salaries, finds skill gaps, drafts cover letters and updates an application tracker. Designed 8 schema-defined tools, an agent loop with step budget, error recovery and human approval for writes, conversation memory and step traces, plus a 10-scenario evaluation harness and a Streamlit UI.
