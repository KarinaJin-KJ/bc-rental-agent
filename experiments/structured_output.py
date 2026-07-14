# experiments/structured_output.py
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel
from typing import Literal

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# Define the schema you want
class ListingAnalysis(BaseModel):
    listing_summary: str
    price_assessment: Literal["good_deal", "fair", "overpriced"]
    red_flags: list[str]
    recommended_questions: list[str]
    confidence: Literal["high", "medium", "low"]

# Ask Gemini to fill it in
listing_text = """
2BD/1BA condo in East Vancouver. $2,650/month. 
Private entrance from side of house. Laundry in suite. 
Available immediately. No pets. Landlord lives on-site.
Renovated kitchen. Close to Commercial-Broadway SkyTrain.
"""

response = client.models.generate_content(
    model="gemini-2.5-flash",
    config=types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=ListingAnalysis,
        system_instruction="You are a BC rental expert. Analyze listings carefully. Flag 'private entrance from side of house' as a potential basement suite / shared property red flag."
    ),
    contents=f"Analyze this Vancouver rental listing:\n\n{listing_text}"
)

# Parse the result — Pydantic validates it automatically
result = ListingAnalysis.model_validate_json(response.text)

print(f"Summary: {result.listing_summary}")
print(f"Price assessment: {result.price_assessment}")
print(f"Red flags: {result.red_flags}")
print(f"Questions to ask: {result.recommended_questions}")
print(f"Confidence: {result.confidence}")