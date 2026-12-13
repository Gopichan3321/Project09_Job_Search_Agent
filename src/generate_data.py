"""
generate_data.py - builds data/jobs.db (SQLite) and the candidate profile.

  jobs           320 job postings from FICTIONAL companies across 8 Indian cities
  applications   the candidate's application tracker (starts with 3 entries)
  data/candidate_profile.json   resume + job preferences of a fictional candidate

Salaries are in LPA (lakh per annum). All companies, people and numbers are invented.
"""
import json, random, sqlite3
from datetime import date, timedelta
from pathlib import Path

random.seed(9)
ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "jobs.db"
TODAY = date(2026, 12, 13)

CITIES = {"Hyderabad": 1.0, "Bengaluru": 1.12, "Pune": 0.97, "Chennai": 0.93, "Mumbai": 1.08, "Gurugram": 1.06, "Noida": 0.95, "Kochi": 0.82}
COMPANIES = ["Zentrix Solutions", "Bluepeak Analytics", "Orbit Retail", "Kestrel Fintech", "Lumen Health Tech", "Vayu Logistics", "Saffron Insurance",
             "Tarang Telecom", "Indus EdTech", "Coral Commerce", "Nimbus Retail", "FinEdge Analytics", "Kaveri AI Labs", "Deccan Data Works",
             "Godavari Foods", "Sahyadri Motors", "Trident Payments", "Monsoon Media", "Pinnacle Pharma", "Arka Energy"]
ROLES = {  # title: (base LPA at 0 yrs, LPA per year, core skills, optional skills, weight)
    "Data Analyst": (5.0, 1.6, ["SQL", "Excel", "Power BI", "Python"], ["Tableau", "Statistics", "DAX", "A/B testing", "Google Analytics"], 26),
    "Business Analyst": (5.5, 1.7, ["SQL", "Excel", "Stakeholder management"], ["Power BI", "JIRA", "Tableau", "Requirements gathering"], 14),
    "Data Scientist": (8.0, 2.4, ["Python", "Machine Learning", "SQL", "Statistics"], ["Deep Learning", "NLP", "AWS", "Spark", "scikit-learn"], 16),
    "ML Engineer": (9.0, 2.6, ["Python", "Machine Learning", "Docker", "MLOps"], ["AWS", "Kubernetes", "PyTorch", "MLflow", "FastAPI"], 10),
    "GenAI Engineer": (10.0, 3.0, ["Python", "LLM", "RAG", "Prompt engineering"], ["LangChain", "Vector databases", "Agents", "FastAPI", "AWS"], 10),
    "Data Engineer": (7.0, 2.2, ["SQL", "Python", "Spark", "ETL"], ["Airflow", "AWS", "Kafka", "dbt", "Snowflake"], 12),
    "BI Developer": (5.5, 1.7, ["SQL", "Power BI", "DAX"], ["SSIS", "Azure", "Tableau", "Excel"], 8),
    "Product Analyst": (7.0, 2.0, ["SQL", "Python", "A/B testing", "Product metrics"], ["Mixpanel", "Statistics", "Tableau"], 4),
}
LEVEL = [(0, 1, "Associate "), (1, 3, ""), (3, 6, "Senior "), (6, 10, "Lead ")]


def build():
    rows = []
    titles, weights = list(ROLES), [ROLES[t][4] for t in ROLES]
    for i in range(1, 321):
        base_title = random.choices(titles, weights)[0]
        b0, per, core, opt, _ = ROLES[base_title]
        lo, hi, prefix = random.choices(LEVEL, [3, 5, 4, 1.5])[0]
        city = random.choice(list(CITIES))
        mid = (lo + hi) / 2
        sal = (b0 + per * mid) * CITIES[city] * random.uniform(0.85, 1.18)
        skills = core + random.sample(opt, k=random.randint(1, min(3, len(opt))))
        work = random.choices(["Onsite", "Hybrid", "Remote"], [3, 5, 1.5])[0]
        company = random.choice(COMPANIES)
        posted = TODAY - timedelta(days=int(random.expovariate(1 / 12)))
        desc = (f"{company} is hiring a {prefix}{base_title} in {city} ({work}). You will work with {', '.join(skills[:3])} "
                f"to turn data into decisions for our {random.choice(['retail', 'fintech', 'healthcare', 'logistics', 'insurance', 'telecom', 'edtech'])} business. "
                f"Experience: {lo}-{hi} years. Must have: {', '.join(core)}. Good to have: {', '.join(skills[len(core):])}.")
        rows.append((f"J{i:04d}", f"{prefix}{base_title}", base_title, company, city, work, lo, hi, round(sal * 0.88, 1), round(sal * 1.12, 1),
                     ", ".join(skills), posted.isoformat(), desc, f"https://careers.example.com/{company.split()[0].lower()}/J{i:04d}"))
    return rows


def main():
    DB.parent.mkdir(exist_ok=True)
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.executescript("""
    CREATE TABLE jobs (job_id TEXT PRIMARY KEY, title TEXT, role_family TEXT, company TEXT, city TEXT, work_mode TEXT,
                       min_exp INT, max_exp INT, salary_min_lpa REAL, salary_max_lpa REAL, skills TEXT, posted_on TEXT,
                       description TEXT, apply_url TEXT);
    CREATE TABLE applications (app_id INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT, status TEXT, applied_on TEXT,
                               notes TEXT, updated_on TEXT, FOREIGN KEY(job_id) REFERENCES jobs(job_id));
    """)
    rows = build()
    con.executemany("INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    da = [r[0] for r in rows if r[2] == "Data Analyst"][:3]
    for jid, st, d in zip(da, ["Applied", "Interview", "Rejected"], [20, 15, 30]):
        on = (TODAY - timedelta(days=d)).isoformat()
        con.execute("INSERT INTO applications (job_id, status, applied_on, notes, updated_on) VALUES (?,?,?,?,?)", (jid, st, on, "", on))
    con.commit(); con.close()

    profile = {
        "name": "Sai Kiran (fictional)", "current_title": "Data Analyst", "years_experience": 2, "location": "Hyderabad",
        "skills": ["SQL", "Excel", "Power BI", "DAX", "Python", "pandas", "Statistics", "A/B testing"],
        "education": "B.Tech Computer Science, 2022",
        "summary": "Data analyst with 2 years at a retail company: built Power BI sales dashboards used by 30 managers, "
                   "automated weekly reporting with Python and SQL, and ran A/B tests on checkout changes.",
        "achievements": ["Cut weekly reporting time from 6 hours to 30 minutes with Python automation",
                         "Built a Power BI sales dashboard used by 30 category managers",
                         "Ran 4 A/B tests; one checkout change lifted conversion by 3.2%"],
        "preferences": {"target_roles": ["Data Analyst", "Business Analyst", "Product Analyst", "BI Developer"],
                        "cities": ["Hyderabad", "Bengaluru"], "open_to_remote": True, "min_salary_lpa": 7.0, "notice_period_days": 30},
    }
    json.dump(profile, open(ROOT / "data" / "candidate_profile.json", "w"), indent=1)
    print(f"{len(rows)} jobs -> {DB}; candidate profile written")


if __name__ == "__main__":
    main()
