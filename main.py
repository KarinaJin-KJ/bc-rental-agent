import os
from dotenv import load_dotenv
load_dotenv()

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

if __name__ == "__main__":
    main()
