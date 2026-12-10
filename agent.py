"""Chapter 6: an agent. It plans, acts with tools, observes the results, and repeats.
Memory: the conversation is kept between your questions, so "block it" can refer back.
Chapter 7: the model call goes through llm_client (Ollama or a hosted API).
Run:  python agent.py   (you are logged in as customer C1001; an empty line quits)
"""
import json
import time
import re

CLAIM = re.compile(
    r"\bcard\b.{0,40}\b(blocked|frozen|deactivated)\b|"
    r"\b(blocked|frozen|deactivated)\b.{0,40}\bcard\b|"
    r"\bi('ve| have)?\s+(just\s+)?(blocked|frozen|deactivated)\b", re.I)
BLOCK_REQUEST = re.compile(r"\b(block|freeze|deactivate)\b", re.I)
SAFE_ANSWER = ("I can't block cards here. To block your card, use the mobile app "
               "or call the 24x7 helpline.")

import llm_client
from agent_tools import AGENT_TOOLS
from bank_tools import run_tool

MAX_STEPS = 6          # hard stop on model calls per question
MAX_HISTORY = 20       # keep memory small: an 8 GB laptop and a 4096-token window

SYSTEM = (
    "You are a support agent for Example Bank. The customer is logged in. "
    "Work step by step: decide what you need, use a tool, read the result, then decide the next step. "

    "For every question about bank rules, reporting deadlines, time limits, fees, "
    "or what the customer should do, you MUST call policy_search before answering. "

    "For an unrecognised or disputed card transaction, you MUST first call "
    "get_recent_transactions to check the customer's transactions. "
    "Then you MUST call policy_search to check the dispute procedure. "
    "Use both results in your final answer. "

    "For the customer's own data, use the account tools. Never invent numbers or card digits. "
    "Card blocking is disabled in this public demo. "
    "Never call block_card or claim that you can block a card. "
    "Tell the customer to contact the bank through an official channel. "
    "When reporting balances, quote the tool's 'display' field exactly. "
    "Never format currency yourself. "

    "Never block a card unless the customer clearly asks for it. "
    "Keep the final answer short."
)


class Agent:
    def __init__(self, customer_id: str, confirm=lambda question: False):
        self.customer_id = customer_id
        self.confirm = confirm                      # fail closed: no confirmation means no write
        self.messages = [{"role": "system", "content": SYSTEM}]

    def _call_model(self) -> dict:
        return llm_client.chat(self.messages, AGENT_TOOLS)

    def _trim_memory(self) -> None:
        """Keep the system prompt and the most recent messages, never cutting a tool reply loose."""
        rest = self.messages[1:]
        if len(rest) > MAX_HISTORY:
            rest = rest[-MAX_HISTORY:]
            while rest and rest[0]["role"] != "user":
                rest = rest[1:]
        self.messages = [self.messages[0]] + rest

    def ask(self, question: str) -> dict:
        """Run plan -> act -> observe until the model answers in words, or MAX_STEPS is reached."""
        self.messages.append({"role": "user", "content": question})
        self._trim_memory()
        if BLOCK_REQUEST.search(question):
            self.messages.append({"role": "assistant", "content": SAFE_ANSWER})
            return {"answer": SAFE_ANSWER, "steps": 0, "trace": [], "seconds": 0.0}
        trace, start = [], time.perf_counter()
        for step in range(1, MAX_STEPS + 1):
            message = self._call_model()
            self.messages.append(message)
            tool_calls = message.get("tool_calls") or []
            if not tool_calls:
                answer = message.get("content", "")
                if CLAIM.search(answer):
                    answer = SAFE_ANSWER
                    self.messages[-1] = {"role": "assistant", "content": answer}
                return {"answer": answer, "steps": step, "trace": trace,
                        "seconds": round(time.perf_counter() - start, 1)}
            for call in tool_calls:
                name = call["function"]["name"]
                arguments = call["function"].get("arguments") or {}
                result = run_tool(self.customer_id, name, arguments, self.confirm)
                trace.append({"step": step, "tool": name, "arguments": arguments, "error": "error" in result})
                self.messages.append({"role": "tool", "tool_name": name, "content": json.dumps(result)})
        return {"answer": "Sorry, I could not finish that. Please contact our helpline.",
                "steps": MAX_STEPS, "trace": trace, "seconds": round(time.perf_counter() - start, 1)}


if __name__ == "__main__":
    agent = Agent("C1001", confirm=lambda q: input(f"  [confirm] {q} (yes/no): ").strip().lower() == "yes")
    print("Example Bank agent. Logged in as C1001. Empty line to quit.")
    while True:
        question = input("\nYou: ").strip()
        if not question:
            break
        reply = agent.ask(question)
        for t in reply["trace"]:
            print(f"  [step {t['step']}] {t['tool']} {t['arguments']}{'  (error)' if t['error'] else ''}")
        print(f"Agent ({reply['steps']} model calls, {reply['seconds']} s): {reply['answer']}")
