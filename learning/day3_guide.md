# Day 3 — Complete Guide: Web Scraping Craigslist Vancouver (2026 Edition)

---

## 🎯 The Goal for Today
You have successfully built the "brain" that understands what a user wants (the `Requirements` parser). But an agent without data is just a chatbot. 

Today, you are building the "eyes" of your agent. You will write code that actively reaches out to the real world—specifically, Craigslist Vancouver—and pulls down raw rental listings that match the user's budget. You won't be using AI to read the listings yet. Today is purely about **HTTP requests, HTML parsing, and avoiding modern 2026 anti-bot systems**.

---

## 🛑 The Reality of Web Scraping in 2026
Since 2024, web scraping has changed dramatically. Almost all major platforms (including Craigslist) now use advanced fingerprinting (like Cloudflare or TLS fingerprinting) to block simple `requests` or `httpx` scripts. 

While learning `BeautifulSoup` is still necessary for parsing HTML, **Playwright is now the industry standard** for fetching the data, because it launches a real Chromium browser that looks like a human to anti-bot systems.

### 📚 Morning Reading List (9:00am - 11:00am)

**1. The Basics of Web Scraping & HTML**
* **Reading Link:** [Beautiful Soup 4 Quick Start](https://www.crummy.com/software/BeautifulSoup/bs4/doc/#quick-start)
* **What you'll learn:** How to take a giant wall of messy HTML text and easily extract things like `<span class="price">$2,500</span>`. 

**2. Modern Browser Automation (The 2026 Standard)**
* **Reading Link:** [Playwright Python Docs](https://playwright.dev/python/docs/intro)
* **What you'll learn:** How to write a script that opens a hidden Chrome browser, waits for JavaScript to load, and extracts the HTML *after* the page is fully rendered.

**3. "Inspect Element" (Practical Exercise)**
* Open Google Chrome, go to [vancouver.craigslist.org/search/apa](https://vancouver.craigslist.org/search/apa).
* Right-click on a price and click **"Inspect"**.
* Look at the HTML code. Notice how every price has the same class name? Notice how every listing is wrapped in an `<li>` or `<div>` with a specific class? **This is how your scraper will find the data.**

---

## 🔨 Afternoon Build Session (11:00am - 3:00pm)

### Hour 3: Setup & Exploring Craigslist URLs
First, let's install the tools we need in your terminal (make sure your `.venv` is activated!):
```bash
# We install playwright for fetching, and beautifulsoup for parsing
pip install beautifulsoup4 httpx playwright
playwright install chromium
```

Next, play with the Craigslist URL in your browser. Notice what happens when you set a max price of $2800 and search for 2 bedrooms. The URL changes to something like:
`https://vancouver.craigslist.org/search/apa?max_price=2800&min_bedrooms=2`

### Hour 4: Build `src/scraper/craigslist.py`

Create a new folder `src/scraper/` and add an empty `__init__.py` file so Python knows it's a module.
Then, create `src/scraper/craigslist.py`.

Here is your framework. Your mission is to fill in the `TODO` sections.

```python
# src/scraper/craigslist.py
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import time
from src.models import Requirements

def build_search_url(reqs: Requirements) -> str:
    """
    Takes our Pydantic Requirements object and builds a valid Craigslist URL.
    """
    base_url = "https://vancouver.craigslist.org/search/apa"
    
    # TODO: Build the query string based on reqs.max_price, reqs.bedrooms, etc.
    pass

def fetch_listings(url: str, limit: int = 20) -> list[dict]:
    """
    Fetches the Craigslist search results using Playwright to bypass modern blocks.
    """
    print(f"🕵️‍♂️ Scraping: {url}")
    
    results = []
    
    # Using Playwright in 2026 to avoid simple HTTP blocks
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        # TODO: Use page.goto(url) to load the page
        # TODO: Get the HTML using page.content()
        # TODO: Pass the HTML into BeautifulSoup(html, "html.parser")
        # TODO: Find all the listing cards and extract Title, Price, and Link (up to `limit`).
        
        browser.close()
    
    return results
```

---

## 🔗 Evening Integration (3:30pm - 5:30pm)

### Hour 5-6: Save the Data and Wire it to `main.py`

Once your scraper can successfully fetch titles and prices from Craigslist, wire it up to your main script!

```python
    # ... inside main.py (after parsing reqs) ...

    # 4. Scrape the listings
    from src.scraper.craigslist import build_search_url, fetch_listings
    import json
    import os

    print("\n🔍 Booting up Playwright web scraper...")
    search_url = build_search_url(reqs)
    raw_results = fetch_listings(search_url, limit=5)
    
    # 5. Save them to disk for now
    os.makedirs("data", exist_ok=True)
    with open("data/raw_listings.json", "w") as f:
        json.dump(raw_results, f, indent=2)
        
    print(f"\n✅ Successfully scraped {len(raw_results)} listings and saved to data/raw_listings.json")
```

**Test it vigorously!**
Run `python main.py`, ask for a 2-bedroom under $3000, and check `data/raw_listings.json`.

### Hour 7-8: Reflection & Concepts Journal

1. Update your `LEARNINGS.md` for Day 3. Answer this specific question: *"Why do simple HTTP requests (like httpx or requests) fail on modern websites in 2026, and why is Playwright necessary?"*
2. Update your `Concepts_Journal.md` with definitions for: **HTML DOM**, **BeautifulSoup**, and **Headless Browsers (Playwright)**.

---

## ✅ Day 3 Success Criteria
- [x] `src/scrapers/craigslist.py` is written.
- [x] You understand why Playwright is the 2026 standard for scraping over `httpx`.
- [x] `main.py` successfully calls the scraper and generates a `data/raw_listings.json` file.
- [x] `LEARNINGS.md` and `Concepts_Journal.md` are updated.
