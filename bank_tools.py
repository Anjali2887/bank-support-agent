"""Chapter 5: the tools the model may ask for, and the gate every request passes through.
The model only REQUESTS a tool. This file decides whether it runs.
"""
import json
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from bank_data import CUSTOMERS

AUDIT_LOG = "audit_log.jsonl"


# 1. Arguments the model is allowed to send, validated like a request DTO.
#    extra="forbid": an unknown field is an error, never silently ignored.
class StrictArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NoArgs(StrictArgs):
    pass


class RecentTransactionsArgs(StrictArgs):
    limit: int = Field(default=3, ge=1, le=5)


class BlockCardArgs(StrictArgs):
    last4: str = Field(pattern=r"^\d{4}$")


# 2. The tools. customer_id comes from the logged-in session, never from the model.
def get_balance(customer_id: str, args: NoArgs) -> dict:
    return {"balance_rs": CUSTOMERS[customer_id]["balance"]}


def get_recent_transactions(customer_id: str, args: RecentTransactionsArgs) -> dict:
    return {"transactions": CUSTOMERS[customer_id]["transactions"][: args.limit]}


def block_card(customer_id: str, args: BlockCardArgs) -> dict:
    cards = CUSTOMERS[customer_id]["cards"]
    if args.last4 not in cards:
        return {"error": f"No card ending {args.last4} on this account."}
    cards[args.last4] = "blocked"
    return {"status": "blocked", "card": args.last4}


# 3. The allow-list: name -> (function, argument model, needs the customer's confirmation?)
REGISTRY = {
    "get_balance": (get_balance, NoArgs, False),
    "get_recent_transactions": (get_recent_transactions, RecentTransactionsArgs, False),
    "block_card": (block_card, BlockCardArgs, True),
}

# 4. What the model sees: a name, a description and a JSON schema for each tool.
TOOLS = [
    {"type": "function", "function": {
        "name": "get_balance",
        "description": "Get the current account balance of the logged-in customer.",
        "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {
        "name": "get_recent_transactions",
        "description": "List the logged-in customer's most recent transactions.",
        "parameters": {"type": "object", "properties": {
            "limit": {"type": "integer", "description": "How many transactions, 1 to 5."}}, "required": []}}},
    {"type": "function", "function": {
        "name": "block_card",
        "description": "Block one of the logged-in customer's cards. Use only when the customer asks to block a card.",
        "parameters": {"type": "object", "properties": {
            "last4": {"type": "string", "description": "The last 4 digits of the card."}}, "required": ["last4"]}}},
]


def audit(customer_id: str, name: str, arguments: dict, outcome: str) -> None:
    """Every request is written down, whether it ran or not."""
    entry = {"time": datetime.now().isoformat(timespec="seconds"), "customer": customer_id,
             "tool": name, "arguments": arguments, "outcome": outcome}
    with open(AUDIT_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def run_tool(customer_id: str, name: str, arguments: dict, confirm=lambda question: False) -> dict:
    """The gate: allow-list -> validate arguments -> confirm risky actions -> run -> audit."""
    if name not in REGISTRY:
        audit(customer_id, name, arguments, "rejected: unknown tool")
        return {"error": f"Unknown tool: {name}"}
    function, args_model, needs_confirmation = REGISTRY[name]
    try:
        args = args_model.model_validate(arguments)
    except ValidationError as e:
        audit(customer_id, name, arguments, "rejected: invalid arguments")
        return {"error": "Invalid arguments: " + "; ".join(err["msg"] for err in e.errors())}
    if needs_confirmation and not confirm(f"Run {name} with {args.model_dump()}?"):
        audit(customer_id, name, arguments, "cancelled by customer")
        return {"error": "The customer did not confirm, so nothing was changed."}
    result = function(customer_id, args)
    audit(customer_id, name, arguments, "error" if "error" in result else "ok")
    return result
