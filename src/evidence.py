from pathlib import Path
from ast import walk
from src.models import Evidence
from src.tools.maps import get_walking_time
from datetime import datetime
import json
import logging
logger = logging.getLogger(__name__)


def create_transit_evidence(map_tool_result: dict, listing_id: str, walk_limit: int) -> Evidence:
    status = map_tool_result.get('status', 'unknown')
    walk_minutes = map_tool_result.get('walk_minutes')
    if status == 'ok' and walk_minutes is not None:
        within = walk_minutes <= walk_limit
        return Evidence(
            claim=f"Walk time to {map_tool_result.get('station')} is {walk_minutes} min ({'within' if within else 'exceeds'} {walk_limit} min limit)",
            source="Google Maps Distance Matrix API",
            confidence="confirmed",
            metadata={"walk_minutes": walk_minutes, "station": map_tool_result.get('station')},
            retrieved_at=datetime.now(),
        )
    elif status == "address_too_vague":
        return Evidence(
            claim=f"Walking distance unavailable -- address too vague to geocode for listing {listing_id}",
            source="Google Maps Distance Matrix API",
            confidence="unavailable",
        )
    else:
        return Evidence(
            claim=f"Walking distance lookup failed: {map_tool_result.get('message', 'Unknown error')}",
            source="Google Maps Distance Matrix API",
            confidence="unavailable",
        )


def create_web_evidence(web_tool_result: dict, listing_id: str)->Evidence:
    status = web_tool_result.get('status', 'unknown')
    summary = web_tool_result.get('summary', '')
    sources = web_tool_result.get('sources', [])
    
    if status == 'ok':
        return Evidence(
            claim=f"Web reputation scan: {summary}",
            source=sources[0] if sources else "Tavily Web Search",
            confidence="confirmed",
            retrieved_at = datetime.now(),
        )
    elif status == "no_results":
        return Evidence(
            claim=f"No web results found for this listing: {summary}",
            source="Tavily Web Search",
            confidence="uncertain",
        )
    else:
        return Evidence(
            claim=f"Web scan failed: {summary}",
            source="Tavily Web Search",
            confidence="unavailable",
        )

"""Saves evidence log for a listing to JSON. Returns the file path."""
def write_evidence_log(listing_id: str, evidence_list: list[Evidence], run_id: str="latest") -> Path:
    log_dir = Path(f"data/evidence/{run_id}")
    log_dir.mkdir(parents = True, exist_ok = True)

    safer_id = listing_id.replace("/", "_").replace(":", "_")
    log_file = Path(f"data/evidence/{run_id}/{safer_id}.json")

    data = {
        "listing_id": listing_id,
        "generated_at": datetime.now().isoformat(),
        "evidence_count": len(evidence_list),
        "evidence": [e.model_dump() for e in evidence_list],
    }

    with open(log_file, "w") as f:
        json.dump(data, f, indent=2, default=str)
    logger.info(f"Evidence log saved: {log_file}")
    return log_file


def read_evidence_log(listing_id: str, run_id: str = "latest") -> list[Evidence]:
    safer_id = listing_id.replace("/", "_").replace(":", "_")
    log_file = Path(f"data/evidence/{run_id}/{safer_id}.json")

    if not log_file.exists():
        return []  # Return empty list if no log exists

    try:
        with open(log_file, "r") as f:
            data = json.load(f)
        # Return only the list of evidence items
        return [Evidence(**e) for e in data.get("evidence", [])]
    except Exception as e:
        logger.warning(f"Failed to read evidence log {log_file}: {e}")
        return []