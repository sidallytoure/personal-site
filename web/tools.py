"""The chatbot's one tool (intent 07): run Fair Split's real code so a visitor can see the project work.

The model never does the arithmetic: every amount in a reply must come from this tool's result.
Tool input is visitor data; item names can't change the rules, and the tool can't touch anything but labs.fairsplit.
"""

import json

from labs import fairsplit

MAX_TOOL_CALLS = 3  # per visitor message; a fourth request is refused and the model must answer with what it has
MAX_PEOPLE = 20
MAX_ITEMS = 30

FAIR_SPLIT_TOOL = {
    "name": "fair_split",
    "description": (
        "Run Abdel-Rhamane's Fair Split project on a bill and return each person's exact share. Use it only when the visitor "
        "asks to split a bill or to see Fair Split work. Prices and tax are plain decimals like \"12.50\"; tip is a percent of "
        "the pre-tax subtotal. Copy every amount from the result; never compute or round an amount yourself."
    ),
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {
            "people": {"type": "array", "items": {"type": "string"}, "description": "Everyone on the bill, by name."},
            "items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "price": {"type": "string", "description": "Plain decimal, at most two places, e.g. \"18.00\"."},
                        "shared_by": {"type": "array", "items": {"type": "string"}, "description": "Names from people."},
                    },
                    "required": ["name", "price", "shared_by"],
                    "additionalProperties": False,
                },
            },
            "tax": {"type": "string", "description": "Tax in dollars, plain decimal; \"0\" if none."},
            "tip_percent": {"type": "string", "description": "Tip as a percent of the subtotal; \"0\" if none."},
        },
        "required": ["people", "items", "tax", "tip_percent"],
        "additionalProperties": False,
    },
}

TOOLS = [FAIR_SPLIT_TOOL]


def run_tool(name: str, args) -> tuple[str, bool]:
    """(result JSON text, is_error). Never raises: a bad call becomes an error result the model can read."""
    if name != "fair_split":
        return json.dumps({"ok": False, "error": f"there is no tool called {name!r}"}), True
    if not isinstance(args, dict):
        return json.dumps({"ok": False, "error": "arguments must be an object"}), True
    people, items = args.get("people"), args.get("items")
    if isinstance(people, list) and len(people) > MAX_PEOPLE or isinstance(items, list) and len(items) > MAX_ITEMS:
        return json.dumps({"ok": False, "error": f"at most {MAX_PEOPLE} people and {MAX_ITEMS} items"}), True
    result = fairsplit.split(people, items, args.get("tax", "0"), args.get("tip_percent", "0"))
    return json.dumps(result), not result["ok"]
