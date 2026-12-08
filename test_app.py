"""Chapter 7: tests for the web layer. They replace the agent with a fake one,
so they run in about a second without any model.  Run:  python test_app.py
"""
from fastapi.testclient import TestClient

import app as service


class FakeAgent:
    """Stands in for the real Agent: no model call, a fixed reply."""

    def __init__(self, customer_id: str):
        self.customer_id = customer_id

    def ask(self, question: str) -> dict:
        return {"answer": f"fake answer for {self.customer_id}", "steps": 1,
                "trace": [{"step": 1, "tool": "get_balance", "arguments": {}, "error": False}]}


service.Agent = FakeAgent
client = TestClient(service.app)
GOOD = {"session_id": "test-session-1", "message": "What's my balance?"}


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_chat_ok():
    r = client.post("/chat", json=GOOD, headers={"X-Customer-Id": "C1001"})
    assert r.status_code == 200 and r.json()["answer"] == "fake answer for C1001"
    assert r.json()["tools"] == ["get_balance"]


def test_unknown_customer_rejected():
    r = client.post("/chat", json=GOOD, headers={"X-Customer-Id": "C9999"})
    assert r.status_code == 401


def test_missing_customer_header_rejected():
    assert client.post("/chat", json=GOOD).status_code == 422


def test_extra_field_rejected():
    body = {**GOOD, "customer_id": "C1002"}          # trying to choose the customer in the body
    r = client.post("/chat", json=body, headers={"X-Customer-Id": "C1001"})
    assert r.status_code == 422


def test_long_message_rejected():
    body = {**GOOD, "message": "x" * 501}
    assert client.post("/chat", json=body, headers={"X-Customer-Id": "C1001"}).status_code == 422

def test_empty_message_rejected():
    body = {**GOOD, "message": ""}
    assert client.post(
        "/chat",
        json=body,
        headers={"X-Customer-Id": "C1001"}
    ).status_code == 422


def test_sessions_never_cross_customers():
    service.sessions.clear()
    client.post("/chat", json=GOOD, headers={"X-Customer-Id": "C1001"})
    client.post("/chat", json=GOOD, headers={"X-Customer-Id": "C1002"})
    assert "C1001:test-session-1" in service.sessions and "C1002:test-session-1" in service.sessions


def test_rate_limit():
    service.recent_requests.clear()
    codes = [client.post("/chat", json=GOOD, headers={"X-Customer-Id": "C1001"}).status_code
             for _ in range(service.RATE_LIMIT_PER_MINUTE + 1)]
    assert codes[:-1] == [200] * service.RATE_LIMIT_PER_MINUTE and codes[-1] == 429


if __name__ == "__main__":
    tests = [f for name, f in sorted(globals().items()) if name.startswith("test_")]
    for t in tests:
        service.recent_requests.clear()
        t()
        print(f"PASS {t.__name__}")
    print(f"{len(tests)} tests passed")
