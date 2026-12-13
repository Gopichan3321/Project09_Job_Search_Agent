"""
chat.py - talk to the Job Search Assistant in the terminal.

  python src/chat.py            # Claude if API_KEY is set in config.py, else demo mode
  python src/chat.py --demo
  python src/chat.py --trace    # also print every tool call the agent makes

Try:
  Find data analyst jobs in Hyderabad or Bengaluru for me
  Is the second one a good fit?
  Write a cover letter for the first one
  Save the first one as Applied
  What salary should I expect as a Data Analyst in Bengaluru?
  Which skills should I learn to become a Data Scientist?
  Show my application tracker
"""
import argparse, json
from agent import get_agent


def confirm(tool, args):
    print(f"\n  ⚠ The agent wants to change your tracker: {tool}({json.dumps(args)})")
    return input("  Allow? [y/N] ").strip().lower() == "y"


ap = argparse.ArgumentParser(); ap.add_argument("--demo", action="store_true"); ap.add_argument("--trace", action="store_true"); a = ap.parse_args()
agent = get_agent(confirm=confirm, force_demo=a.demo)
print(f"Job Search Assistant · mode: {agent.name}\nType 'quit' to exit.\n")
while True:
    try:
        q = input("You: ").strip()
    except (EOFError, KeyboardInterrupt):
        break
    if q.lower() in ("quit", "exit"):
        break
    if not q:
        continue
    out = agent.run(q)
    if a.trace:
        for s in out["trace"]:
            print(f"  [{s['step']}] {s['tool']}({json.dumps(s['input'])}) -> {'ok' if s['ok'] else 'ERROR/DECLINED'} ({s['ms']} ms)")
    print(f"\nAgent: {out['answer']}\n  ({out['steps']} tool calls, {out['seconds']} s)\n")
