"""Chapter 6: give the agent one more tool, policy_search, built on your Chapter 3 retrieval.
Same allow-list, same gate: a new tool is a new entry, never a new back door.
"""
from pydantic import BaseModel, Field

from bank_tools import REGISTRY, TOOLS
from rag_retrieve import CHUNK_BY_ID, hybrid_search


class PolicySearchArgs(BaseModel):
    query: str = Field(min_length=3, max_length=200)


def policy_search(customer_id: str, args: PolicySearchArgs) -> dict:
    """Read-only: the 3 best policy sections for the query, with ids the agent can cite."""
    results = []
    for chunk_id in hybrid_search(args.query, k=3):
        chunk = CHUNK_BY_ID[chunk_id]
        results.append({"id": chunk_id, "version": chunk["metadata"]["version"], "text": chunk["text"]})
    return {"results": results}


REGISTRY["policy_search"] = (policy_search, PolicySearchArgs, False)  # read-only: no confirmation

AGENT_TOOLS = TOOLS + [
    {"type": "function", "function": {
        "name": "policy_search",
        "description": "Search Example Bank's policies. Use it for any question about rules, limits, "
                       "time limits, fees or what the customer should do.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string", "description": "A short search query in plain words."}},
            "required": ["query"]}}},
]
