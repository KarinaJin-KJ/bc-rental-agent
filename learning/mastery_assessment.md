# Mastery Assessment — BC Rental Research Agent

> **How to use this:** After finishing a phase, test yourself against each criterion.
> Don't look at your code. Try to answer from memory and understanding.
>
> - ✅ **Know It** — Can explain it clearly to someone who has never seen it
> - ✅ **Own It** — Can build it from scratch given an empty file and the concept name
> - ✅ **Master It** — Can debug a broken version, explain why it broke, and optimize it

---

## Concept 1: What an Agent Is

### Know It — Can you explain...
- What is the difference between a regular LLM call and an agent?
- Why do agents need a loop? What would break if the loop only ran once?
- Name 3 things an agent can do that a chatbot cannot.
- What does "autonomous" mean in the context of an agent? What does it *not* mean?

### Own It — Can you build...
- [ ] An agent that, given a goal ("find the cheapest 2-bed in Vancouver"), decides what to search for, searches, and returns a result — without you scripting the steps
- [ ] An agent with a maximum iteration limit (so it can't loop forever)
- [ ] An agent that can explain *what it decided* and *why* at each step

### Master It — Can you diagnose...
- An agent that keeps calling the same tool in an infinite loop — what causes this and how do you fix it?
- An agent that ignores its tools entirely and just answers from training data — what prompt change fixes this?
- An agent that calls tools in the wrong order — how do you guide the order without hardcoding it?

---

## Concept 2: The ReAct Loop (Reason + Act)

### Know It — Can you explain...
- What does ReAct stand for? What does each part do?
- Draw the ReAct loop from memory (just boxes and arrows). Label: Goal, Think, Act, Observe, Answer.
- Why is the "Observe" step critical? What happens to the agent's context after a tool call?
- How is ReAct different from simple chain-of-thought prompting?

### Own It — Can you build...
- [ ] A ReAct loop in pure Python (~30 lines) that: takes a goal, sends it to Gemini, executes whatever tool the model requests, feeds the result back, and repeats until the model produces a final answer
- [ ] A version that logs each Think/Act/Observe step to a file for debugging

### Master It — Can you diagnose...
- The agent produces a "final answer" after just one tool call, even when more research is needed — what prompt instruction changes this behavior?
- The agent's tool results aren't being passed back correctly — how do you identify this from the logs?

---

## Concept 3: Function Calling / Tool Use

### Know It — Can you explain...
- What are the 3 required fields in a Gemini tool declaration? What does each do?
- Why does the tool *description* matter so much? What would happen if all descriptions were blank?
- What does the model return when it wants to call a tool? What does your code do with that response?
- What is the difference between a tool call response and a final answer response? How do you tell them apart in code?

### Own It — Can you build...
- [ ] A tool declaration for `search_buildings(neighbourhood: str, min_year: int) -> list[Building]` — write the full JSON Schema
- [ ] The Python function that executes when the model calls that tool
- [ ] The message-append logic that feeds tool results back into the conversation

### Master It — Can you diagnose...
- The model never calls your tool even when it should — you look at the tool declaration. What 3 things might be wrong?
- The model calls your tool with the wrong argument types (a string where you expected an int) — where does the problem originate and how do you prevent it?

---

## Concept 4: Structured Output with Pydantic

### Know It — Can you explain...
- What is Pydantic? What problem does it solve in this project?
- What is the difference between `response_schema` (Gemini) and free-text output?
- Why is regex parsing of LLM output a bad idea? Give one concrete failure scenario.
- What does Pydantic do when the model returns a field with the wrong type?

### Own It — Can you build...
- [ ] A Pydantic model for `ScreeningResult` with: listing ID, tier (3 valid values only), list of rejection reasons, list of evidence items
- [ ] A Gemini call that returns a `ScreeningResult` — guaranteed, validated, no parsing code
- [ ] A nested Pydantic model: `Report` that contains a list of `ScreeningResult` objects

### Master It — Can you diagnose...
- Your structured output call works 95% of the time but occasionally returns `None` for required fields — what causes this and how do you add a fallback?
- You added a new field to your Pydantic model but old data in SQLite doesn't have it — how do you handle migration?

---

## Concept 5: Prompt Engineering for Agents

### Know It — Can you explain...
- What is a system prompt? When does it run? Can the model ignore it?
- What is chain-of-thought prompting? Give one example of a prompt that uses it.
- What is a few-shot example in a prompt? Why does including one improve output quality?
- What is the difference between a prompt that says "recommend a listing" vs. "classify this listing with explicit reasons per constraint"? Why does the second produce more reliable output?

### Own It — Can you build...
- [ ] A screening prompt that: defines the agent's role, states the requirements, provides the listing data, asks for classification with *one explicit reason per rejected constraint*, and specifies the output format
- [ ] A prompt that includes a one-shot example of a correctly classified listing
- [ ] Two versions of the same prompt (v1 and v2) and an A/B test to compare their outputs on the same 5 listings

### Master It — Can you diagnose...
- Your classifier is too lenient (passing listings that should be rejected) — without seeing bad output, name 3 prompt changes that might fix this
- Your classifier keeps producing "qualified but needs confirmation" for everything — what is the prompt likely missing?

---

## Concept 6: Web Scraping

### Know It — Can you explain...
- What is the difference between a static and a dynamic web page? Which tool do you use for each?
- What is a CSS selector? Give an example of one that selects all listing titles on a Craigslist results page.
- Why must you add delays between requests? What happens if you don't?
- What is deduplication in scraping? Name 2 strategies for the same listing appearing on multiple sources.

### Own It — Can you build...
- [ ] A scraper for Craigslist Vancouver that fetches listing URLs from the search page, then visits each URL to extract: title, price, bedrooms, address, description
- [ ] A normalizer that takes the raw scraped dict and produces a valid `Listing` Pydantic model, with graceful handling of missing fields
- [ ] SQLite storage with upsert (insert if new, skip if duplicate)

### Master It — Can you diagnose...
- Your scraper worked last week but is now returning empty results for price — what are the 3 most likely causes?
- Your deduplication is missing some duplicates — walk me through how you'd improve the matching logic

---

## Concept 7: Funnel Architecture

### Know It — Can you explain...
- What is a funnel in a data pipeline? Why is "cheap before expensive" a core principle?
- How many stages does your funnel have? What does each stage eliminate and at what cost?
- If Gemini Flash costs $0.10/1M tokens and Pro costs $2.00/1M tokens, what is the cost ratio? How much does the funnel save you on 1000 listings?
- What is the risk of making Stage 1 (hard filter) too aggressive?

### Own It — Can you build...
- [ ] Stage 1: pure Python hard filter — filters by price, bedrooms, and explicit veto keywords in the title (no LLM)
- [ ] Stage 2: Flash pre-screen — batch 10 listings per call, return a JSON array of pass/fail per listing
- [ ] A function that logs funnel ratios: `{total, after_stage_1, after_stage_2, sent_to_deep_research}`

### Master It — Can you diagnose...
- Your Stage 2 Flash pre-screen is passing too many basement suites — look at your veto prompt. What's likely wrong?
- Your pipeline is too slow (takes 2 minutes for 50 listings) — what's the bottleneck and how do you fix it?

---

## Concept 8: Tool Design Principles

### Know It — Can you explain...
- What does "narrow" mean for tool design? Give one example of a tool that is too broad.
- What does "idempotent" mean? Why is it important for tools in an agent loop?
- Why does the tool description matter more than the tool name?
- What is the difference between a tool and a prompt instruction? When do you use each?

### Own It — Can you build...
- [ ] A well-designed tool declaration for `get_walk_time_to_skytrain(address: str, station: str) -> WalkTimeResult` — with a description that tells the model exactly when to use it vs. when not to
- [ ] The same tool with a poorly-written description — and explain the specific failure mode each causes
- [ ] A tool that internally retries on failure and returns a structured error result rather than raising an exception

### Master It — Can you diagnose...
- Your agent calls `get_walk_time` 3 times for the same listing — what does this tell you about the tool design or the agent's memory?
- Your agent calls `search_web` before `get_walk_time` even though walk time is a hard constraint — what prompt or tool change would reorder this?

---

## Concept 9: Evidence Tracing + Uncertainty Labeling

### Know It — Can you explain...
- What are the 4 confidence levels in your evidence model? Define each one with an example.
- Why is a black-box recommendation less useful than an evidence-traced one? Give a concrete scenario.
- What is epistemic honesty in the context of an AI system? Why does it matter for a rental agent?
- When should a field be labeled `[NEEDS CONFIRMATION]` vs. `rejected`?

### Own It — Can you build...
- [ ] An `Evidence` Pydantic model: claim, source URL, retrieved_at timestamp, confidence level
- [ ] A function that appends evidence to a listing's audit trail as the agent discovers information
- [ ] A report section that lists all evidence for a listing, grouped by confidence level

### Master It — Can you diagnose...
- A listing in the report says "walk time: 8 minutes [confirmed]" but the Google Maps API returned an error for that address — how did this slip through your evidence system, and how do you fix it?

---

## Concept 10: The Playbook Pattern

### Know It — Can you explain...
- What is a playbook in the context of an LLM agent? How is it different from a system prompt?
- Why is it better to store domain knowledge in a Markdown file rather than hardcoding it in prompts?
- Name 5 BC-rental-specific heuristics that belong in your playbook (that you wrote from knowledge, not copied).
- Who should be able to update the playbook? What technical skill do they need?

### Own It — Can you build...
- [ ] A `bc_playbook.md` with at least 10 entries covering: basement suite red flags, building age signals, YVR aircraft noise zones, strata fee warning signs, RTB dispute red flags
- [ ] A `load_playbook()` function that reads the Markdown file and formats it for injection into a Gemini prompt
- [ ] A prompt that injects the playbook as a "reference document" and instructs the model on how to use it

### Master It — Can you diagnose...
- The classifier is consistently missing a red flag that's in the playbook — walk through how you'd debug whether the issue is in the playbook content, the playbook injection, or the model's use of it

---

## Concept 11: RAG (Retrieval-Augmented Generation)

### Know It — Can you explain...
- What problem does RAG solve? Why can't you just put the entire BC RTA in the prompt?
- What is an embedding? What does it mean for two texts to be "similar" in embedding space?
- What are the 3 phases of building a RAG system? (Hint: they happen in a specific order)
- What is chunking? What makes a good chunk size for legal documents like the BC RTA?
- What is the difference between RAG and fine-tuning? When would you choose each?

### Own It — Can you build...
- [ ] An ingest pipeline: download BC RTA → split by section → store section number + text as chunks
- [ ] An embedding pipeline: send each chunk to Gemini `text-embedding-004` → store vectors + metadata in ChromaDB
- [ ] A Q&A function: embed the user's question → query ChromaDB for top 5 chunks → inject chunks into Gemini Pro prompt → return answer with RTA section citations

### Master It — Can you diagnose...
- Your law assistant is returning answers that sound correct but cite the wrong RTA section — what are the 3 most likely causes?
- A user asks "what is the maximum damage deposit?" and the assistant returns "I don't have that information" — but the answer is in the RTA. Walk through your debugging process.
- Your RAG answers are too generic and don't use the retrieved chunks — what prompt change fixes this?

---

## Concept 12: Weighted Scoring Models

### Know It — Can you explain...
- Why is a continuous score (0–100) more useful than a 3-tier classification for rental research?
- What does "normalization" mean for a scoring dimension? Give an example using walk time.
- What is an uncertainty penalty? Why is it fair to apply one?
- How would you determine the "right" weights for each dimension? What data would you need?

### Own It — Can you build...
- [ ] A `score_listing(listing, evidence, requirements) -> ScoringResult` function that returns a 0–100 score with a per-dimension breakdown
- [ ] A price efficiency sub-scorer that compares listing price to a baseline median (hardcoded for now)
- [ ] A score breakdown table rendered into the Markdown report

### Master It — Can you diagnose...
- Your top-scored listing is actually the one the human user wouldn't choose — what does this reveal about your scoring model? How would you improve it?
- Two listings have similar scores (75 vs. 77) but one is clearly better — what does this suggest about your normalization or weights?

---

## Bonus Concept: FastAPI + Streaming

### Know It — Can you explain...
- What is the difference between a synchronous and asynchronous API endpoint in FastAPI?
- What are Server-Sent Events (SSE)? How are they different from WebSockets?
- Why should a long-running agent run return a `run_id` immediately rather than blocking?

### Own It — Can you build...
- [ ] A `POST /run` endpoint that starts the pipeline in the background and returns `{"run_id": "..."}`
- [ ] A `GET /stream/{run_id}` SSE endpoint that streams progress events: `{"type": "listing_checked", "id": "...", "tier": "..."}`
- [ ] A React component that reads the SSE stream and updates the UI as events arrive

---

## Final Self-Assessment Checklist

After Day 10, go through this list. Be honest — partial credit is fine.

| Concept | Know It | Own It | Master It |
|---|---|---|---|
| What an agent is | ☐ | ☐ | ☐ |
| ReAct loop | ☐ | ☐ | ☐ |
| Function calling / tool use | ☐ | ☐ | ☐ |
| Structured output + Pydantic | ☐ | ☐ | ☐ |
| Prompt engineering | ☐ | ☐ | ☐ |
| Web scraping | ☐ | ☐ | ☐ |
| Funnel architecture | ☐ | ☐ | ☐ |
| Tool design principles | ☐ | ☐ | ☐ |
| Evidence tracing | ☐ | ☐ | ☐ |
| Playbook pattern | ☐ | ☐ | ☐ |
| RAG architecture | ☐ | ☐ | ☐ |
| Weighted scoring | ☐ | ☐ | ☐ |
| FastAPI + streaming | ☐ | ☐ | ☐ |

### Scoring Guide

- **All "Know It" checked** → You understood the project. You can explain it in an interview.
- **All "Own It" checked** → You built the project. You can build a similar one from scratch.
- **All "Master It" checked** → You mastered the project. You can extend, debug, and teach it.

> [!TIP]
> Any concept where you can only check "Know It" — go back and deliberately break that part of your code, then fix it. Breaking things intentionally is the fastest path to "Master It".

---

## Interview Stress Tests (If You Want to Go Deeper)

These are questions you should be able to answer fluently after this project:

1. *"Walk me through how your agent decides which tool to call."*
2. *"How do you prevent your agent from hallucinating facts about a listing?"*
3. *"If I gave you 10,000 listings, how would you make your pipeline cost-efficient?"*
4. *"What is RAG and why did you use it instead of fine-tuning for the law assistant?"*
5. *"How do you know your scoring model is fair? What are its failure modes?"*
6. *"A renter asks your law assistant if their landlord can evict them. How does your system answer, and how do you ensure it doesn't give incorrect legal advice?"*
7. *"Your scraper broke overnight. How do you detect it, and how do you make it resilient?"*
8. *"Explain the evidence model in your system. Why does it matter?"*
