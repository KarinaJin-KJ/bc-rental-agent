import hashlib
"""
File: src/normalizers/craigslist_norm.py
Purpose: Translates raw scraped dictionaries into canonical Listing Pydantic objects.
         Acts as the centralized data cleaning layer for Craigslist.
"""
from src.models import Listing

def normalize_craigslist_post(raw: dict) -> Listing | None:

    """
    Takes a raw dictionary from the Craigslist scraper and returns 
    a clean Listing object. Returns None if the data is invalid.
    """
    
    # STEP 1: Guard Clauses (Fail Fast)
    if (
        'price' not in raw or 
        'title' not in raw or
        'url' not in raw
        ):
        return None
    
    # STEP 2: Extraction & Cleaning
    post_title = raw['title']
    post_url = raw['url']

    # --- PRICE ---
    dirty_price = raw.get("price")
    if isinstance(dirty_price, (int, float)):
        post_price = int(dirty_price)
    elif dirty_price in ("$0", "", None):
        post_price = 0
    else:
        post_price = int(str(dirty_price).replace("$", "").replace(",", "").split("/")[0].strip())

    # --- stable ID ---
    post_id = raw.get("id", "")
    stable_id = f"cl_{post_id}" if post_id else f"cl_hash_{_hash_url_to_stable_id(post_url)}"

    # --- neighbourhood ---
    post_neighbourhood = _extract_neighbourhood(post_url)
    
    # STEP 3: Imputation (Defaults)

    post_bedrooms = None
    post_bathrooms = None
    post_address = "Address not provided"
    post_city = "Vancouver"
    post_description = "No description provided"
    post_source = "craigslist"

    # STEP 4: Instantiation
    return Listing(
        id=stable_id,
        title=post_title,
        price=post_price,
        url=post_url,
        bedrooms=post_bedrooms,
        bathrooms=post_bathrooms,
        address=post_address,
        city=post_city,
        neighbourhood=post_neighbourhood,
        description=post_description,
        source=post_source,
        raw=raw
    )

def _hash_url_to_stable_id(url: str) -> str:
    """Creates a random 8-character ID from a URL if the scraper fails to find an ID."""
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
    Normalizes a list of raw dictionaries. 
    Loops through them, skips broken ones, and returns a clean list of Listings.
    """
    results = []
    skipped = 0

    for raw in raw_listings:
        if source == "craigslist":
            listing = normalize_craigslist_post(raw)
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