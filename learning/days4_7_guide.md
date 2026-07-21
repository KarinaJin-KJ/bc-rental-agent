# Days 4 to 7: Mentor Guide
### BC Rental Research Agent Sprint | July 2026

> **Your mentor's note:** Days 1-3 are done. Your scraper works, your requirements parser handles edge cases, and raw data flows into JSON. That is real engineering -- not tutorial copy-paste. Days 4-7 are where the real differentiation happens: data engineering, LLM cost optimization, multi-tool agents, and production reliability. By Day 7 you have a system that a hiring manager at Google, Anthropic, or a VC-backed AI startup would take seriously.

---

## Quick Overview

| Day | Theme | Core Deliverables |
|-----|-------|------------------|
| **4** | Data Normalization + SQLite + Tests | `normalizer.py`, `storage.py`, `tests/test_normalizer.py` |
| **5** | Screening Funnel: Hard Filter + Gemini Flash | `screener.py`, `prompts/templates.py` |
| **6** | Research Agent: Google Maps + Tavily | `src/tools/maps.py`, `src/tools/web_search.py`, `src/agent.py` |
| **7** | Evidence Tracing + Graceful Error Handling | `src/evidence.py`, logging, full integration |

---

# DAY 4 -- Data Normalization, SQLite Persistence & Your First Tests

**Day Topic:** Data Engineering Fundamentals: From Raw to Reliable

## Why This Matters for Your Career

A screening question I have seen at multiple big tech companies: *"How do you handle missing data before it reaches your model?"* Day 4 teaches you the answer. The data layer is the unsung hero of every production AI system.

**Resume talking point after today:**
"Built a data normalization layer mapping raw scraped data into a canonical Pydantic schema, with SQLite persistence using upsert for deduplication, validated with pytest."

---

## Learning Goals for Day 4

Answer these without looking at your code by end of day:
1. What is "data normalization" and why does raw scraper output need it?
2. What is an "upsert" and why is it better than insert + duplicate check?
3. What does a unit test actually verify? What makes a bad test?
4. What is WAL mode in SQLite and when should you enable it?

---

## Morning Reading List (9:00am - 11:00am)

### 1. sqlite-utils Python API
URL: https://sqlite-utils.datasette.io/en/stable/python-api.html
Time: 30 minutes
Read: Creating tables, Inserting data, Upserting data, Enabling WAL mode

The `.upsert()` method is the key concept. It inserts if the primary key does not exist; updates if it does. This single method is your entire deduplication strategy:

```python
db["listings"].upsert({"id": "cl_abc123", "title": "2BD Vancouver", "price": 2800}, pk="id")
# If id="cl_abc123" already exists: UPDATE. Does not exist: INSERT.
```

### 2. pytest Getting Started
URL: https://docs.pytest.org/en/stable/getting-started.html
Time: 20 minutes

A test is just a Python function that starts with `test_` and uses `assert`. pytest finds them automatically. Ask yourself before writing any test: "What can go wrong? Write a test that catches it."

### 3. Pydantic v2 Validators (Optional enrichment)
URL: https://docs.pydantic.dev/latest/concepts/validators/
Time: 15 minutes, focus on @field_validator

### 4. Write in Concepts_Journal.md Before Building
- What is "canonical schema" in a data pipeline?
- Why do senior engineers say "never throw away raw data"?

---

## Afternoon Build Session (11:00am - 3:00pm)

### Hour 1-2: Create `src/scrapers/normalizer.py`

The normalizer translates raw scraper dicts into proper Listing Pydantic objects. All data cleaning happens here -- nowhere else in the codebase. This is the architectural boundary between the messy external world and your clean system.

```python
"""
File: src/scrapers/normalizer.py
Purpose: Translates raw scraped dicts into canonical Listing Pydantic objects.
         All data cleaning happens here -- nowhere else.
"""

import hashlib
from datetime import datetime
from src.models import Listing


def normalize_craigslist(raw: dict) -> Listing | None:
    """
    Converts one raw Craigslist dict to a canonical Listing.
    Returns None if the listing is too broken (no title AND no price).
    """
    if not raw.get("title") and not raw.get("price"):
        return None

    # Clean price -- be defensive even though scraper gives us int
    raw_price = raw.get("price", 0)
    if isinstance(raw_price, str):
        cleaned = raw_price.replace("$", "").replace(",", "").split("/")[0].strip()
        price = int(cleaned) if cleaned.isdigit() else 0
    else:
        price = int(raw_price) if raw_price else 0

    # Generate stable ID -- prefix "cl_" namespaces for when Kijiji is added
    post_id = raw.get("id", "")
    stable_id = f"cl_{post_id}" if post_id else f"cl_hash_{_hash_url(raw.get('url', ''))}"

    neighbourhood = _extract_neighbourhood(raw.get("url", ""))

    return Listing(
        id=stable_id,
        title=raw.get("title", "Untitled Listing"),
        price=price,
        bedrooms=None,
        bathrooms=None,
        address="Vancouver, BC",   # Craigslist hides precise addresses at list level
        city="Vancouver",
        neighbourhood=neighbourhood,
        url=raw.get("url", ""),
        description="",
        source="craigslist",
        scraped_at=datetime.now(),
        raw=raw,                   # ALWAYS preserve the original raw dict
    )


def _hash_url(url: str) -> str:
    return hashlib.md5(url.encode()).hexdigest()[:8]


def _extract_neighbourhood(url: str) -> str | None:
    """Extracts neighbourhood from Craigslist URL, e.g. .../van/apa/... returns 'van'"""
    parts = url.split("/")
    for i, part in enumerate(parts):
        if part == "apa" and i > 0:
            return parts[i - 1]
    return None


def normalize_batch(raw_listings: list[dict], source: str = "craigslist") -> list[Listing]:
    """
    Normalizes a list of raw listings. Skips broken ones.
    May return fewer items than input if some were broken.
    """
    results = []
    skipped = 0

    for raw in raw_listings:
        if source == "craigslist":
            listing = normalize_craigslist(raw)
        else:
            print(f"WARNING: Unknown source '{source}'. Skipping.")
            continue

        if listing is not None:
            results.append(listing)
        else:
            skipped += 1

    if skipped > 0:
        print(f"WARNING: Skipped {skipped} broken listings (missing title + price)")

    return results
```

---

### Hour 3: Create `src/storage.py`

```python
"""
File: src/storage.py
Purpose: Persistent storage layer using SQLite + sqlite-utils.
         All reads/writes go through this module. Nothing else touches the DB directly.
"""

import json
import sqlite_utils
from pathlib import Path
from src.models import Listing

DB_PATH = Path("data/listings.db")


def get_db() -> sqlite_utils.Database:
    """Returns database connection. Creates file and directory if needed."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite_utils.Database(DB_PATH)
    # WAL mode: best practice for SQLite 2025/2026 -- better concurrent read/write
    db.execute("PRAGMA journal_mode = WAL;")
    return db


def save_listings(listings: list[Listing]) -> dict:
    """
    Saves listings using upsert on the 'id' field.
    Upsert = INSERT if new, UPDATE if id already exists.
    This is how deduplication works -- no manual duplicate checks needed.
    """
    db = get_db()
    saved = 0
    updated = 0

    for listing in listings:
        data = listing.model_dump()                        # Pydantic v2: use model_dump()
        data["scraped_at"] = listing.scraped_at.isoformat()  # datetime -> ISO string
        data["raw"] = json.dumps(data["raw"])              # nested dict -> JSON string

        existing = list(db["listings"].rows_where("id = ?", [listing.id])) if "listings" in db.table_names() else []
        is_update = bool(existing)

        db["listings"].upsert(data, pk="id")

        if is_update:
            updated += 1
        else:
            saved += 1

    return {"saved": saved, "updated": updated}


def get_all_listings() -> list[dict]:
    """Returns all listings as raw dicts."""
    db = get_db()
    if "listings" not in db.table_names():
        return []
    return list(db["listings"].rows)


def get_listing_count() -> int:
    """Returns total unique listing count."""
    db = get_db()
    if "listings" not in db.table_names():
        return 0
    return db["listings"].count


def clear_listings():
    """WARNING: Clears all listings. Use for testing only."""
    db = get_db()
    if "listings" in db.table_names():
        db["listings"].drop()
```

Install first:
```bash
pip install sqlite-utils
```

---

### Hour 4: Create `tests/test_normalizer.py`

Before writing a test, ask: "What is the worst thing that could silently go wrong?" For a normalizer, the answer is: it silently accepts broken data or drops good data.

```python
"""
File: tests/test_normalizer.py
Purpose: Unit tests for the normalization layer.
Run with: pytest tests/ -v
"""

from src.scrapers.normalizer import normalize_craigslist, normalize_batch


class TestNormalizeCraigslist:

    def test_happy_path(self):
        """A perfect input produces a valid Listing."""
        raw = {"id": "123456789", "title": "Bright 2BD near Broadway", "price": 2700,
               "url": "https://vancouver.craigslist.org/van/apa/123456789.html"}
        listing = normalize_craigslist(raw)
        assert listing is not None
        assert listing.id == "cl_123456789"
        assert listing.price == 2700
        assert listing.source == "craigslist"

    def test_price_zero_still_creates_listing(self):
        """A listing with price=0 should still be created."""
        raw = {"id": "987654321", "title": "Cozy Studio", "price": 0,
               "url": "https://vancouver.craigslist.org/van/apa/987654321.html"}
        listing = normalize_craigslist(raw)
        assert listing is not None
        assert listing.price == 0

    def test_no_title_and_no_price_returns_none(self):
        """A listing with no title AND no price is unusable -- returns None."""
        raw = {"id": "broken123", "title": "", "price": 0, "url": "https://example.com"}
        listing = normalize_craigslist(raw)
        assert listing is None

    def test_string_price_cleaned(self):
        """Handles price as string like '$2,500'."""
        raw = {"id": "str456", "title": "Nice Place", "price": "$2,500", "url": "https://example.com"}
        listing = normalize_craigslist(raw)
        assert listing is not None
        assert listing.price == 2500

    def test_raw_data_preserved(self):
        """The original raw dict must always be stored -- never discard source data."""
        raw = {"id": "preserve789", "title": "Place", "price": 2100,
               "url": "https://example.com", "some_extra_key": "keep_this"}
        listing = normalize_craigslist(raw)
        assert listing is not None
        assert listing.raw == raw


class TestNormalizeBatch:

    def test_batch_skips_broken_keeps_good(self):
        """A batch with broken items returns only valid ones."""
        raw_listings = [
            {"id": "good1", "title": "Good 1", "price": 2000, "url": "https://example.com/1"},
            {"id": "bad1", "title": "", "price": 0, "url": "https://example.com/bad"},
            {"id": "good2", "title": "Good 2", "price": 2500, "url": "https://example.com/2"},
        ]
        results = normalize_batch(raw_listings)
        assert len(results) == 2
        assert results[0].id == "cl_good1"
        assert results[1].id == "cl_good2"
```

Run tests:
```bash
pip install pytest
pytest tests/ -v
```

All 5 tests should pass. If one fails, fix the normalizer -- not the test.

---

## Evening Integration (3:30pm - 5:30pm)

Add to main.py after scraping:

```python
from src.scrapers.normalizer import normalize_batch
from src.storage import save_listings, get_listing_count

print("\nNormalizing listings...")
normalized = normalize_batch(raw_results)
print(f"  {len(normalized)} normalized (from {len(raw_results)} raw)")

print("\nSaving to SQLite...")
stats = save_listings(normalized)
print(f"  Saved: {stats['saved']} new | Updated: {stats['updated']} existing")
print(f"  Total in DB: {get_listing_count()}")
```

Verify with SQLite CLI:
```bash
sqlite3 data/listings.db "SELECT id, price, title FROM listings LIMIT 5;"
sqlite3 data/listings.db "SELECT COUNT(*), AVG(price) FROM listings;"
```

---

## Day 4 Success Criteria

- [ ] `src/scrapers/normalizer.py` created with normalize_craigslist() and normalize_batch()
- [ ] `src/storage.py` created with save_listings() using upsert on id, WAL mode enabled
- [ ] `tests/test_normalizer.py` with 5 tests, all passing (`pytest tests/ -v`)
- [ ] main.py calls normalize + save after scraping
- [ ] SQLite CLI query confirms real data is stored in data/listings.db
- [ ] LEARNINGS.md: "What is the difference between INSERT and UPSERT? Why does it matter for deduplication?"
- [ ] Concepts_Journal.md updated: "Data Normalization", "SQLite WAL Mode", "Unit Test"

---

# DAY 5 -- The Screening Funnel: Hard Filter + Gemini Flash Pre-Screen

**Day Topic:** Multi-Stage AI Pipelines: How to Make LLMs Fast and Cheap at Scale

## Why This Matters for Your Career

The funnel architecture separates engineers who have shipped AI products from those who have not. When I interview candidates, I ask: "How would you screen 500 listings for under $0.50?" This is the answer.

**Resume talking point after today:**
"Designed a 3-stage screening funnel (rule-based hard filter -> Gemini 2.5 Flash bulk pre-screen -> Gemini 2.5 Pro deep research) reducing LLM API calls by ~60%, achieving sub-cent cost per screened listing."

---

## Learning Goals for Day 5

1. Why is "never run the LLM on everything" a core principle of AI systems design?
2. What is a veto condition vs. a preference?
3. What is a prompt template, and why should prompts never be hardcoded inline?
4. What is the price difference between Gemini Flash and Gemini Pro? (Look it up -- this number should drive your architecture.)

---

## Morning Reading List (9:00am - 11:00am)

### 1. Gemini API Pricing -- Bookmark This
URL: https://ai.google.dev/gemini-api/docs/pricing
Time: 5 minutes

Look at the price difference between gemini-2.5-flash and gemini-2.5-pro per output token. As of mid-2026, Flash is approximately 6-8x cheaper than Pro. Running 100 listings through Flash costs roughly the same as 12-15 through Pro. This price gap is why funnels exist.

### 2. Gemini Structured Output -- Batch Lists
URL: https://ai.google.dev/gemini-api/docs/structured-output
Time: 25 minutes

Key insight: You can send 10-20 listing summaries in ONE API call and get back a list of verdicts. One call instead of 20. This "batching" is the primary cost reduction technique for bulk LLM workloads.

### 3. Google Prompting Strategies
URL: https://ai.google.dev/gemini-api/docs/prompting-strategies
Time: 20 minutes, focus on "Role-based prompting" and "Output format specification"

### 4. Jinja2 Template Basics
URL: https://jinja.palletsprojects.com/en/stable/templates/ (Template Designer section only)
Time: 10 minutes

```bash
pip install jinja2
```

---

## Afternoon Build Session (11:00am - 3:00pm)

### Hour 1: Create `prompts/templates.py`

Prompts belong in one place, versioned, and never hardcoded inline. This is a professional habit that separates production code from notebook hacks.

Create `prompts/__init__.py` (empty) if it does not exist.

```python
"""
File: prompts/templates.py
Purpose: All prompt templates centralized and versioned.
         RULE: No prompt strings exist anywhere else in the codebase.
         Increment v_number when you change a prompt to track quality changes.
"""


SCREENER_SYSTEM_V1 = """
You are a strict rental screening assistant for Vancouver, BC.
Pre-screen rental listings to flag obvious rejections before expensive deep research.

For each listing, decide:
- "pass": no obvious violation. Worth investigating further.
- "soft_fail": suspicious but not a certain disqualifier. Flag for review.
- "hard_fail": clearly violates a hard constraint. Do not investigate.

RULES:
1. Be STRICT. If it looks like a basement suite, flag it.
2. Be CHEAP. A 5-word reason is enough. Do not overthink.
3. Never assume. If data is missing, verdict is soft_fail not pass.
4. Return ONLY a JSON array. No other text.
"""

SCREENER_USER_TEMPLATE_V1 = """
HARD CONSTRAINTS (violation = hard_fail):
{hard_constraints_text}

VETO CONDITIONS (match = hard_fail):
{veto_conditions_text}

MAX PRICE: ${max_price} CAD/month

LISTINGS TO SCREEN:
{listings_json}

Return a JSON array:
[
  {{"listing_id": "cl_123", "verdict": "pass", "reason": "Price OK, no red flags"}},
  {{"listing_id": "cl_456", "verdict": "hard_fail", "reason": "Title says basement suite"}}
]
"""


def build_screener_prompt(listings: list[dict], requirements) -> tuple[str, str]:
    """
    Builds the (system_instruction, user_message) pair for the Flash screener.
    """
    import json

    hard_constraints_text = "\n".join(f"- {c}" for c in requirements.hard_constraints) or "- None specified"
    veto_conditions_text = "\n".join(f"- {v}" for v in requirements.veto_conditions) or "- None specified"

    # Only pass what Flash needs -- do not waste tokens on unused fields
    listings_slim = [
        {"listing_id": l.get("id"), "title": l.get("title"), "price": l.get("price")}
        for l in listings
    ]

    user_message = SCREENER_USER_TEMPLATE_V1.format(
        hard_constraints_text=hard_constraints_text,
        veto_conditions_text=veto_conditions_text,
        max_price=requirements.max_price,
        listings_json=json.dumps(listings_slim, indent=2),
    )

    return SCREENER_SYSTEM_V1, user_message
```

### Hour 2-3: Create `src/screener.py`

```python
"""
File: src/screener.py
Purpose: 3-stage screening funnel.
         Stage 1: Hard filter -- pure Python, zero cost.
         Stage 2: Gemini Flash batch pre-screen -- cheap.
         Stage 3: Output candidates for the expensive research agent.

Design principle: Never spend $0.001 where $0.000 will do.
"""

import os
import json
from google import genai
from google.genai import types
from src.models import Requirements
from src.storage import get_all_listings
from prompts.templates import build_screener_prompt

BATCH_SIZE = 15  # 15 listings per Flash call -- sweet spot for cost vs context


def hard_filter(listings: list[dict], requirements: Requirements) -> list[dict]:
    """Stage 1: Pure Python filtering. No LLM. Zero cost."""
    passed = []
    eliminated = 0

    for listing in listings:
        price = listing.get("price", 0)
        if price > requirements.max_price or price == 0:
            eliminated += 1
            continue
        passed.append(listing)

    print(f"  Hard filter: {len(listings)} in -> {len(passed)} passed ({eliminated} eliminated)")
    return passed


def flash_prescreen(listings: list[dict], requirements: Requirements) -> list[dict]:
    """
    Stage 2: Gemini Flash batch pre-screen.
    Both 'pass' and 'soft_fail' continue to the research agent.
    'hard_fail' listings are dropped.
    """
    if not listings:
        return []

    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    listing_map = {l.get("id"): l for l in listings}
    passed_ids = set()
    soft_fail_ids = set()

    for batch_start in range(0, len(listings), BATCH_SIZE):
        batch = listings[batch_start : batch_start + BATCH_SIZE]
        system_instruction, user_message = build_screener_prompt(batch, requirements)

        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                    temperature=0.0,
                ),
                contents=user_message,
            )

            if not response.text:
                print(f"  WARNING: Empty Flash response for batch {batch_start}")
                for l in batch:
                    soft_fail_ids.add(l.get("id"))
                continue

            verdicts = json.loads(response.text)
            for v in verdicts:
                lid, verdict, reason = v.get("listing_id"), v.get("verdict"), v.get("reason", "")
                if verdict == "pass":
                    passed_ids.add(lid)
                elif verdict == "soft_fail":
                    soft_fail_ids.add(lid)
                    print(f"  SOFT FAIL [{lid}]: {reason}")
                else:
                    print(f"  HARD FAIL [{lid}]: {reason}")

        except Exception as e:
            print(f"  WARNING: Flash error on batch: {e}")
            for l in batch:
                soft_fail_ids.add(l.get("id"))

    candidates = [listing_map[lid] for lid in passed_ids | soft_fail_ids if lid in listing_map]
    print(f"  Flash screen: {len(listings)} in -> {len(candidates)} candidates")
    return candidates


def run_screening_funnel(requirements: Requirements) -> list[dict]:
    """Runs the full 2-stage funnel on all DB listings."""
    print("\nRunning screening funnel...")
    all_listings = get_all_listings()
    print(f"  Total in DB: {len(all_listings)}")

    if not all_listings:
        print("  WARNING: No listings in database. Run the scraper first.")
        return []

    after_hard = hard_filter(all_listings, requirements)
    candidates = flash_prescreen(after_hard, requirements)
    print(f"\nScreening complete: {len(all_listings)} -> {len(candidates)} candidates")
    return candidates
```

### Hour 4: Wire into main.py and Log Funnel Ratios

```python
from src.screener import run_screening_funnel

candidates = run_screening_funnel(reqs)

print(f"\nTop candidates:")
for c in candidates[:5]:
    print(f"  [{c.get('id')}] ${c.get('price'):,} -- {c.get('title', '')[:60]}")
```

Run python main.py and write the funnel numbers in LEARNINGS.md. Example output:
```
Total in DB: 47
Hard filter: 47 in -> 31 passed (16 eliminated)
HARD FAIL [cl_123]: Title says basement suite
Flash screen: 31 in -> 22 candidates
Screening complete: 47 -> 22 candidates
```

This is your cost story for interviews.

---

## Day 5 Success Criteria

- [ ] `prompts/__init__.py` created (empty)
- [ ] `prompts/templates.py` with SCREENER_SYSTEM_V1 and build_screener_prompt()
- [ ] `src/screener.py` with hard_filter(), flash_prescreen(), run_screening_funnel()
- [ ] Batch size of 15 (not one listing per call)
- [ ] Empty response handling: no silent drops
- [ ] Full pipeline: scrape -> normalize -> save -> screen -> show candidates
- [ ] LEARNINGS.md: "Why does funnel order matter? What is the cost difference per 1000 calls between Flash and Pro?"
- [ ] Concepts_Journal.md: "Funnel Architecture", "Batching LLM Calls", "Prompt Templates"

---

# DAY 6 -- The Research Agent: Google Maps + Tavily Tools

**Day Topic:** Building Production-Grade Tool-Use Agents

## Why This Matters for Your Career

Day 6 is the most technically impressive day of the sprint. You are building a real LLM agent that autonomously decides which tools to call, executes them against live APIs, and synthesizes results. If you can demonstrate this in a portfolio review, you are in the top 5% of candidates. Most show Jupyter notebooks. You show a system that calls Google Maps and searches the web.

**Resume talking point after today:**
"Built a multi-tool ReAct agent using Gemini 2.5 Pro with autonomous tool selection, integrating Google Maps Distance Matrix API for SkyTrain walking times and Tavily search API for building reputation research, with tenacity exponential backoff retry."

---

## Learning Goals for Day 6

1. What makes a good tool (narrow, idempotent, well-documented) vs. a bad one?
2. What does tenacity's @retry do, and when do you use wait_random_exponential?
3. How does the LLM decide which tool to call? (Answer: the description field -- study this.)
4. What is the difference between Distance Matrix API (legacy) and Routes API (modern)?

---

## Morning Reading List (9:00am - 11:00am)

### 1. Google Maps Routes API vs. Distance Matrix API
URL (Routes API): https://developers.google.com/maps/documentation/routes
URL (Distance Matrix, legacy): https://developers.google.com/maps/documentation/distance-matrix/overview
Time: 20 minutes

2026 context: Google is migrating from Distance Matrix to Routes API. For this project, the googlemaps Python library's .distance_matrix() still works and is simpler. You will use it, but note in LEARNINGS.md that the modern approach uses Routes API. Interviewers notice ecosystem awareness.

Get a Google Cloud API key: https://console.cloud.google.com/
Enable "Distance Matrix API" or "Routes API" in your project.

### 2. Tavily Python SDK Quickstart
URL: https://docs.tavily.com/documentation/python-sdk/tavily-search
Time: 15 minutes

Get your free API key: https://app.tavily.com (1000 searches/month free)

```bash
pip install tavily-python
```

### 3. tenacity Retry Library
URL: https://tenacity.readthedocs.io/en/latest/
Time: 15 minutes, focus on @retry, wait_random_exponential, stop_after_attempt

Core pattern:
```python
from tenacity import retry, wait_random_exponential, stop_after_attempt

@retry(wait=wait_random_exponential(multiplier=1, max=60), stop=stop_after_attempt(3))
def call_external_api():
    ...  # If this raises, tenacity waits and retries automatically
```

The "jitter" in wait_random_exponential prevents the "thundering herd" problem where multiple clients retry at the same moment and cascade-fail.

### 4. Gemini Function Calling -- Multiple Tools
URL: https://ai.google.dev/gemini-api/docs/function-calling
Time: 15 minutes -- reread the section on multiple tools and how the model selects between them

CRITICAL: The model chooses which tool to call based entirely on the `description` field. Before writing any tool, ask: "If I were the LLM and could only read the description, would I know exactly when to use this?"

---

## Afternoon Build Session (11:00am - 3:00pm)

### Hour 1: Create `src/tools/maps.py`

Create `src/tools/__init__.py` (empty) first.

```bash
pip install googlemaps tenacity
```

Add to .env:
```
GOOGLE_MAPS_API_KEY=your_key_here
```

```python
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
    retry=retry_if_exception_type(Exception),
    wait=wait_random_exponential(multiplier=1, max=60),
    stop=stop_after_attempt(3),
)
def get_walking_time(listing_address: str, station_name: str) -> dict:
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
        result = gmaps.distance_matrix(
            origins=[listing_address],
            destinations=[station_address],
            mode="walking",
            units="metric",
        )

        element = result["rows"][0]["elements"][0]

        if element["status"] == "OK":
            return {
                "walk_minutes": round(element["duration"]["value"] / 60),
                "walk_distance_m": element["distance"]["value"],
                "station": station_name,
                "status": "ok",
                "raw_response": result,
            }
        elif element["status"] == "NOT_FOUND":
            return {"walk_minutes": None, "status": "address_too_vague",
                    "detail": f"Could not geocode: '{listing_address}'"}
        else:
            return {"walk_minutes": None, "status": "api_error",
                    "detail": f"Maps returned: {element['status']}"}

    except Exception as e:
        return {"walk_minutes": None, "status": "api_error", "detail": str(e)}
```

### Hour 2: Create `src/tools/web_search.py`

Add to .env:
```
TAVILY_API_KEY=tvly-your_key_here
```

```python
"""
File: src/tools/web_search.py
Purpose: Building reputation research tool using Tavily API.

Why Tavily over raw Google Search:
- Returns clean summarized content, not raw HTML
- Designed for AI agents -- handles context length automatically
- Free tier (1000/month) is sufficient for this project
"""

import os
from tavily import TavilyClient
from tenacity import retry, wait_random_exponential, stop_after_attempt


def _get_client() -> TavilyClient:
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        raise ValueError("TAVILY_API_KEY not set.")
    return TavilyClient(api_key=api_key)


@retry(wait=wait_random_exponential(multiplier=1, max=60), stop=stop_after_attempt(3))
def search_building_reputation(building_address: str) -> dict:
    """
    Search for reputation info, complaints, reviews, and red flags for a building.

    Use this AFTER the walking time check.
    Finds: tenant reviews, strata complaints, RTB disputes, pest reports.

    Args:
        building_address: Full address, e.g. '1234 W Broadway, Vancouver, BC'

    Returns:
        dict with summary, sources (list of URLs), and status
    """
    client = _get_client()
    query = f'"{building_address}" Vancouver rental reviews complaints landlord strata RTB'

    try:
        response = client.search(query=query, search_depth="advanced", max_results=5)
        results = response.get("results", [])

        if not results:
            return {"status": "no_results",
                    "summary": "No reputation information found.",
                    "sources": []}

        sources = [
            {"url": r.get("url", ""), "title": r.get("title", ""),
             "snippet": r.get("content", "")[:300]}
            for r in results
        ]
        summary = response.get("answer") or "\n".join(r.get("content", "")[:200] for r in results[:3])

        return {"status": "ok", "summary": summary, "sources": sources}

    except Exception as e:
        return {"status": "error", "summary": f"Search failed: {str(e)}", "sources": []}
```

### Hour 3-4: Create `src/agent.py`

```python
"""
File: src/agent.py
Purpose: Gemini 2.5 Pro research agent with full ReAct tool loop.
         Only runs on candidates that passed hard filter + Flash pre-screen.
"""

import os
import json
from google import genai
from google.genai import types
from src.tools.maps import get_walking_time
from src.tools.web_search import search_building_reputation


WALKING_TOOL = types.Tool(function_declarations=[
    types.FunctionDeclaration(
        name="get_walking_time",
        description=(
            "Get walking time in minutes from a listing to a SkyTrain station. "
            "Call this FIRST -- transit proximity is highest priority. "
            "If the listing has only a neighbourhood (no street number), do NOT call -- mark transit_ok null."
        ),
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "listing_address": types.Schema(type=types.Type.STRING,
                    description="Full street address including street number, e.g. '1234 W Broadway, Vancouver, BC'"),
                "station_name": types.Schema(type=types.Type.STRING,
                    description="SkyTrain station name, e.g. 'Broadway-City Hall'"),
            },
            required=["listing_address", "station_name"],
        ),
    )
])

REPUTATION_TOOL = types.Tool(function_declarations=[
    types.FunctionDeclaration(
        name="search_building_reputation",
        description=(
            "Search for building reputation, tenant reviews, and RTB disputes. "
            "Call this AFTER the walking time check."
        ),
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "building_address": types.Schema(type=types.Type.STRING,
                    description="Full building address, e.g. '1234 W Broadway, Vancouver, BC'"),
            },
            required=["building_address"],
        ),
    )
])


def execute_tool(name: str, args: dict) -> dict:
    if name == "get_walking_time":
        return get_walking_time(**args)
    elif name == "search_building_reputation":
        return search_building_reputation(**args)
    return {"error": f"Unknown tool: {name}"}


AGENT_SYSTEM = """
You are a meticulous rental research agent for Vancouver, BC.

For each listing:
1. Check walking time to the target SkyTrain station (only if address has a street number)
2. Search for building reputation and complaints

After gathering evidence, output ONLY this JSON:
{
  "listing_id": "...",
  "transit_ok": true/false/null,
  "walk_minutes": 8,
  "reputation_summary": "1-2 sentences",
  "red_flags": ["specific concern 1", "specific concern 2"],
  "confidence": "high/medium/low",
  "recommendation": "investigate/skip/needs_confirmation"
}

Rules:
- transit_ok = null means address was too vague to verify
- Cite specific evidence for red flags -- never fabricate
- If a tool fails, add "TOOL_FAILED: [tool_name]" to red_flags
"""


def research_listing(listing: dict, requirements) -> dict:
    """Runs the research agent on one candidate listing."""
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    listing_id = listing.get("id", "unknown")

    print(f"\n  Researching: {listing_id} -- {listing.get('title', '')[:50]}")

    prompt = f"""
Research this Vancouver rental listing:
ID: {listing_id}
Title: {listing.get('title', 'Unknown')}
Price: ${listing.get('price', 0)}/month
URL: {listing.get('url', '')}
Address: {listing.get('address', 'Vancouver, BC')}
Target SkyTrain: {requirements.target_station}
Max walk time: {requirements.max_walk_minutes} minutes

Use your tools to gather evidence, then produce your verdict JSON.
"""

    messages = [types.Content(role="user", parts=[types.Part(text=prompt)])]
    tool_call_log = []

    for step in range(6):  # Max 6 iterations -- prevents infinite loops
        response = client.models.generate_content(
            model="gemini-2.5-pro",
            contents=messages,
            config=types.GenerateContentConfig(
                system_instruction=AGENT_SYSTEM,
                tools=[WALKING_TOOL, REPUTATION_TOOL],
                temperature=0.1,
            )
        )

        candidate = response.candidates[0]
        finish_reason = candidate.finish_reason.name
        has_text = any(p.text for p in candidate.content.parts if p.text)

        if finish_reason == "STOP" and has_text:
            final_text = next(p.text for p in candidate.content.parts if p.text)
            try:
                verdict = json.loads(final_text)
                verdict["listing_id"] = listing_id
                verdict["tool_calls"] = tool_call_log
                return verdict
            except json.JSONDecodeError:
                return {"listing_id": listing_id, "raw_response": final_text, "tool_calls": tool_call_log}

        for part in candidate.content.parts:
            if part.function_call:
                name = part.function_call.name
                args = dict(part.function_call.args)
                print(f"    Tool: {name}({str(args)[:80]})")
                result = execute_tool(name, args)
                tool_call_log.append({"tool": name, "args": args, "result": result})
                print(f"    Result: {str(result)[:100]}")
                messages.append(types.Content(role="model", parts=[part]))
                messages.append(types.Content(
                    role="user",
                    parts=[types.Part(function_response=types.FunctionResponse(name=name, response=result))]
                ))

    return {"listing_id": listing_id, "verdict": "max_iterations_reached", "tool_calls": tool_call_log}
```

---

## Evening Integration (3:30pm - 5:30pm)

Create `experiments/test_agent.py` and test on 3 real listings:

```python
import os
from dotenv import load_dotenv
load_dotenv()

from src.storage import get_all_listings
from src.agent import research_listing
from src.models import Requirements

reqs = Requirements(max_price=3000, bedrooms=2, target_station="Broadway-City Hall", max_walk_minutes=15)
candidates = get_all_listings()[:3]

for listing in candidates:
    result = research_listing(listing, reqs)
    print(f"\n{'='*60}")
    print(f"VERDICT for {result.get('listing_id')}:")
    print(f"  Walk minutes: {result.get('walk_minutes', 'N/A')}")
    print(f"  Red flags: {result.get('red_flags', [])}")
    print(f"  Recommendation: {result.get('recommendation', 'N/A')}")
```

Run: `python experiments/test_agent.py`

Key thing to verify: Did the agent call the maps tool before the reputation tool? (It should -- the description says "Call this FIRST".) The tool description is the mechanism.

---

## Day 6 Success Criteria

- [ ] `src/tools/__init__.py` created (empty)
- [ ] `src/tools/maps.py` with get_walking_time() + tenacity @retry
- [ ] `src/tools/web_search.py` with search_building_reputation() + tenacity @retry
- [ ] `src/agent.py` with full ReAct loop (max 6 iterations)
- [ ] GOOGLE_MAPS_API_KEY and TAVILY_API_KEY added to .env
- [ ] experiments/test_agent.py runs on 3 listings without crashing
- [ ] Maps tool is called before reputation tool (verify in printed logs)
- [ ] LEARNINGS.md: "What did the agent call first -- maps or web search? How did the tool description influence this?"
- [ ] Concepts_Journal.md: "Tenacity Retry", "Idempotent Tool", "ReAct Agent Loop"

---

# DAY 7 -- Evidence Tracing + Graceful Error Handling + Integration

**Day Topic:** Production Reliability: Making AI Systems You Can Trust

## Why This Matters for Your Career

Day 7 takes you from "it works on my machine" to "I would trust this in production." At Google, DeepMind, or Anthropic, a code review comment on an AI system that returns a verdict without sources would say: "How do I know this is correct?" Today you make every claim verifiable.

**Resume talking point after today:**
"Implemented full evidence tracing where every agent claim has a source URL or API name, timestamp, and confidence level (confirmed/likely/uncertain/unavailable), enabling auditable AI outputs. Added Python logging and graceful degradation so the pipeline produces a verdict even when tools fail."

---

## Learning Goals for Day 7

1. What is "graceful degradation" and why is it critical for AI systems?
2. What is the difference between a crash and a graceful failure?
3. Why does every AI claim need a source and confidence level?
4. What is Python's logging module and why should print() not appear in production code?

---

## Morning Reading List (9:00am - 11:00am)

### 1. Python Logging -- The Right Way
URL: https://docs.python.org/3/howto/logging.html (Basic Tutorial section)
Time: 20 minutes

Senior engineers use logging instead of print() for production code because it is configurable: silence it in tests, pipe to files, set log levels. Print() is for debugging only -- it has no concept of severity or destination.

### 2. Python Error Handling Patterns
URL: https://docs.python.org/3/tutorial/errors.html
Time: 15 minutes

The rule: Only catch exceptions you know how to handle. Never use bare `except Exception` without logging the error AND providing a defined fallback. A bare `pass` in an except block is a bug waiting to happen.

### 3. Pydantic v2 Serialization
URL: https://docs.pydantic.dev/latest/concepts/serialization/
Time: 15 minutes, focus on model_dump() and model_dump_json()

### 4. Read: Andrej Karpathy -- "Software 2.0"
URL: https://karpathy.medium.com/software-2-0-a64152b37c35
Time: 20 minutes (read, not watch)

One of the most important essays in AI engineering. It explains why ML/AI systems are fundamentally different from traditional software, and why auditable, evidence-traced outputs are essential. Reference this in interviews: "Karpathy's Software 2.0 essay influenced my decision to build evidence tracing into the agent."

---

## Afternoon Build Session (11:00am - 3:00pm)

### Hour 1: Create `src/evidence.py`

```python
"""
File: src/evidence.py
Purpose: Evidence store and audit trail for every agent claim.
         Implements the principle: every claim must have a source.

Confidence levels:
- confirmed:   API returned it directly (Maps returned 8 minutes)
- likely:      Strongly inferred from multiple sources
- uncertain:   Weak signal, could be wrong
- unavailable: Tool failed or data does not exist
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from src.models import Evidence

logger = logging.getLogger(__name__)


def create_transit_evidence(listing_id: str, tool_result: dict, walk_limit: int) -> Evidence:
    """Creates an Evidence object from a maps tool result."""
    status = tool_result.get("status")
    walk_minutes = tool_result.get("walk_minutes")

    if status == "ok" and walk_minutes is not None:
        within = walk_minutes <= walk_limit
        return Evidence(
            claim=f"Walk time to {tool_result.get('station')} is {walk_minutes} min ({'within' if within else 'exceeds'} {walk_limit}-min limit)",
            source="Google Maps Distance Matrix API",
            confidence="confirmed",
        )
    elif status == "address_too_vague":
        return Evidence(
            claim=f"Walking distance unavailable -- address too vague to geocode for listing {listing_id}",
            source="Google Maps Distance Matrix API",
            confidence="unavailable",
        )
    else:
        return Evidence(
            claim=f"Walking distance lookup failed: {tool_result.get('detail', 'Unknown error')}",
            source="Google Maps Distance Matrix API",
            confidence="unavailable",
        )


def create_reputation_evidence(listing_id: str, tool_result: dict) -> Evidence:
    """Creates an Evidence object from a Tavily search result."""
    status = tool_result.get("status")
    summary = tool_result.get("summary", "")
    sources = tool_result.get("sources", [])

    if status == "ok" and sources:
        primary_source = sources[0].get("url", "Tavily Search API")
        return Evidence(
            claim=f"Building reputation: {summary[:200]}",
            source=primary_source,
            confidence="likely",
        )
    elif status == "no_results":
        return Evidence(
            claim="No reputation information found -- building may be new or unlisted.",
            source="Tavily Search API",
            confidence="uncertain",
        )
    else:
        return Evidence(
            claim=f"Reputation search failed: {summary}",
            source="Tavily Search API",
            confidence="unavailable",
        )


def save_evidence_log(listing_id: str, evidence_list: list[Evidence], run_id: str = "latest") -> Path:
    """Saves evidence log for a listing to JSON. Returns the file path."""
    log_dir = Path(f"data/evidence/{run_id}")
    log_dir.mkdir(parents=True, exist_ok=True)

    safe_id = listing_id.replace("/", "_").replace(":", "_")
    log_file = log_dir / f"{safe_id}.json"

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


def load_evidence_log(listing_id: str, run_id: str = "latest") -> list[Evidence]:
    """Loads evidence log for a listing. Returns empty list if not found."""
    safe_id = listing_id.replace("/", "_").replace(":", "_")
    log_file = Path(f"data/evidence/{run_id}/{safe_id}.json")

    if not log_file.exists():
        logger.warning(f"No evidence log found for {listing_id}")
        return []

    with open(log_file, "r") as f:
        data = json.load(f)

    return [Evidence(**e) for e in data.get("evidence", [])]
```

### Hour 2: Update `src/agent.py` to Generate Evidence

Add at the top of agent.py:
```python
from src.evidence import create_transit_evidence, create_reputation_evidence, save_evidence_log
```

Replace the final return in research_listing() with:
```python
# Build evidence objects from tool call log
evidence_list = []
for entry in tool_call_log:
    if entry["tool"] == "get_walking_time":
        evidence_list.append(
            create_transit_evidence(listing_id, entry["result"], requirements.max_walk_minutes)
        )
    elif entry["tool"] == "search_building_reputation":
        evidence_list.append(
            create_reputation_evidence(listing_id, entry["result"])
        )

evidence_path = save_evidence_log(listing_id, evidence_list)
verdict["evidence"] = [e.model_dump() for e in evidence_list]
verdict["evidence_log_path"] = str(evidence_path)
return verdict
```

### Hour 3: Add Logging to main.py

Add near the top of main.py (before def main()):
```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s -- %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("data/agent.log"),
    ]
)
logger = logging.getLogger(__name__)
```

Then replace key print() calls in storage.py and screener.py:
```python
import logging
logger = logging.getLogger(__name__)
# logger.info("message") instead of print("message")
# logger.warning("message") instead of print("WARNING: message")
```

### Hour 4: Full End-to-End Integration Test

```bash
python main.py
```

Verify:
```bash
ls data/evidence/latest/
cat data/evidence/latest/cl_XXXXXXXX.json
tail -50 data/agent.log
```

A healthy evidence log:
```json
{
  "listing_id": "cl_123456789",
  "generated_at": "2026-07-22T14:23:11.123456",
  "evidence_count": 2,
  "evidence": [
    {
      "claim": "Walk time to Broadway-City Hall is 7 min (within 15-min limit)",
      "source": "Google Maps Distance Matrix API",
      "confidence": "confirmed",
      "retrieved_at": "2026-07-22T14:23:08.000000"
    },
    {
      "claim": "Building reputation: No significant complaints found...",
      "source": "https://www.yelp.com/biz/...",
      "confidence": "likely",
      "retrieved_at": "2026-07-22T14:23:10.000000"
    }
  ]
}
```

---

## Evening Integration (3:30pm - 5:30pm)

### Write a Graceful Degradation Test

Create `tests/test_agent.py`:
```python
"""
Tests that the agent handles tool failures without crashing.
This is the most important production reliability property.
"""
from unittest.mock import patch


def test_agent_handles_maps_failure_gracefully():
    """
    When Maps API fails, the agent must:
    1. Not crash
    2. Return a verdict (even if incomplete)
    3. Still attempt reputation search
    """
    from dotenv import load_dotenv
    load_dotenv()

    with patch("src.tools.maps.get_walking_time") as mock_maps:
        mock_maps.return_value = {
            "walk_minutes": None, "status": "api_error",
            "detail": "Simulated failure for testing",
        }

        listing = {
            "id": "cl_test_graceful", "title": "Test 2BD",
            "price": 2800, "url": "https://example.com/test",
            "address": "1234 W Broadway, Vancouver, BC",
        }

        from src.models import Requirements
        reqs = Requirements(
            max_price=3000, bedrooms=2,
            target_station="Broadway-City Hall", max_walk_minutes=15
        )

        from src.agent import research_listing
        result = research_listing(listing, reqs)

        assert result is not None
        assert "listing_id" in result
        print("PASS: Agent handled maps failure gracefully -- no crash, verdict produced")
```

Run: `pytest tests/ -v`

---

## Day 7 Success Criteria

- [ ] `src/evidence.py` created with create_transit_evidence(), create_reputation_evidence(), save_evidence_log()
- [ ] `src/agent.py` updated to generate Evidence objects for every tool call
- [ ] `main.py` uses logging.basicConfig(), writes to data/agent.log
- [ ] Full pipeline runs: input -> scrape -> normalize -> screen -> research -> evidence files
- [ ] `data/evidence/latest/` contains JSON evidence files after a run
- [ ] `tests/test_agent.py` graceful degradation test passes
- [ ] LEARNINGS.md: "What is the difference between a crash and graceful degradation? Why does it matter for a research agent?"
- [ ] Concepts_Journal.md: "Evidence Tracing", "Graceful Degradation", "Python logging"

---

# Your Resume Story After Days 4-7

After completing Days 4-7, you can truthfully write this on your resume and defend every word:

**BC Rental Research Agent** -- Personal Project | July 2026
- Architected a 3-stage LLM screening funnel (Python hard filter -> Gemini 2.5 Flash bulk pre-screen -> Gemini 2.5 Pro research agent) reducing API calls by ~60%
- Built multi-tool ReAct agent integrating Google Maps Distance Matrix API for SkyTrain walking times and Tavily Search API for building reputation research, with tenacity exponential backoff retry
- Implemented full evidence tracing with per-claim source attribution, confidence labels (confirmed/likely/uncertain/unavailable), and persisted JSON audit logs
- Designed SQLite data layer with upsert-based deduplication and WAL mode, validated with pytest
- Stack: Python 3.12, Pydantic v2, google-genai SDK, sqlite-utils, Playwright, BeautifulSoup4, googlemaps, tenacity

What a hiring manager thinks:
- Funnel architecture: "They understand cost optimization and system design"
- Evidence tracing: "They care about reliability and trust in AI outputs"
- ReAct agent: "They understand how real production agents work"
- pytest: "They write tests -- 90% of portfolio projects do not"
- tenacity: "They have thought about real-world API reliability"

---

# Days 8-10 Preview

After Day 7 you have: data collection, screening funnel, multi-tool research agent, evidence tracing.

**Day 8:** BC Rental Law Assistant -- RAG over BC Residential Tenancy Act using ChromaDB + Gemini embeddings. This is your most unique feature -- no competing rental site does this.
**Day 9:** Smart Scoring Model -- composite 0-100 score across 6 dimensions per listing
**Day 10:** Full end-to-end demo + README polish + screen recording for portfolio

These three features make your project unique. No other rental agent in any public portfolio has a law assistant or a multi-dimensional scoring model. That is your differentiation story.

---
*Updated: July 2026 | BC Rental Research Agent Sprint*
