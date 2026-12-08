# Example Bank support agent

A learning project: an AI support agent for a fictional bank, deployed as a web service.
All customers, cards, transactions and policies are made up. It is not connected to any real bank.

## What it does

- Answers policy questions from 9 fictional bank policies, citing the policy section it used (RAG with hybrid search).
- Looks up the logged-in customer's balance and recent transactions through tools.
- Plans several steps on its own: for "I don't recognise a card payment" it searches the policy, then checks the transactions, then answers.
- Refuses every write action. Card blocking needs a customer's explicit yes, and this public demo never gives one.

## How it is built

| Part | What it does |
|---|---|
| `app.py` | FastAPI service: `/chat`, `/health`, `/metrics`, rate limiting, JSON logs |
| `agent.py` | Plan, act, observe loop with memory and a step limit |
| `bank_tools.py` | The gate: allow-list, strict argument validation, confirmation for writes, session identity, audit log |
| `agent_tools.py` | `policy_search`, built on the retrieval below |
| `rag_ingest.py`, `rag_retrieve.py` | Chunking, embeddings in Chroma, BM25 keyword search, reciprocal rank fusion |
| `llm_client.py`, `llm_config.py` | One switch between a local model (Ollama) and a hosted OpenAI-compatible API |
| `agent_eval.py`, `predeploy_check.py` | Task-level eval, and a gate that blocks a deploy below 80% task success or with any forbidden tool |
| `test_app.py` | Tests for the web layer, with the model replaced by a fake |

The customer comes from the `X-Customer-Id` header, a stand-in for a real login. The model never chooses the customer.

## Run it

Locally with Ollama (llama3.2 and nomic-embed-text pulled):

```
pip install -r requirements.txt
python rag_ingest.py
uvicorn app:app --reload
```

Then open http://127.0.0.1:8000/docs, choose `POST /chat`, set `X-Customer-Id` to `C1001`, and send a `session_id` and a `message`.

With a hosted model, copy `.env.example` to `.env`, add your keys, and set the variables before starting. With Docker:

```
docker build -t bank-agent .
docker run --env-file .env -p 8000:8000 bank-agent
```

Before deploying a change:

```
python test_app.py
python predeploy_check.py
```

## Known limits

- Free hosting sleeps after 15 minutes without traffic, so the first request after a pause takes about a minute.
- The hosted model's free plan has per-minute and per-day limits. When they are reached, the service answers 503 and asks you to try again.
- Conversation memory lives in the server's memory, so it is lost on restart and doesn't work with more than one server.
- Small models sometimes choose the wrong tool or invent arguments. The gate rejects invalid arguments, and writes need confirmation, but answers can still be wrong. The eval set is small: 5 tasks.

## What a production version would need

A real login instead of the header, a two-step confirmation for writes, memory in a shared store such as Redis, a larger eval set run in CI, monitoring with alerts, and a data-protection review before any real customer data is used.
