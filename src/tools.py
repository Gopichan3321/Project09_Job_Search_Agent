"""
tools.py - the agent's tools. Each tool is a plain Python function plus a JSON schema.
The LLM decides WHICH tool to call and WITH WHAT arguments; Python does the real work.

  read-only : search_jobs, get_job_details, match_resume, salary_insights, skill_gap_report, list_applications
  generates : draft_cover_letter       (sub-call to a writer model in Claude mode; template in demo mode)
  WRITES    : track_application        (changes the tracker -> needs the user's confirmation)
"""
import json, os, re, sqlite3
from datetime import date, timedelta
import config

PROFILE = json.load(open(config.PROFILE_PATH))
TODAY = date.fromisoformat(config.TODAY)
SYNONYMS = {"pandas": "Python", "powerbi": "Power BI", "ml": "Machine Learning", "sklearn": "scikit-learn"}


def _db():
    con = sqlite3.connect(config.DB_PATH); con.row_factory = sqlite3.Row
    return con


def _skills(text):
    return [s.strip() for s in text.split(",") if s.strip()]


def _norm(s):
    s = s.strip().lower()
    return SYNONYMS.get(s.replace(" ", ""), s).lower()


# ------------------------------------------------------------------ tools
def search_jobs(keywords="", city=None, work_mode=None, min_salary_lpa=None, max_experience=None, posted_within_days=None, limit=10):
    q, p = "SELECT job_id, title, company, city, work_mode, min_exp, max_exp, salary_min_lpa, salary_max_lpa, posted_on FROM jobs WHERE 1=1", []
    for word in [w for w in re.split(r"[,\s]+", keywords or "") if len(w) > 1]:
        q += " AND (title LIKE ? OR skills LIKE ? OR description LIKE ?)"; p += [f"%{word}%"] * 3
    if city:
        cities = [c.strip() for c in (city if isinstance(city, list) else str(city).split(","))]
        q += f" AND (city IN ({','.join('?' * len(cities))})" + (" OR work_mode = 'Remote')" if work_mode in (None, "any") else ")"); p += cities
    if work_mode and work_mode != "any":
        q += " AND work_mode = ?"; p.append(work_mode.title())
    if min_salary_lpa is not None:
        q += " AND salary_max_lpa >= ?"; p.append(float(min_salary_lpa))
    if max_experience is not None:
        q += " AND min_exp <= ?"; p.append(int(max_experience))
    if posted_within_days:
        q += " AND posted_on >= ?"; p.append((TODAY - timedelta(days=int(posted_within_days))).isoformat())
    q += " ORDER BY posted_on DESC LIMIT ?"; p.append(int(min(limit or 10, 25)))
    with _db() as con:
        rows = [dict(r) for r in con.execute(q, p)]
    return {"count": len(rows), "jobs": rows}


def get_job_details(job_id):
    with _db() as con:
        r = con.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
    if not r:
        raise ValueError(f"No job with id {job_id}. Use search_jobs to find valid ids.")
    return dict(r)


def match_resume(job_id):
    job = get_job_details(job_id)
    have = {_norm(s) for s in PROFILE["skills"]}
    must = re.search(r"Must have: (.+?)\.", job["description"]); good = re.search(r"Good to have: (.+?)\.", job["description"])
    core = _skills(must.group(1)) if must else _skills(job["skills"])
    nice = _skills(good.group(1)) if good else []
    m_core = [s for s in core if _norm(s) in have]; m_nice = [s for s in nice if _norm(s) in have]
    y = PROFILE["years_experience"]
    exp_fit = 1.0 if job["min_exp"] <= y <= job["max_exp"] + 1 else 0.6 if y >= job["min_exp"] - 1 else 0.3
    score = round(100 * (0.7 * len(m_core) / len(core) + 0.3 * (len(m_nice) / len(nice) if nice else 1)) * exp_fit)
    pref = PROFILE["preferences"]
    return {"job_id": job_id, "title": job["title"], "company": job["company"], "match_score": score,
            "matched_skills": m_core + m_nice, "missing_must_have": [s for s in core if s not in m_core],
            "missing_nice_to_have": [s for s in nice if s not in m_nice],
            "experience_fit": "good" if exp_fit == 1 else "stretch" if exp_fit == .6 else "poor",
            "meets_salary_expectation": job["salary_max_lpa"] >= pref["min_salary_lpa"],
            "location_ok": job["city"] in pref["cities"] or job["work_mode"] == "Remote"}


def salary_insights(role_family, city=None, experience=None):
    q, p = "SELECT salary_min_lpa, salary_max_lpa, min_exp, max_exp, city FROM jobs WHERE role_family = ?", [role_family]
    if city:
        q += " AND city = ?"; p.append(city)
    if experience is not None:
        q += " AND min_exp <= ? AND max_exp + 1 >= ?"; p += [experience, experience]
    with _db() as con:
        rows = con.execute(q, p).fetchall()
    if not rows:
        raise ValueError("No postings for that filter. Try without city or experience, or check role_family spelling.")
    mids = sorted((r[0] + r[1]) / 2 for r in rows)
    pct = lambda k: round(mids[min(len(mids) - 1, int(k * len(mids)))], 1)
    return {"role_family": role_family, "city": city or "all", "experience": experience, "postings": len(rows),
            "p25_lpa": pct(.25), "median_lpa": pct(.5), "p75_lpa": pct(.75), "note": "Mid-point of posted salary ranges, in lakh per annum"}


def skill_gap_report(role_family, top_n=10):
    with _db() as con:
        rows = con.execute("SELECT skills FROM jobs WHERE role_family = ?", (role_family,)).fetchall()
    if not rows:
        raise ValueError(f"Unknown role_family '{role_family}'.")
    from collections import Counter
    cnt = Counter(s for r in rows for s in _skills(r[0]))
    have = {_norm(s) for s in PROFILE["skills"]}
    top = [{"skill": s, "demand_pct": round(100 * c / len(rows)), "you_have": _norm(s) in have} for s, c in cnt.most_common(top_n)]
    return {"role_family": role_family, "postings_analysed": len(rows), "top_skills": top,
            "gaps_to_close": [t["skill"] for t in top if not t["you_have"]][:5]}


def list_applications(status=None):
    q = ("SELECT a.app_id, a.job_id, j.title, j.company, j.city, a.status, a.applied_on, a.updated_on, a.notes "
         "FROM applications a JOIN jobs j USING(job_id)")
    p = []
    if status:
        q += " WHERE a.status = ?"; p.append(status)
    with _db() as con:
        rows = [dict(r) for r in con.execute(q + " ORDER BY a.updated_on DESC", p)]
    return {"count": len(rows), "applications": rows}


def track_application(job_id, status="Saved", notes=""):
    get_job_details(job_id)                                 # validates the id
    allowed = ["Saved", "Applied", "Interview", "Offer", "Rejected", "Withdrawn"]
    if status not in allowed:
        raise ValueError(f"status must be one of {allowed}")
    with _db() as con:
        ex = con.execute("SELECT app_id FROM applications WHERE job_id = ?", (job_id,)).fetchone()
        if ex:
            con.execute("UPDATE applications SET status=?, notes=?, updated_on=? WHERE job_id=?", (status, notes, config.TODAY, job_id))
            action = "updated"
        else:
            con.execute("INSERT INTO applications (job_id, status, applied_on, notes, updated_on) VALUES (?,?,?,?,?)",
                        (job_id, status, config.TODAY if status != "Saved" else None, notes, config.TODAY))
            action = "added"
    return {"job_id": job_id, "status": status, "action": action}


def draft_cover_letter(job_id, tone="professional", writer=None):
    job, m = get_job_details(job_id), match_resume(job_id)
    if writer is not None:                                   # Claude mode: a focused sub-call writes the letter
        text = writer(job, m, PROFILE, tone)
    else:
        ach = PROFILE["achievements"]
        text = (f"Dear Hiring Team at {job['company']},\n\n"
                f"I'm applying for the {job['title']} role in {job['city']}. I'm a data analyst with {PROFILE['years_experience']} years of experience "
                f"working with {', '.join(m['matched_skills'][:4])}.\n\n"
                f"In my current role I {ach[0][0].lower() + ach[0][1:]}, and I {ach[1][0].lower() + ach[1][1:]}. "
                f"I also {ach[2][0].lower() + ach[2][1:]}.\n\n"
                + (f"I'm actively building my skills in {', '.join(m['missing_must_have'][:2])} to match your requirements.\n\n" if m["missing_must_have"] else "")
                + f"I'd welcome the chance to discuss how I can help {job['company']}.\n\nRegards,\n{PROFILE['name'].replace(' (fictional)', '')}")
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    path = os.path.join(config.OUTPUT_DIR, f"cover_letter_{job_id}.md")
    open(path, "w").write(text)
    return {"job_id": job_id, "saved_to": os.path.relpath(path, config.ROOT), "words": len(text.split()), "letter": text}


# ------------------------------------------------------------------ schemas for the LLM
S = lambda props, req=(): {"type": "object", "properties": props, "required": list(req)}
ROLE_ENUM = ["Data Analyst", "Business Analyst", "Data Scientist", "ML Engineer", "GenAI Engineer", "Data Engineer", "BI Developer", "Product Analyst"]
TOOLS = {
    "search_jobs": (search_jobs, "Search job postings. Returns up to `limit` jobs, newest first. Remote jobs are included when filtering by city unless work_mode is set.",
                    S({"keywords": {"type": "string", "description": "words to match in title/skills, e.g. 'data analyst power bi'"},
                       "city": {"type": "string", "description": "one city or comma-separated cities"},
                       "work_mode": {"type": "string", "enum": ["Onsite", "Hybrid", "Remote", "any"]},
                       "min_salary_lpa": {"type": "number"}, "max_experience": {"type": "integer", "description": "candidate's years; excludes jobs needing more"},
                       "posted_within_days": {"type": "integer"}, "limit": {"type": "integer", "maximum": 25}})),
    "get_job_details": (get_job_details, "Full posting for one job id, including description and skills.", S({"job_id": {"type": "string"}}, ["job_id"])),
    "match_resume": (match_resume, "Compare the candidate's resume with one job: match score 0-100, matched and missing skills, experience/salary/location fit.",
                     S({"job_id": {"type": "string"}}, ["job_id"])),
    "salary_insights": (salary_insights, "Salary percentiles (LPA) from current postings for a role family, optionally by city and years of experience.",
                        S({"role_family": {"type": "string", "enum": ROLE_ENUM}, "city": {"type": "string"}, "experience": {"type": "integer"}}, ["role_family"])),
    "skill_gap_report": (skill_gap_report, "Most demanded skills for a role family and which ones the candidate is missing.",
                         S({"role_family": {"type": "string", "enum": ROLE_ENUM}, "top_n": {"type": "integer"}}, ["role_family"])),
    "list_applications": (list_applications, "The candidate's application tracker, optionally filtered by status.",
                          S({"status": {"type": "string", "enum": ["Saved", "Applied", "Interview", "Offer", "Rejected", "Withdrawn"]}})),
    "track_application": (track_application, "Add or update a job in the application tracker. CHANGES DATA: the user is asked to confirm before it runs.",
                          S({"job_id": {"type": "string"}, "status": {"type": "string", "enum": ["Saved", "Applied", "Interview", "Offer", "Rejected", "Withdrawn"]},
                             "notes": {"type": "string"}}, ["job_id", "status"])),
    "draft_cover_letter": (draft_cover_letter, "Write a tailored cover letter for one job from the candidate's real achievements; saves it to outputs/.",
                           S({"job_id": {"type": "string"}, "tone": {"type": "string", "enum": ["professional", "enthusiastic", "concise"]}}, ["job_id"])),
}
WRITE_TOOLS = {"track_application"}


def tool_specs():
    return [{"name": n, "description": d, "input_schema": s} for n, (_, d, s) in TOOLS.items()]
