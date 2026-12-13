"""
config.py - the ONLY file you need to edit.

Paste your Anthropic API key below (console.anthropic.com):
  API_KEY = "sk-ant-..."
Leave it empty to run in DEMO MODE (rule-based planner, no API calls, free).

⚠️  Delete your key before pushing to GitHub or sharing the zip.
"""
import os

API_KEY = ""          # <-- paste your key here

MODEL = "claude-sonnet-5-5"     # the agent's "brain" (see docs.claude.com for current model names)
WRITER_MODEL = "claude-haiku-5-5"  # cover-letter drafting sub-task
TEMPERATURE = 0.2
MAX_STEPS = 8                   # guardrail: max tool calls per user request
MAX_TOKENS = 1500
MAX_RETRIES = 4

API_KEY = API_KEY or os.environ.get("ANTHROPIC_API_KEY", "")
DEMO_MODE = not API_KEY
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DB_PATH = os.path.join(ROOT, "data", "jobs.db")
PROFILE_PATH = os.path.join(ROOT, "data", "candidate_profile.json")
OUTPUT_DIR = os.path.join(ROOT, "outputs")
TODAY = "2026-12-13"            # fixed "today" so the sample data's dates stay meaningful
