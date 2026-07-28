"""
File: src/tools/web_search.py
Purpose: Building reputation research tool using Tavily API.

Tool design principles:
- NARROW: specific focus on building reviews, bedbugs, strata issues
- IDEMPOTENT: read-only web searches
- DOCUMENTED: tells the LLM to use this ONLY when we have a real address
"""

import os
from tavily import TavilyClient
from tenacity import retry, wait_random_exponential, stop_after_attempt, retry_if_exception_type

def _get_tavily_client() -> TavilyClient:
    """
    Initializes and returns the Tavily API Client.
    Just like Google Maps, this client acts as our connection to Tavily's servers.
    """
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        raise ValueError("TAVILY_API_KEY not set.")
    return TavilyClient(api_key=api_key)

# 3. (R) RESILIENCE: The Tenacity Safety Net
@retry(
    retry=retry_if_exception_type(Exception), # Retry on network errors
    wait=wait_random_exponential(multiplier=1, max=30), # Backoff up to 30s
    stop=stop_after_attempt(3),
)
# 1. (T) TYPE HINTS: Strict inputs and outputs
def search_building_reputation(building_address: str) -> dict:
    # 2. (D) DOCSTRING: The perfect description for the LLM
    """
    Search the web for building reputation, bedbugs, noise complaints, or strata issues.

    Call this to research a building's history ONLY if you have a specific street address
    OR a well-known building name (e.g., 'Station Square', 'Brentwood Solo').
    Do NOT call this for generic neighbourhood searches.
    Do NOT call this if the address is "Address not provided".

    Args:
        building_address: Full street address or building name, e.g. '1234 W Broadway' or 'Station Square'

    Returns:
        A text string containing the summarized research results from the web.
    """
    # Defensive programming: if the LLM gets confused and passes a bad address
    if not building_address or "not provided" in building_address.lower():
        return {"status": "address_too_vague", "message": "No specific address provided. Cannot search reputation."}

    client = _get_tavily_client()
    
    #  construct a highly targeted search query to help Tavily find exactly what i want
    query = f"{building_address} Vancouver apartment building reviews, including bedbugs, noise construction, strata issues, and other problems"
    
    try:
        # --- The Execution ---
        # ask Tavily for a "basic" search, and we explicitly ask it to include 
        # an AI-generated 'answer' summarizing the top results.
        response = client.search(
            query=query,
            search_depth="basic",
            include_answer=True,
            max_results=3
        )
        
        # 4. (C) CLEAN RETURN
        # Tavily's API is very clean. If it generated an answer, we return it directly!
        if response.get("answer"):
            return {
                "status":"ok",
                "summary": response["answer"],
                "sources": [r.get("url") for r in response.get("results", [])]
            }
        else:
            # Fallback if there is no AI answer: just return the snippets of the top sites
            snippets = []
            for result in response.get("results", []):
                website_preview = result.get("content", "")
                snippets.append(website_preview)
            if snippets:
                return {
                    "status":"ok",
                    "summary": "\n".join(snippets),
                    "sources": [r.get("url") for r in response.get("results", [])]
                }
            else:
                return {
                    "status": "no_results", 
                    "summary": "No reputation data found."
                }
            
    except Exception as e:
        # Graceful degradation: don't crash, just tell the LLM the search failed.
        return {
            "status": "api_error",
            "summary": f"Web search failed: {str(e)}",
            "sources": []
        }
