# Day 2 — Complete Guide: Deep Dive into Prompts & Requirements Parsing

---

## 🎯 The Goal for Today
Yesterday you learned the mechanics: how to ping the Gemini API and how to use Pydantic to force JSON outputs. You also got a head start and built `src/models.py` (which was originally a Day 2 task—great job!).

Today is about **Intelligence**. You are going to build the very first active component of your agent: `src/requirements_parser.py`. 
You will give the AI a messy, human-written sentence like *"I want a 2-bed near Broadway for under 3 grand, absolutely no basements,"* and force the AI to cleanly translate that into your `Requirements` schema.

---

## 📚 Morning Reading List (9:00am - 11:00am)

You only have two things to research this morning. Spend about 30 minutes reading and the rest of the time thinking about how you'll apply them.

**1. Prompt Engineering Strategies (Focus on "Few-Shot" and "Chain of Thought")**
* **Reading Link:** [Google's Official Prompting Strategies Guide](https://ai.google.dev/gemini-api/docs/prompting-strategies) (Read the sections on "Few-Shot Prompting" and "Chain of Thought").
* **Few-Shot Prompting**: This is the technique of giving the AI 2 or 3 examples of inputs and desired outputs inside the prompt *before* you give it the actual task. It is the #1 way to improve accuracy.
* **Chain of Thought**: Telling the AI to "think step by step" before it outputs the final JSON.

**2. Handling Vague Inputs (Mental Exercise)**
* Think about edge cases. What if a user says *"I want a cheap apartment"*? "Cheap" is not an integer. How will your prompt tell the AI to handle missing or vague variables for your `Requirements` schema?

---

## 🔨 Afternoon Build Session (11:00am - 3:00pm)

### Hour 3-4: Build `src/requirements_parser.py`

This is your main engineering task for the day. You are going to create a function that takes a plain string and returns a Pydantic `Requirements` object.

```python
# src/requirements_parser.py
import os
from google import genai
from google.genai import types
from .models import Requirements

def parse_requirements(user_input: str) -> Requirements:
    """
    Takes a messy natural language string from the user and uses Gemini 
    to convert it into a structured Requirements object.
    """
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    
    # TODO: Write a highly detailed system instruction.
    # Tell the AI how to handle missing data (e.g., if no walk time is specified, default to 15).
    # Tell it what constitutes a "hard constraint" vs a "preference".
    system_instruction = """
    You are an expert real estate assistant. Your job is to extract search requirements...
    (Add your prompt engineering here!)
    """

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=Requirements,
            system_instruction=system_instruction
        ),
        contents=user_input
    )
    
    # Parse the response back into our Pydantic object
    return Requirements.model_validate_json(response.text)
```

**Your Mission:**
1. Create the file and paste the framework above.
2. Spend time writing an incredible `system_instruction`. 
3. Run quick tests at the bottom of the file to see if it correctly extracts things like `max_price`, `target_station`, and `veto_conditions`.

---

## 🔗 Evening Integration (3:30pm - 5:30pm)

### Hour 5-6: Wire it to `main.py`

Now that your parser works, let's plug it into the engine! Update your `main.py` to actually take user input from the terminal and print out the parsed results.

```python
# main.py
import os
from dotenv import load_dotenv

def main():
    load_dotenv()
    print("BC Rental Research Agent")
    print("=" * 40)

    from src.requirements_parser import parse_requirements

    # 1. Ask the user what they want
    print("\nTell me what you're looking for.")
    print("Example: '2-bed near Broadway SkyTrain, max 2800, no basement'")
    user_input = input("> ")

    # 2. Parse it using your new tool
    print("\nThinking...")
    reqs = parse_requirements(user_input)

    # 3. Print the result nicely!
    print("\n✅ Understood! Here is your structured search profile:")
    print(f"- Budget: Up to ${reqs.max_price}")
    print(f"- Bedrooms: {reqs.bedrooms}")
    print(f"- Target Station: {reqs.target_station} (Max {reqs.max_walk_minutes} min walk)")
    print(f"- Vetoes: {reqs.veto_conditions}")

if __name__ == "__main__":
    main()
```

**Test it vigorously!**
Run `python main.py` and try throwing weird edge cases at it:
* *"I want a 1 bedroom in Burnaby under 2000"* (Normal)
* *"I have a dog and hate stairs"* (How does it handle the vetoes?)
* *"Find me a place"* (What happens when it has NO data? Does your prompt handle this gracefully?)

### Hour 7-8: Reflection & Concepts Journal

1. Update your `LEARNINGS.md` for Day 2. Answer this specific question: *"What happens when the model gets a vague requirement, and how did I handle it in my prompt?"*
2. Update your `Concepts_Journal.md` with any new techniques you learned about Prompt Engineering (like Few-Shot or Chain of Thought).

---

## ✅ Day 2 Success Criteria
- [ ] `src/requirements_parser.py` is written and working.
- [ ] You have written a robust system prompt that handles missing or vague information gracefully.
- [ ] `main.py` is updated to take CLI input using `input("> ")`.
- [ ] You have successfully tested 5 completely different edge-case inputs in your terminal.
- [ ] `LEARNINGS.md` is updated.
