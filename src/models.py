from pydantic import BaseModel, Field
from typing import Literal
from datetime import datetime

class Listing(BaseModel):
    """A normalized rental listing from any source."""
    id: str                              # Unique ID (source + posting ID)
    title: str
    price: int                           # CAD per month
    bedrooms: int | None = None
    bathrooms: float | None = None
    address: str
    city: str = "Vancouver"
    neighbourhood: str | None = None
    url: str
    description: str
    source: Literal["craigslist", "kijiji", "padmapper", "manual"]
    scraped_at: datetime = Field(default_factory=datetime.now)
    raw: dict = Field(default_factory=dict)  # Always keep the original

class Requirements(BaseModel):
    """Structured representation of what the user wants."""
    max_price: int
    min_price: int = 0
    bedrooms: int
    target_station: str                  # e.g. "Broadway-City Hall SkyTrain"
    max_walk_minutes: int = 15
    min_build_year: int | None = None
    unit_type: Literal["condo", "apartment", "any"] = "any"
    hard_constraints: list[str] = []
    veto_conditions: list[str] = []
    preferences: list[str] = []
    reasoning: str = Field(default="", description="Explain step-by-step how you interpreted the user's input before filling out the other fields.")

class Evidence(BaseModel):
    """A single piece of evidence supporting a claim about a listing."""
    claim: str                           # e.g. "Walk time to Broadway SkyTrain is 8 minutes"
    source: str                          # e.g. URL or "Google Maps API"
    confidence: Literal["confirmed", "likely", "uncertain", "unavailable"]
    metadata: dict = Field(default_factory=dict) # Structured typed data (e.g. {"walk_minutes": 8})
    retrieved_at: datetime = Field(default_factory=datetime.now)


class DimensionScore(BaseModel):
    """One scoring dimension with its contribution."""
    name: str
    raw_score: float                     # 0-100 before weighting
    weight: float                        # 0-1, all weights sum to 1
    contribution: float                  # raw_score * weight

class ClassifyResult(BaseModel):
    """The agent's verdict on a single listing."""
    listing_id: str
    tier: Literal["strong_match", "needs_confirmation", "rejected"]
    composite_score: float | None = None # 0-100
    dimension_scores: list[DimensionScore] = []
    rejection_reasons: list[str] = []
    confirmation_items: list[str] = []
    evidence: list[Evidence] = []
    agent_notes: str = ""

# Backwards compatibility alias
ScreeningResult = ClassifyResult

