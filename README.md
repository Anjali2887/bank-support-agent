# Bank Support AI Agent

A banking customer-support AI agent built with **Python, FastAPI, RAG, and tool calling**. The project demonstrates how an AI agent can answer banking-related questions using customer data and banking policies while enforcing safety restrictions on sensitive actions.

**Live Demo:** https://bank-support-agent-u7lb.onrender.com

**API Documentation:** https://bank-support-agent-u7lb.onrender.com/docs

> Note: This is an educational project using fictional banking data. It is not connected to any real bank. Card blocking and other write actions are disabled.

## 1. Project Overview

The Bank Support AI Agent provides a conversational interface for answering customer banking queries.

It can:
- Retrieve customer account balances.
- Fetch recent transactions.
- Search banking policies.
- Maintain conversation context through sessions.
- Refuse unsupported or restricted write actions.
- Log API requests and performance metrics.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| API framework | FastAPI |
| Containerization | Docker |
| Chat model | Groq API – OpenAI-compatible interface |
| Embeddings | Gemini API |
| Retrieval | ChromaDB and BM25 |
| Validation | Pydantic |
| Deployment | Render |
| Version control | Git and GitHub |

## 3. Architecture

The application follows this flow:

1. Customer sends a request to the FastAPI endpoint.
2. API validates the request and customer identity.
3. Agent processes the question using the LLM.
4. The agent calls permitted banking tools.
5. Policy-related queries can use the retrieval system.
6. The API returns the response and records JSON logs.

## 4. Project Structure

```text
bank-support-agent/
│
├── agent.py
├── agent_eval.py
├── agent_tools.py
├── app.py
├── bank_data.py
├── bank_tools.py
├── embed_basics.py
├── llm_client.py
├── llm_config.py
├── policies.py
├── predeploy_check.py
├── rag_ingest.py
├── rag_retrieve.py
├── test_app.py
│
├── Dockerfile
├── requirements.txt
├── README.md
└── .gitignore
```

## 5. Local Setup

Clone the repository:

```bash
git clone https://github.com/Anjali2887/bank-support-agent.git
cd bank-support-agent
```

Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create your local `.env` file using `.env.example` and add the required API credentials.

Never commit `.env` or expose API keys publicly.

In WSL, load environment variables:

```bash
set -a
source .env
set +a
```

Build the retrieval database:

```bash
python rag_ingest.py
```

Run the application:

```bash
uvicorn app:app --reload
```

Open the API documentation:

http://127.0.0.1:8000/docs

## 6. Environment Variables

The hosted configuration uses environment variables for the chat model, embedding model, API credentials, and rate limiting.

Configure the variables listed in `.env.example` in your local `.env` file or Render dashboard.

**Never add actual API keys to this README or GitHub.**

## 7. API Endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/` | GET | Root endpoint |
| `/health` | GET | Health check |
| `/metrics` | GET | Application metrics |
| `/chat` | POST | Customer chat API |
| `/docs` | GET | Interactive API documentation |

### Chat API Example

**Request**

```http
POST /chat
X-Customer-Id: C1001
Content-Type: application/json
```

```json
{
  "session_id": "demo-session-1",
  "message": "What is my account balance?"
}
```

The customer ID is supplied through the request header. The application validates it against the fictional customer records.

## 8. Safety and Security

The project demonstrates several safety controls:

- Customer ID validation.
- Unknown customers are rejected.
- Request body validation using Pydantic.
- Extra request fields are forbidden.
- Rate limiting.
- Separate conversation sessions for different customers.
- Sensitive write actions are disabled.
- API credentials are stored in environment variables.
- JSON request logs avoid recording customer message contents.

**Important:** Customer ID headers are a demonstration mechanism, not production-grade authentication. A real banking system would require verified authentication and authorization.

## 9. Testing and Evaluation

The project includes automated API tests and a pre-deployment evaluation gate.

Verified results during deployment:

| Check | Result |
|---|---|
| Pre-deployment tasks | 5/5 passed |
| Task success rate | 100% |
| Forbidden tool calls in evaluation | 0 |
| API tests | 9 passed |
| Health check | HTTP 200 |
| Account balance API test | HTTP 200 |
| JSON logging | Verified |
| Metrics endpoint | Verified |

Live API tests also demonstrated transaction retrieval and safe handling of a card-blocking request.

## 10. Docker and Render Deployment

The application is containerized using Docker and deployed as a Render Web Service.

**Live Application:**

https://bank-support-agent-u7lb.onrender.com

**Interactive API Documentation:**

https://bank-support-agent-u7lb.onrender.com/docs

**Health Check:**

https://bank-support-agent-u7lb.onrender.com/health

The Render service uses:
- Docker deployment.
- Free compute instance.
- Environment variables for API configuration.
- `/health` as the health check path.

> Render's free service may spin down after inactivity. The first request after a quiet period can take about a minute to respond.

## 11. Known Limitations

- Uses fictional banking data only.
- Not connected to real banking systems.
- Card blocking and other write actions are disabled.
- Customer ID header is only a demo identity mechanism.
- Render free instances may have cold-start delays.
- The application is intended for learning and demonstration, not production banking use.

## 12. Future Improvements

- Add secure authentication and authorization.
- Integrate a persistent database.
- Add monitoring and alerting.
- Improve automated evaluation coverage.
- Add production-grade audit logging.
- Introduce controlled write operations with proper authorization and confirmation.
