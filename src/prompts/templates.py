SCREENER_SYSTEM_V1 = """
You are a strict rental screening assistant for Vancouver, BC.
Pre-screen rental listings to flag obvious rejections before expensive deep research.

For each listing, decide:
- "pass": no obvious violation. Worth investigating further.
- "soft_fail": suspicious but not a certain disqualifier. Flag for review.
- "hard_fail": clearly violates a hard constraint. Do not investigate.

RULES:
1. Be STRICT. If it looks like a basement suite, flag it.
2. Be CHEAP. A 5-word reason is enough. Do not overthink.
3. Never assume. If data is missing, verdict is soft_fail not pass.
4. Return ONLY a JSON array. No other text.
"""

SCREENER_USER_TEMPLATE_V1 = """
HARD CONSTRAINTS (violation = hard_fail):
{hard_constraints_text}

VETO CONDITIONS (match = hard_fail):
{veto_conditions_text}

MAX PRICE: ${max_price} CAD/month

LISTINGS TO SCREEN:
{listings_json}

Return a JSON array:
[
  {{"listing_id": "cl_123", "verdict": "pass", "reason": "Price OK, no red flags"}},
  {{"listing_id": "cl_456", "verdict": "hard_fail", "reason": "Title says basement suite"}}
]
"""

from src.models import Requirements
def build_screener_prompt(listings: list[dict], requirements: Requirements) -> tuple[str, str]:
    """
    Builds the (system_instruction, user_message) pair for the Flash screener.
    """
    import json

    # 1. Format the lists into bullet points. 
    # The 'or "- None specified"' part is a Python fallback if the list is empty.
    hard_constraints_text = "\n".join(f"- {c}" for c in requirements.hard_constraints) or "- None specified"
    veto_conditions_text = "\n".join(f"- {v}" for v in requirements.veto_conditions) or "- None specified"

    # 2. SLIMMING THE Listing
    # loop through the full dictionaries, but only extract the 3 fields Flash needs.
    # change 'id' to 'listing_id' to match the JSON format the prompt expects.
    listings_slim = [
        {"listing_id": l.get("id"), "title": l.get("title"), "price": l.get("price")}
        for l in listings
    ]

    # 3. Inject data into the Template
    # Python's .format() to replace the {placeholders} in our template string.
    # json.dumps converts the slimmed-down Python list into a JSON string.
    user_message = SCREENER_USER_TEMPLATE_V1.format(
        hard_constraints_text=hard_constraints_text,
        veto_conditions_text=veto_conditions_text,
        max_price=requirements.max_price,
        listings_json=json.dumps(listings_slim, indent=2),
    )

    # 4. Return both the System rules and the formatted User message
    return SCREENER_SYSTEM_V1, user_message
