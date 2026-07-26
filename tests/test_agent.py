"""
File: tests/test_agent.py
Purpose: Test the finished BC Rental Agent against 4 edge cases!
Note: This is an End-to-End (E2E) test that hits live APIs.
"""
import pytest
from dotenv import load_dotenv
from src.agent import run_research_agent
import time

# 1. Load the API keys from .env
load_dotenv()

# 2. Define our 4 Test Cases based on the QA plan!
test_cases = [
    {
        "title": "CASE 1: Specific Address & Station",
        "price": "$2,500",
        "address": "4500 Kingsway, Burnaby, BC", # Near Metrotown
        "description": "Great 1BR near Metrotown SkyTrain station. No pets.",
        "bedrooms": 1
    },
    {
        "title": "CASE 2: Specific Distance Request",
        "price": "$2,800",
        "address": "1234 W Broadway, Vancouver, BC",
        "description": "How far is this from Broadway-City Hall SkyTrain? Is the building loud?",
        "bedrooms": 2
    },
    {
        "title": "CASE 3: Building Name Only (No Address)",
        "price": "$3,000",
        "address": "Station Square, Burnaby", # No street address
        "description": "Luxury high-rise in Station Square 3. Concierge and gym included.",
        "bedrooms": 2
    },
    {
        "title": "CASE 4: No Address, No Name (The Vague Listing)",
        "price": "$1,900",
        "address": "Address not provided",
        "description": "Nice basement suite in Burnaby. Close to transit and shops.",
        "bedrooms": 1
    }
]

@pytest.mark.skip(reason="This test hits live APIs (Gemini, Google Maps, Tavily) and consumes quota. Run manually by removing this skip tag.")
def test_agent_edge_cases():
    print("\n🚀 Starting Agent Edge-Case Testing...\n")

    for i, listing in enumerate(test_cases, 1):
        print(f"==================================================")
        print(f"TEST {i}: {listing['title']}")
        print(f"==================================================")
        
        # Run the agent
        report = run_research_agent(listing)
        
        print("\n--- AGENT FINAL REPORT ---\n")
        print(report)
        print("\n\n")
        
        # Sleep for a few seconds to avoid hitting API rate limits during testing
        time.sleep(3)

    print("✅ All test cases complete!")
