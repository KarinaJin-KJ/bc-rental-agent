"""
File: src/classifier.py
Purpose: Classify listings into tiers with explicit per-constraint reasoning.
         Uses BC Playbook domain knowledge injected into the prompt.

Design principle: Don't ask the LLM to "recommend."
Ask it to "classify with explicit reasons per hard constraint."
Auditable AI outputs > confident guesses.
"""

import os
import re
import logging
from datetime import datetime
from pathlib import Path
from google import genai
from google.genai import types
from src.models import ClassifyResult, Evidence, DimensionScore, Requirements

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

Return ONLY valid JSON matching the ClassifyResult schema. No extra text.
"""


def compute_composite_score(
    listing: dict,
    research_report: str,
    requirements: Requirements,
    evidence_list: list[Evidence],
) -> list[DimensionScore]:
    """
    Computes a 0-100 composite score across 6 dimensions.
    All dimensions are normalized to 0-100 BEFORE weighting so they are mathematically comparable.
    Final score = sum of (raw_score * weight) for all dimensions.
    """
    price = listing.get("price", 0)
    scores: list[DimensionScore] = []

    # 1. Price Efficiency (25% weight) — Linear utility with baseline anchor at max budget
    if requirements.max_price > 0 and price > 0:
        pct_saved = (requirements.max_price - price) / requirements.max_price
        price_score = max(0.0, min(100.0, pct_saved * 100.0 + 50.0))
    else:
        price_score = 50.0
    scores.append(DimensionScore(
        name="Price Efficiency",
        raw_score=round(price_score, 1),
        weight=0.25,
        contribution=round(price_score * 0.25, 1)
    ))

    # 2. Transit Convenience (25% weight) — Vancouver TOD model (15 min walk = passing 50 baseline)
    walk_minutes = None
    for e in evidence_list:
        #Read typed metadata directly if available
        if hasattr(e, 'metadata') and isinstance(e.metadata, dict) and "walk_minutes" in e.metadata:
            walk_minutes = e.metadata["walk_minutes"]
            break
        # Fallback: RegEx parse claim string if metadata isn't present
        elif hasattr(e, 'claim') and "Walk time" in e.claim and getattr(e, 'confidence', '') == "confirmed":
            m = re.search(r'(\d+)\s*min', e.claim)
            if m:
                walk_minutes = int(m.group(1))
                break

    if walk_minutes is not None and requirements.max_walk_minutes > 0:
        transit_score = max(0.0, min(100.0, 100.0 - (walk_minutes / requirements.max_walk_minutes) * 50.0))
    else:
        transit_score = 40.0  # Conservative unknown/missing address penalty
    scores.append(DimensionScore(
        name="Transit",
        raw_score=round(transit_score, 1),
        weight=0.25,
        contribution=round(transit_score * 0.25, 1)
    ))

    # 3. Building Reputation (20% weight) — Loss aversion (red flags hurt 2x more than positives)
    report_lower = research_report.lower()
    red_flags = sum(1 for kw in ["bedbug", "complaint", "rtb", "dispute", "mold", "pest", "infestation", "leak"] if kw in report_lower)
    positives = sum(1 for kw in ["well-maintained", "responsive", "quiet", "renovated", "clean", "secure", "well maintained"] if kw in report_lower)
    reputation_score = min(100.0, max(0.0, 70.0 - (red_flags * 20.0) + (positives * 10.0)))
    scores.append(DimensionScore(
        name="Reputation",
        raw_score=round(reputation_score, 1),
        weight=0.20,
        contribution=round(reputation_score * 0.20, 1)
    ))

    # 4. Listing Freshness (10% weight) — 14-day market decay curve
    scraped_at = listing.get("scraped_at", "")
    try:
        if isinstance(scraped_at, datetime):
            days_old = (datetime.now() - scraped_at).days
        elif scraped_at:
            days_old = (datetime.now() - datetime.fromisoformat(str(scraped_at))).days
        else:
            days_old = 7
        freshness_score = max(0.0, 100.0 - (days_old * 7.0))
    except Exception:
        freshness_score = 50.0
    scores.append(DimensionScore(
        name="Freshness",
        raw_score=round(freshness_score, 1),
        weight=0.10,
        contribution=round(freshness_score * 0.10, 1)
    ))

    # 5. Universal Amenity Density (10% weight) — Category fulfillment (Cooling, Laundry, Kitchen, Parking/Storage, Security)
    combined_text = (listing.get("title", "") + " " + listing.get("description", "")).lower()
    amenity_categories = {
        "cooling": ["air conditioning", "a/c", "ac", "central air", "cooling"],
        "laundry": ["in-suite laundry", "washer", "dryer", "laundry in unit", "laundry"],
        "kitchen": ["dishwasher", "microwave", "oven", "stove", "stainless steel", "full kitchen"],
        "parking_storage": ["parking", "garage", "ev charging", "storage", "locker", "bike"],
        "security_services": ["concierge", "security", "front desk", "elevator", "gym", "fitness", "fob"],
    }
    matched_count = sum(
        1 for keywords in amenity_categories.values()
        if any(kw in combined_text for kw in keywords)
    )
    amenity_score = min(100.0, (matched_count / len(amenity_categories)) * 100.0)
    scores.append(DimensionScore(
        name="Amenities",
        raw_score=round(amenity_score, 1),
        weight=0.10,
        contribution=round(amenity_score * 0.10, 1)
    ))

    # 6. Data Quality / Uncertainty Penalty (10% weight) — Epistemic uncertainty
    if evidence_list:
        unavailable = sum(1 for e in evidence_list if hasattr(e, 'confidence') and e.confidence in ["unavailable", "uncertain"])
        quality_score = max(0.0, 100.0 - (unavailable * 25.0))
    else:
        quality_score = 50.0
    scores.append(DimensionScore(
        name="Data Quality",
        raw_score=round(quality_score, 1),
        weight=0.10,
        contribution=round(quality_score * 0.10, 1)
    ))

    return scores


def classify_listing(
    listing: dict,
    research_report: str,
    requirements: Requirements,
    evidence_list: list[Evidence],
) -> ClassifyResult:
    """
    Classifies a listing into strong_match / needs_confirmation / rejected
    and attaches a 6-dimension composite score.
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
            model="gemini-2.0-flash",
            config=types.GenerateContentConfig(
                system_instruction=CLASSIFIER_SYSTEM,
                response_mime_type="application/json",
                response_schema=ClassifyResult,
                temperature=0.0, 
            ),
            contents=user_message,
        )
        if response.text:
            result = ClassifyResult.model_validate_json(response.text)
            result.evidence = evidence_list

            # Compute math scores and attach to result
            dimension_scores = compute_composite_score(listing, research_report, requirements, evidence_list)
            result.dimension_scores = dimension_scores
            result.composite_score = round(sum(d.contribution for d in dimension_scores), 1)
            return result
    except Exception as e:
        logger.error("Classifier failed for %s: %s", listing_id, e)

    # Fallback: compute math score even if LLM fails
    dimension_scores = compute_composite_score(listing, research_report, requirements, evidence_list)
    composite = round(sum(d.contribution for d in dimension_scores), 1)

    return ClassifyResult(
        listing_id=listing_id,
        tier="needs_confirmation",
        composite_score=composite,
        dimension_scores=dimension_scores,
        rejection_reasons=[],
        confirmation_items=["Classifier failed — manual review required"],
        evidence=evidence_list,
        agent_notes="Automatic classification unavailable. Math score computed from available data.",
    )

