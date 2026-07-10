# BC Rental Research Agent — 10-Day Intensive Sprint

> **80 hours total (10 days × 8 hours)**
> Morning: 2h concept learning · Afternoon: 4h building · Evening: 2h integration + reflection

## Daily Structure (Repeat Every Day)

| Block | Time | Activity |
|---|---|---|
| 🧠 Morning | 9–11am | Read concept notes, study patterns, run small experiments |
| 🔨 Afternoon | 11am–3pm | Focused build session — one deliverable at a time |
| ☕ Break | 3–3:30pm | Walk, eat, rest your eyes |
| 🔗 Evening | 3:30–5:30pm | Integrate today's code into the project, write tests, reflect |

---

## Day 1 — Gemini API + Agent Mental Model

### 🧠 Morning (2h)

1. **What an agent is** — not a chatbot, not a script. An LLM in a loop that decides what to do, executes tools, observes results, and loops until done.
2. **The ReAct loop:** `Goal → Think → Pick Tool → Execute → Observe → Think → ... → Answer`
3. **Gemini API basics:** message roles (user/model/tool), `generate_content()`, generation config

**Read:** Gemini API Quickstart (30 min) · google-genai SDK README (20 min) · ReAct paper abstract (15 min)

### 🔨 Afternoon (4h)

- **P0-1:** Project skeleton (`bc-rental-agent/` directory structure, `.env`, `pyproject.toml`)
- **P0-2:** `experiments/hello_gemini.py` — plain chat completion, see the raw response object
- **P0-3:** `experiments/first_agent.py` — mock weather tool, full tool-call loop

```python
# The loop you'll build today:
while True:
    response = client.models.generate_content(messages, tools=tools)
    if response.candidates[0].finish_reason == "STOP":
        break
    tool_result = execute_tool(response)
    messages.append(tool_result)
```

### 🔗 Evening (2h)

- Create `LEARNINGS.md` — write your first entry: "What surprised me about how the agent loop works"
- Checkpoint: explain the ReAct loop out loud without notes

---

## Day 2 — Function Calling Deep Dive + Pydantic Schemas

### 🧠 Morning (2h)

1. **Function calling:** tool declaration (name, description, JSON Schema parameters), how the model chooses which tool to call based on the description text
2. **Structured output:** `response_schema` + Pydantic models → guaranteed JSON shape, no regex parsing
3. **Prompt engineering:** system prompts, chain-of-thought ("think step by step"), few-shot examples

### 🔨 Afternoon (4h)

- **P0-4:** `src/models.py` — all Pydantic schemas: `Listing`, `Requirements`, `Evidence`, `ScreeningResult`
- **P0-5:** `src/requirements_parser.py` — natural language → `Requirements` Pydantic object via Gemini structured output

Test it:
```bash
python -c "from src.requirements_parser import parse; print(parse('2-bed near Broadway SkyTrain, max 2800, no basement'))"
```

### 🔗 Evening (2h)

- Wire requirements parser into `main.py` as the CLI entry point
- Test with 5 different natural-language inputs, verify parsing quality
- LEARNINGS.md: "What happens when the model gets a vague requirement? How did I handle it?"

---

## Day 3 — Web Scraping: Craigslist Vancouver

### 🧠 Morning (2h)

1. **Web scraping pipeline:** HTTP request → HTML → parse DOM with BeautifulSoup → extract fields
2. **Craigslist Vancouver structure:** search URL format, listing index vs. detail page (two requests per listing), how to extract price/title/address/description
3. **Politeness:** `time.sleep(1)` between requests, real User-Agent header, deduplication by Craigslist posting ID

```bash
pip install beautifulsoup4 httpx playwright && playwright install chromium
```

### 🔨 Afternoon (4h)

- **P1-1:** `src/scrapers/craigslist.py` — scrapes Craigslist Vancouver for 2-bed apartments
- **P1-2:** `src/scrapers/normalizer.py` — maps raw scraped data → canonical `Listing` schema
- **P1-3:** `src/storage.py` — SQLite with `sqlite-utils`, deduplication on listing ID

```bash
python -c "from src.scrapers.craigslist import scrape; scrape(max_results=50)"
sqlite3 data/listings.db "SELECT COUNT(*), AVG(price) FROM listings;"
```

### 🔗 Evening (2h)

- `tests/test_normalizer.py` — test normalization handles missing price, missing address
- LEARNINGS.md: "What are 3 edge cases in scraping that I had to handle?"

---

## Day 4 — Screening Funnel (Hard Filter + Gemini Flash)

### 🧠 Morning (2h)

1. **Funnel architecture:** Stage 1 = no LLM (pure Python filter, free), Stage 2 = Gemini Flash (fast, cheap), Stage 3 = Gemini Pro (deep, expensive). Never run expensive operations on bad candidates.
2. **Batch processing:** send 10–20 listings per Flash call instead of one at a time
3. **Prompt template hygiene:** prompts live in `prompts/templates.py`, versioned, never hardcoded inline

### 🔨 Afternoon (4h)

- **P2-1:** `src/screener.py` — hard filter (Python) + Gemini Flash pre-screen with veto check
- **P2-2:** `prompts/templates.py` — all prompt templates as named, versioned functions

Run and log funnel ratios:
```
Total scraped: 87
After hard filter: 52 (40% eliminated)
After Flash veto check: 34 (35% eliminated)
Candidates for deep research: 34
```

### 🔗 Evening (2h)

- LEARNINGS.md: "Why does the order of funnel stages matter? What's the cost difference between Flash and Pro per 1000 calls?"

---

## Day 5 — Research Agent: Maps + Web Search Tools

### 🧠 Morning (2h)

1. **Tool design principles:** narrow (one job), documented (LLM reads description!), idempotent (same in → same out). Bad: `research_listing()`. Good: `get_walk_time()`, `search_web()`.
2. **Google Maps Distance Matrix API:** origins/destinations/mode=walking, returns seconds → convert to minutes
3. **Tavily API:** designed for agents, returns clean markdown summaries. Use for building reputation, strata complaints, landlord reviews.

```bash
pip install tavily-python googlemaps tenacity
```

### 🔨 Afternoon (4h)

- **P3-1:** `src/tools/maps.py` — SkyTrain walking distance tool with retry logic
- **P3-2:** `src/tools/web_search.py` — Tavily building reputation research tool
- **P3-3:** `src/agent.py` — Gemini 2.5 Pro research agent with full tool-call loop

Run the agent on 3 real listings, inspect tool call logs.

### 🔗 Evening (2h)

- LEARNINGS.md: "What did the agent call first — maps or web search? Why? How did the tool description influence this?"

---

## Day 6 — Evidence Tracing + Graceful Error Handling

### 🧠 Morning (2h)

1. **Evidence tracing:** every claim needs a source. Confidence labels: `confirmed` (API returned it), `likely` (inferred), `uncertain` (weak signal), `unavailable` (tool failed)
2. **Graceful degradation:** tool fails → mark claim "unavailable", never crash. LLM returns bad JSON → retry once with schema reminder, then fallback. Vague address → mark walk time as "needs confirmation"
3. **Tenacity retry patterns:** exponential backoff for API rate limits

### 🔨 Afternoon (4h)

- **P3-4:** `src/evidence.py` — evidence store with per-listing audit trail
- **P3-5:** Add retry decorators + error handling to all tools and agent loop
- **P3-6:** Run agent on 10 real listings with deliberate API key break — verify it degrades gracefully

### 🔗 Evening (2h)

- Inspect the evidence logs for 3 listings — are sources cited correctly?
- LEARNINGS.md: "What's the difference between a crash and graceful degradation? Why does it matter for a research agent?"

---

## Day 7 — BC Playbook + Classifier + Markdown Report

### 🧠 Morning (2h)

1. **The Playbook Pattern:** domain knowledge as a Markdown file injected into prompts. Non-engineers can update it. Keeps knowledge separate from code.
2. **Tier classification as auditing:** don't ask LLM to "recommend" — ask it to "classify with explicit reasons per hard constraint"
3. **Uncertainty labeling:** `[NEEDS CONFIRMATION]` is better than assumed/omitted. Epistemic honesty = trust.

```bash
pip install jinja2
```

### 🔨 Afternoon (4h)

- **P4-1:** `config/bc_playbook.md` — BC heuristics: basement suite red flags, strata fee signals, YVR aircraft noise zones, RTB dispute patterns
- **P4-2:** `src/classifier.py` — tier + score classification with explicit per-constraint reasoning
- **P4-3:** `src/reporter.py` — Markdown + JSON report generator using Jinja2 templates
- **P4-4:** 🎉 FIRST FULL END-TO-END RUN: `python main.py run --requirement "..." --output reports/run_001.md`

### 🔗 Evening (2h)

- Read `reports/run_001.md` carefully — are decisions correct? Any wrong rejections?
- Add 3 new playbook entries based on what you observed in the real output
- LEARNINGS.md: "What is one thing the classifier got wrong, and how did I fix the prompt?"

---

## Day 8 — BC Rental Law Assistant (RAG)

### 🧠 Morning (2h)

1. **Why RAG:** BC RTA is 100+ pages. Can't fit in a prompt. Solution: chunk → embed → store → retrieve top-N chunks at query time → inject into prompt.
2. **Embeddings:** vectors that represent text meaning. Similar meaning = similar vectors = nearby in space. Gemini `text-embedding-004` generates them.
3. **ChromaDB:** local vector DB (single file). `collection.add()` to store. `collection.query()` to retrieve top-N by similarity.
4. **Chunking strategy:** split by RTA section, include section number + URL as metadata per chunk.

```bash
pip install chromadb
```

### 🔨 Afternoon (4h)

- **P5C-1:** `src/law_assistant/ingest.py` — download + chunk BC RTA into sections
- **P5C-2:** `src/law_assistant/embed.py` — Gemini embeddings → ChromaDB
- **P5C-3:** `src/law_assistant/qa.py` — RAG Q&A with RTA section citations

Test with 10 newcomer questions. Every answer must cite the RTA section number.

### 🔗 Evening (2h)

- Add `--law-query "..."` flag to `main.py`
- LEARNINGS.md: "What is the difference between RAG and fine-tuning? Why did I choose RAG for the RTA?"

---

## Day 9 — Smart Scoring Model

### 🧠 Morning (2h)

1. **Why scoring > binary tiers:** continuous, rankable, shows trade-offs explicitly
2. **Dimension design:** price efficiency, transit convenience, building reputation, listing freshness, amenity density, uncertainty penalty
3. **Normalization:** convert each dimension to 0–100 before applying weights so they're comparable

### 🔨 Afternoon (4h)

- **P5B-1:** `src/classifier.py` — extend with composite 0–100 scoring
- **P5B-2:** Score breakdown table in Markdown report
- **P5B-3:** Re-run full pipeline, compare tiered vs. scored rankings — do they agree?

Score breakdown added to every listing in the report:
```
| Dimension        | Score | Weight | Contribution |
|------------------|-------|--------|--------------|
| Price efficiency | 72    | 25%    | 18.0         |
| Transit          | 95    | 25%    | 23.8         |
| Reputation       | 60    | 20%    | 12.0         |
| ...              | ...   | ...    | ...          |
| TOTAL            |       |        | 77.3 / 100   |
```

### 🔗 Evening (2h)

- Pick top 3 + bottom 3 scored listings — do the scores feel right intuitively?
- Tune one weight based on your judgment
- LEARNINGS.md: "What is a risk of a scoring model? When could it mislead someone?"

---

## Day 10 — Web UI (FastAPI + React) + Final Demo

### 🧠 Morning (2h)

1. **FastAPI basics:** `@app.post()`, `@app.get()`, async endpoints, `StreamingResponse` for SSE
2. **React basics you need:** components, `useState`, `useEffect`, `fetch()`, `EventSource` for streaming
3. **Agent API design:** don't block on long jobs — return `run_id` immediately, stream progress events, query results by ID

```bash
pip install fastapi uvicorn sse-starlette
npm create vite@latest web -- --template react
```

### 🔨 Afternoon (4h)

- **P5A-1:** `api/main.py` — FastAPI: `/run`, `/results/{run_id}`, `/stream/{run_id}`, `/law-query`
- **P5A-2:** `web/` — React app: requirement input, live SSE feed of listings being checked, results dashboard with scores and tiers
- **P5A-3:** Full browser-to-report demo — enter requirement, watch agent work in real time

### 🔗 Evening (2h — Final)

- End-to-end demo from browser UI — record a screen capture
- Clean up: `README.md` setup instructions, `.env.example`, remove hardcoded values
- Final `LEARNINGS.md` entry: "If I started over tomorrow, what would I do differently?"
- **You're done.** You have a working, differentiated, deployed-locally product.

---

## 10-Day Build Summary

| Day | Built | Core Concept Mastered |
|---|---|---|
| 1 | Project skeleton + first agent loop | ReAct pattern, Gemini API |
| 2 | Models + requirements parser | Structured output, Pydantic, prompt engineering |
| 3 | Craigslist scraper + SQLite storage | Web scraping, data normalization |
| 4 | Screening funnel | Funnel architecture, batch LLM calls |
| 5 | Research agent + Maps + Tavily | Tool design, external API integration |
| 6 | Evidence tracing + error handling | Evidence logging, graceful degradation |
| 7 | Playbook + classifier + full report | Playbook pattern, uncertainty labeling |
| 8 | BC Law Assistant | RAG, embeddings, vector databases |
| 9 | Smart scoring | Weighted scoring, normalization |
| 10 | Web UI + final demo | FastAPI, React, streaming |
