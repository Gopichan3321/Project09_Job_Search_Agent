"""Builds notebooks/job_search_agent.ipynb (then executed with nbconvert)."""
import nbformat as nbf
from pathlib import Path

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md("""
# 🧭 Job Search Assistant: Python + Agentic AI (Claude tool use)
**Project 9 of 10 · Data Analytics Portfolio**

**Problem:** job hunting is a multi-step chore: search several boards, read each posting, compare it with your resume, check whether the salary is fair, write a tailored cover letter, and keep track of where you applied. A chatbot can *talk* about this. An **agent** can *do* it, by calling tools, reading the results, and deciding the next step.

| Agentic AI concept | In this project |
|---|---|
| **Tools** (functions + JSON schemas) | 8 tools in `src/tools.py`: search, details, resume match, salary, skill gap, tracker read/write, cover letter |
| **Agent loop** (reason → act → observe → repeat) | `ClaudeAgent.run` in `src/agent.py` |
| **Planning** | system prompt: search → match top results → rank |
| **Memory** | short-term: conversation history; long-term: candidate profile + SQLite tracker |
| **Error recovery** | tool errors go back to the model as `is_error` results so it can fix its arguments |
| **Guardrails** | step budget (8), schema-validated arguments, no invented facts, **human approval for writes** |
| **Sub-agent / delegation** | cover letters written by a separate, cheaper writer model |
| **Observability** | full trace of every step: tool, arguments, success, latency |

> **Run mode:** with an Anthropic key in `src/config.py`, Claude decides which tools to call. Without a key, a **DEMO MODE** rule-based planner picks the tools, and everything else is identical (same tools, same database, approval gate and trace). **The traces saved in this notebook come from DEMO MODE.** The market analysis in §1 is real analysis of the job database.
""")

code("""
import sys, json, sqlite3, subprocess
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib.pyplot as plt, seaborn as sns

BASE = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(BASE / "src"))
subprocess.run([sys.executable, str(BASE / "src/generate_data.py")], check=True)   # fresh database -> repeatable run
import config
from tools import TOOLS, tool_specs, PROFILE, search_jobs, match_resume
from agent import get_agent, SYSTEM

IMG = BASE / "images"; IMG.mkdir(exist_ok=True)
sns.set_theme(style="whitegrid")
PURPLE, TEAL, AMBER, GREY, RED = "#6D28D9", "#0D9488", "#F59E0B", "#94A3B8", "#DC2626"
def save(fig, name):
    fig.tight_layout(); fig.savefig(IMG / f"{name}.png", dpi=150); plt.show()

con = sqlite3.connect(config.DB_PATH)
jobs = pd.read_sql("SELECT * FROM jobs", con)
jobs["salary_mid"] = (jobs.salary_min_lpa + jobs.salary_max_lpa) / 2
print(f"{len(jobs)} postings · {jobs.company.nunique()} companies · {jobs.city.nunique()} cities")
print("Candidate:", PROFILE["name"], "|", PROFILE["current_title"], PROFILE["years_experience"], "yrs |", ", ".join(PROFILE["skills"]))
""")

md("## 1. The job market the agent works with (SQL + pandas analysis)")
code("""
fig, ax = plt.subplots(1, 2, figsize=(13, 4.2))
order = jobs.groupby("role_family").salary_mid.median().sort_values().index
sns.boxplot(data=jobs, y="role_family", x="salary_mid", order=order, color="#DDD6FE", ax=ax[0], showfliers=False)
ax[0].set_xlabel("Salary mid-point (LPA)"); ax[0].set_ylabel(""); ax[0].set_title("Salary by role family", loc="left", fontweight="bold")
cnt = jobs.city.value_counts()
ax[1].barh(cnt.index[::-1], cnt.values[::-1], color=PURPLE); ax[1].set_title("Postings by city", loc="left", fontweight="bold")
save(fig, "01_market_overview")
""")
code("""
from collections import Counter
rows = []
for rf, g in jobs.groupby("role_family"):
    c = Counter(s.strip() for sk in g.skills for s in sk.split(","))
    for s, n in c.items():
        rows.append({"role": rf, "skill": s, "pct": n / len(g) * 100})
sk = pd.DataFrame(rows)
extras = sk[sk.pct < 100]                         # drop each role's universal must-haves
top_skills = extras.groupby("skill").pct.max().sort_values(ascending=False).head(14).index
heat = extras[extras.skill.isin(top_skills)].pivot_table(index="skill", columns="role", values="pct", fill_value=0).loc[top_skills]
fig, ax = plt.subplots(figsize=(11, 5.5))
sns.heatmap(heat, annot=True, fmt=".0f", cmap="Purples", cbar_kws={"label": "% of postings"}, ax=ax)
ax.set_title("Beyond the must-haves: extra skills employers ask for (% of postings)", loc="left", fontweight="bold"); ax.set_xlabel(""); ax.set_ylabel("")
plt.xticks(rotation=30, ha="right")
save(fig, "02_skill_demand")
""")
md("Every role has a fixed set of must-haves (SQL, Python and Power BI for analysts; LLM, RAG and prompt engineering for GenAI). The heatmap shows the **extras** that separate candidates: Tableau and Statistics for analysts, scikit-learn and Deep Learning for data scientists, AWS and FastAPI for GenAI engineers. The agent's `skill_gap_report` tool uses exactly this data.")

md("## 2. Tools: the agent's hands")
code("""
pd.DataFrame([{"tool": t["name"], "writes data": t["name"] == "track_application",
               "arguments": ", ".join(t["input_schema"]["properties"]), "description": t["description"][:95]} for t in tool_specs()])
""")
code("""
# tools are ordinary, testable Python functions
res = search_jobs("data analyst", city="Hyderabad", min_salary_lpa=7, max_experience=2, limit=3)
print(json.dumps(res, indent=1)[:700])
print(json.dumps(match_resume(res["jobs"][0]["job_id"]), indent=1))
""")
md("""
The LLM never touches the database directly. It can only call these functions with **schema-validated arguments**. The schemas are the contract: name, description (when to use it) and typed parameters with enums.
""")

md("""
## 3. The agent loop
```python
while True:
    response = client.messages.create(model, system=SYSTEM, tools=tool_specs(), messages=messages)
    if response.stop_reason != "tool_use":        # the model is done -> final answer
        break
    for call in tool_use_blocks(response):
        if call.name in WRITE_TOOLS and not confirm(call):   # human-in-the-loop
            result = "user declined"
        else:
            try:    result = TOOLS[call.name](**call.input)
            except Exception as e: result = {"error": str(e)}   # model sees the error and can recover
        messages.append(tool_result(call.id, result))
    if steps > MAX_STEPS: stop                     # budget guardrail
```
""")
code("print(SYSTEM[:1400] + ' ...')")

md("## 4. A multi-turn session (with trace)")
code("""
approvals = []
def auto_approve(tool, args):
    approvals.append((tool, args)); print(f"   ⚠ approval requested: {tool}({args}) -> approved (notebook demo)"); return True

agent = get_agent(confirm=auto_approve)
print("Mode:", agent.name, "\\n")
session = ["Find data analyst jobs in Hyderabad or Bengaluru for me",
           "Is the second one a good fit for me?",
           "Write a concise cover letter for the first one",
           "Save the first one as Applied",
           "Show my application tracker"]
transcript = []
for q in session:
    out = agent.run(q)
    transcript.append({"user": q, **out})
    print(f"🧑 {q}")
    for s in out["trace"]:
        print(f"   🔧 step {s['step']}: {s['tool']}({json.dumps(s['input'])}) -> {'ok' if s['ok'] else 'FAILED'}")
    print(f"🤖 {out['answer'][:700]}\\n")
""")
code("""
tr = pd.DataFrame([{"turn": i + 1, "user": t["user"][:45], "step": s["step"], "tool": s["tool"], "ok": s["ok"], "ms": s["ms"]}
                   for i, t in enumerate(transcript) for s in t["trace"]])
fig, ax = plt.subplots(figsize=(10, 3.6))
colors = {t: c for t, c in zip(TOOLS, sns.color_palette("Set2", len(TOOLS)))}
y = 0
for i, t in enumerate(transcript):
    for s in t["trace"]:
        ax.barh(len(transcript) - i, 1, left=s["step"] - 1, color=colors[s["tool"]], edgecolor="white")
ax.set_yticks(range(1, len(transcript) + 1), [t["user"][:38] for t in transcript][::-1], fontsize=9)
ax.set_xlabel("tool calls in this turn")
handles = [plt.Rectangle((0, 0), 1, 1, color=colors[t]) for t in tr.tool.unique()]
ax.legend(handles, tr.tool.unique(), fontsize=8, loc="lower right")
ax.set_title("Agent trace: which tools each request needed", loc="left", fontweight="bold")
save(fig, "03_agent_trace")
""")
md("A broad request (\"find jobs for me\") fans out into a search plus one `match_resume` per promising result, up to the step budget. Narrow requests take a single tool call. Pronouns like *\"the second one\"* resolve through memory of the last search.")

md("## 5. Guardrails in action")
code("""
deny = get_agent(confirm=lambda t, a: False)
deny.run("Find data analyst jobs in Hyderabad")
out = deny.run("Save the first one as Applied")
print("Write declined →", out["answer"])
print("Tracker unchanged:", pd.read_sql("SELECT COUNT(*) n FROM applications", sqlite3.connect(config.DB_PATH)).n[0], "rows")

from agent import _execute
res, ok = _execute("match_resume", {"job_id": "J9999"}, lambda *a: True)
print("\\nBad tool input → returned to the model as an error, not a crash:", res)
res, ok = _execute("track_application", {"job_id": "J0103", "status": "Hired!"}, lambda *a: True)
print("Invalid status →", res)
""")

md("""
## 6. Evaluation: 10 task scenarios
Each scenario checks that the agent picked the right tool(s) **and** that the answer contains the right facts from the tools. Re-run with your key to evaluate Claude on the same tasks.
""")
code("""
subprocess.run([sys.executable, str(BASE / "src/generate_data.py")], check=True, capture_output=True)
SCEN = [
    ("Find data analyst jobs in Hyderabad or Bengaluru for me", {"search_jobs", "match_resume"}, lambda a: "J0" in a and "match" in a.lower()),
    ("Show remote data analyst jobs", {"search_jobs"}, lambda a: "Remote" in a),
    ("Any GenAI engineer jobs posted this week?", {"search_jobs"}, lambda a: "GenAI" in a),
    ("Is J0103 a good fit for me?", {"match_resume"}, lambda a: "/100" in a),
    ("Tell me about job J0043", {"get_job_details"}, lambda a: "Trident Payments" in a),
    ("What salary should I expect as a Data Analyst in Bengaluru?", {"salary_insights"}, lambda a: "median" in a.lower()),
    ("Which skills should I learn to become a Data Scientist?", {"skill_gap_report"}, lambda a: "Machine Learning" in a),
    ("Write an enthusiastic cover letter for J0103", {"draft_cover_letter"}, lambda a: "Bluepeak" in a),
    ("Mark J0103 as Interview", {"track_application"}, lambda a: "Interview" in a),
    ("Show my application tracker", {"list_applications"}, lambda a: "J0103" in a and "Interview" in a),
]
ev_agent = get_agent(confirm=lambda t, a: True)
rows = []
for q, exp_tools, check in SCEN:
    out = ev_agent.run(q)
    used = {s["tool"] for s in out["trace"]}
    rows.append({"task": q, "expected_tools": ", ".join(sorted(exp_tools)), "tools_used": ", ".join(sorted(used)),
                 "right_tools": exp_tools <= used, "answer_ok": bool(check(out["answer"])), "steps": out["steps"], "seconds": out["seconds"]})
ev = pd.DataFrame(rows); ev["success"] = ev.right_tools & ev.answer_ok
print(f"Mode: {ev_agent.name} · task success {ev.success.mean():.0%} · avg tool calls {ev.steps.mean():.1f}")
ev[["task", "tools_used", "right_tools", "answer_ok", "steps"]]
""")
md("""
**How to read this:** in demo mode the planner is hand-written for these kinds of requests, so high scores are expected. They show that the **tools, memory, approval gate and evaluation harness work end to end**. The real test is Claude on the same 10 tasks, plus harder ones that need judgement: *"I'd relocate to Pune for 12+ LPA, what are my best options and what should I learn first?"*. A rule-based planner can't handle that; an LLM agent can chain search → match → skill gap → salary on its own.
""")

md("## 7. Save results")
code("""
res = {"mode": ev_agent.name, "task_success": float(ev.success.mean()), "avg_steps": float(ev.steps.mean()), "scenarios": ev.to_dict("records"),
       "n_jobs": len(jobs), "salary_median_by_role": jobs.groupby("role_family").salary_mid.median().round(1).to_dict(),
       "session": [{"user": t["user"], "tools": [s["tool"] for s in t["trace"]], "answer": t["answer"][:400]} for t in transcript]}
json.dump(res, open(BASE / "data/key_results.json", "w"), indent=1, default=float)
subprocess.run([sys.executable, str(BASE / "src/generate_data.py")], check=True, capture_output=True)   # leave a clean tracker
print(json.dumps({k: res[k] for k in ["mode", "task_success", "avg_steps"]}, indent=1))
""")

nb = nbf.v4.new_notebook(); nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
Path(__file__).resolve().parents[1].joinpath("notebooks/job_search_agent.ipynb").write_text(nbf.writes(nb))
print("notebook written")
