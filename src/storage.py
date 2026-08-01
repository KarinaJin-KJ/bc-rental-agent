"""
File: src/storage.py
Purpose: Persistent storage layer using SQLite + sqlite-utils.
         All reads/writes go through this module. Nothing else touches the DB directly.
"""
import json
import sqlite_utils
from pathlib import Path
from src.models import Listing
import logging
logger = logging.getLogger(__name__)

# Hardcode the database path to the 'data' folder
DB_PATH = Path("data/listings.db")


def get_db() -> sqlite_utils.Database:
    """Returns database connection. Creates file and directory if needed."""
    # Ensure the 'data' folder exists
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    
    db = sqlite_utils.Database(DB_PATH)
    
    # WAL mode: best practice for SQLite -- better concurrent read/write
    db.execute("PRAGMA journal_mode = WAL;")
    return db


def save_listings(listings: list[Listing]) -> dict:
    """
    Saves listings using upsert on the 'id' field.
    Upsert = INSERT if new, UPDATE if id already exists.
    """
    db = get_db()
    saved = 0
    updated = 0

    for listing in listings:
        # Convert the Pydantic object back into a basic dictionary
        data = listing.model_dump()                        
        
        # SQLite cannot store complex objects like datetimes or nested dictionaries.
        #  convert to strings before saving!
        data["scraped_at"] = listing.scraped_at.isoformat()  # datetime -> string
        data["raw"] = json.dumps(data["raw"])                # dictionary -> JSON string

        # Check if this is an update or a brand new listing (for our counter)
        existing = list(db.table("listings").rows_where("id = ?", [listing.id])) if "listings" in db.table_names() else []
        is_update = bool(existing)

        # The magic line: upsert automatically creates the table if it doesn't exist!
        db.table("listings").upsert(data, pk="id")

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
    return list(db.table("listings").rows)


def get_listing_count() -> int:
    """Returns total unique listing count."""
    db = get_db()
    if "listings" not in db.table_names():
        return 0
    return db.table("listings").count


def clear_listings():
    """WARNING: Clears all listings. Use for testing only."""
    db = get_db()
    if "listings" in db.table_names():
        db.table("listings").drop()
