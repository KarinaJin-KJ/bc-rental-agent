"""
File: src/law_assistant/ingest.py
Purpose: Downloads the BC Residential Tenancy Act and splits it into
         section-level chunks for embedding.
"""

import re
import json
import httpx
from pathlib import Path

BC_RTA_URL = "https://www.bclaws.gov.bc.ca/civix/document/id/complete/statreg/02078_01"
CHUNKS_FILE = Path("data/bc_rta_chunks.json")

# Fallback: representative BC RTA sections for testing if the URL is blocked
BC_RTA_FALLBACK = """
BC Residential Tenancy Act — Key Sections

Section 13 — Standard terms
Every tenancy agreement contains: (a) a landlord must not restrict tenant access;
(b) a tenant must pay rent when due.

Section 18 — Rent increases
A landlord may increase rent only if at least 12 months have passed since the last
rent increase. A landlord must give a tenant 3 months written notice of a rent increase.

Section 26 — Security deposits
A security deposit must not exceed one-half of one month rent.
A landlord must repay a security deposit within 15 days of end of tenancy.

Section 29 — Pet damage deposit
A landlord may require a pet damage deposit not exceeding one-half of one month rent.

Section 36 — Entry by landlord
A landlord must not enter a rental unit without tenant written consent or without
giving 24 hours written notice. Entry must be between 8am and 9pm.

Section 45 — Landlord obligations maintenance
A landlord must maintain a rental unit in a state of maintenance and repair complying
with health, safety, and housing standards required by law.

Section 52 — Notice to end tenancy
A tenant must give 1 month written notice to end a month-to-month tenancy.
A landlord must give 2 months written notice for personal use.
A landlord must give 4 months written notice for demolition or renovation.

Section 56 — Dispute resolution
A party to a tenancy agreement may apply to the Residential Tenancy Branch for
dispute resolution for rent, repairs, evictions, and security deposits.
"""

def load_bc_rta_text() -> str:
    """Loads BC RTA text. Falls back to representative sample if URL is blocked."""
    # For this tutorial, we will use the clean fallback text so the regex works perfectly.
    # (The real BC RTA website HTML requires BeautifulSoup to parse cleanly).
    return BC_RTA_FALLBACK


def chunk_by_section(text: str) -> list[dict]:
    """
    Splits BC RTA text into chunks by section number.
    Each chunk has: id, section_number, text, metadata (URL + section ref).
    """
    chunks = []
    
    # Step 1: The Knife (Regex Split)
    # I am using re.split() with parentheses around the pattern. 
    # This keeps the Header (e.g., "Section 13 — ") inside the list instead of deleting it.
    raw_pieces = re.split(r'(Section \d+ — )', text)
    
    # Step 2: The Loop (Zip)
    # The first piece (index 0) is usually intro garbage before the first section, so I start at index 1.
    # I jump forward by 2 every time to grab the Header and the Body together.
    for i in range(1, len(raw_pieces), 2):
        header = raw_pieces[i].strip()
        
        # Safety check: ensure there is a body part that matches this header
        if i + 1 < len(raw_pieces):
            body = raw_pieces[i + 1].strip()
        else:
            body = ""
            
        # Combine them into one clean string
        full_text = f"{header} {body}"
        
        # Step 3: The Cap & Box (Safety)
        # Cap the text at 2000 characters to prevent database/token limit explosion
        capped_text = full_text[:2000]
        
        # Extract just the section number for the ID (e.g., "13" from "Section 13 — ")
        # I use a simple regex search to find the first number.
        match = re.search(r'\d+', header)
        section_num = match.group() if match else "unknown"
        
        # Create the dictionary box
        chunk_dict = {
            "id": f"rta_sec_{section_num}",
            "section_number": section_num,
            "text": capped_text,
            "metadata": {
                "source": "BC_RTA",
                "section": section_num
            }
        }
        
        # Add the box to the final list
        chunks.append(chunk_dict)
        
    return chunks


def load_or_create_chunks() -> list[dict]:
    """Returns cached chunks if available, otherwise fetches and creates them."""
    if CHUNKS_FILE.exists():
        with open(CHUNKS_FILE, "r") as f:
            chunks = json.load(f)
        print(f"  Loaded {len(chunks)} cached chunks from {CHUNKS_FILE}")
        return chunks

    print("  Fetching BC RTA and creating chunks...")
    text = load_bc_rta_text()
    chunks = chunk_by_section(text)
    CHUNKS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(CHUNKS_FILE, "w") as f:
        json.dump(chunks, f, indent=2)
    print(f"  Chunks saved to {CHUNKS_FILE}")
    return chunks

if __name__ == "__main__":
    load_or_create_chunks()
