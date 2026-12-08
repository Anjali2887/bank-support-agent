"""Chapter 7: your agent as a web service.
Run on your laptop:  uvicorn app:app --reload      then open http://127.0.0.1:8000/docs
Learning project on fictional data. Card blocking is switched off in this public demo.
"""
import json
import os
import time
import uuid
from collections import defaultdict, deque

from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from agent import Agent
from bank_data import CUSTOMERS
from llm_client import LLMError

RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE", "10"))
MAX_SESSIONS = 100

app = FastAPI(title="Example Bank agent",
              description="Learning project on fictional data. Card blocking is disabled.")
sessions: dict[str, Agent] = {}                 # conversation memory, one Agent per session
recent_requests = defaultdict(deque)            # client ip -> times of its recent requests
metrics = {"requests": 0, "errors": 0, "rate_limited": 0, "total_ms": 0}


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: str = Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9-]+$")
    message: str = Field(min_length=1, max_length=500)


class ChatResponse(BaseModel):
    request_id: str
    answer: str
    steps: int
    tools: list[str]
    seconds: float


def log_event(**fields) -> None:
    """One JSON line per event: easy to search in the host's log viewer. No customer data."""
    print(json.dumps({"time": round(time.time(), 3), **fields}), flush=True)


def allow(client: str) -> bool:
    """Sliding window: at most RATE_LIMIT_PER_MINUTE requests per client in 60 seconds."""
    now, window = time.time(), recent_requests[client]
    while window and now - window[0] > 60:
        window.popleft()
    if len(window) >= RATE_LIMIT_PER_MINUTE:
        return False
    window.append(now)
    return True


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/metrics")
def get_metrics() -> dict:
    served = metrics["requests"] - metrics["errors"] - metrics["rate_limited"]
    return {**metrics, "avg_ms": round(metrics["total_ms"] / served) if served else 0,
            "sessions": len(sessions)}


@app.post("/chat", response_model=ChatResponse)
def chat(body: ChatRequest, request: Request, x_customer_id: str = Header()) -> ChatResponse:
    request_id = uuid.uuid4().hex[:12]
    metrics["requests"] += 1
    # Demo login: a real system takes the customer from a verified login token, never from the model.
    if x_customer_id not in CUSTOMERS:
        metrics["errors"] += 1
        log_event(request_id=request_id, status=401)
        raise HTTPException(status_code=401, detail="Unknown customer. Use C1001 or C1002.")
    client = request.client.host if request.client else "unknown"
    if not allow(client):
        metrics["rate_limited"] += 1
        log_event(request_id=request_id, status=429)
        raise HTTPException(status_code=429, detail="Too many requests. Try again in a minute.")

    key = f"{x_customer_id}:{body.session_id}"   # memory never crosses customers
    if key not in sessions:
        if len(sessions) >= MAX_SESSIONS:
            sessions.pop(next(iter(sessions)))      # forget the oldest conversation
        sessions[key] = Agent(x_customer_id)        # no confirm function: every write is refused

    start = time.perf_counter()
    try:
        reply = sessions[key].ask(body.message)
    except LLMError as exc:
        metrics["errors"] += 1
        log_event(request_id=request_id, status=503, error=str(exc), rate_limited=exc.rate_limited)
        raise HTTPException(status_code=503, detail="The assistant is busy. Please try again shortly.")
    ms = round((time.perf_counter() - start) * 1000)
    metrics["total_ms"] += ms
    tools = [t["tool"] for t in reply["trace"]]
    log_event(request_id=request_id, status=200, customer=x_customer_id, latency_ms=ms,
              steps=reply["steps"], tools=tools, tool_errors=sum(t["error"] for t in reply["trace"]),
              message_chars=len(body.message))
    return ChatResponse(request_id=request_id, answer=reply["answer"], steps=reply["steps"],
                        tools=tools, seconds=round(ms / 1000, 1))
