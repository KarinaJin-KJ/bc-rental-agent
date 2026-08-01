"""
File: craigslist.py
Created Date: 2026-07-15
Last Updated: 2026-07-15
Description: This file acts as our "assassin". It contains the logic to convert 
             user requirements into a valid Craigslist URL, bypass anti-bot systems 
             using Playwright, and extract rental data using BeautifulSoup.
"""

import urllib.parse
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from src.models import Requirements

import logging
logger = logging.getLogger(__name__)

def build_search_url(reqs: Requirements) -> str:
    """
    Function: build_search_url
    Description: Converts the user's structured Requirements (Pydantic object) into a Craigslist URL.
                 It extracts the min price, max price, and bedrooms, and attaches them to the 
                 end of the URL as "query parameters" (e.g., ?max_price=2000).
    """
    base_url = "https://vancouver.craigslist.org/search/apa"
    
    # We create a dictionary to hold the parameters Craigslist expects
    params = {}
    
    if reqs.min_price > 0:
        params["min_price"] = reqs.min_price
    if reqs.max_price > 0:
        params["max_price"] = reqs.max_price
    if reqs.bedrooms > 0:
        params["min_bedrooms"] = reqs.bedrooms
        
    # If we added any parameters to our dictionary, we encode them into a URL string
    if params:
        # urlencode turns {"max_price": 2000} into "max_price=2000"
        query_string = urllib.parse.urlencode(params)
        return f"{base_url}?{query_string}"
        
    return base_url

def fetch_listings(url: str, limit: int = 20) -> list[dict]:
    """
    Function: fetch_listings
    Description: Uses Playwright (an invisible Chromium browser) to load the page and 
                 bypass security. Then uses BeautifulSoup to find all the listing boxes 
                 and extract the Title, Price, URL, and Post ID.
    """
    print(f"🕵️‍♂️ Infiltrating Craigslist: {url}")
    
    results = []
    
    # --- PHASE 1: PLAYWRIGHT (The Assassin) ---
    with sync_playwright() as p:
        # 1. The Disguise: Launch the invisible browser
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        # 2. The Infiltration: Go to the website and WAIT for JavaScript to finish loading
        page.goto(url)
        page.wait_for_load_state("networkidle")
        
        # 3. The Theft: Grab the fully loaded raw HTML payload
        html_payload = page.content()
        
        # Always close the browser to save memory!
        browser.close() 
        
    # --- PHASE 2: BEAUTIFUL SOUP (The Translator) ---
    soup = BeautifulSoup(html_payload, "html.parser")
    
    # 4. Find all the big boxes holding individual listings
    #Craigslist uses class "cl-search-result" for these boxes
    listing_boxes = soup.find_all("div", class_="cl-search-result")
    
    # Loop through the boxes, but stop if we hit our limit
    for box in listing_boxes[:limit]:
        
        # Extract the Title (looking for the <a> tag with class "posting-title")
        title_element = box.find("a", class_="posting-title")
        # .strip() removes invisible spaces. If the title doesn't exist, use "Unknown"
        title = title_element.text.strip() if title_element else "Unknown Title"
        
        # Extract the Link (the 'href' sticky note on the title tag)
        link = title_element.get("href") if title_element else ""
        
        # Extract the Price (looking for the <span> tag with class "priceinfo")
        price_element = box.find("span", class_="priceinfo")
        price_text = price_element.text.strip() if price_element else "$0"
        
        # Clean the price string (remove '$' and ',') and convert to an Integer for our database
        price_cleaned = int(price_text.replace("$", "").replace(",", "")) if price_text != "$0" else 0
        
        # Extract the Post ID (our custom sticky note "data-pid" on the main box!)
        post_id = box.get("data-pid", "unknown_id")
        
        # Save the extracted data into a dictionary
        results.append({
            "id": post_id,
            "title": title,
            "price": price_cleaned,
            "url": link,
        })
        
    return results

if __name__ == "__main__":
    # This block only runs if we click 'Run' on this specific file directly.
    # Let's test our code!
    test_reqs = Requirements(max_price=3000, min_price=1000, bedrooms=2, target_station="UBC")
    test_url = build_search_url(test_reqs)
    
    print(f"Generated URL: {test_url}")
    
    # Fetch just the top 3 listings to make sure it works
    test_listings = fetch_listings(test_url, limit=3)
    
    print("\n--- TEST RESULTS ---")
    for item in test_listings:
        print(f"ID: {item['id']} | Price: ${item['price']} | Title: {item['title']}")
