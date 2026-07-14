import os
import json
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# --- Step 1: Define a mock tool ---
# This simulates what your Maps API tool will look like on Day 5

def get_rent_median(neighbourhood: str, bedrooms: int) -> dict:
    """
    Mock function: returns fake rent data.
    In the real project, this will call an API.
    """
    fake_data = {
        "kitsilano": {2: 3200, 1: 2400},
        "burnaby": {2: 2600, 1: 1900},
        "surrey": {2: 2200, 1: 1700},
        "downtown": {2: 3800, 1: 2800},
    }
    area = neighbourhood.lower()
    if area in fake_data and bedrooms in fake_data[area]:
        return {"neighbourhood": neighbourhood, "bedrooms": bedrooms, "median_rent_cad": fake_data[area][bedrooms]}
    return {"error": f"No data for {neighbourhood} with {bedrooms} bedrooms"}

# --- Step 2: Declare the tool to Gemini ---
# This JSON Schema is how the model learns WHAT the tool does and WHEN to use it
rent_tool = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name="get_rent_median",
            description="gets rent data",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "neighbourhood": types.Schema(type=types.Type.STRING, description="The Vancouver neighbourhood name, e.g. 'Kitsilano', 'Burnaby', 'Surrey'"),
                    "bedrooms": types.Schema(type=types.Type.INTEGER, description="Number of bedrooms, e.g. 1 or 2"),
                },
                required=["neighbourhood", "bedrooms"],
            ),
        )
    ]
)

# --- Step 3: Run the agent loop ---
messages = [
    types.Content(
        role="user",
        parts=[types.Part(text="I'm looking at a 2-bedroom in Kitsilano for $3,500/month and another in Burnaby for $2,700/month. Which is the better deal relative to the local market?")]
    )
]

print("=== AGENT LOOP STARTING ===\n")

for step in range(5):  # Max 5 iterations so it can't loop forever
    print(f"--- Step {step + 1} ---")

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=messages,
        config=types.GenerateContentConfig(tools=[rent_tool])
    )

    candidate = response.candidates[0]
    finish_reason = candidate.finish_reason.name

    print(f"Finish reason: {finish_reason}")

    # Check if the model wants to call a tool
    if finish_reason == "STOP" and candidate.content.parts[0].text:
        print(f"\n✅ FINAL ANSWER:\n{candidate.content.parts[0].text}")
        break

    # Check for tool calls
    for part in candidate.content.parts:
        if part.function_call:
            tool_name = part.function_call.name
            tool_args = dict(part.function_call.args)
            print(f"🔧 Model wants to call: {tool_name}({tool_args})")

            # Execute the tool
            tool_result = get_rent_median(**tool_args)
            print(f"📊 Tool result: {tool_result}")

            # Add model's tool-call message to history
            messages.append(types.Content(role="model", parts=[part]))

            # Add tool result back to the conversation
            messages.append(
                types.Content(
                    role="user",
                    parts=[types.Part(
                        function_response=types.FunctionResponse(
                            name=tool_name,
                            response=tool_result
                        )
                    )]
                )
            )
