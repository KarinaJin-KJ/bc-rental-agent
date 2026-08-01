"""
File: src/classifier.py
Purpose: Classify listings into tiers with explicit per-constraint reasoning.
         Uses BC Playbook domain knowledge injected into the prompt.

Design principle: Don't ask the LLM to "recommend."
Ask it to "classify with explicit reasons per hard constraint."
Auditable AI outputs > confident guesses.
"""

import os
import logging
from pathlib import Path
from google import genai
from google.genai import types
from src.models import ScreeningResult, Evidence

logger = logging.getLogger(__name__)

PLAYBOOK_PATH = Path("config/bc_playbook.md")
_PLAYBOOK_TEXT = PLAYBOOK_PATH.read_text() if PLAYBOOK_PATH.exists() else "No playbook loaded."


CLASSIFIER_SYSTEM = """
You are an expert BC rental analyst. Classify a rental listing into one of three tiers
with explicit reasoning for each decision.

TIERS:
- strong_match: Meets all hard constraints, no red flags, genuinely promising
- needs_confirmation: Meets most constraints but has 1-2 items needing verification
- rejected: Violates a hard constraint or has disqualifying red flags

RULES:
1. NEVER classify as strong_match if any hard constraint is violated.
2. For every rejection_reason, cite the specific evidence or playbook rule.
3. If data is missing, use needs_confirmation — never assume or fabricate.
4. Use the BC Playbook knowledge provided to inform red flag detection.

Return ONLY valid JSON matching the ScreeningResult schema. No extra text.
"""


def classify_listing(
    listing: dict,
    research_report: str,
    requirements,
    evidence_list: list[Evidence],
) -> ScreeningResult:
    """
    ENGINEER NOTES:
    Classifies a listing into strong_match / needs_confirmation / rejected.

    Args:
        listing: Raw listing dict from the database
        research_report: The Markdown report from the research agent
        requirements: Requirements Pydantic object
        evidence_list: List of Evidence objects from the evidence log

    Returns:
        ScreeningResult Pydantic object with tier, reasons, and evidence
    """
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    listing_id = listing.get("id", "unknown")

    evidence_text = "\n".join(
        f"- [{e.confidence.upper()}] {e.claim} (Source: {e.source})"
        for e in evidence_list
    ) or "No evidence collected."

    user_message = f"""
BC PLAYBOOK (domain rules):
{_PLAYBOOK_TEXT}

LISTING TO CLASSIFY:
ID: {listing_id}
Title: {listing.get('title', 'Unknown')}
Price: ${listing.get('price', 0)}/month
Address: {listing.get('address', 'Unknown')}

USER REQUIREMENTS:
- Max price: ${requirements.max_price}
- Bedrooms: {requirements.bedrooms}
- Target station: {requirements.target_station}
- Max walk: {requirements.max_walk_minutes} minutes
- Hard constraints: {', '.join(requirements.hard_constraints) or 'None'}
- Veto conditions: {', '.join(requirements.veto_conditions) or 'None'}

RESEARCH FINDINGS:
{research_report}

EVIDENCE COLLECTED:
{evidence_text}

Return JSON only. Tier must be one of: strong_match, needs_confirmation, rejected.
"""

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            config=types.GenerateContentConfig(
                system_instruction=CLASSIFIER_SYSTEM,
                response_mime_type="application/json",
                response_schema=ScreeningResult,
                temperature=0.0,  # Deterministic — auditable AI requires consistency
            ),
            contents=user_message,
        )
        if response.text:
            result = ScreeningResult.model_validate_json(response.text)
            result.evidence = evidence_list
            return result
    except Exception as e:
        logger.error("Classifier failed for %s: %s", listing_id, e)

    return ScreeningResult(
        listing_id=listing_id,
        tier="needs_confirmation",
        rejection_reasons=[],
        confirmation_items=["Classifier failed — manual review required"],
        evidence=evidence_list,
        agent_notes="Automatic classification unavailable. Classifier error.",
    )
