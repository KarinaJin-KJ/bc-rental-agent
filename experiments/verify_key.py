import os
from dotenv import load_dotenv
from google import genai

# Load environment variables from .env file
load_dotenv()

# Initialize the Gemini client
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

try:
    print("Sending request to Gemini...")
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents="Say 'API key works!' and nothing else."
    )
    print("\n✅ Success! Gemini says:")
    print(response.text)
except Exception as e:
    print("\n❌ Error: Could not connect to Gemini.")
    print(f"Details: {e}")
