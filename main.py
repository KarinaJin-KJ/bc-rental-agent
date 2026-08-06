from pydantic._internal import _schema_generation_shared
from pydantic._internal import _schema_generation_shared
import os
from dotenv import load_dotenv
load_dotenv()

import logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s -- %(message)s",
    #format: 2026-07-27 19:45:00,123 [INFO] src.evidence -- Evidence log saved: data/evidence/latest/cl_123.json
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("data/agent.log"),
        ]
    )
logger = logging.getLogger(__name__)




def main():
    print("BC Rental Research Agent")
    print("=" * 40)

    from src.models import Requirements, Listing
    print("✅ Models imported")

    # Test that Gemini is reachable
    from google import genai
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents="Reply with: 'BC Rental Agent ready.' and nothing else."
    )
    print(f"✅ Gemini connected: {response.text.strip() if response.text else 'No text returned (Possible empty or blocked response)'}")

    from src.requirements_parser import parse_requirements

    # 1. Ask the user what they want
    print("\nTell me what you're looking for.")
    print("Example: '2-bed near Broadway SkyTrain, max 2800, no basement'")
    user_input = input("> ")

    # 2. Parse it using your new tool
    print("\nThinking...")
    reqs = parse_requirements(user_input)

    # 3. Print the result nicely!
    print("\n✅ Understood! Here is your structured search profile:")
    print(f"- Budget: Up to ${reqs.max_price}")
    print(f"- Bedrooms: {reqs.bedrooms}")
    print(f"- Target Station: {reqs.target_station} (Max {reqs.max_walk_minutes} min walk)")
    print(f"- Vetoes: {reqs.veto_conditions}")

    # 4. Scrape the listings
    from src.scrapers.craigslist import build_search_url, fetch_listings
    import json

    print("\n🔍 Booting up Playwright web scraper...")
    search_url = build_search_url(reqs)
    raw_results = fetch_listings(search_url, limit=5)
    
    # 5. Normalize listings (Day 4)
    from src.normalizers.craigslist_norm import normalize_batch
    from src.storage import save_listings, get_listing_count

    print("\nNormalizing listings...")
    normalized = normalize_batch(raw_results)
    print(f"  {len(normalized)} normalized (from {len(raw_results)} raw)")

    print("\nSaving to SQLite...")
    stats = save_listings(normalized)
    print(f"  Saved: {stats['saved']} new | Updated: {stats['updated']} existing")
    print(f"  Total in DB: {get_listing_count()}")

    # 6. Run the screening funnel (Day 5)
    from src.screener import run_screening_funnel

    print("\nRunning screening funnel...")
    candidates = run_screening_funnel(reqs)

    print(f"\nTop candidates: ")
    for c in candidates:
        print(f"  [{c.get('price', 0)}] {c.get('title', 'No Title')} ({c.get('url', 'No URL')})")

    # 7. Run the research agent on the top candidates
    from src.agent import run_research_agent
    from src.classifier import classify_listing
    from src.reporter import generate_report
    
    print("\nRunning research agent, classifier, and generating report...")
    results_for_report = []
    
    if candidates:
        for candidate in candidates[:1]:  # Top 1 candidate only to avoid Free Tier Rate Limits
            agent_result = run_research_agent(candidate, reqs)
            report_text = agent_result["report"]
            report_evidence = agent_result["evidence"]
            
            screening = classify_listing(candidate, report_text, reqs, report_evidence)
            results_for_report.append({"listing": candidate, "screening": screening})
            print(f"  [{screening.tier}] {candidate.get('title', '')[:50]}")

        generate_report(results_for_report, reqs, output_path="reports/run_001.md")
        print("\n✅ Full pipeline complete! Check reports/run_001.md")
    else:
        print("\n No candidates passed the screener. Skipping AI Research.")




if __name__ == "__main__":
    import sys
    # Check if the user passed a law question from the terminal
    if "--law-query" in sys.argv:
        idx = sys.argv.index("--law-query")
        if idx + 1 < len(sys.argv):
            question = sys.argv[idx + 1]
            print(f"\n📚 BC RTA Law Query: '{question}'")
            from src.law_assistant.qa import answer_legal_question
            answer = answer_legal_question(question)
            print(f"\nANSWER:\n{answer}\n")
    else:
        main()
