import pytest
from unittest.mock import patch
from src.models import Requirements
from src.screener import hard_filter, flash_prescreen

def test_hard_filter_drops_high_price():
    # 1. Arrange
    reqs = Requirements(
        max_price=2000, 
        bedrooms=1, 
        target_station="Broadway",
        max_walk_minutes=15
    )
    listings = [
        {"id": "cl_1", "price": 1500, "title": "Good"},
        {"id": "cl_2", "price": 2500, "title": "Too expensive"},
        {"id": "cl_3", "price": 0, "title": "Missing price"}
    ]

    # 2. Act
    passed = hard_filter(listings, reqs)

    # 3. Assert
    assert len(passed) == 1
    assert passed[0]["id"] == "cl_1"


@patch("src.screener.genai.Client")
def test_flash_prescreen_handles_api_failure(mock_client_class):
    # 1. Arrange
    reqs = Requirements(
        max_price=2000, 
        bedrooms=1, 
        target_station="Broadway",
        max_walk_minutes=15
    )
    listings = [
        {"id": "cl_1", "price": 1500, "title": "Test 1"},
        {"id": "cl_2", "price": 1500, "title": "Test 2"}
    ]
    
    # Setup the mock to simulate a crash! 

    mock_instance = mock_client_class.return_value
    mock_instance.models.generate_content.side_effect = Exception("Simulated API Crash")

    # 2. Act
    candidates = flash_prescreen(listings, reqs)

    # 3. Assert
    # Even though the API crashed, we expect graceful degradation:
    # Both listings should be returned (they were added to the soft_fail_ids bucket)
    assert len(candidates) == 2
    candidate_ids = [c["id"] for c in candidates]
    assert "cl_1" in candidate_ids
    assert "cl_2" in candidate_ids
