import os
# pyrefly: ignore [missing-import]
from dotenv import load_dotenv
# pyrefly: ignore [missing-import]
from google import genai
# pyrefly: ignore [missing-import]
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# 1. Define a mock tool (The "Act" part of ReAct)
def get_weather(location: str) -> str:
    print(f"  [Tool Executing] Fetching weather for {location}...")
    if "vancouver" in location.lower():
        return "Raining, 12°C"
    return "Sunny, 20°C"

# 2. Tell Gemini about the tool using a Schema
weather_tool = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name="get_data",
            description="Gets some data.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "location": types.Schema(
                        type=types.Type.STRING, 
                        description="The city name"
                    ),
                },
                required=["location"],
            ),
        )
    ]
)

# 3. The Conversation History
messages = [
    types.Content(
        role="user",
        parts=[types.Part(text="What is the weather like in Vancouver today? Should I bring an umbrella?")]
    )
]

print("=== Starting Agent Loop ===")

# 4. The ReAct Loop
for step in range(3): # Max 3 steps to prevent infinite loops
    print(f"\n--- Step {step + 1} ---")
    
    # Send history and tools to the model
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=messages,
        config=types.GenerateContentConfig(tools=[weather_tool])
    )
    
    candidate = response.candidates[0]
    
    # Did the model give a final text answer?
    if candidate.finish_reason.name == "STOP" and candidate.content.parts[0].text:
        print(f"🤖 Agent Final Answer:\n{candidate.content.parts[0].text}")
        break # Break the loop, we are done!
        
    # Did the model want to call a tool?
    for part in candidate.content.parts:
        if part.function_call:
            tool_name = part.function_call.name
            tool_args = dict(part.function_call.args)
            
            print(f"🧠 Agent Think: I need to use the '{tool_name}' tool with args: {tool_args}")
            
            # Execute the python function
            if tool_name == "get_weather":
                result = get_weather(**tool_args)
                print(f"👀 Agent Observe: Tool returned '{result}'")
                
                # Append the model's tool call to history
                messages.append(types.Content(role="model", parts=[part]))
                
                # Append the tool's result to history so the model can read it
                messages.append(
                    types.Content(
                        role="user",
                        parts=[types.Part(
                            function_response=types.FunctionResponse(
                                name=tool_name,
                                response={"result": result}
                            )
                        )]
                    )
                )
