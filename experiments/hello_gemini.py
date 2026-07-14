import os
# pyrefly: ignore [missing-import]
from dotenv import load_dotenv
# pyrefly: ignore [missing-import]
from google import genai
# pyrefly: ignore [missing-import]
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

print("Sending question to Gemini...")
response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents="What is the average rent for a 2-bedroom apartment in Vancouver BC in 2025? Answer in one sentence."
)

print("\n=== THE HUMAN-READABLE TEXT ===")
print(response.text)

print("\n=== THE RAW RESPONSE OBJECT UNDER THE HOOD ===")
# Let's peek inside the raw object Gemini sends back
print(f"Model used: {response.model_version}")
print(f"Finish reason: {response.candidates[0].finish_reason.name}")
print(f"Input tokens (cost): {response.usage_metadata.prompt_token_count}")
print(f"Output tokens (cost): {response.usage_metadata.candidates_token_count}")
