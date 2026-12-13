"""
agent.py - the Job Search Assistant agent.

ClaudeAgent : a real tool-use agent loop on the Anthropic API
              think -> call tool(s) -> read results -> repeat -> answer
              with a step budget, error recovery, human approval for writes,
              conversation memory and a full trace of every step.
DemoAgent   : offline stand-in. A rule-based planner picks tools from keywords,
              then runs them through the SAME tool layer, approval gate and trace.
              It shows the mechanics for free, but it is not an LLM.

Usage:
  agent = get_agent(confirm=lambda tool, args: True)
  out = agent.run("Find data analyst jobs in Hyderabad and rank them for me")
  out["answer"], out["trace"]
"""
import json, re, time
import config
from tools import TOOLS, WRITE_TOOLS, PROFILE, tool_specs

SYSTEM = f"""You are a job-search assistant for one candidate. You help them find suitable jobs, judge fit, understand salaries,
close skill gaps, write cover letters and keep their application tracker up to date.

Candidate profile:
{json.dumps(PROFILE, indent=1)}

Today is {config.TODAY}.

How to work:
- Use the tools for every fact about jobs, salaries, skills or applications. Never invent job ids, companies or numbers.
- For "find me jobs" requests: search with the candidate's preferences (cities, remote, min salary, experience) unless told otherwise,
  then run match_resume on the most promising results and rank by match score.
- Plan briefly, then act. Prefer few, well-chosen tool calls (you have a budget of {config.MAX_STEPS} per request).
- If a tool returns an error, read it, fix your arguments and try once more, or explain the problem.
- track_application changes the user's data. Only call it when the user asked to save, apply or update something.
  The user is asked to confirm before it runs; if they decline, respect it.
- Final answers: concise, scannable, with job ids, company, city, salary range and match score where relevant.
  Point out trade-offs honestly (e.g. salary below expectation, missing must-have skills)."""


def _short(obj, n=3500):
    s = json.dumps(obj, default=str)
    return s if len(s) <= n else s[:n] + '..."(truncated)"'


def _execute(name, args, confirm, writer=None):
    """Runs a tool with the approval gate. Returns (result, ok)."""
    fn = TOOLS[name][0]
    if name in WRITE_TOOLS and not confirm(name, args):
        return {"declined": True, "message": "The user did not approve this change. Nothing was written."}, False
    try:
        if name == "draft_cover_letter":
            return fn(**args, writer=writer), True
        return fn(**args), True
    except Exception as e:                      # errors go back to the model so it can recover
        return {"error": str(e)}, False


# ====================================================================== Claude
class ClaudeAgent:
    name = "claude"

    def __init__(self, confirm=None):
        import anthropic
        self.client = anthropic.Anthropic(api_key=config.API_KEY)
        self.confirm = confirm or (lambda tool, args: input(f"Allow {tool}({args})? [y/N] ").strip().lower() == "y")
        self.history = []
        self.usage = {"llm_calls": 0, "input_tokens": 0, "output_tokens": 0}

    def _create(self, **kw):
        import anthropic
        for attempt in range(config.MAX_RETRIES):
            try:
                r = self.client.messages.create(**kw)
                self.usage["llm_calls"] += 1; self.usage["input_tokens"] += r.usage.input_tokens; self.usage["output_tokens"] += r.usage.output_tokens
                return r
            except (anthropic.RateLimitError, anthropic.APIConnectionError, anthropic.InternalServerError):
                time.sleep(2 ** attempt * 5)
        raise RuntimeError("Claude API failed after retries")

    def _writer(self, job, match, profile, tone):
        prompt = (f"Write a {tone} cover letter (180-230 words) for this job, using ONLY the candidate's real achievements. "
                  f"No invented facts. Mention 2-3 matched skills naturally; if a must-have skill is missing, say briefly how they are building it.\n\n"
                  f"<job>{json.dumps(job)}</job>\n<match>{json.dumps(match)}</match>\n<candidate>{json.dumps(profile)}</candidate>")
        r = self._create(model=config.WRITER_MODEL, max_tokens=700, temperature=0.5, messages=[{"role": "user", "content": prompt}])
        return "".join(b.text for b in r.content if b.type == "text")

    def run(self, user_msg):
        t0, trace, steps = time.time(), [], 0
        messages = self.history + [{"role": "user", "content": user_msg}]
        answer = ""
        while True:
            r = self._create(model=config.MODEL, max_tokens=config.MAX_TOKENS, temperature=config.TEMPERATURE,
                             system=SYSTEM, tools=tool_specs(), messages=messages)
            blocks = []
            for b in r.content:
                if b.type == "text":
                    blocks.append({"type": "text", "text": b.text})
                elif b.type == "tool_use":
                    blocks.append({"type": "tool_use", "id": b.id, "name": b.name, "input": b.input})
            messages.append({"role": "assistant", "content": blocks})
            thoughts = " ".join(x["text"] for x in blocks if x["type"] == "text").strip()
            if r.stop_reason != "tool_use":
                answer = thoughts
                break
            results = []
            for blk in [x for x in blocks if x["type"] == "tool_use"]:
                steps += 1
                if steps > config.MAX_STEPS:      # guardrail: step budget
                    res, ok = {"error": f"Step budget of {config.MAX_STEPS} reached. Answer with what you have."}, False
                else:
                    t = time.time()
                    res, ok = _execute(blk["name"], blk["input"], self.confirm, self._writer)
                    trace.append({"step": steps, "thought": thoughts[:300], "tool": blk["name"], "input": blk["input"], "ok": ok,
                                  "result_preview": _short(res, 300), "ms": round((time.time() - t) * 1000)})
                results.append({"type": "tool_result", "tool_use_id": blk["id"], "content": _short(res), "is_error": not ok})
            messages.append({"role": "user", "content": results})
        self.history = messages[-20:]                # short-term memory (kept small to control tokens)
        while self.history and not (self.history[0]["role"] == "user" and isinstance(self.history[0]["content"], str)):
            self.history.pop(0)                      # history must start with a plain user message
        return {"answer": answer, "trace": trace, "steps": steps, "seconds": round(time.time() - t0, 2), "mode": self.name}


# ====================================================================== Demo (offline)
ROLE_WORDS = {"data analyst": "Data Analyst", "business analyst": "Business Analyst", "data scientist": "Data Scientist", "ml engineer": "ML Engineer",
              "machine learning": "ML Engineer", "genai": "GenAI Engineer", "gen ai": "GenAI Engineer", "data engineer": "Data Engineer",
              "bi developer": "BI Developer", "power bi developer": "BI Developer", "product analyst": "Product Analyst"}
CITY_WORDS = ["Hyderabad", "Bengaluru", "Bangalore", "Pune", "Chennai", "Mumbai", "Gurugram", "Noida", "Kochi"]


class DemoAgent:
    name = "demo (rule-based planner, no LLM)"

    def __init__(self, confirm=None):
        self.confirm = confirm or (lambda tool, args: input(f"Allow {tool}({args})? [y/N] ").strip().lower() == "y")
        self.last_jobs = []          # memory: ids from the last search, so "the first one" works
        self.usage = {"llm_calls": 0, "input_tokens": 0, "output_tokens": 0}

    def _call(self, trace, name, args, thought):
        t = time.time()
        res, ok = _execute(name, args, self.confirm)
        trace.append({"step": len(trace) + 1, "thought": thought, "tool": name, "input": args, "ok": ok,
                      "result_preview": _short(res, 300), "ms": round((time.time() - t) * 1000)})
        return res, ok

    def _job_ref(self, text):
        m = re.search(r"\bJ\d{4}\b", text, re.I)
        if m:
            return m.group().upper()
        ordinals = {"first": 0, "top": 0, "1st": 0, "second": 1, "2nd": 1, "third": 2, "3rd": 2}
        for w, i in ordinals.items():
            if re.search(rf"\b{w}\b", text, re.I) and len(self.last_jobs) > i:
                return self.last_jobs[i]
        return self.last_jobs[0] if self.last_jobs and re.search(r"\b(it|that job|this job|that one|this one)\b", text, re.I) else None

    def run(self, msg):
        t0, trace, low = time.time(), [], msg.lower()
        pref = PROFILE["preferences"]
        role = next((v for k, v in ROLE_WORDS.items() if k in low), None)
        cities = [("Bengaluru" if c == "Bangalore" else c) for c in CITY_WORDS if c.lower() in low]
        job = self._job_ref(msg)

        if re.search(r"\b(save|track|mark|update|applied|add)\b", low) and job:
            status = next((s for s in ["Applied", "Interview", "Offer", "Rejected", "Withdrawn"] if s.lower() in low), "Saved")
            res, ok = self._call(trace, "track_application", {"job_id": job, "status": status, "notes": ""}, f"User wants to record {job} as {status}.")
            answer = f"Done: {job} is now **{status}** in your tracker." if ok else f"Not changed: {res.get('message') or res.get('error')}"
        elif "cover letter" in low:
            job = job or (self.last_jobs[0] if self.last_jobs else None)
            if not job:
                answer = "Which job should the cover letter be for? Give me a job id (like J0103) or search first."
            else:
                tone = next((t for t in ["enthusiastic", "concise"] if t in low), "professional")
                res, ok = self._call(trace, "draft_cover_letter", {"job_id": job, "tone": tone}, f"Draft a {tone} cover letter for {job}.")
                answer = f"Cover letter for {job} saved to `{res['saved_to']}`:\n\n{res['letter']}" if ok else res["error"]
        elif re.search(r"\b(tracker|my applications|application status|where do i stand|pipeline)\b", low):
            res, _ = self._call(trace, "list_applications", {}, "Read the application tracker.")
            lines = [f"- {a['job_id']} · {a['title']} at {a['company']} ({a['city']}): **{a['status']}** (updated {a['updated_on']})" for a in res["applications"]]
            answer = f"You have {res['count']} tracked applications:\n" + "\n".join(lines)
        elif re.search(r"\b(salary|pay|ctc|lpa|earn)\b", low):
            r_ = role or PROFILE["current_title"]; c_ = cities[0] if cities else PROFILE["location"]
            res, ok = self._call(trace, "salary_insights", {"role_family": r_, "city": c_, "experience": PROFILE["years_experience"]}, f"Salary data for {r_} in {c_}.")
            if not ok:
                res, ok = self._call(trace, "salary_insights", {"role_family": r_}, "No postings for that filter: retry without city and experience.")
            answer = (f"{r_} salaries ({res['city']}, {res['postings']} postings): P25 {res['p25_lpa']} · **median {res['median_lpa']}** · P75 {res['p75_lpa']} LPA. "
                      f"Your minimum expectation is {pref['min_salary_lpa']} LPA.") if ok else res["error"]
        elif re.search(r"\b(skill|gap|learn|upskill|improve)\b", low):
            r_ = role or PROFILE["current_title"]
            res, _ = self._call(trace, "skill_gap_report", {"role_family": r_, "top_n": 10}, f"What {r_} postings ask for vs the resume.")
            top = ", ".join(f"{s['skill']} {s['demand_pct']}%{' ✔' if s['you_have'] else ''}" for s in res["top_skills"][:8])
            answer = f"Top skills in {res['postings_analysed']} {r_} postings: {top}. **Learn next:** {', '.join(res['gaps_to_close']) or 'nothing major'}."
        elif job and re.search(r"\b(match|fit|suit|good for me|should i)\b", low):
            res, _ = self._call(trace, "match_resume", {"job_id": job}, f"Score the resume against {job}.")
            answer = (f"{job} ({res['title']}, {res['company']}): match **{res['match_score']}/100**, experience {res['experience_fit']}. "
                      f"Missing must-haves: {', '.join(res['missing_must_have']) or 'none'}.")
        elif job:
            res, ok = self._call(trace, "get_job_details", {"job_id": job}, f"Look up {job}.")
            answer = res["description"] + f"\nSalary {res['salary_min_lpa']}-{res['salary_max_lpa']} LPA · posted {res['posted_on']}" if ok else res["error"]
        else:                                                    # default: find and rank jobs
            kw = role or pref["target_roles"][0]
            args = {"keywords": kw.lower(), "city": ",".join(cities or pref["cities"]), "min_salary_lpa": pref["min_salary_lpa"],
                    "max_experience": PROFILE["years_experience"] + 1, "limit": 15}
            if re.search(r"\b(this week|recent|latest|new)\b", low):
                args["posted_within_days"] = 7
            if "remote" in low:
                args["work_mode"] = "Remote"; args.pop("city")
            res, _ = self._call(trace, "search_jobs", args, "Search with the candidate's preferences.")
            if res["count"] == 0 and "posted_within_days" in args:
                args.pop("posted_within_days")
                res, _ = self._call(trace, "search_jobs", args, "Nothing this week: widen to all dates.")
            scored = []
            for j in res["jobs"][: config.MAX_STEPS - len(trace)]:
                m, _ = self._call(trace, "match_resume", {"job_id": j["job_id"]}, f"Score fit for {j['job_id']}.")
                scored.append((m["match_score"], j, m))
            scored.sort(key=lambda x: -x[0])
            self.last_jobs = [j["job_id"] for _, j, _ in scored]
            lines = [f"{i}. **{j['job_id']}** {j['title']}, {j['company']} ({j['city']}, {j['work_mode']}) · {j['salary_min_lpa']}-{j['salary_max_lpa']} LPA · "
                     f"match {s}/100" + (f" · missing {', '.join(m['missing_must_have'])}" if m["missing_must_have"] else "")
                     for i, (s, j, m) in enumerate(scored[:5], 1)]
            answer = (f"Found {res['count']} matching postings; I scored the top {len(scored)} against your resume:\n" + "\n".join(lines)
                      if scored else "No postings match those filters. Try a wider city list or a lower salary floor.")
        return {"answer": answer, "trace": trace, "steps": len(trace), "seconds": round(time.time() - t0, 3), "mode": self.name}


def get_agent(confirm=None, force_demo=False):
    return DemoAgent(confirm) if (force_demo or config.DEMO_MODE) else ClaudeAgent(confirm)
