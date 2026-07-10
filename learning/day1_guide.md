# Day 1 — Complete Guide

---

## First: Your Student Gemini Pro Account — What It Is and What You Need

Your **Google One AI Premium / Gemini Advanced student subscription** gives you:
- ✅ Access to Gemini 2.5 Pro in the **chat interface** (gemini.google.com)
- ✅ 2TB Google Drive storage
- ❌ **NOT** free API credits for coding

**For this project, you need a completely separate thing: an AI Studio API key.**

This is what you actually need:

| What | Where | Cost |
|---|---|---|
| Chat assistant | gemini.google.com (your student account) | Included in your subscription |
| **API key for coding** | **aistudio.google.com** | **Free tier — no credit card needed to start** |

**The free tier at AI Studio is enough for all of Day 1 through Day 4.** You won't hit limits during normal learning. If you do, you'll get a `429 RESOURCE_EXHAUSTED` error — just wait 60 seconds and continue. When you're ready to do full pipeline runs (Day 5+), you can add a billing account with a $10 budget — that will last weeks of development.

**Key models available to you:**
- `gemini-2.5-flash` — your main workhorse (fast, generous free quota, great for pre-screening)
- `gemini-2.5-pro` — the deep reasoner (stricter rate limits on free tier, save for research agent phase)

> **Action item before you read anything else:** Go to [aistudio.google.com](https://aistudio.google.com), sign in with your Google account, click **"Get API key"** in the left sidebar, create a key, and copy it somewhere safe. This takes 2 minutes.

---

## About YouTube Tutorials — My Honest Take

Here's my honest recommendation: **don't start with YouTube for this project.**

The reason: most YouTube tutorials on LLM agents are:
- Filmed 12–18 months ago using OpenAI or older Gemini SDKs
- Teaching the API that existed then (the SDK has changed significantly)
- Focused on making a cool demo, not on understanding the underlying concepts

You'd spend time watching something that doesn't match the code you're about to write, which is confusing rather than helpful.

**What actually works for Day 1:**
1. The official docs (30 min reading = solid foundation)
2. Running the code yourself (1 line at a time, seeing what each response looks like)
3. Me — ask me anything as you build

**When YouTube IS useful (save these for later):**
- **Conceptual overview of agents** (watch *before* Day 1 evening, as background): search "Andrej Karpathy LLM intro" or "AI agents explained simply" for mental models
- **Specific debugging help** when something visual would help

**Channels worth bookmarking for later in the project (not now):**
- Sam Witteveen — Google Developer Expert, covers Gemini-specific patterns
- IndyDevDan — practical agent building patterns
- AI Explained — conceptual, very clear

**The rule:** When you're confused about a *concept*, read docs. When you're confused about *code*, bring it here and we'll debug it together. YouTube is for inspiration, not primary learning.

---

## Your Reading List — Direct Links

These are the only things you need to read on Day 1. All are short and practical.

### Read in order (total: ~90 minutes):

**1. Gemini API Quickstart (Python)**
🔗 https://ai.google.dev/gemini-api/docs/quickstart?lang=python
⏱ 20 minutes
What you'll learn: How to install the SDK, make your first API call, understand the response object

**2. Function Calling — the core of agents**
🔗 https://ai.google.dev/gemini-api/docs/function-calling
⏱ 25 minutes
What you'll learn: How to declare tools, how the model decides to call them, what the message flow looks like

**3. Structured Output**
🔗 https://ai.google.dev/gemini-api/docs/structured-output?lang=python
⏱ 15 minutes
What you'll learn: How to force Gemini to return valid JSON matching a Pydantic schema

**4. google-genai SDK on PyPI (scroll to "Generating Content" examples)**
🔗 https://github.com/googleapis/python-genai?tab=readme-ov-file#generating-content
⏱ 15 minutes
What you'll learn: The SDK's actual syntax — what you'll type every day

**5. Pydantic Basics (just the intro)**
🔗 https://docs.pydantic.dev/latest/concepts/models/
⏱ 15 minutes
What you'll learn: How to define a model, what validation means, how to use `.model_dump()`

**Total reading: ~90 minutes.** Don't go deeper than these pages on Day 1. More detail comes naturally when you hit it while building.

---

## Day 1 — Hour by Hour (8 Hours Total)

### Hour 1 (9:00–10:00am) — Setup Everything

**Do not skip this.** A broken environment will cost you hours later.

```bash
# 1. Create the project
mkdir bc-rental-agent
cd bc-rental-agent

# 2. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate      # Mac/Linux
# venv\Scripts\activate        # Windows

# 3. Install Day 1 packages
pip install google-genai pydantic python-dotenv

# 4. Verify Python version (needs 3.11+)
python --version

# 5. Create the .env file
touch .env
```

Open `.env` in any text editor and add:
```
GEMINI_API_KEY=your_key_from_aistudio_here
```

**Create the project skeleton:**
```
bc-rental-agent/
├── .env
├── .gitignore
├── experiments/        ← your scratch files, safe to break things here
├── src/
│   ├── __init__.py
│   └── models.py
├── prompts/
│   └── __init__.py
├── config/
├── tests/
├── data/
├── LEARNINGS.md        ← your daily journal
└── main.py
```

Create `.gitignore`:
```
.env
venv/
__pycache__/
*.pyc
data/*.db
```

**Verify your API key works:**
```python
# experiments/verify_key.py
import os
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents="Say 'API key works!' and nothing else."
)
print(response.text)
```

Run it: `python experiments/verify_key.py`

If you see "API key works!" — move on. If you see an error, stop and fix it before reading.

---

### Hour 2 (10:00–11:00am) — Read the Docs

Work through the reading list above **in order**. Don't skip ahead.

**How to read docs effectively:**
- Read once for understanding, not memorization
- When you see a code example, mentally trace what each line does
- Write questions in `LEARNINGS.md` as you go — "I don't understand what `finish_reason` means"
- You will NOT remember everything. That's fine. You'll look things up when you build.

**By the end of Hour 2 you should be able to answer:**
- What does `client.models.generate_content()` return?
- What is a "tool" in Gemini terminology?
- What is a Pydantic model and why does it matter?

---

### Hour 3 (11:00am–12:00pm) — Hello Gemini (Plain Chat)

Write `experiments/hello_gemini.py`. The goal is NOT to make something useful — it's to **deeply understand the response object**.

```python
# experiments/hello_gemini.py
import os
import json
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# --- Experiment 1: Basic call ---
response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents="What is the average rent for a 2-bedroom apartment in Vancouver BC in 2025?"
)

print("=== Full response text ===")
print(response.text)

print("\n=== What's inside the response object? ===")
print(f"Model used: {response.model_version}")
print(f"Finish reason: {response.candidates[0].finish_reason}")
print(f"Input tokens: {response.usage_metadata.prompt_token_count}")
print(f"Output tokens: {response.usage_metadata.candidates_token_count}")

# --- Experiment 2: System prompt changes behavior ---
from google.genai import types

response2 = client.models.generate_content(
    model="gemini-2.5-flash",
    config=types.GenerateContentConfig(
        system_instruction="You are a Vancouver real estate expert. Always cite specific neighborhoods and give concrete numbers. Be very direct — no hedging.",
    ),
    contents="What is the average rent for a 2-bedroom apartment in Vancouver BC?"
)

print("\n=== With system prompt ===")
print(response2.text)

# --- Experiment 3: Temperature affects creativity ---
response3 = client.models.generate_content(
    model="gemini-2.5-flash",
    config=types.GenerateContentConfig(temperature=0.0),  # Deterministic
    contents="List 5 red flags to watch for when viewing a rental in Vancouver."
)

print("\n=== Temperature=0 (consistent output) ===")
print(response3.text)
```

**Run it and study the output.** Notice:
- How does the system prompt change the response tone and specificity?
- What are "input tokens" and "output tokens"?
- What does `finish_reason` tell you?

---

### Hour 4 (12:00–1:00pm) — Your First Tool Call

This is the **most important code you write on Day 1**. Take your time.

```python
# experiments/first_tool_call.py
import os
import json
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# --- Step 1: Define a mock tool ---
# This simulates what your Maps API tool will look like on Day 5

def get_rent_median(neighbourhood: str, bedrooms: int) -> dict:
    """
    Mock function: returns fake rent data.
    In the real project, this will call an API.
    """
    fake_data = {
        "kitsilano": {2: 3200, 1: 2400},
        "burnaby": {2: 2600, 1: 1900},
        "surrey": {2: 2200, 1: 1700},
        "downtown": {2: 3800, 1: 2800},
    }
    area = neighbourhood.lower()
    if area in fake_data and bedrooms in fake_data[area]:
        return {"neighbourhood": neighbourhood, "bedrooms": bedrooms, "median_rent_cad": fake_data[area][bedrooms]}
    return {"error": f"No data for {neighbourhood} with {bedrooms} bedrooms"}

# --- Step 2: Declare the tool to Gemini ---
# This JSON Schema is how the model learns WHAT the tool does and WHEN to use it
rent_tool = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name="get_rent_median",
            description="Get the median monthly rent in CAD for a specific Vancouver neighbourhood and bedroom count. Use this when you need to compare a listing's price to the local market median.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "neighbourhood": types.Schema(type=types.Type.STRING, description="The Vancouver neighbourhood name, e.g. 'Kitsilano', 'Burnaby', 'Surrey'"),
                    "bedrooms": types.Schema(type=types.Type.INTEGER, description="Number of bedrooms, e.g. 1 or 2"),
                },
                required=["neighbourhood", "bedrooms"],
            ),
        )
    ]
)

# --- Step 3: Run the agent loop ---
messages = [
    types.Content(
        role="user",
        parts=[types.Part(text="I'm looking at a 2-bedroom in Kitsilano for $3,500/month and another in Burnaby for $2,700/month. Which is the better deal relative to the local market?")]
    )
]

print("=== AGENT LOOP STARTING ===\n")

for step in range(5):  # Max 5 iterations so it can't loop forever
    print(f"--- Step {step + 1} ---")

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=messages,
        config=types.GenerateContentConfig(tools=[rent_tool])
    )

    candidate = response.candidates[0]
    finish_reason = candidate.finish_reason.name

    print(f"Finish reason: {finish_reason}")

    # Check if the model wants to call a tool
    if finish_reason == "STOP" and candidate.content.parts[0].text:
        print(f"\n✅ FINAL ANSWER:\n{candidate.content.parts[0].text}")
        break

    # Check for tool calls
    for part in candidate.content.parts:
        if part.function_call:
            tool_name = part.function_call.name
            tool_args = dict(part.function_call.args)
            print(f"🔧 Model wants to call: {tool_name}({tool_args})")

            # Execute the tool
            tool_result = get_rent_median(**tool_args)
            print(f"📊 Tool result: {tool_result}")

            # Add model's tool-call message to history
            messages.append(types.Content(role="model", parts=[part]))

            # Add tool result back to the conversation
            messages.append(
                types.Content(
                    role="user",
                    parts=[types.Part(
                        function_response=types.FunctionResponse(
                            name=tool_name,
                            response=tool_result
                        )
                    )]
                )
            )
```

**Run this and study what happens:**
- How many steps does it take?
- Does it call both tools or just one?
- What does the final answer say?

**Experiment:** Change the tool description to something vague like "gets rent data" — does the model still know when to use it?

---

### Hour 5 (1:00–2:00pm) — Structured Output with Pydantic

```python
# experiments/structured_output.py
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel
from typing import Literal

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# Define the schema you want
class ListingAnalysis(BaseModel):
    listing_summary: str
    price_assessment: Literal["good_deal", "fair", "overpriced"]
    red_flags: list[str]
    recommended_questions: list[str]
    confidence: Literal["high", "medium", "low"]

# Ask Gemini to fill it in
listing_text = """
2BD/1BA condo in East Vancouver. $2,650/month. 
Private entrance from side of house. Laundry in suite. 
Available immediately. No pets. Landlord lives on-site.
Renovated kitchen. Close to Commercial-Broadway SkyTrain.
"""

response = client.models.generate_content(
    model="gemini-2.5-flash",
    config=types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=ListingAnalysis,
        system_instruction="You are a BC rental expert. Analyze listings carefully. Flag 'private entrance from side of house' as a potential basement suite / shared property red flag."
    ),
    contents=f"Analyze this Vancouver rental listing:\n\n{listing_text}"
)

# Parse the result — Pydantic validates it automatically
result = ListingAnalysis.model_validate_json(response.text)

print(f"Summary: {result.listing_summary}")
print(f"Price assessment: {result.price_assessment}")
print(f"Red flags: {result.red_flags}")
print(f"Questions to ask: {result.recommended_questions}")
print(f"Confidence: {result.confidence}")
```

**Notice:** "Landlord lives on-site" and "private entrance from side of house" should appear as red flags. Does the model catch them?

---

### Hour 6 (2:00–3:00pm) — Build `src/models.py` (Your Project Foundation)

Now write the real, permanent Pydantic schemas for your entire project.

```python
# src/models.py
from pydantic import BaseModel, Field
from typing import Literal
from datetime import datetime

class Listing(BaseModel):
    """A normalized rental listing from any source."""
    id: str                              # Unique ID (source + posting ID)
    title: str
    price: int                           # CAD per month
    bedrooms: int | None = None
    bathrooms: float | None = None
    address: str
    city: str = "Vancouver"
    neighbourhood: str | None = None
    url: str
    description: str
    source: Literal["craigslist", "kijiji", "padmapper", "manual"]
    scraped_at: datetime = Field(default_factory=datetime.now)
    raw: dict = Field(default_factory=dict)  # Always keep the original

class Requirements(BaseModel):
    """Structured representation of what the user wants."""
    max_price: int
    min_price: int = 0
    bedrooms: int
    target_station: str                  # e.g. "Broadway-City Hall SkyTrain"
    max_walk_minutes: int = 15
    min_build_year: int | None = None
    unit_type: Literal["condo", "apartment", "any"] = "any"
    hard_constraints: list[str] = []
    veto_conditions: list[str] = []
    preferences: list[str] = []

class Evidence(BaseModel):
    """A single piece of evidence supporting a claim about a listing."""
    claim: str                           # e.g. "Walk time to Broadway SkyTrain is 8 minutes"
    source: str                          # e.g. URL or "Google Maps API"
    confidence: Literal["confirmed", "likely", "uncertain", "unavailable"]
    retrieved_at: datetime = Field(default_factory=datetime.now)

class DimensionScore(BaseModel):
    """One scoring dimension with its contribution."""
    name: str
    raw_score: float                     # 0-100 before weighting
    weight: float                        # 0-1, all weights sum to 1
    contribution: float                  # raw_score * weight

class ScreeningResult(BaseModel):
    """The agent's verdict on a single listing."""
    listing_id: str
    tier: Literal["strong_match", "needs_confirmation", "rejected"]
    composite_score: float | None = None # 0-100
    dimension_scores: list[DimensionScore] = []
    rejection_reasons: list[str] = []
    confirmation_items: list[str] = []
    evidence: list[Evidence] = []
    agent_notes: str = ""
```

---

### Hour 7 (3:30–4:30pm) — Evening Integration

Wire everything together into `main.py`:

```python
# main.py
import os
from dotenv import load_dotenv
load_dotenv()

def main():
    print("BC Rental Research Agent")
    print("=" * 40)

    from src.models import Requirements, Listing
    print("✅ Models imported")

    # Test that Gemini is reachable
    from google import genai
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents="Reply with: 'BC Rental Agent ready.' and nothing else."
    )
    print(f"✅ Gemini connected: {response.text.strip()}")

    print("\n✅ Day 1 complete. Environment is working.")

if __name__ == "__main__":
    main()
```

Run: `python main.py`

If both lines print with ✅ — Day 1 is done.

---

### Hour 8 (4:30–5:30pm) — Reflect and Write LEARNINGS.md

Open `LEARNINGS.md` and write answers to these questions **without looking at your code**:

```markdown
# LEARNINGS.md

## Day 1 — [Today's Date]

### What I built today
-

### 3 things I now understand that I didn't this morning
1.
2.
3.

### What confused me and how I resolved it (or how it's still open)
-

### The ReAct loop in my own words (explain as if to a friend)
[Write 3-5 sentences]

### Why does the tool description matter so much?
[Write 2-3 sentences]

### One thing I want to explore tomorrow morning before building
-
```

This is not optional homework — it's the actual learning mechanism. If you skip it, you'll have run code without retaining anything.

---

## Day 1 Success Criteria

By end of Day 1 you should have:

- [ ] API key from AI Studio working
- [ ] `bc-rental-agent/` project skeleton created
- [ ] `experiments/verify_key.py` prints "API key works!"
- [ ] `experiments/hello_gemini.py` shows different outputs with/without system prompt
- [ ] `experiments/first_tool_call.py` shows the agent calling the tool and synthesizing an answer
- [ ] `experiments/structured_output.py` returns a valid `ListingAnalysis` Pydantic object
- [ ] `src/models.py` written with all 5 schemas
- [ ] `python main.py` runs cleanly with two ✅ lines
- [ ] `LEARNINGS.md` has a Day 1 entry written from memory

If all 9 boxes are checked, you're ready for Day 2.

---

## Quick Help Reference

**If the API returns a 429 error:** Wait 60 seconds, try again. On the free tier this is normal.

**If you see `ModuleNotFoundError`:** Your virtual environment isn't activated. Run `source venv/bin/activate` first.

**If `response.text` gives an AttributeError:** The model returned a tool call instead of text. Check `response.candidates[0].content.parts` — there's a `function_call` in there.

**If Pydantic gives a `ValidationError`:** The model returned JSON that doesn't match your schema. Print `response.text` raw to see what it actually returned.

**Anytime you're stuck:** Copy the error message and the code that caused it, and ask me. That's what I'm here for.
