"""
File: src/agent.py
Purpose: The Gemini 2.5 Pro Research Agent that uses tools to analyze listings.
    1. Use goofogle map to calculate the walking distance
    2. Use tavily to search for the rental building's reputation
    3. Create Evidence objects and save to JSON
"""

from src.models import Requirements
from src.evidence import write_evidence_log
from src.evidence import create_web_evidence
from src.evidence import create_transit_evidence
import os
from google import genai
from google.genai import types

# Import custom tools
from src.tools.maps import get_walking_time
from src.tools.web_search import search_building_reputation

import logging
logger = logging.getLogger(__name__)

# ==============================================================================
# 1. THE SYSTEM PROMPT (Get the prompt ready
# ==============================================================================

SYSTEM_PROMPT = """
You are a highly analytical BC Rental Research Agent. Your job is to analyze rental listings in Greater Vancouver and generate a concise, factual research report for the user.

RULES:
1. TRANSIT PRIORITY: Always use the `get_walking_time` tool to find the exact walking distance to a SkyTrain station if a specific street address is provided.
2. REPUTATION CHECK: Use the `search_building_reputation` tool to search for noise, construction, bedbugs, or strata issues if a street address or building name is provided.
3. BE FACTUAL: Never guess or hallucinate transit times or building history. If a tool fails or an address is vague, state that the data is unavailable.
4. NO FLUFF: Keep the final report structured, professional, and straight to the point. Focus on Red Flags and Green Flags.

OUTPUT FORMAT:
Provide the final analysis in Markdown format, including:
- Summary of the listing
- Commute & Transit Analysis
- Building Reputation & Red Flags
- Final Verdict (Recommend, Proceed with Caution, or Avoid)
"""

# ==============================================================================
# 2. THE BOILERPLATE (The Setup)
# ==============================================================================
def _get_gemini_client() -> genai.Client:
    """Initializes the Gemini client."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not set.")
    return genai.Client(api_key=api_key)

# Define the list of tools the AI is allowed to use
AGENT_TOOLS = [get_walking_time, search_building_reputation]

# ==============================================================================
# 3. THE REACT LOOP 
# ==============================================================================
def run_research_agent(listing_data: dict, user_reqs: Requirements) -> dict:
    """
    Takes a single rental listing, lets the AI use tools to research it,
    and returns a final markdown report.
    """
    # instantiate the client 
    client = _get_gemini_client()

    # Create an evidence log
    evidence_log = []
    
    # Initialize the chat session with the System Prompt and Tools
    chat = client.chats.create(
        model="gemini-2.5-flash",
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=AGENT_TOOLS,
            temperature=0.0 # Enforce factual research, not creative storytelling
        )
    )

    print(f"🕵️  Agent starting research on: {listing_data.get('title', 'Unknown Listing')}")
    
    # The first message send in the chat session
    # The initial message sent to kick off the conversation
    current_message = f"Please research this listing:\n{str(listing_data)}"
    
    # ==============================================================================
    # THE CORE LOGIC: The ReAct Loop
    # ==============================================================================
    for _ in range(5): # Enterprise Safety Net: Max 5 iterations
        # Step 1: Send the message (or the tool answers) to the AI
        response = chat.send_message(current_message)
        
        # Step 2: Did the AI decide it needs to use a tool?
        if response.function_calls:
            # The angent can ask for multiple tools at once, so we loop through them
            tool_answers_to_send_back = []
            
            for tool_call in response.function_calls:
                tool_name = tool_call.name or "unknown"
                tool_args = tool_call.args or {}
                
                print(f"   [Tool Request] The AI is using: {tool_name}")
                
                # Step 3: Run the actual Python function the AI asked for
                if tool_name == "get_walking_time":
                    tool_result = get_walking_time(**tool_args)
                    walk_limit=user_reqs.max_walk_minutes
                    evidence = create_transit_evidence(tool_result, listing_data["id"], walk_limit)
                    evidence_log.append(evidence)
                elif tool_name == "search_building_reputation":
                    tool_result = search_building_reputation(**tool_args)
                    evidence = create_web_evidence(tool_result, listing_data["id"])
                    evidence_log.append(evidence)
                else:
                    tool_result = {"error": f"Unknown tool: {tool_name}"}
                
                # Format the python result into the strict format Gemini requires
                tool_answers_to_send_back.append(
                    types.Part.from_function_response(
                        name=tool_name,
                        response={"result": tool_result}
                    )
                )
            
            # Update the message so that on the next loop, the AI gets the tool answers
            current_message = tool_answers_to_send_back
            
        else:
            """
            This else block handles: 
                1. absolutely no tools called or need in current listing. 
                2. called tools in 1st iteration. It designed 5 interations. After 1st, message updated. No need tools for 2nd iteration. 
                    so return the report and evidence in 2nd iteration.
            """

            # Step 4: No tool calls! The AI has finished researching and wrote the final report.
            print("   [Done] Research complete.")

            # Save evidence 
            listing_id = listing_data.get("id", "unknown_id")
            write_evidence_log(listing_id, evidence_log)


            return {
                "report": response.text or "Error: Agent returned an empty response.",
                "evidence": evidence_log,
            }
            
    # Step 5: If the loop hits 5 iterations and hasn't returned, we force it to stop
    return {
        "report": "Error: Agent got stuck in a loop and failed to finish the research.",
        "evidence": evidence_log,
    }
