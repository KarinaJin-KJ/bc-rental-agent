"""
File: src/screener.py
Purpose: 3-stage screening funnel.
         Stage 1: Hard filter -- pure Python, zero cost.
         Stage 2: Gemini Flash batch pre-screen -- cheap.
         Stage 3: Output candidates for the expensive research agent.

Design principle: Never spend $0.001 where $0.000 will do.
"""

import os
import json
from google import genai
from google.genai import types

from src.models import Requirements
from src.storage import get_all_listings
from src.prompts.templates import build_screener_prompt

import logging
logger = logging.getLogger(__name__)

BATCH_SIZE = 15  # 15 listings per Flash call -- sweet spot for cost vs context


def hard_filter(listings: list[dict], requirements: Requirements) -> list[dict]:
    """Stage 1: Pure Python filtering. No LLM. Zero cost."""
    passed = []
    eliminated = 0

    for listing in listings:
        price = listing.get("price", 0)
        if price > requirements.max_price or price == 0:
            eliminated += 1
            continue
        passed.append(listing)

    print(f"  Hard filter: {len(listings)} in -> {len(passed)} passed ({eliminated} eliminated)")
    return passed


def flash_prescreen(listings: list[dict], requirements: Requirements) -> list[dict]:
    """
    Stage 2: Gemini Flash batch pre-screen.
    Both 'pass' and 'soft_fail' continue to the research agent.
    'hard_fail' listings are dropped.
    """
    if not listings:
        return []

    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    listing_map = {l.get("id"): l for l in listings}
    passed_ids = set()
    soft_fail_ids = set()

    for batch_start in range(0, len(listings), BATCH_SIZE):
        batch = listings[batch_start : batch_start + BATCH_SIZE]
        system_instruction, user_message = build_screener_prompt(batch, requirements)

        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                    temperature=0.0,
                ),
                contents=user_message,
            )

            if not response.text:
                print(f"  WARNING: Empty Flash response for batch {batch_start}")
                for l in batch:
                    soft_fail_ids.add(l.get("id"))
                continue

            verdicts = json.loads(response.text)
            for v in verdicts:
                lid, verdict, reason = v.get("listing_id"), v.get("verdict"), v.get("reason", "")
                if verdict == "pass":
                    passed_ids.add(lid)
                elif verdict == "soft_fail":
                    soft_fail_ids.add(lid)
                    print(f"  SOFT FAIL [{lid}]: {reason}")
                else:
                    print(f"  HARD FAIL [{lid}]: {reason}")

        except Exception as e:
            print(f"  WARNING: Flash error on batch: {e}")
            for l in batch:
                soft_fail_ids.add(l.get("id"))

    candidates = [listing_map[lid] for lid in passed_ids | soft_fail_ids if lid in listing_map]
    print(f"  Flash screen: {len(listings)} in -> {len(candidates)} candidates")
    return candidates


def run_screening_funnel(requirements: Requirements) -> list[dict]:
    """Runs the full 2-stage funnel on all DB listings."""
    print("\nRunning screening funnel...")
    all_listings = get_all_listings()
    print(f"  Total in DB: {len(all_listings)}")

    if not all_listings:
        print("  WARNING: No listings in database. Run the scraper first.")
        return []

    after_hard = hard_filter(all_listings, requirements)
    candidates = flash_prescreen(after_hard, requirements)
    print(f"\nScreening complete: {len(all_listings)} -> {len(candidates)} candidates")
    return candidates
