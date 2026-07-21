# LEARNINGS.md

## Day 1 

### What I built today
-

### 3 things I now understand that I didn't this morning
1.
2.
3.

### What confused me and how I resolved it (or how it's still open)
-

### The ReAct loop in my own words (explain as if to a friend)


### Why does the tool description matter so much?


### One thing I want to explore tomorrow morning before building
-

## Day 3

### Why do simple HTTP requests fail on modern websites, and why is Playwright necessary?
Standard HTTP libraries like `requests` or `httpx` get blocked instantly by modern bot-mitigation systems (Cloudflare, DataDome) because they don't have human fingerprints (like TLS handshakes or JavaScript execution capabilities). Playwright solves this by spinning up a full, headless Chromium browser, which looks identical to a real human user to the security systems. 

### What are 3 edge cases in scraping that I had to handle?
1. **The "Lazy Landlord" Problem:** Landlords forget to check filter boxes (like "Furnished" or "Pets"), so we must cast a "Broad Net" and only filter by strict math parameters (Price/Bedrooms) in the URL to avoid losing 50% of the listings. We let the AI filter the rest later!
2. **Missing Titles/Prices:** Not every listing has perfect HTML. We used `if price_element else "$0"` to prevent the code from crashing when a tag is missing.
3. **Dirty Data:** Prices come back as `"$2,500"`. We had to use Python string methods (`.replace` and `.strip`) to clean the text and convert it into a pure integer (`2500`) so our database and AI can perform math equations on it later.

## Day 4

### What is the difference between INSERT and UPSERT? Why does it matter for deduplication?
