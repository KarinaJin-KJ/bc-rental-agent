"""
File: src/tools/maps.py
Purpose: Walking distance tool for the research agent.
         Uses Google Maps Distance Matrix API.

Tool design principles:
- NARROW: one job (walking distance between two addresses)
- IDEMPOTENT: same inputs always return same distance
- DOCUMENTED: description tells the LLM exactly when to call this
"""

import os
import googlemaps
from tenacity import retry, wait_random_exponential, stop_after_attempt, retry_if_exception_type

SKYTRAIN_STATIONS = {
    "Broadway-City Hall": "Broadway-City Hall Station, Vancouver, BC",
    "Commercial-Broadway": "Commercial-Broadway Station, Vancouver, BC",
    "Main Street-Science World": "Main Street-Science World Station, Vancouver, BC",
    "Burrard": "Burrard SkyTrain Station, Vancouver, BC",
    "Granville": "Granville SkyTrain Station, Vancouver, BC",
    "Waterfront": "Waterfront SkyTrain Station, Vancouver, BC",
    "Metrotown": "Metrotown SkyTrain Station, Burnaby, BC",
    "King George": "King George SkyTrain Station, Surrey, BC",
    "Surrey Central": "Surrey Central SkyTrain Station, Surrey, BC",
}

def _get_maps_client() -> googlemaps.Client:
    api_key = os.getenv("GOOGLE_MAPS_API_KEY")
    if not api_key:
        raise ValueError("GOOGLE_MAPS_API_KEY not set.")
    return googlemaps.Client(key=api_key)


@retry(
    retry=retry_if_exception_type(Exception), # Retry if any general error happens
    wait=wait_random_exponential(multiplier=1, max=60), # Jitter + Backoff up to 60s
    stop=stop_after_attempt(3), # Give up after 3 tries
)
# 1. (T) TYPE HINTS: Strict inputs and outputs
def get_walking_time(listing_address: str, station_name: str) -> dict:
    # 2. (D) DOCSTRING: The perfect description for the LLM
    """
    Get walking time in minutes from a listing address to a SkyTrain station.

    Call this FIRST for every listing -- transit proximity is highest priority.
    If the listing has only a neighbourhood name (no street number), do NOT call
    this -- mark transit_ok as null instead.

    Args:
        listing_address: Full street address, e.g. '1234 W Broadway, Vancouver, BC'
        station_name: SkyTrain station name, e.g. 'Broadway-City Hall'

    Returns:
        dict with walk_minutes (int or None), status ('ok'/'address_too_vague'/'api_error')
    """
    gmaps = _get_maps_client()
    station_address = SKYTRAIN_STATIONS.get(station_name, f"{station_name} SkyTrain Station, Vancouver, BC")

    try:
        # --- The Execution ---
        result = gmaps.distance_matrix( # type: ignore
            origins=[listing_address],
            destinations=[station_address],
            mode="walking",
            units="metric"
        )
        
        # 4. (C) CLEAN RETURN: Parse the messy Google response into a clean dictionary
        element = result["rows"][0]["elements"][0]
        
        if element["status"] == "OK":
            seconds = element["duration"]["value"]
            return {"status": "ok", "walk_minutes": int(seconds / 60), "station": station_name, "address": listing_address}
        elif element["status"] == "NOT_FOUND":
            return {"status": "address_too_vague", "walk_minutes": None, "station": station_name}
        else:
            return {"status": "api_error", "message": element.get("status"), "station": station_name}
            
    except Exception as e:
        # If it truly fails, return a clean error to the LLM so it knows what happened!
        return {"status": "error", "message": f"Could not calculate route: {str(e)}"}
