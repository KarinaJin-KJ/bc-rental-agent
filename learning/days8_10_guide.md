# Days 8 to 10: Mentor Guide
### BC Rental Research Agent Sprint | July 2026

> **Your mentor's note before we dive in:** I have reviewed every file you've written across Days 1–6 — every scraper, every test, every prompt template, and every experiment. Let me give you a complete and honest assessment before we go into the final three days. This is the kind of feedback you'd get in a real code review at a big tech company, not a tutorial. Read it carefully. Then we build.

---

## Honest Assessment: What You've Done (Days 1–6)

### ✅ What You Did Well

**1. You understand the ReAct loop — genuinely.**
Your `first_tool_call.py` and `agent.py` both implement the full loop correctly. You handle the response properly, dispatch to the right tool function, and feed results back into the conversation. Many junior engineers copy-paste the loop and don't understand what `messages.append()` is doing. You do. I can tell from the comments you wrote.

**2. Your tool design is production-grade.**
`maps.py` and `web_search.py` follow the three principles: narrow, idempotent, documented. The docstrings are written *for the LLM* — they tell the model when to call the tool, when not to, and what to pass. That is a skill senior engineers often struggle to explain. You have internalized it.

**3. Your Pydantic schemas are well-architected.**
`models.py` already has `Evidence`, `DimensionScore`, and `ScreeningResult` defined. This is forward-thinking. You didn't just write what Day 2 asked for — you built the full data model for Days 6–9 as well. That is the mindset of a systems thinker, not a tutorial follower.

**4. Your tests test the right things.**
`test_normalizer.py` tests edge cases: no ID, zero price, missing title, string price. `test_screener.py` tests graceful degradation under API failure. `test_agent.py` tests the boundary cases (vague address, no address, building name only). You are testing failure modes, not just the happy path. This is what separates production engineers from notebook developers.

**5. Your Concepts Journal is excellent.**
The ELI5 / Professional Explanation / Confusion Log format shows you are processing the material at multiple levels — not just copying and pasting. The entry on `Literal` types is especially strong.

---

### ⚠️ What Needs Work (Honest, Specific Feedback)

**1. The `agent.py` diverged from the plan in one important way.**
The guide specified a JSON-output agent that returns a structured `ScreeningResult` dict. Your agent returns a Markdown report instead. Both are valid approaches — but the Markdown approach makes downstream processing (like the scoring model on Day 10) much harder. Keep Markdown for the report layer, but ensure the agent also logs its tool call results so the evidence layer can pick them up.

**2. `LEARNINGS.md` is nearly empty.**
Day 1 entries are template-only. Day 3 and Day 4 start entries are there. Day 5 and Day 6 entries are missing. The reflection practice is not optional — it is the primary learning mechanism. When an interviewer asks "Tell me about a time you handled missing data in production," the answer lives in your LEARNINGS.md entries, not your code. **Write all missing entries before Day 8.**

**3. `scraper/craigslist.py` has commented-out price cleaning — "accidental coupling".**
The price is passed as a raw string like `"$2,500"` to the normalizer, which handles it — good. But the system only works because two defensive layers are compensating for each other. Fix the scraper to output integers, and let the normalizer focus on other cleaning tasks. This pattern is called "accidental coupling" and is a common code review flag.

**4. `src/evidence.py`, `src/classifier.py`, `src/reporter.py`, and `config/bc_playbook.md` are not built yet.**
These are the Day 7 deliverables from the original sprint plan. Day 8 of this guide starts there.

---

### Where You Actually Are (Honest Accounting)

| Module | Status |
|---|---|
| Project structure, Gemini connection | ✅ Done |
| Pydantic models (all schemas) | ✅ Done |
| Requirements parser (NL → structured) | ✅ Done |
| Craigslist scraper + Playwright | ✅ Done |
| Data normalizer + SQLite storage | ✅ Done |
| Screening funnel (hard filter + Flash) | ✅ Done |
| Prompt templates (versioned) | ✅ Done |
| Research agent (ReAct loop) | ✅ Done |
| Maps tool + Tavily tool + retry | ✅ Done |
| Tests (normalizer, screener, agent) | ✅ Done |
| `evidence.py` — evidence tracing | ❌ Not built |
| `config/bc_playbook.md` — BC domain rules | ❌ Not built |
| `src/classifier.py` — tier + score | ❌ Not built |
| `src/reporter.py` — Markdown report | ❌ Not built |
| RAG law assistant (ChromaDB) | ❌ Not built |
| Web UI (FastAPI + React) | ❌ Not built |

You have 3 days left and 6 modules to build. This is achievable if you are focused.

---

## Quick Overview — Days 8 to 10

| Day | Theme | Core Deliverables |
|-----|-------|-------------------|
| **8** | Evidence Tracing + Playbook + Classifier + Full Report | `evidence.py`, `bc_playbook.md`, `classifier.py`, `reporter.py`, first full end-to-end run |
| **9** | BC Law Assistant (RAG with ChromaDB) | `law_assistant/ingest.py`, `embed.py`, `qa.py` — query BC Residential Tenancy Act |
| **10** | Smart Scoring + Web UI + Portfolio Polish | Extended `classifier.py`, FastAPI backend, React frontend, README, screen recording |

---

# DAY 8 — Evidence Tracing + Playbook + Classifier + First Full End-to-End Run

**Day Topic:** Making AI Decisions Auditable and Domain-Aware

## Why This Matters for Your Career

At every serious AI company — Google DeepMind, Anthropic, OpenAI — the most common question about an AI system is not "Is it accurate?" but "How do I know it's accurate?" Evidence tracing is your answer. The Playbook pattern (domain knowledge as a Markdown file) is one of the most practical and underappreciated patterns in production AI. When a product manager asks "Why did the system reject this listing?", your evidence log and playbook give the answer.

**Resume talking point after today:**
"Built a full evidence tracing system where every agent verdict cites a source, timestamp, and confidence label (confirmed/likely/uncertain/unavailable), with a BC-domain playbook of red flags injected into prompts to enforce local expertise. First full end-to-end pipeline run: natural language input → scrape → normalize → screen → research → classify → Markdown report."

---

## Learning Goals for Day 8

Answer these without looking at your code by end of day:

1. What is "evidence tracing" and why is it different from just logging?
2. What is the Playbook Pattern and why is domain knowledge stored as Markdown instead of hardcoded in Python?
3. What is the difference between `tier` classification (strong_match / needs_confirmation / rejected) and a 0–100 score? When would you use each?
4. What is Python's `logging` module? Why should senior engineers not use `print()` in production code?
5. What does "graceful degradation" mean? What does your system do when the Maps API returns an error?

---

## Morning Reading List (9:00am – 11:00am)

### 1. Python logging — The Professional Standard
URL: https://docs.python.org/3/howto/logging.html (Basic Tutorial section only)
Time: 20 minutes

The key insight: `print()` has no concept of severity, destination, or filtering.
`logging.info()`, `logging.warning()`, and `logging.error()` let you silence debug
output in production, write to files, and monitor systems at scale.

```python
# ❌ Amateur
print("Saved listing cl_123")

# ✅ Professional
import logging
logger = logging.getLogger(__name__)
logger.info("Saved listing %s", "cl_123")
```

### 2. Jinja2 Templates — The Report Generator
URL: https://jinja.palletsprojects.com/en/stable/templates/
Time: 15 minutes — Template Designer section, first 3 concepts only

```bash
pip install jinja2
```

### 3. Read Andrej Karpathy's "Software 2.0"
URL: https://karpathy.medium.com/software-2-0-a64152b37c35
Time: 20 minutes

This is the most important essay in AI engineering. It explains why auditable,
evidence-traced outputs are essential when neural networks make decisions.
Reference this in interviews: "Karpathy's Software 2.0 influenced my decision to
build evidence tracing — you can't inspect neural weights, so you inspect evidence instead."

### 4. Write in Concepts_Journal.md Before Building
- What is the difference between a crash and graceful degradation?
- Why does every AI claim need a source and confidence level?
- What does it mean to "inject domain knowledge" into a prompt?

---

## Afternoon Build Session (11:00am – 3:00pm)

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
    """Creates an Evidence object from a Maps tool result."""
    status = tool_result.get("status")
    walk_minutes = tool_result.get("walk_minutes")

    if status == "ok" and walk_minutes is not None:
        within = walk_minutes <= walk_limit
        return Evidence(
            claim=f"Walk time to target SkyTrain is {walk_minutes} min "
                  f"({'within' if within else 'exceeds'} the {walk_limit}-min limit)",
            source="Google Maps Distance Matrix API",
            confidence="confirmed",
        )
    elif status == "address_too_vague":
        return Evidence(
            claim=f"Walking distance unavailable — address too vague to geocode: {listing_id}",
            source="Google Maps Distance Matrix API",
            confidence="unavailable",
        )
    else:
        detail = tool_result.get("message", "Unknown error")
        return Evidence(
            claim=f"Walking distance lookup failed: {detail}",
            source="Google Maps Distance Matrix API",
            confidence="unavailable",
        )


def create_reputation_evidence(listing_id: str, tool_result: str) -> Evidence:
    """
    Creates an Evidence object from a Tavily web search result.
    Note: our web_search tool returns a string summary, not a dict.
    """
    if not tool_result or "failed" in tool_result.lower() or "no reputation" in tool_result.lower():
        return Evidence(
            claim="No reputation information found — building may be new or unlisted.",
            source="Tavily Search API",
            confidence="uncertain",
        )
    return Evidence(
        claim=f"Building reputation: {tool_result[:300]}",
        source="Tavily Search API",
        confidence="likely",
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
        "evidence": [e.model_dump(mode="json") for e in evidence_list],
    }

    with open(log_file, "w") as f:
        json.dump(data, f, indent=2, default=str)

    logger.info("Evidence log saved: %s", log_file)
    return log_file


def load_evidence_log(listing_id: str, run_id: str = "latest") -> list[Evidence]:
    """Loads evidence log for a listing. Returns empty list if not found."""
    safe_id = listing_id.replace("/", "_").replace(":", "_")
    log_file = Path(f"data/evidence/{run_id}/{safe_id}.json")

    if not log_file.exists():
        logger.warning("No evidence log found for %s", listing_id)
        return []

    with open(log_file, "r") as f:
        data = json.load(f)

    return [Evidence(**e) for e in data.get("evidence", [])]
```

---

### Hour 2: Create `config/bc_playbook.md`

Domain knowledge stored as Markdown — not hardcoded in Python. This is the Playbook Pattern. Non-engineers can update it, you can version it with git, and you inject it directly into prompts.

```markdown
# BC Rental Playbook — Heuristics and Red Flags
*Version 1.0 | Updated July 2026*

## Basement Suite Red Flags
- "Basement suite", "garden suite", "below-grade" — immediate veto if user specified no basement
- "Split-level" — sometimes euphemism for basement
- Price under $1,600/month for a 2BR in Vancouver almost certainly indicates a basement suite

## Strata Fee Signals
- Strata fees in Metro Vancouver average $400–800/month for a 2BR (NOT included in rent)
- "No strata" or "freehold" — positive signal, lower total monthly cost
- "Strata includes heat, hot water, and parking" — adjust effective price comparison

## YVR Aircraft Noise Zones
- Richmond (all): HIGH noise exposure — flag for noise-sensitive users
- South Vancouver below 49th Ave: MEDIUM-HIGH
- Marpole: MEDIUM
- Burnaby south of Lougheed: LOW-MEDIUM

## RTB (Residential Tenancy Branch) Red Flags
If web search mentions:
- "RTB hearing", "dispute resolution" — strong red flag
- "Illegal rent increase" — immediate red flag
- "Eviction dispute" — flag for review

## Craigslist-Specific Scam Patterns
- Price 30%+ below neighbourhood median — likely scam or bait-and-switch
- "First and last month" demanded before showing — suspicious
- Photos are professional renders, not real photos — suspicious

## Walk Score Proxies (when Maps API unavailable)
- "Downtown" / "Yaletown" — assume 5-10 min walk to SkyTrain
- "Kitsilano" / "Point Grey" — assume 15-25 min walk
- "East Van" / "Commercial Drive" — assume 8-15 min walk
All proxy estimates: confidence = "uncertain"

## Price Efficiency Benchmarks (Metro Vancouver, 2026)
- 2BR downtown: $3,000–$3,800 = fair
- 2BR East Van: $2,400–$3,000 = fair
- 2BR Burnaby: $2,200–$2,800 = fair
- 2BR Surrey: $1,800–$2,400 = fair
- 20%+ above range: "above market"
- 25%+ below range: "investigate — price anomaly"
```

---

### Hour 3: Create `src/classifier.py`

```python
"""
File: src/classifier.py
Purpose: Classify listings into tiers with explicit per-constraint reasoning.
         Uses BC Playbook domain knowledge injected into the prompt.

Design principle: Don't ask the LLM to "recommend."
Ask it to "classify with explicit reasons per hard constraint."
Auditable AI outputs > confident guesses.
"""

import os
import logging
from pathlib import Path
from google import genai
from google.genai import types
from src.models import ScreeningResult, Evidence, DimensionScore

logger = logging.getLogger(__name__)

PLAYBOOK_PATH = Path("config/bc_playbook.md")
_PLAYBOOK_TEXT = PLAYBOOK_PATH.read_text() if PLAYBOOK_PATH.exists() else "No playbook loaded."


CLASSIFIER_SYSTEM = """
You are an expert BC rental analyst. Classify a rental listing into one of three tiers
with explicit reasoning for each decision.

TIERS:
- strong_match: Meets all hard constraints, no red flags, genuinely promising
- needs_confirmation: Meets most constraints but has 1-2 items needing verification
- rejected: Violates a hard constraint or has disqualifying red flags

RULES:
1. NEVER classify as strong_match if any hard constraint is violated.
2. For every rejection_reason, cite the specific evidence or playbook rule.
3. If data is missing, use needs_confirmation — never assume or fabricate.
4. Use the BC Playbook knowledge provided to inform red flag detection.

Return ONLY valid JSON matching the ScreeningResult schema. No extra text.
"""


def classify_listing(
    listing: dict,
    research_report: str,
    requirements,
    evidence_list: list[Evidence],
) -> ScreeningResult:
    """
    Classifies a listing into strong_match / needs_confirmation / rejected.

    Args:
        listing: Raw listing dict from the database
        research_report: The Markdown report from the research agent
        requirements: Requirements Pydantic object
        evidence_list: List of Evidence objects from the evidence log

    Returns:
        ScreeningResult Pydantic object with tier, reasons, and evidence
    """
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    listing_id = listing.get("id", "unknown")

    evidence_text = "\n".join(
        f"- [{e.confidence.upper()}] {e.claim} (Source: {e.source})"
        for e in evidence_list
    ) or "No evidence collected."

    user_message = f"""
BC PLAYBOOK (domain rules):
{_PLAYBOOK_TEXT}

LISTING TO CLASSIFY:
ID: {listing_id}
Title: {listing.get('title', 'Unknown')}
Price: ${listing.get('price', 0)}/month
Address: {listing.get('address', 'Unknown')}

USER REQUIREMENTS:
- Max price: ${requirements.max_price}
- Bedrooms: {requirements.bedrooms}
- Target station: {requirements.target_station}
- Max walk: {requirements.max_walk_minutes} minutes
- Hard constraints: {', '.join(requirements.hard_constraints) or 'None'}
- Veto conditions: {', '.join(requirements.veto_conditions) or 'None'}

RESEARCH FINDINGS:
{research_report}

EVIDENCE COLLECTED:
{evidence_text}

Return JSON only. Tier must be one of: strong_match, needs_confirmation, rejected.
"""

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            config=types.GenerateContentConfig(
                system_instruction=CLASSIFIER_SYSTEM,
                response_mime_type="application/json",
                response_schema=ScreeningResult,
                temperature=0.0,  # Deterministic — auditable AI requires consistency
            ),
            contents=user_message,
        )
        if response.text:
            result = ScreeningResult.model_validate_json(response.text)
            result.evidence = evidence_list
            return result
    except Exception as e:
        logger.error("Classifier failed for %s: %s", listing_id, e)

    return ScreeningResult(
        listing_id=listing_id,
        tier="needs_confirmation",
        rejection_reasons=[],
        confirmation_items=["Classifier failed — manual review required"],
        evidence=evidence_list,
        agent_notes="Automatic classification unavailable. Classifier error.",
    )
```

---

### Hour 4: Create `src/reporter.py` + First Full End-to-End Run

```python
"""
File: src/reporter.py
Purpose: Generates Markdown reports for each pipeline run.
         Uses Jinja2 templates for clean separation of data and presentation.
"""

from datetime import datetime
from pathlib import Path
from jinja2 import Environment, BaseLoader
from src.models import Requirements

REPORT_TEMPLATE = """
# BC Rental Research Report
Generated: {{ generated_at }}

---

## User Requirements
- Budget: up to ${{ requirements.max_price }}/month
- Bedrooms: {{ requirements.bedrooms }}
- Target station: {{ requirements.target_station }} (max {{ requirements.max_walk_minutes }} min walk)
{% if requirements.veto_conditions %}- Vetoes: {{ requirements.veto_conditions | join(', ') }}{% endif %}

---

{% for result in results %}
## Listing {{ loop.index }}: {{ result.listing.get('title', 'Unknown') }}
**URL:** {{ result.listing.get('url', 'N/A') }}
**Price:** ${{ result.listing.get('price', 0) }}/month
**Tier:** {{ result.screening.tier | upper }}

### Evidence
{% for e in result.screening.evidence -%}
- [{{ e.confidence | upper }}] {{ e.claim }}
  *(Source: {{ e.source }})*
{% endfor %}
{% if result.screening.rejection_reasons %}
### Rejection Reasons
{% for r in result.screening.rejection_reasons %}- {{ r }}
{% endfor %}
{% endif %}
{% if result.screening.confirmation_items %}
### Items Needing Confirmation
{% for c in result.screening.confirmation_items %}- {{ c }}
{% endfor %}
{% endif %}
### Agent Notes
{{ result.screening.agent_notes }}

---
{% endfor %}
*Generated by BC Rental Research Agent | Gemini 2.5 | July 2026*
"""


def generate_report(
    results: list[dict],
    requirements: Requirements,
    output_path: str = "reports/run_latest.md",
) -> str:
    """
    Generates a Markdown report for a full pipeline run.

    Args:
        results: List of dicts with keys 'listing' (dict) and 'screening' (ScreeningResult)
        requirements: The user's Requirements object
        output_path: Where to write the report

    Returns:
        The rendered Markdown string
    """
    env = Environment(loader=BaseLoader())
    template = env.from_string(REPORT_TEMPLATE)

    rendered = template.render(
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        requirements=requirements,
        results=results,
    )

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        f.write(rendered)

    print(f"  Report written to: {output_path}")
    return rendered
```

**Add to `main.py` after the research agent section:**

```python
# Add logging near the top of main.py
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

# After the research agent step, add:
from src.classifier import classify_listing
from src.reporter import generate_report

print("\nRunning classifier and generating report...")
results_for_report = []

for candidate in candidates[:3]:  # Top 3 candidates only
    report_text = run_research_agent(candidate)
    screening = classify_listing(candidate, report_text, reqs, [])
    results_for_report.append({"listing": candidate, "screening": screening})
    print(f"  [{screening.tier}] {candidate.get('title', '')[:50]}")

generate_report(results_for_report, reqs, output_path="reports/run_001.md")
print("\n✅ Full pipeline complete! Check reports/run_001.md")
```

---

## Evening Integration (3:30pm – 5:30pm)

1. Run full pipeline: `python main.py`
2. Open `reports/run_001.md` — read it carefully. Are classifications correct? Any wrong rejections?
3. Add 3 new entries to `config/bc_playbook.md` based on what you observed
4. Verify `data/agent.log` was created

Write in LEARNINGS.md:
- What is the Playbook Pattern? Why is domain knowledge stored as Markdown?
- Why does the classifier use `temperature=0.0`? What would happen with `temperature=1.0`?
- What is one classifier decision that surprised you? Was it right or wrong? Why?

---

## Day 8 Success Criteria

### Code Deliverables
- [ ] `src/evidence.py` — all 4 functions implemented
- [ ] `config/bc_playbook.md` — at least 5 domain rules
- [ ] `src/classifier.py` — `classify_listing()` using BC Playbook + Gemini Flash
- [ ] `src/reporter.py` — `generate_report()` using Jinja2 template
- [ ] `main.py` — full pipeline runs end-to-end
- [ ] `reports/run_001.md` — exists with real listings and real verdicts
- [ ] `data/agent.log` — exists with INFO-level logging

### Concept Verification (Self-Test — No Peeking)
- [ ] Explain the Playbook Pattern in 30 seconds to a non-engineer
- [ ] Give a concrete example of each confidence level from your own project
- [ ] Why does the classifier produce `rejection_reasons` instead of just yes/no?
- [ ] What would happen with `temperature=1.5` in the classifier?
- [ ] Write Jinja2 `{% for %}` loop syntax and `{{ variable }}` from memory

### LEARNINGS.md
- [ ] Day 8 entry written
- [ ] Missing Day 5 and Day 6 entries written (past due)

---

# DAY 9 — BC Law Assistant: Retrieval-Augmented Generation (RAG)

**Day Topic:** RAG: How to Teach an LLM What It Doesn't Know

## Why This Matters for Your Career

RAG is the #1 most-asked-about technique in AI engineering interviews in 2026. The ability to build a RAG pipeline from scratch — without LangChain — is a high-signal differentiator. Most candidates describe RAG as a concept. You will be able to build one.

More importantly: no competing rental agent has a law assistant. The BC RTA is 100+ pages. Your project gives users legal context they can't get anywhere else.

**Resume talking point after today:**
"Built a RAG pipeline over the BC Residential Tenancy Act: chunked by section, embedded with Gemini text-embedding-004, stored in ChromaDB, retrieved top-3 chunks at query time with cosine similarity, and cited section numbers in every answer. No LangChain used — implemented from primitives."

---

## Learning Goals for Day 9

Answer these without looking at code by end of day:

1. What is RAG and when do you use it instead of fine-tuning?
2. What is a "chunk" and why does chunking strategy matter?
3. What is an embedding? What does "similar vectors" mean?
4. How does ChromaDB store and retrieve embeddings? What is cosine similarity?
5. Why does every RAG answer need to cite a source?

---

## Morning Reading List (9:00am – 11:00am)

### 1. RAG vs. Fine-Tuning vs. In-Context Learning
Time: 15 minutes (think first, then verify)

Write your own hypothesis in Concepts_Journal.md first:
- **Fine-tuning:** Bake new knowledge into model weights permanently. Like training an employee.
- **RAG:** Retrieve relevant docs at query time, inject into context. Like giving an employee a manual.
- **In-context learning:** Put knowledge directly in the system prompt. Doesn't scale (BC RTA = 100+ pages).

Why RAG is right for BC RTA:
1. Document is too long for one context window
2. We need section-level citations
3. Legislation changes — RAG is updateable, fine-tuning is not
4. Fine-tuning for a 100-page document is overkill

### 2. Gemini Embeddings Documentation
URL: https://ai.google.dev/gemini-api/docs/embeddings
Time: 20 minutes

Focus on:
- `text-embedding-004`: produces a 768-dimensional vector for any text
- `task_type`: use `RETRIEVAL_DOCUMENT` for chunks, `RETRIEVAL_QUERY` for user questions
- Wrong `task_type` degrades retrieval quality significantly — this is a common mistake

### 3. ChromaDB Getting Started
URL: https://docs.trychroma.com/getting-started
Time: 20 minutes

Key methods:
- `client.create_collection(name)` — create a collection (like a DB table)
- `collection.add(documents, embeddings, metadatas, ids)` — store chunks
- `collection.query(query_embeddings, n_results)` — retrieve top-N similar chunks

```bash
pip install chromadb httpx
```

### 4. Scan BC Residential Tenancy Act Table of Contents
URL: https://www.bclaws.gov.bc.ca/civix/document/id/complete/statreg/02078_01
Time: 10 minutes — section numbers and headings only

Key sections:
- Sections 18-28: Rent and rent increases
- Sections 26-30: Security deposits
- Section 36: Entry by landlord
- Section 45: Landlord maintenance obligations
- Sections 52-55: Ending a tenancy / notice periods
- Sections 56-65: RTB dispute resolution

---

## Afternoon Build Session (11:00am – 3:00pm)

### Setup
```bash
mkdir -p src/law_assistant
touch src/law_assistant/__init__.py
```

---

### Hour 1: Create `src/law_assistant/ingest.py`

```python
"""
File: src/law_assistant/ingest.py
Purpose: Downloads the BC Residential Tenancy Act and splits it into
         section-level chunks for embedding.

Chunking strategy: By section number.
Why sections? Because a user asking "How much notice does a landlord need?"
needs Section 52 specifically — not a 500-word window of random text.
Section-level chunks = precise, citable answers.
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
    try:
        response = httpx.get(BC_RTA_URL, timeout=30, follow_redirects=True)
        if response.status_code == 200:
            text = re.sub(r'<[^>]+>', ' ', response.text)
            text = re.sub(r'\s+', ' ', text).strip()
            return text
    except Exception as e:
        print(f"  WARNING: Could not fetch BC RTA online ({e}). Using fallback.")
    return BC_RTA_FALLBACK


def chunk_by_section(text: str) -> list[dict]:
    """
    Splits BC RTA text into chunks by section number.
    Each chunk has: id, section_number, text, metadata (URL + section ref).
    """
    section_pattern = re.compile(r'Section\s+(\d+)\s*[—\-–]?\s*([^\n.]+)?', re.IGNORECASE)
    chunks = []
    matches = list(section_pattern.finditer(text))

    for i, match in enumerate(matches):
        section_num = match.group(1)
        section_title = (match.group(2) or "").strip()
        start = match.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        section_text = text[start:end].strip()

        if len(section_text) < 50:
            continue

        chunks.append({
            "id": f"section_{section_num}",
            "section_number": section_num,
            "section_title": section_title,
            "text": section_text[:2000],  # Cap at 2000 chars per chunk
            "metadata": {
                "source": "BC Residential Tenancy Act",
                "url": f"https://www.bclaws.gov.bc.ca/civix/document/id/complete/statreg/02078_01#section{section_num}",
                "section": section_num,
            }
        })

    print(f"  Chunked {len(chunks)} sections from BC RTA")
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
```

---

### Hour 2: Create `src/law_assistant/embed.py`

```python
"""
File: src/law_assistant/embed.py
Purpose: Embeds BC RTA chunks using Gemini text-embedding-004
         and stores them in ChromaDB for semantic similarity search.

CRITICAL: task_type matters.
- RETRIEVAL_DOCUMENT: use when embedding chunks (stored in DB)
- RETRIEVAL_QUERY: use when embedding the user's question (at query time)
Using the wrong task_type degrades retrieval quality significantly.
"""

import os
import chromadb
from google import genai
from src.law_assistant.ingest import load_or_create_chunks

CHROMA_DIR = "data/chroma_bc_rta"
COLLECTION_NAME = "bc_rta_sections"


def get_chroma_collection() -> chromadb.Collection:
    """Returns (or creates) the ChromaDB collection for BC RTA sections."""
    chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)
    return chroma_client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},  # cosine similarity is standard for text
    )


def embed_texts(texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT") -> list[list[float]]:
    """
    Embeds a list of texts using Gemini text-embedding-004.
    Returns a list of 768-dimensional vectors (one per text).
    """
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    embeddings = []

    for i in range(0, len(texts), 100):  # Batch limit of 100
        batch = texts[i:i + 100]
        response = client.models.embed_content(
            model="models/text-embedding-004",
            contents=batch,
            config={"task_type": task_type},
        )
        for emb in response.embeddings:
            embeddings.append(emb.values)

    return embeddings


def ingest_to_chromadb(force_reload: bool = False) -> chromadb.Collection:
    """
    Loads BC RTA chunks, embeds them, and stores in ChromaDB.
    Skips if collection already has data (use force_reload=True to re-embed).
    """
    collection = get_chroma_collection()

    if collection.count() > 0 and not force_reload:
        print(f"  ChromaDB already has {collection.count()} chunks. Skipping ingestion.")
        return collection

    chunks = load_or_create_chunks()
    print(f"  Embedding {len(chunks)} chunks with Gemini text-embedding-004...")

    texts = [c["text"] for c in chunks]
    ids = [c["id"] for c in chunks]
    metadatas = [c["metadata"] for c in chunks]
    embeddings = embed_texts(texts, task_type="RETRIEVAL_DOCUMENT")

    if collection.count() > 0:
        collection.delete(ids=collection.get()["ids"])

    collection.add(
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas,
        ids=ids,
    )

    print(f"  Stored {len(chunks)} chunks in ChromaDB at {CHROMA_DIR}")
    return collection
```

---

### Hour 3–4: Create `src/law_assistant/qa.py`

```python
"""
File: src/law_assistant/qa.py
Purpose: RAG-powered Q&A over the BC Residential Tenancy Act.
         Every answer cites the exact section number it came from.

The RAG loop:
1. Embed the user's question (task_type: RETRIEVAL_QUERY)
2. Find top-3 most similar chunks in ChromaDB (cosine similarity)
3. Inject chunks + section numbers into the prompt
4. Generate answer that MUST cite section numbers

Rule: If answer cannot be grounded in retrieved chunks, say so explicitly.
We NEVER hallucinate legal answers.
"""

import os
from google import genai
from google.genai import types
from src.law_assistant.embed import embed_texts, get_chroma_collection, ingest_to_chromadb


LAW_ASSISTANT_SYSTEM = """
You are a BC Residential Tenancy Act expert assistant for renters in British Columbia.

RULES:
1. ONLY use information from the provided RTA sections. Do NOT use general knowledge.
2. ALWAYS cite the specific section number (e.g., "Section 18") in your answer.
3. If not covered by the provided sections, say:
   "This specific question is not covered by the BC RTA sections I have access to.
   For authoritative answers, visit: https://www2.gov.bc.ca/gov/content/housing-tenancy"
4. Use plain language — your users may not know legal terminology.
5. Clarify that you provide information, not legal advice.
"""


def answer_rta_question(question: str, n_chunks: int = 3) -> dict:
    """
    Answers a BC RTA question using RAG.

    Returns:
        dict with 'answer', 'citations' (list of section refs), 'chunks_used'
    """
    print(f"\n  RAG query: '{question[:60]}...'")

    collection = get_chroma_collection()
    if collection.count() == 0:
        print("  Ingesting BC RTA into ChromaDB first...")
        ingest_to_chromadb()
        collection = get_chroma_collection()

    # Embed with RETRIEVAL_QUERY (not RETRIEVAL_DOCUMENT — critical difference!)
    query_embedding = embed_texts([question], task_type="RETRIEVAL_QUERY")[0]

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(n_chunks, collection.count()),
        include=["documents", "metadatas", "distances"],
    )

    retrieved_chunks = [
        {
            "text": doc,
            "section": meta.get("section", "?"),
            "url": meta.get("url", ""),
            "similarity": round(1 - dist, 3),  # Convert distance to similarity
        }
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        )
    ]

    top_sim = retrieved_chunks[0]["similarity"] if retrieved_chunks else "N/A"
    print(f"  Retrieved {len(retrieved_chunks)} chunks (top similarity: {top_sim})")

    context = "\n\n".join(
        f"--- Section {c['section']} ---\n{c['text']}\n(URL: {c['url']})"
        for c in retrieved_chunks
    )

    user_message = f"""
RETRIEVED BC RTA SECTIONS (use ONLY these to answer):
{context}

USER QUESTION:
{question}

Answer based only on the retrieved sections above. Cite section numbers.
"""

    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        config=types.GenerateContentConfig(
            system_instruction=LAW_ASSISTANT_SYSTEM,
            temperature=0.1,  # Near-deterministic for legal content
        ),
        contents=user_message,
    )

    return {
        "answer": response.text or "Unable to generate answer.",
        "citations": [f"Section {c['section']}" for c in retrieved_chunks],
        "chunks_used": retrieved_chunks,
    }
```

**Add `--law-query` flag to `main.py`:**

```python
# At the END of main(), add:
import sys
if "--law-query" in sys.argv:
    idx = sys.argv.index("--law-query")
    if idx + 1 < len(sys.argv):
        question = sys.argv[idx + 1]
        print(f"\n\n📚 BC RTA Law Query: '{question}'")
        from src.law_assistant.qa import answer_rta_question
        result = answer_rta_question(question)
        print(f"\n{result['answer']}")
        print(f"\nSources cited: {', '.join(result['citations'])}")
```

Test with 5 newcomer questions:
```bash
python main.py --law-query "How much notice does a landlord need to give before raising rent?"
python main.py --law-query "Can my landlord enter my apartment without telling me?"
python main.py --law-query "What is the maximum security deposit a landlord can charge?"
python main.py --law-query "How much notice do I need to give to move out?"
python main.py --law-query "What happens if a landlord raises rent illegally?"
```

**Every answer must cite a section number. If it doesn't, the retrieval failed — investigate why.**

---

## Evening Integration (3:30pm – 5:30pm)

1. Run the ingest pipeline manually:
```bash
python -c "
from dotenv import load_dotenv; load_dotenv()
from src.law_assistant.embed import ingest_to_chromadb
collection = ingest_to_chromadb()
print(f'Collection has {collection.count()} chunks')
"
```

2. Verify ChromaDB exists:
```bash
ls -la data/chroma_bc_rta/
ls -la data/bc_rta_chunks.json
```

3. Write in LEARNINGS.md — Day 9:
   - "What is the difference between RAG and fine-tuning? When would you choose each?"
   - "What is `task_type` in Gemini embeddings? What happens if you use the wrong one?"
   - "What is cosine similarity? Why is it better than Euclidean distance for text?"
   - "One RAG answer that surprised me — was it correct? Why?"

4. Add to Concepts_Journal.md:
   - **Concept: RAG (Retrieval-Augmented Generation)**
     - ELI5: Giving the AI a book to look things up in, rather than asking it to memorize everything.
     - Professional: Include embeddings, vector DB, chunking, cosine similarity, task_type.

---

## Day 9 Success Criteria

### Code Deliverables
- [ ] `src/law_assistant/__init__.py` — empty
- [ ] `src/law_assistant/ingest.py` — `load_or_create_chunks()` with section-level chunks + metadata
- [ ] `src/law_assistant/embed.py` — `ingest_to_chromadb()` embeds with Gemini, stores in ChromaDB
- [ ] `src/law_assistant/qa.py` — `answer_rta_question()` retrieves top-3 + generates cited answer
- [ ] `data/chroma_bc_rta/` — directory exists and is populated
- [ ] `data/bc_rta_chunks.json` — chunked text cached to disk
- [ ] `main.py` — `--law-query "..."` flag works end-to-end
- [ ] 5 law queries tested — every answer cites at least one section number

### Concept Verification (Self-Test)
- [ ] Explain RAG to a non-technical friend in under 60 seconds
- [ ] What is `task_type`? What are the two values you use and when?
- [ ] Why cosine similarity instead of Euclidean distance?
- [ ] What is a "chunk"? Why section-based vs. fixed word count?
- [ ] What is the difference between `collection.add()` and `collection.query()`?

### LEARNINGS.md
- [ ] Day 9 entry written (all 4 prompts answered)
- [ ] Concepts_Journal.md — "RAG" entry added

---

# DAY 10 — Smart Scoring + Web UI + Portfolio Polish

**Day Topic:** Finishing Strong: Make the Project Undeniable

## Why This Matters for Your Career

Day 10 is what separates your project from a tutorial. Every other candidate in your pool has a Jupyter notebook or a chatbot. You will have:

1. A scoring model that ranks listings on 6 dimensions
2. A working web UI with FastAPI backend + React frontend
3. A screen recording for your portfolio
4. A professional README explaining your architecture decisions

**Resume talking point after today:**
"Built a full-stack rental research agent: FastAPI backend with async endpoints and Server-Sent Events (SSE) for live agent progress streaming, React frontend with real-time status feed, and a composite 0–100 scoring model across 6 dimensions (price efficiency, transit, reputation, freshness, amenity density, uncertainty penalty). The only rental tool in the Vancouver market with a built-in BC RTA legal assistant."

---

## Learning Goals for Day 10

1. What is FastAPI? Why is it better than Flask for AI agent backends?
2. What is Server-Sent Events (SSE)? How is it different from WebSockets?
3. What is a composite scoring model? How do you normalize 6 dimensions to 0–100?
4. What is a `run_id` and why does the API return it immediately instead of waiting?
5. What is the difference between `npm run dev` and `npm run build`?

---

## Morning Reading List (9:00am – 11:00am)

### 1. FastAPI Getting Started
URL: https://fastapi.tiangolo.com/tutorial/first-steps/
Time: 20 minutes — First Steps, Path Parameters, Request Body only

FastAPI is the standard for Python AI agent APIs in 2026. Auto-generates OpenAPI docs,
type validation via Pydantic, and async support out of the box.

```bash
pip install fastapi uvicorn sse-starlette
```

### 2. Server-Sent Events (SSE) — The Agent Streaming Pattern
URL: https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events
Time: 15 minutes

SSE is how you stream agent progress to the browser in real time:
- Browser opens an `EventSource` connection to `/stream/{run_id}`
- FastAPI sends events as the agent processes each listing
- Browser receives events and updates the UI live
- SSE is simpler than WebSockets for one-directional (server → browser) use cases

### 3. React Basics — The 3 Things You Need Today
Time: 10 minutes. You only need:
- `useState`: a variable that triggers a UI re-render when it changes
- `useEffect`: runs code when the component loads (open the EventSource here)
- `fetch()`: makes HTTP requests from JavaScript

```bash
npm create vite@latest web -- --template react
cd web && npm install
```

---

## Afternoon Build Session (11:00am – 3:00pm)

### Hour 1: Extend `src/classifier.py` with Composite Scoring

Add this function to `src/classifier.py`:

```python
def compute_composite_score(
    listing: dict,
    research_report: str,
    requirements,
    evidence_list: list,
) -> list[DimensionScore]:
    """
    Computes a 0-100 composite score across 6 dimensions.
    All dimensions normalized to 0-100 BEFORE weighting so they're comparable.
    Final score = sum of (raw_score * weight) for all dimensions.
    """
    import re
    from datetime import datetime

    price = listing.get("price", 0)
    scores = []

    # 1. Price Efficiency (25% weight)
    if requirements.max_price > 0 and price > 0:
        pct = (requirements.max_price - price) / requirements.max_price
        price_score = max(0, min(100, pct * 100 + 50))
    else:
        price_score = 50
    scores.append(DimensionScore(name="Price Efficiency", raw_score=round(price_score, 1),
                                 weight=0.25, contribution=round(price_score * 0.25, 1)))

    # 2. Transit Convenience (25% weight)
    walk_minutes = None
    for e in evidence_list:
        if hasattr(e, 'claim') and "Walk time" in e.claim and e.confidence == "confirmed":
            m = re.search(r'(\d+)\s*min', e.claim)
            if m:
                walk_minutes = int(m.group(1))
                break
    if walk_minutes is not None:
        transit_score = max(0, min(100, 100 - (walk_minutes / requirements.max_walk_minutes) * 80))
    else:
        transit_score = 40  # Unknown — penalty for missing address
    scores.append(DimensionScore(name="Transit", raw_score=round(transit_score, 1),
                                 weight=0.25, contribution=round(transit_score * 0.25, 1)))

    # 3. Building Reputation (20% weight)
    report_lower = research_report.lower()
    red_flags = sum(1 for kw in ["bedbug", "complaint", "rtb", "dispute", "mold"] if kw in report_lower)
    positives = sum(1 for kw in ["well-maintained", "responsive", "quiet", "renovated"] if kw in report_lower)
    reputation_score = min(100, max(0, 70 - (red_flags * 20) + (positives * 10)))
    scores.append(DimensionScore(name="Reputation", raw_score=round(reputation_score, 1),
                                 weight=0.20, contribution=round(reputation_score * 0.20, 1)))

    # 4. Listing Freshness (10% weight)
    scraped_at_str = listing.get("scraped_at", "")
    try:
        days_old = (datetime.now() - datetime.fromisoformat(scraped_at_str)).days if scraped_at_str else 7
        freshness_score = max(0, 100 - (days_old * 7))
    except Exception:
        freshness_score = 50
    scores.append(DimensionScore(name="Freshness", raw_score=round(freshness_score, 1),
                                 weight=0.10, contribution=round(freshness_score * 0.10, 1)))

    # 5. Amenity Density (10% weight)
    combined = (listing.get("title", "") + " " + listing.get("description", "")).lower()
    amenities = ["parking", "laundry", "dishwasher", "balcony", "gym", "storage", "bike"]
    amenity_score = min(100, sum(1 for a in amenities if a in combined) * 15)
    scores.append(DimensionScore(name="Amenities", raw_score=round(amenity_score, 1),
                                 weight=0.10, contribution=round(amenity_score * 0.10, 1)))

    # 6. Data Quality / Uncertainty Penalty (10% weight)
    if evidence_list:
        unavailable = sum(1 for e in evidence_list if hasattr(e, 'confidence') and e.confidence in ["unavailable", "uncertain"])
        quality_score = max(0, 100 - (unavailable * 25))
    else:
        quality_score = 50
    scores.append(DimensionScore(name="Data Quality", raw_score=round(quality_score, 1),
                                 weight=0.10, contribution=round(quality_score * 0.10, 1)))

    return scores
```

Update `classify_listing()` to attach scores:
```python
# Inside classify_listing(), after getting the LLM result:
dimension_scores = compute_composite_score(listing, research_report, requirements, evidence_list)
composite = round(sum(d.contribution for d in dimension_scores), 1)
result.dimension_scores = dimension_scores
result.composite_score = composite
return result
```

---

### Hour 2: Create `api/main.py` — FastAPI Backend

```bash
mkdir -p api
touch api/__init__.py
```

```python
"""
File: api/main.py
Purpose: FastAPI backend for the BC Rental Research Agent.

Architecture: non-blocking design.
- POST /run → starts pipeline in background, returns run_id immediately
- GET /results/{run_id} → returns results when ready
- GET /stream/{run_id} → SSE stream of live progress events
- POST /law-query → RAG question to BC RTA
"""

import os
import uuid
import asyncio
import json
from dotenv import load_dotenv
from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import AsyncGenerator

load_dotenv()

app = FastAPI(title="BC Rental Research Agent API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory run store (use Redis in production)
runs: dict[str, dict] = {}


class RunRequest(BaseModel):
    requirement: str


class LawQueryRequest(BaseModel):
    question: str


@app.get("/health")
def health_check():
    return {"status": "ok", "version": "1.0.0"}


@app.post("/run")
def start_run(request: RunRequest, background_tasks: BackgroundTasks) -> dict:
    """
    Starts a pipeline run in the background.
    Returns run_id immediately — frontend polls for results.
    Why not wait? A full run takes 30-120 seconds. Blocking HTTP would time out.
    """
    run_id = str(uuid.uuid4())[:8]
    runs[run_id] = {"status": "running", "requirement": request.requirement,
                    "events": [], "results": None}
    background_tasks.add_task(_run_pipeline, run_id, request.requirement)
    return {"run_id": run_id, "status": "started"}


@app.get("/results/{run_id}")
def get_results(run_id: str) -> dict:
    """Returns results. Check 'status': running | complete | failed."""
    if run_id not in runs:
        return {"error": "Run not found"}
    run = runs[run_id]
    return {"run_id": run_id, "status": run["status"],
            "requirement": run["requirement"], "results": run.get("results")}


@app.get("/stream/{run_id}")
async def stream_events(run_id: str):
    """SSE endpoint: streams progress events to the browser as they happen."""
    async def event_generator() -> AsyncGenerator[str, None]:
        last_index = 0
        while True:
            if run_id not in runs:
                yield f"data: {json.dumps({'event': 'error', 'message': 'Run not found'})}\n\n"
                return
            run = runs[run_id]
            while last_index < len(run["events"]):
                yield f"data: {json.dumps(run['events'][last_index])}\n\n"
                last_index += 1
            if run["status"] in ("complete", "failed"):
                yield f"data: {json.dumps({'event': 'done', 'status': run['status']})}\n\n"
                return
            await asyncio.sleep(0.5)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.post("/law-query")
def law_query(request: LawQueryRequest) -> dict:
    """Answers a BC RTA question using RAG."""
    from src.law_assistant.qa import answer_rta_question
    return answer_rta_question(request.question)


def _emit(run_id: str, event_type: str, data: dict) -> None:
    if run_id in runs:
        runs[run_id]["events"].append({"event": event_type, **data})


def _run_pipeline(run_id: str, requirement: str) -> None:
    """Background task: runs the full pipeline, emits SSE events at each stage."""
    try:
        _emit(run_id, "stage", {"message": "Parsing requirements...", "stage": 1})
        from src.requirements_parser import parse_requirements
        reqs = parse_requirements(requirement)

        _emit(run_id, "stage", {"message": "Scraping Craigslist...", "stage": 2})
        from src.scrapers.craigslist import build_search_url, fetch_listings
        raw_results = fetch_listings(build_search_url(reqs), limit=5)

        _emit(run_id, "stage", {"message": f"Normalizing {len(raw_results)} listings...", "stage": 3})
        from src.normalizers.craigslist_norm import normalize_batch
        from src.storage import save_listings
        save_listings(normalize_batch(raw_results))

        _emit(run_id, "stage", {"message": "Running screening funnel...", "stage": 4})
        from src.screener import run_screening_funnel
        candidates = run_screening_funnel(reqs)

        results = []
        for i, candidate in enumerate(candidates[:3]):
            _emit(run_id, "listing", {
                "message": f"Researching listing {i+1}/{min(3, len(candidates))}...",
                "listing_id": candidate.get("id"),
                "title": candidate.get("title", ""),
            })
            from src.agent import run_research_agent
            report_text = run_research_agent(candidate)

            from src.classifier import classify_listing, compute_composite_score
            evidence_list = []
            screening = classify_listing(candidate, report_text, reqs, evidence_list)
            dimension_scores = compute_composite_score(candidate, report_text, reqs, evidence_list)
            screening.dimension_scores = dimension_scores
            screening.composite_score = round(sum(d.contribution for d in dimension_scores), 1)

            results.append({
                "listing": {k: v for k, v in candidate.items() if k != "raw"},
                "screening": screening.model_dump(mode="json"),
                "report": report_text,
            })

        runs[run_id]["status"] = "complete"
        runs[run_id]["results"] = results
        _emit(run_id, "complete", {"message": f"Done! {len(results)} listings analyzed.", "count": len(results)})

    except Exception as e:
        runs[run_id]["status"] = "failed"
        _emit(run_id, "error", {"message": f"Pipeline failed: {str(e)}"})
```

Start the API:
```bash
uvicorn api.main:app --reload --port 8000
```

---

### Hour 3–4: Build the React Frontend

```bash
cd web && npm install
```

Replace `web/src/App.jsx`:

```jsx
import { useState, useEffect, useRef } from 'react'
import './App.css'

const API = 'http://localhost:8000'

export default function App() {
  const [req, setReq] = useState('')
  const [runId, setRunId] = useState(null)
  const [events, setEvents] = useState([])
  const [results, setResults] = useState([])
  const [status, setStatus] = useState('idle')
  const [lawQ, setLawQ] = useState('')
  const [lawA, setLawA] = useState(null)
  const esRef = useRef(null)

  const startRun = async () => {
    if (!req.trim()) return
    setEvents([]); setResults([]); setStatus('running')
    const res = await fetch(`${API}/run`, {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ requirement: req })
    })
    setRunId((await res.json()).run_id)
  }

  useEffect(() => {
    if (!runId) return
    esRef.current?.close()
    const es = new EventSource(`${API}/stream/${runId}`)
    esRef.current = es
    es.onmessage = (e) => {
      const ev = JSON.parse(e.data)
      setEvents(p => [...p, ev])
      if (ev.event === 'done') {
        setStatus(ev.status); es.close()
        fetch(`${API}/results/${runId}`).then(r => r.json())
          .then(d => setResults(d.results || []))
      }
    }
    return () => es.close()
  }, [runId])

  const askLaw = async () => {
    if (!lawQ.trim()) return
    setLawA('Searching BC RTA...')
    const res = await fetch(`${API}/law-query`, {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ question: lawQ })
    })
    setLawA((await res.json()).answer)
  }

  const tierColor = { strong_match: '#4ade80', needs_confirmation: '#fbbf24', rejected: '#f87171' }

  return (
    <div className="app">
      <h1>🏠 BC Rental Research Agent</h1>
      <p className="sub">Gemini 2.5 Pro · Google Maps · Tavily · BC RTA · July 2026</p>

      <div className="card">
        <h2>Find Your Rental</h2>
        <textarea value={req} onChange={e => setReq(e.target.value)}
          placeholder="e.g. 2-bed near Broadway SkyTrain, max $2800, no basement suites" rows={3} />
        <button onClick={startRun} disabled={status === 'running'}>
          {status === 'running' ? '⏳ Researching...' : '🔍 Search & Research'}
        </button>
      </div>

      {events.length > 0 && (
        <div className="card">
          <h2>Live Agent Feed</h2>
          <div className="feed">
            {events.map((e, i) => (
              <div key={i} className={`ev ev-${e.event}`}>
                {e.event === 'stage' && `⚙️ ${e.message}`}
                {e.event === 'listing' && `🔍 ${e.message}: "${(e.title||'').slice(0,40)}"`}
                {e.event === 'complete' && `✅ ${e.message}`}
                {e.event === 'error' && `❌ ${e.message}`}
              </div>
            ))}
          </div>
        </div>
      )}

      {results.length > 0 && (
        <div className="card">
          <h2>Results ({results.length} listings analyzed)</h2>
          {results.sort((a, b) => (b.screening.composite_score||0) - (a.screening.composite_score||0))
            .map((r, i) => (
            <div key={i} className="listing" style={{borderColor: tierColor[r.screening.tier]}}>
              <div className="lh">
                <span className="badge" style={{background: tierColor[r.screening.tier], color: '#000'}}>
                  {r.screening.tier.replace(/_/g,' ').toUpperCase()}
                </span>
                <span className="price">${r.listing.price}/mo</span>
                {r.screening.composite_score && <span className="score">Score: {r.screening.composite_score}/100</span>}
              </div>
              <h3>{r.listing.title}</h3>
              <a href={r.listing.url} target="_blank" rel="noreferrer">View listing →</a>

              {r.screening.dimension_scores?.length > 0 && (
                <table><thead><tr><th>Dimension</th><th>Score</th><th>Weight</th><th>Points</th></tr></thead>
                <tbody>{r.screening.dimension_scores.map((d, j) => (
                  <tr key={j}><td>{d.name}</td><td>{d.raw_score}</td>
                    <td>{Math.round(d.weight*100)}%</td><td>{d.contribution}</td></tr>
                ))}</tbody></table>
              )}

              {r.screening.rejection_reasons?.length > 0 && (
                <div className="reasons">
                  <strong>Rejection Reasons:</strong>
                  <ul>{r.screening.rejection_reasons.map((rr, j) => <li key={j}>{rr}</li>)}</ul>
                </div>
              )}
              {r.screening.confirmation_items?.length > 0 && (
                <div className="confirm">
                  <strong>Needs Confirmation:</strong>
                  <ul>{r.screening.confirmation_items.map((c, j) => <li key={j}>{c}</li>)}</ul>
                </div>
              )}
              <p className="notes"><em>{r.screening.agent_notes}</em></p>
              <details><summary>Full Report</summary><pre>{r.report}</pre></details>
            </div>
          ))}
        </div>
      )}

      <div className="card law">
        <h2>📚 BC Tenancy Law Assistant</h2>
        <p>Ask any question about the BC Residential Tenancy Act.</p>
        <input value={lawQ} onChange={e => setLawQ(e.target.value)}
          placeholder="e.g. How much notice does a landlord need before raising rent?"
          onKeyDown={e => e.key === 'Enter' && askLaw()} />
        <button onClick={askLaw}>Ask</button>
        {lawA && <pre className="law-ans">{lawA}</pre>}
      </div>
    </div>
  )
}
```

Replace `web/src/App.css`:

```css
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:system-ui,sans-serif;background:#0f172a;color:#e2e8f0;min-height:100vh}
.app{max-width:900px;margin:0 auto;padding:24px}
h1{font-size:2rem;font-weight:700;color:#7dd3fc;margin-bottom:4px}
.sub{color:#64748b;margin-bottom:32px;font-size:.9rem}
h2{font-size:1.1rem;font-weight:600;margin-bottom:12px;color:#cbd5e1}
h3{font-size:1rem;margin:6px 0}
.card{background:#1e293b;border:1px solid #334155;border-radius:12px;padding:20px;margin-bottom:20px}
.law{border-color:#7c3aed}
textarea,input{width:100%;background:#0f172a;border:1px solid #334155;border-radius:8px;color:#e2e8f0;padding:12px;font-size:.9rem;margin-bottom:10px;resize:vertical}
textarea:focus,input:focus{outline:none;border-color:#7dd3fc}
button{background:#0284c7;color:#fff;border:none;border-radius:8px;padding:10px 20px;cursor:pointer;font-weight:600}
button:hover{background:#0369a1}
button:disabled{background:#334155;cursor:not-allowed}
.feed{font-family:monospace;font-size:.82rem;max-height:180px;overflow-y:auto}
.ev{padding:3px 0;border-bottom:1px solid #1e293b}
.ev-complete{color:#4ade80}.ev-error{color:#f87171}
.listing{border:1px solid #334155;border-radius:8px;padding:14px;margin-bottom:10px}
.lh{display:flex;align-items:center;gap:12px;margin-bottom:8px}
.badge{font-size:.7rem;font-weight:700;padding:2px 8px;border-radius:4px}
.price{font-weight:700;color:#7dd3fc}.score{color:#4ade80;font-weight:600;font-size:.85rem}
a{color:#7dd3fc;font-size:.85rem}
table{width:100%;border-collapse:collapse;font-size:.8rem;margin:8px 0}
th,td{padding:4px 8px;border:1px solid #334155;text-align:left}
th{background:#0f172a;color:#94a3b8}
.reasons ul,.confirm ul{padding-left:18px;margin-top:4px;font-size:.85rem}
.reasons ul{color:#f87171}.confirm ul{color:#fbbf24}
.notes{font-size:.82rem;color:#94a3b8;margin-top:6px}
details{margin-top:8px}summary{cursor:pointer;color:#64748b;font-size:.82rem}
pre{background:#0f172a;padding:10px;border-radius:6px;font-size:.75rem;white-space:pre-wrap;margin-top:8px;max-height:250px;overflow-y:auto}
.law-ans{background:#0f172a;padding:12px;border-radius:6px;white-space:pre-wrap;font-size:.85rem;margin-top:12px;border-left:3px solid #7c3aed}
```

Start both servers:
```bash
# Terminal 1: Backend
uvicorn api.main:app --reload --port 8000

# Terminal 2: Frontend
cd web && npm run dev
```

Open http://localhost:5173

---

## Evening (Final Session — 3:30pm–5:30pm)

### Write `README.md` in the project root

```markdown
# BC Rental Research Agent

An AI-powered rental research assistant for Greater Vancouver, BC.
Built: July 2026

## What It Does

1. Takes a natural language requirement ("2-bed near Broadway, max $2800, no basements")
2. Scrapes Craigslist Vancouver using Playwright
3. Normalizes listings into a canonical schema via Pydantic
4. Runs a 3-stage screening funnel: Python hard filter → Gemini 2.5 Flash → Gemini 2.5 Pro
5. Runs a ReAct research agent with Google Maps (walking times) and Tavily (building reputation)
6. Classifies each listing with explicit per-claim evidence tracing
7. Computes a 0–100 composite score across 6 dimensions
8. Answers BC Residential Tenancy Act questions via RAG (ChromaDB + Gemini embeddings)
9. Streams all of the above to a React web UI in real time via Server-Sent Events

## Architecture

```
NL Input → Requirements Parser → Scraper → Normalizer → SQLite
                                                           ↓
                    Research Agent ← Screening Funnel ←───┘
                   /             \
             Maps API       Tavily Search
                   \             /
                    Evidence Layer → Classifier → Score → Report
                                                            ↓
                                                    FastAPI + React UI
```

## Stack
- **LLM:** Gemini 2.5 Pro (research agent), Gemini 2.5 Flash (screening, classifier)
- **Embeddings:** Gemini text-embedding-004
- **Vector DB:** ChromaDB (local, persistent)
- **Scraping:** Playwright + BeautifulSoup4
- **Storage:** SQLite + sqlite-utils (upsert deduplication, WAL mode)
- **Data Validation:** Pydantic v2
- **Retry Logic:** tenacity (exponential backoff)
- **Backend:** FastAPI + uvicorn
- **Frontend:** React + Vite
- **External APIs:** Google Maps Distance Matrix API, Tavily Search API

## Setup

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env   # Add your API keys
python main.py
```

API keys needed: GEMINI_API_KEY, GOOGLE_MAPS_API_KEY, TAVILY_API_KEY

## Key Design Decisions

**Why a 3-stage funnel?** Running Pro on 100 listings costs ~$0.50. Running on the 20 that pass costs ~$0.10.

**Why evidence tracing?** Every claim cites a source, timestamp, and confidence level. AI decisions are auditable.

**Why RAG for BC RTA?** The Act is 100+ pages — too long for a context window. RAG retrieves only relevant sections and grounds every answer in a citable source.
```

### Create `.env.example`
```
GEMINI_API_KEY=       # From Google AI Studio: https://aistudio.google.com
GOOGLE_MAPS_API_KEY=  # From Google Cloud Console (enable Distance Matrix API)
TAVILY_API_KEY=       # From Tavily.com (1000 searches/month free)
```

### Final Test
```bash
python main.py                          # Full pipeline test
curl http://localhost:8000/health       # API health check
```

### Record the Screen Capture
Open http://localhost:5173. Record:
1. Type a requirement → click Search
2. Watch the live event feed
3. See research results with scores and tiers
4. Ask a BC RTA law question → see a cited answer

This recording goes in your portfolio and application emails.

---

## Day 10 Success Criteria

### Code Deliverables
- [ ] `src/classifier.py` — `compute_composite_score()` with 6 dimensions, weights sum to 1.0
- [ ] `api/main.py` — FastAPI with `/run`, `/results/{id}`, `/stream/{id}`, `/law-query`
- [ ] `web/src/App.jsx` — React frontend with live SSE feed, results dashboard, law assistant
- [ ] React runs at http://localhost:5173
- [ ] FastAPI runs at http://localhost:8000
- [ ] Full browser-to-report demo works end-to-end
- [ ] `README.md` — architecture diagram, setup instructions, stack, design decisions
- [ ] `.env.example` — all required keys listed, no values
- [ ] Screen recording saved

### Concept Verification (Self-Test)
- [ ] What is the difference between `@app.get()` and `@app.post()`? When do you use each?
- [ ] Draw the SSE data flow: browser → EventSource → FastAPI → browser
- [ ] Why does the API return `run_id` immediately instead of waiting 60 seconds?
- [ ] Why must all 6 dimensions be normalized to 0–100 before weighting?
- [ ] What is the "Data Quality" dimension? What problem does it solve?

### LEARNINGS.md Final Entry
- [ ] "If I started this project over tomorrow, what would I do differently? What would I keep exactly the same?"
- [ ] "The one technical decision in this project I'm most proud of, and why."
- [ ] "One thing about the ML/AI job market in July 2026 that this project prepared me for."

---

# Your Resume Story After the Full Sprint

**BC Rental Research Agent** — Personal Project | July 2026

- Architected a full AI agent pipeline: NL requirement parsing → Craigslist scraping → 3-stage LLM screening funnel → multi-tool ReAct research agent → evidence-traced classification → composite scoring → web UI
- Built RAG pipeline over BC Residential Tenancy Act: section-level chunking, Gemini text-embedding-004, ChromaDB, top-3 retrieval with cosine similarity, section-number citations
- Implemented composite 0–100 scoring model across 6 weighted dimensions
- Streamed agent progress to React frontend via Server-Sent Events using FastAPI async endpoints
- **Stack:** Python 3.12, Pydantic v2, google-genai SDK, ChromaDB, sqlite-utils, Playwright, FastAPI, React, tenacity, Jinja2

| What You Built | Signal to Hiring Manager |
|---|---|
| 3-stage funnel | "Understands cost optimization — not just accuracy" |
| Evidence tracing | "Cares about trust and auditability in AI outputs" |
| RAG from primitives | "No LangChain crutch — understands the underlying components" |
| Composite scoring | "Product thinking — makes AI decisions explainable and rankable" |
| SSE streaming | "Knows how to build responsive AI UIs, not just CLI tools" |
| pytest + mocking | "Writes tests — 90%+ of portfolio projects don't" |
| README + screen recording | "Knows how to communicate what they built" |

You are in the top 5% of ML/AI entry-level candidates.

---
*Updated: July 2026 | BC Rental Research Agent Sprint*
*The best time to start applying is Day 11.*
