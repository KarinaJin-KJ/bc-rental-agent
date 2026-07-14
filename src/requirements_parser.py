import os
import sys
# Add the project root to the Python path so we can import from 'src'
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv
from google import genai
from google.genai import types

# Import the Requirements blueprint you built on Day 1!
from src.models import Requirements

# Load API keys from the .env file
load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

def parse_requirements(user_input: str) -> Requirements:
    """
    Takes a messy natural language string from the user and uses Gemini 
    to convert it into a structured Requirements object.
    """
    
    # ---------------------------------------------------------
    # YOUR TASK: Write an incredible System Instruction here!
    # 1. Tell the AI what its persona is.

    # 2. Tell the AI how to handle vague inputs (like "cheap").
    
    # 3. Add a "Few-Shot" example (a fake input and fake output).
    # 4. Remind it to use the `reasoning` field to think step-by-step!
    # ---------------------------------------------------------
    system_instruction = """
    You are an expert real estate assistant for Vancouver, BC.
    Your job is to translate messy, human-written rental requests into strict JSON data.

    RULES FOR MISSING OR VAGUE DATA:
    - If they say "cheap" or do not provide a budget, assume max_price = 2000.
    - If they do not specify bedrooms, assume bedrooms = 1.
    - If they mention things they absolutely hate or cannot have, put those in `veto_conditions`.
    - If they mention things they want but don't strictly demand, put them in `preferences`.

    CHAIN OF THOUGHT:
    You MUST fill out the `reasoning` field first. Use it to explain step-by-step how you are interpreting the user's messy text into strict variables.

    EXAMPLE INPUT:
    "I want a cheap place near Commercial station. Must have in-suite laundry. I hate basements."
    
    EXAMPLE OUTPUT:
    {
      "reasoning": "The user said 'cheap', so I will set max_price to 2000. They didn't specify bedrooms, so I will default to 1. They want to be near Commercial station, so target_station is 'Commercial-Broadway SkyTrain'. 'Must have in-suite laundry' is a hard constraint. 'Hate basements' is a veto condition.",
      "max_price": 2000,
      "min_price": 0,
      "bedrooms": 1,
      "target_station": "Commercial-Broadway SkyTrain",
      "max_walk_minutes": 15,
      "unit_type": "any",
      "hard_constraints": ["in-suite laundry"],
      "veto_conditions": ["basement suite"],
      "preferences": []
    }
    """

    # We send the configuration to Gemini
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=Requirements,
            system_instruction=system_instruction,
            temperature=0.0  # Keep it at 0.0 so the AI isn't overly "creative" with facts
        ),
        contents=user_input
    )
    
    # Pydantic translates the raw JSON text back into a Python object
    if response.text is None:
        raise ValueError("Empty response received from Gemini API.")
    return Requirements.model_validate_json(response.text)

# A quick way to test the file if you run it directly
if __name__ == "__main__":
    print("Testing parser...")
    test_input = "I want a cheap 2-bed near Broadway, no basements"
    result = parse_requirements(test_input)
    
    print("\n--- AI REASONING ---")
    print(result.reasoning)
    
    print("\n--- EXTRACTED REQUIREMENTS ---")
    print(f"Max Price: {result.max_price}")
    print(f"Bedrooms: {result.bedrooms}")
    print(f"Vetoes: {result.veto_conditions}")
