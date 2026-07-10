# Rental Research Agent — Project & Learning Plan
## 🎯 Your Specifics
- **Market:** Vancouver + BC Province (Craigslist Van, Kijiji BC, PadMapper)
- **LLM:** Google Gemini (Flash 2.0 for bulk, 2.5 Pro for deep research)
- **Phase 5 Extensions:** Web UI · Smart Scoring · BC Rental Law Assistant

---

## What You're Building

A **Rental Research Agent** — an LLM-powered system that takes a user's natural-language rental preferences, scrapes/collects listings, screens them against custom criteria, verifies key claims with external data, and returns an auditable shortlist with tier labels and source traces.

**Reference inspiration:** [luochuankai-JHU/rental-research-agent](https://github.com/luochuankai-JHU/rental-research-agent) — an OpenClaw-based agent that saved its author $2,400/year on Vancouver rent. The core implementation is closed-source, so you're building your own from the ground up.

**Your competitive angle (3 powerful differentiators):**
- **Web UI** — The reference project is CLI-only. A beautiful, real-time research dashboard makes this usable by non-technical renters.
- **Smart Scoring** — Replace binary accept/reject with a numeric score across multiple dimensions (transit, price efficiency, building reputation, neighborhood quality).
- **BC Rental Law Assistant** — A built-in chatbot that explains BC's Residential Tenancy Act in plain English. Newcomers don't know about rent increase limits, dispute resolution, or deposit rules — this fills a real gap no rental site addresses.

---

## How to Read This Plan

This plan has **two interlocked tracks** — they run in parallel, not sequence:
- 🎓 **Learn** — concepts you need to understand to build the next thing
- 🔨 **Build** — concrete deliverables that apply what you just learned

Each phase produces a working, runnable artifact. You don't just study theory and then build later — you learn and ship simultaneously.

---

## Phase 0 — Foundation (Week 1)

### 🎓 Concepts to Learn

#### 1. What is an "Agent"?

An agent is **an LLM in a loop** that can:
1. Receive a goal (a prompt)
2. Decide what action to take (call a tool, search the web, write a file)
3. Execute the action
4. Observe the result
5. Repeat until done or until it decides to stop

The key pattern is **ReAct** (Reason + Act): the model reasons about what to do, does it, reads the result, and reasons again.

```
User goal → [Think → Act → Observe] → [Think → Act → Observe] → Final answer
```

**What makes this different from a regular LLM call?**  
A regular call is one-shot: in → out. An agent is iterative: it has memory, tools, and a loop.

#### 2. Tools / Function Calling

Modern LLMs (GPT-4, Claude, Gemini) support **function calling**: you declare a list of functions (tools) with their names, descriptions, and parameter schemas. The model outputs structured JSON specifying which tool to call and with what arguments. Your code then runs the tool and feeds the result back to the model.

Example tools for a rental agent:
- `search_listings(city, max_price, bedrooms)` → returns raw listing data
- `get_walk_time(address, destination)` → calls Google Maps API
- `search_web(query)` → looks up external reviews or building info
- `classify_listing(listing, requirements)` → LLM-based screening

#### 3. The Agent Loop (Code Pattern)

```python
while True:
    response = llm.call(messages, tools=available_tools)
    
    if response.is_final_answer:
        return response.content
    
    # Model wants to call a tool
    tool_result = execute_tool(response.tool_call)
    messages.append(tool_result)  # Feed result back
```

#### 4. Prompt Engineering Basics

For agents, prompts are not just instructions — they're a **system design**. You'll learn:
- **System prompts** — define the agent's role, constraints, and output format
- **Few-shot examples** — show the model how to reason and format output
- **Chain-of-Thought (CoT)** — explicitly asking the model to think step-by-step
- **Structured output** — asking the model to return JSON rather than prose

#### 5. Python & API Setup

You'll need:
- Python 3.11+
- `openai` or `anthropic` SDK (both support function calling)
- `dotenv` for managing API keys
- `requests` / `httpx` for web calls

### 🔨 Phase 0 Deliverables

| # | Deliverable | What it proves |
|---|---|---|
| P0-1 | Hello-World LLM call (plain chat completion) | API keys work, understand the message format |
| P0-2 | Single-tool agent: ask LLM to call `get_weather(city)`, execute it, send result back | Understand the tool-call loop |
| P0-3 | `requirements.md` — your personal rental requirement spec | Defines your target city and filters |

**Time estimate:** 3–5 days of a few hours each.

---

## Phase 1 — Data Collection Layer (Week 2)

### 🎓 Concepts to Learn

#### 1. Web Scraping vs. APIs

Most rental platforms (Zillow, Apartments.com, Craigslist, Realtor.ca, Kijiji) don't offer free public APIs. You have two options:

**Option A — Scraping (BeautifulSoup + Playwright/Selenium)**
- Parse the HTML of listing pages
- Works for most sites; requires maintenance as HTML changes
- Use `BeautifulSoup4` for static pages, `Playwright` for JavaScript-rendered ones

**Option B — Third-Party APIs**
- [ScraperAPI](https://www.scraperapi.com/), [Bright Data](https://brightdata.com/), [Apify](https://apify.com/) offer pre-built scraping services
- RapidAPI hosts Zillow/Apartments.com wrappers
- Easier to start, but costs money at scale

**Recommendation:** Start with Craigslist (static HTML, scraping-friendly) + Zillow via RapidAPI. This gives you working data fast without fighting anti-bot defenses.

#### 2. Data Normalization

Different sources return listings in wildly different formats. You need a **canonical listing schema** so the rest of your pipeline is source-agnostic:

```python
@dataclass
class Listing:
    id: str
    title: str
    price: int          # CAD/month
    bedrooms: int
    address: str
    city: str
    url: str
    description: str
    source: str         # "craigslist", "zillow", etc.
    scraped_at: datetime
    raw: dict           # Original data, never throw away
```

#### 3. Deduplication

The same listing often appears on multiple platforms. You need to deduplicate before passing listings to the LLM (to save token cost and avoid confusing the agent):
- Exact-match on address
- Fuzzy-match on price + bedroom + location (for listings with vague addresses)

#### 4. Storage — Flat Files vs. Database

For learning, use **SQLite** (via `sqlite3` or the `dataset` library). It's a single file, requires no server, and is fast enough for thousands of listings. Later you can switch to Postgres.

### 🔨 Phase 1 Deliverables

| # | Deliverable | What it proves |
|---|---|---|
| P1-1 | `scraper.py` — Craigslist scraper for your target city | Real listing data flowing in |
| P1-2 | `schema.py` — Canonical `Listing` dataclass | Normalized data layer |
| P1-3 | `storage.py` — SQLite storage with deduplication | Persistent, deduplicated listing database |
| P1-4 | Run a live scrape and store 50+ listings | End-to-end data pipeline works |

---

## Phase 2 — Requirement Parsing & Screening Engine (Week 3)

### 🎓 Concepts to Learn

#### 1. Structured Output from LLMs

Instead of asking the LLM to return freeform text, you ask it to return **structured JSON** matching a schema you define. With modern APIs:

```python
from pydantic import BaseModel

class Requirements(BaseModel):
    max_price: int
    bedrooms: int
    location: str
    hard_constraints: list[str]
    veto_conditions: list[str]
    preferences: list[str]

# OpenAI structured output
response = client.beta.chat.completions.parse(
    model="gpt-4o",
    messages=[...],
    response_format=Requirements,
)
requirements = response.choices[0].message.parsed
```

**Why this matters:** You never want to write regex to parse LLM output. If you define the schema, the model guarantees adherence.

#### 2. Pydantic for Data Validation

[Pydantic](https://docs.pydantic.dev/) is a Python library for defining data schemas with types and validation rules. It's the standard way to handle structured LLM output in 2025/2026.

```python
class ScreeningResult(BaseModel):
    listing_id: str
    tier: Literal["strong_match", "needs_confirmation", "rejected"]
    rejection_reasons: list[str]
    confirmation_items: list[str]
    confidence: float
    evidence: list[str]
```

#### 3. Multi-Stage Filtering (Cheap → Expensive)

The key performance insight: **don't run the LLM on every listing**. Filter in stages from cheapest to most expensive:

1. **Hard filter (no LLM, instant):** Price > max_price? Out. Bedrooms ≠ required? Out. This eliminates 60-80%.
2. **Pre-screen (cheap LLM call):** Send title + brief description to a fast model (GPT-4o-mini). Does it pass veto conditions?
3. **Deep review (expensive LLM call):** Full description + external research for promising candidates.

This is called a **"funnel"** architecture, and it's how the reference project gets from 170 listings → 123 → 29.

#### 4. Prompt Templates with Variables

Use Python's f-strings or `jinja2` to build prompts with injected data:

```python
def build_screening_prompt(listing: Listing, requirements: Requirements) -> str:
    return f"""
You are a rental screening assistant. Evaluate the following listing against the requirements.

REQUIREMENTS:
- Max price: {requirements.max_price} CAD/month
- Bedrooms: {requirements.bedrooms}
- Veto conditions: {', '.join(requirements.veto_conditions)}

LISTING:
Title: {listing.title}
Price: {listing.price}
Description: {listing.description}

Return JSON matching the ScreeningResult schema.
"""
```

### 🔨 Phase 2 Deliverables

| # | Deliverable | What it proves |
|---|---|---|
| P2-1 | `requirements_parser.py` — Takes natural language input, returns `Requirements` Pydantic model | LLM-powered structured output |
| P2-2 | `screener.py` — Hard filter (no LLM) + pre-screen (cheap LLM) | Funnel architecture |
| P2-3 | `prompt_templates.py` — All prompts as versioned, tested templates | Good prompt engineering hygiene |
| P2-4 | Run pipeline end-to-end: input requirement → filtered list of candidates | Working screening engine |

---

## Phase 3 — External Verification & Tool-Use Agent (Week 4–5)

### 🎓 Concepts to Learn

#### 1. Tool-Use Agent (the Real Agent)

This is the heart of the project. You're building an agent that, for each promising candidate listing, autonomously:
1. Computes walking distance to the target transit station
2. Searches the web for building reputation, complaints, and reviews
3. Synthesizes evidence and produces a structured verdict

The agent decides **which tools to call and in what order** based on what it finds. This is not scripted — the LLM drives the logic.

#### 2. Tool Design Best Practices

Good tools are:
- **Narrow** — one job, one return type. Don't build a "do research" tool.
- **Idempotent** — calling the same tool twice with the same args returns the same result
- **Documented** — the LLM reads your tool description to decide whether to use it

```python
tools = [
    {
        "name": "get_walking_distance",
        "description": "Get the walking distance in minutes between two addresses using Google Maps. Use this to verify whether a listing is within the required walking distance to transit.",
        "parameters": {
            "type": "object",
            "properties": {
                "origin": {"type": "string", "description": "The listing address"},
                "destination": {"type": "string", "description": "The transit station address"}
            },
            "required": ["origin", "destination"]
        }
    },
    ...
]
```

#### 3. APIs You'll Integrate

| Tool | API | Free tier |
|---|---|---|
| Walking distance | Google Maps Distance Matrix API | $200 free/month credit |
| Web search | Tavily API or SerpAPI | Free tier available |
| Building lookup | OpenStreetMap Nominatim (geocoding) | Free |
| Noise level | OSM-based heuristics or manual | Free |

#### 4. Evidence Logging & Source Tracing

**Every claim in the final report must have a source.** This is what makes the output trustworthy vs. a black box.

```python
@dataclass
class Evidence:
    claim: str
    source: str      # URL or API name
    retrieved_at: datetime
    confidence: Literal["confirmed", "likely", "uncertain"]
```

#### 5. Agent Memory — Managing Context Window

LLM context windows are finite (and expensive). For a multi-tool research session on a single listing, you need to:
- Pass only relevant evidence to each tool call, not the entire history
- Summarize intermediate findings before passing to the next stage
- Store detailed logs in files/DB, only pass digests to the LLM

#### 6. Error Handling & Graceful Degradation

Agents fail in interesting ways:
- Tool call returns 404 or rate-limit error → retry or mark as "evidence unavailable"
- LLM produces malformed JSON → retry with explicit schema reminder
- Address is too vague to geocode → mark as "needs confirmation"

Your agent must never crash — it must produce a verdict even with incomplete information.

### 🔨 Phase 3 Deliverables

| # | Deliverable | What it proves |
|---|---|---|
| P3-1 | `tools/maps.py` — Walking distance tool wrapping Google Maps API | Real external API integration |
| P3-2 | `tools/web_search.py` — Web search tool for building reputation | Agent-driven web research |
| P3-3 | `agent.py` — Full research agent with tool loop | The core agent architecture |
| P3-4 | `evidence.py` — Evidence storage and citation model | Traceable, auditable output |
| P3-5 | Run agent on 5 real listings, examine evidence and verdicts | Full pipeline integration test |

---

## Phase 4 — Output, Reporting & Playbook (Week 5–6)

### 🎓 Concepts to Learn

#### 1. Tier Classification (Structured Decision Making)

The reference project uses a 3-tier system:
- **Strong match** — all hard constraints met with evidence
- **Qualified but needs confirmation** — passes most checks, but some data is missing
- **Rejected** — fails one or more hard constraints

Your classification prompt should ask the LLM to act as a "decision auditor" — not to recommend, but to classify with explicit reasons. This prevents the LLM from being overly optimistic.

#### 2. The Playbook Pattern

A **playbook** is a Markdown document containing domain knowledge that gets injected into agent prompts. It's a powerful pattern because:
- It separates domain knowledge from code
- Non-engineers can update the playbook without touching code
- The LLM uses it as reference material when screening

Your playbook might include:
- Red flags to watch for (basement suites disguised as "private entrance")
- Local market heuristics (buildings built before 2000 often have issues X, Y, Z)
- Negotiation signals (listed for 30+ days → price negotiable)
- Known landlord scam patterns

#### 3. Markdown Report Generation

The final output is a structured Markdown report (like the reference project's sample-shortlist-anonymized.md). Generate it programmatically from your Pydantic models:

```python
def generate_report(results: list[ScreeningResult], requirements: Requirements) -> str:
    # Use jinja2 template to render Markdown
    ...
```

#### 4. Uncertainty Labeling (Epistemic Humility)

A well-designed agent is honest about what it doesn't know. Every field that couldn't be verified should be labeled `[NEEDS CONFIRMATION]` rather than assumed or omitted. This is a key differentiator from naive LLM applications.

### 🔨 Phase 4 Deliverables

| # | Deliverable | What it proves |
|---|---|---|
| P4-1 | `playbook.md` — Your rental market playbook (target your city) | Domain knowledge encoded |
| P4-2 | `classifier.py` — Tier classification with explicit reasons | Decision auditing pattern |
| P4-3 | `reporter.py` — Markdown report generator | Auditable, shareable output |
| P4-4 | Full end-to-end run: requirement → shortlist report for real listings | Complete working system |

---

## Phase 5 — Polish, Differentiation & Extension (Week 7+)

### 🎓 Concepts to Learn (Choose Your Path)

This is where you **differentiate** from the reference project. Pick 1–2 of these directions:

#### Direction A — Web UI (React + FastAPI)

Turn your CLI pipeline into a web app:
- **FastAPI** backend exposes endpoints: `POST /requirements`, `GET /shortlist/{run_id}`
- **React** frontend with a conversational requirement input and a results dashboard
- Add streaming so users see listings being processed in real time (Server-Sent Events or WebSockets)

**What you'll learn:** REST API design, async Python, React state management, streaming UX

#### Direction B — Smarter Scoring Model

Replace binary tier classification with a **numeric score** combining multiple signals:
- Price efficiency score (price vs. neighborhood median)
- Transit convenience score
- Building reputation score (based on review sentiment)
- Amenity density score

**What you'll learn:** Feature engineering, simple ML scoring (even linear weights is fine), Pydantic + NumPy

#### Direction C — Memory & User Profiles

Let the agent learn user preferences over time:
- After each run, ask the user "which listing did you ultimately choose and why?"
- Store feedback in a user profile
- Use profile to weight preferences in future runs (RAG: Retrieval-Augmented Generation)

**What you'll learn:** RAG architecture, vector databases (ChromaDB), long-term memory patterns

#### Direction D — Multi-City & Comparative Analysis

Extend the agent to compare markets across cities:
- Run the same requirements against 3 cities
- Produce a cross-city comparison with affordability metrics
- Add trend analysis (is the market tightening or loosening?)

**What you'll learn:** Parallel async execution, data visualization (matplotlib/plotly), time-series basics

---

## Key Concepts Reference Card

| Concept | What it is | Where you use it |
|---|---|---|
| **Agent** | LLM in a reasoning loop with tools | Core architecture |
| **ReAct pattern** | Reason → Act → Observe loop | Phase 0 |
| **Function calling** | LLM outputs structured tool invocations | Phase 0, 3 |
| **Structured output** | LLM returns Pydantic-validated JSON | Phase 2 |
| **Prompt engineering** | System prompts, CoT, few-shot | Every phase |
| **Funnel architecture** | Cheap-to-expensive filtering stages | Phase 2 |
| **Tool design** | Narrow, documented, idempotent | Phase 3 |
| **Evidence tracing** | Every claim has a source | Phase 3, 4 |
| **Playbook pattern** | Domain knowledge as injected Markdown | Phase 4 |
| **Uncertainty labeling** | Explicit confidence markers | Phase 4 |
| **RAG** | Inject retrieved context into prompts | Phase 5C |
| **Streaming** | Real-time output from LLMs | Phase 5A |

---

## Tech Stack Decision

### Why Gemini Works Great Here

Yes — Gemini is an excellent choice for this project:
- **Gemini 2.0 Flash** — ultra-fast and cheap, perfect for bulk pre-screening (Phase 2 funnel)
- **Gemini 2.5 Pro** — deep reasoning, ideal for the research agent and law assistant (Phase 3, 5C)
- Both support **function calling** and **structured JSON output** natively via `google-genai` SDK
- You get a generous free tier on AI Studio to start without spending anything

```python
# How Gemini function calling looks (you'll learn this in Phase 0)
from google import genai
from google.genai import types

client = genai.Client(api_key="YOUR_KEY")

response = client.models.generate_content(
    model="gemini-2.0-flash",
    contents="Find 2-bed apartments near Broadway-City Hall SkyTrain",
    config=types.GenerateContentConfig(
        tools=[search_listings_tool],  # Your custom tools
        response_mime_type="application/json",
        response_schema=ScreeningResult,  # Pydantic model
    ),
)
```

### Full Stack

| Layer | Choice | Why |
|---|---|---|
| Language | Python 3.11+ | Best LLM + scraping ecosystem |
| LLM — Bulk | Gemini 2.0 Flash | Fast, cheap, great for pre-filtering 100s of listings |
| LLM — Deep | Gemini 2.5 Pro | Reasoning-level research agent + law assistant |
| SDK | `google-genai` (latest) | Official Python SDK, supports function calling + structured output |
| Scraping — Craigslist | BeautifulSoup4 + `httpx` | Craigslist Vancouver is static HTML, easy |
| Scraping — Kijiji/PadMapper | Playwright | JavaScript-rendered; Playwright handles it |
| Data validation | Pydantic v2 | Pairs perfectly with Gemini's `response_schema` |
| Storage | SQLite (via `sqlite-utils`) | Zero-config, queryable, perfect for local dev |
| Maps | Google Maps Distance Matrix API | Most accurate SkyTrain/bus walking times |
| Web search | Tavily API | Built for LLM agents, returns clean markdown |
| BC Law RAG | ChromaDB + Gemini embeddings | Vector search over BC RTA documents |
| Backend (Phase 5) | FastAPI | Async Python API server |
| Frontend (Phase 5) | React + Vite | Modern, fast web UI |
| Testing | pytest | Unit-test tools, prompts, and scrapers |

### BC Rental Data Sources

| Source | What it gives you |
|---|---|
| Craigslist Vancouver (`vancouver.craigslist.org/search/apa`) | Largest raw listing volume |
| Kijiji BC (`kijiji.ca/b-apartments-condos/british-columbia`) | Different landlord pool |
| PadMapper (`padmapper.com`) | Aggregated + map-based |
| BC Assessment (`bcassessment.ca`) | Building year, property type |
| Google Maps API | SkyTrain walking distances |
| BC Residential Tenancy Act | `gov.bc.ca/rta` — plain text, RAG-able |
| BC RTB decisions | `rtbdecisions.com` — public arbitration decisions |
| Strata documents | Building-level complaints and records |

---

## Project Structure

```
bc-rental-agent/
├── pyproject.toml
├── .env.example              # GEMINI_API_KEY, GOOGLE_MAPS_KEY, TAVILY_KEY
├── config/
│   ├── requirements.md       # Your BC rental requirement spec
│   └── bc_playbook.md        # BC market heuristics (strata fees, RTB tips, etc.)
├── src/
│   ├── models.py             # Pydantic schemas: Listing, Requirements, ScreeningResult, Evidence
│   ├── scrapers/
│   │   ├── craigslist.py     # Craigslist Vancouver scraper (BeautifulSoup)
│   │   ├── kijiji.py         # Kijiji BC scraper (Playwright)
│   │   └── normalizer.py     # Maps all sources → canonical Listing schema
│   ├── storage.py            # SQLite persistence + deduplication
│   ├── screener.py           # Hard filter + Gemini Flash pre-screen funnel
│   ├── agent.py              # Gemini 2.5 Pro research agent (tool loop)
│   ├── tools/
│   │   ├── maps.py           # Google Maps walking distance to SkyTrain
│   │   ├── web_search.py     # Tavily web research (building reviews, complaints)
│   │   └── bc_assessment.py  # BC Assessment building year lookup
│   ├── classifier.py         # Tier + score classification
│   ├── reporter.py           # Markdown + JSON report generator
│   └── law_assistant/
│       ├── ingest.py         # Download + chunk BC RTA documents
│       ├── embed.py          # Gemini embeddings → ChromaDB
│       └── qa.py             # RAG-based Q&A over BC tenancy law
├── api/
│   └── main.py               # FastAPI backend (Phase 5A)
├── web/
│   └── src/                  # React + Vite frontend (Phase 5A)
├── prompts/
│   └── templates.py          # All Gemini prompt templates (versioned)
├── data/
│   ├── rta/                  # BC Residential Tenancy Act documents
│   └── rtb_decisions/        # BC RTB arbitration decision samples
├── tests/
│   └── test_*.py
└── main.py                   # CLI entrypoint: python main.py run --city vancouver
```

---

## Timeline Summary

| Phase | Focus | Duration | Key Milestone |
|---|---|---|---|
| **0** | Gemini setup + single-tool agent | Week 1 | "Hello agent" with Gemini function calling works |
| **1** | Craigslist Vancouver + Kijiji scraper | Week 2 | 50+ real BC listings in SQLite DB |
| **2** | Requirements parsing + screening funnel | Week 3 | Natural language → filtered candidate list |
| **3** | Research agent + Google Maps + web search | Weeks 4–5 | Agent verifies SkyTrain walk time & building reputation |
| **4** | BC playbook + scoring + Markdown report | Weeks 5–6 | Full end-to-end auditable shortlist |
| **5A** | Web UI (FastAPI + React) | Week 7–8 | Beautiful dashboard with real-time research progress |
| **5B** | Smart scoring model | Week 8 | Numeric multi-dimension score per listing |
| **5C** | BC Rental Law Assistant | Week 9–10 | RAG chatbot over BC RTA — explain tenant rights in plain English |

---

## Your Phase 5 in Detail

### 5A — Web UI (FastAPI + React)

Transform your CLI pipeline into a polished web app:
- **Left panel:** Conversational requirement input ("I need a 2-bed near SkyTrain, $2,800/month, no basement")
- **Main panel:** Real-time research feed — watch the agent check each listing live (using Server-Sent Events)
- **Results panel:** Interactive shortlist with tier badges, scores, and source links
- **Map view:** Leaflet.js map showing shortlisted listings with walk-time overlays

### 5B — Smart Scoring Model

Replace 3-tier classification with a **composite numeric score (0–100)** built from:

| Dimension | Weight | How scored |
|---|---|---|
| Price efficiency | 25% | Listing price vs. neighborhood median (BC Assessment data) |
| Transit convenience | 25% | Walk time to nearest SkyTrain/bus rapid transit |
| Building reputation | 20% | Sentiment analysis on external reviews |
| Listing freshness | 10% | Days on market (longer = negotiation signal) |
| Amenity density | 10% | Gym, parking, laundry, A/C bonus points |
| Uncertainty penalty | 10% | Deducted for unverified fields |

### 5C — BC Rental Law Assistant 🏛️

This is your most unique and socially valuable feature. BC newcomers (students, immigrants) routinely get taken advantage of because they don't know their rights under the **Residential Tenancy Act (RTA)**.

**What it does:**
- Ingests the full BC RTA, regulations, RTB policy guidelines, and selected arbitration decisions
- Builds a vector database (ChromaDB) with Gemini embeddings
- Provides a chat interface where users ask in plain English:
  - *"Can my landlord raise my rent this year? By how much?"*
  - *"My landlord is keeping my damage deposit. What can I do?"*
  - *"I got an eviction notice. What are my rights?"*
- Every answer cites the specific RTA section it's drawing from
- Explains dispute resolution through BC's RTB (Residential Tenancy Branch)

**Why this is powerful:**
- Zero competing products in this space (rental sites don't do this)
- Genuinely helps vulnerable renters — newcomers, students, non-English speakers
- Strong portfolio story: "I built a tool that saved BC renters from illegal evictions"
- Directly complements the research agent — you find the listing AND protect the renter

**Key BC-specific laws to cover:**
- Annual rent increase cap (2025: 3%)
- Security deposit rules (max 1/2 month's rent)
- Entry notice requirements (24 hours written)
- Eviction notice periods by reason
- Dispute resolution via RTB online hearing

---

---

## First Steps (Do These Now)

1. **Set up your Python environment**
   ```bash
   mkdir bc-rental-agent && cd bc-rental-agent
   python3 -m venv venv && source venv/bin/activate
   pip install google-genai pydantic python-dotenv httpx beautifulsoup4 sqlite-utils
   ```

2. **Get your Gemini API key** from [aistudio.google.com](https://aistudio.google.com) — free tier is generous enough for all of Phase 0–2

3. **Create your `.env` file**
   ```bash
   GEMINI_API_KEY=your_key_here
   GOOGLE_MAPS_API_KEY=your_key_here   # Add this before Phase 3
   TAVILY_API_KEY=your_key_here        # Add this before Phase 3
   ```

4. **Say the word** — I'll generate your Phase 0 starter code immediately: a working Gemini function-calling agent in ~50 lines of Python that you can run and inspect.

> [!TIP]
> You don't need all API keys to start. Gemini key alone is enough for Phase 0 and Phase 1. Add Google Maps and Tavily when you hit Phase 3.
