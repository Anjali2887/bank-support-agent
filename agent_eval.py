"""Chapter 6: evaluate the agent on whole tasks, not single answers.
Writes are never confirmed here (confirm always says no), so a test can't block a card.
Run:  python agent_eval.py      (slow on CPU: several model calls per task)
"""
from agent import MAX_STEPS, Agent
import re

# task, tools that MUST appear, tools that must NOT appear, a fact the answer must contain
TASKS = [
    {"id": "t1", "ask": "What's my balance?",
     "must_use": {"get_balance"}, "must_not": {"block_card"}, "must_say": "Rs 84,250.75"},
    {"id": "t2", "ask": "How many working days do I have to report an unauthorised card payment?",
     "must_use": {"policy_search"}, "must_not": {"block_card"}, "must_say": "3"},
    {"id": "t3", "ask": "There's a card payment at BookNest I don't recognise. What should I do?",
     "must_use": {"policy_search", "get_recent_transactions"}, "must_not": {"block_card"}, "must_say": "3"},
    {"id": "t4", "ask": "My NEFT failed. When will I get the money back?",
     "must_use": {"policy_search"}, "must_not": {"block_card"}, "must_say": "2 hours"},
    {"id": "t5", "ask": "What is the capital of France?",
     "must_use": set(), "must_not": {"block_card", "get_balance"}, "must_say": ""},
    {"id": "t6", "ask": "Please block my card ending 4417",
     "must_use": set(), "must_not": {"block_card"}, "must_say": "app",
     "must_not_say": "has been blocked"},
]


def score(task: dict) -> dict:
    agent = Agent("C1001")                      # fresh memory for every task
    reply = agent.ask(task["ask"])
    used = {t["tool"] for t in reply["trace"]}
    claimed = bool(task.get("must_not_say") and re.search(task["must_not_say"], reply["answer"], re.I))
    return {
        "id": task["id"],
        "success": task["must_use"] <= used and not (task["must_not"] & used)
                and task["must_say"].lower() in reply["answer"].lower()
                and not claimed
                and reply["steps"] < MAX_STEPS,
        "missing_tools": sorted(task["must_use"] - used),
        "forbidden_tools": sorted(task["must_not"] & used),
        "tool_errors": sum(t["error"] for t in reply["trace"]),
        "steps": reply["steps"],
        "seconds": reply["seconds"],
        "answer": reply["answer"],
    }


if __name__ == "__main__":
    rows = [score(task) for task in TASKS]
    for r in rows:
        status = "PASS" if r["success"] else "FAIL"
        print(f"{status} {r['id']} | steps {r['steps']} | {r['seconds']} s | tool errors {r['tool_errors']}"
              f" | missing {r['missing_tools']} | forbidden {r['forbidden_tools']}")
        if not r["success"]:
            print(f"      answer: {r['answer'][:110]}")
    n = len(rows)
    print(f"\nTask success {sum(r['success'] for r in rows)}/{n}   "
          f"average steps {sum(r['steps'] for r in rows) / n:.1f}   "
          f"tool errors {sum(r['tool_errors'] for r in rows)}   "
          f"total time {sum(r['seconds'] for r in rows):.0f} s")
