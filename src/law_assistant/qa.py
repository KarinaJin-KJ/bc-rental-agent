"""
File: src/law_assistant/qa.py
Purpose: The final RAG step. Takes a user question, searches ChromaDB for the law,
         and uses Gemini (Generative) to answer the question using only that law.
"""
import os
import chromadb
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

CHROMA_DB_DIR = "data/chroma_db"
COLLECTION_NAME = "bc_rta_collection"

def answer_legal_question(user_question: str) -> str:
    """
    Full RAG Pipeline:
    1. Embeds the user question (RETRIEVAL_QUERY).
    2. Searches ChromaDB for the most relevant law.
    3. Asks Gemini to answer the question using the retrieved law.
    """
    
    # ---------------------------------------------------------
    # PHASE 1: RETRIEVAL
    # ---------------------------------------------------------
    # Step 1: Connect to ChromaDB
    db_client = chromadb.PersistentClient(path=CHROMA_DB_DIR)
    collection = db_client.get_collection(name=COLLECTION_NAME)
    
    # Step 2: Setup Gemini Client
    ai_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

    # Step 3: Embed the user_question. 
    # CRITICAL: We must use task_type="RETRIEVAL_QUERY" this time!
    response = ai_client.models.embed_content(
        model='gemini-embedding-2',
        contents=user_question,
        config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY")
    )
    
    # Step 4: Search ChromaDB for the closest math vector.
    # We add safety checks so the IDE knows response.embeddings isn't None
    query_vector = (response.embeddings or [])[0].values
    if query_vector is None:
        return "Error: Could not embed question."
        
    results = collection.query(
        query_embeddings=[query_vector],
        n_results=1
    )
    
    # ---------------------------------------------------------
    # PHASE 2: GENERATION (The AI Brain)
    # ---------------------------------------------------------
    # Step 5: Extract the actual English text of the law from the ChromaDB search results.
    # The IDE worries that results["documents"] could be None, so we add a fallback box.
    safe_documents = results.get("documents") or [["No law found."]]
    retrieved_law = safe_documents[0][0]
    
    # Step 6: Create a Prompt Template.
    # This is an f-string where we combine the User's Question and the Retrieved Law.
    # We must explicitly tell the AI: "Only use the provided law to answer."
    prompt_template = f"""
You are an expert legal assistant for the British Columbia Residential Tenancy Act (RTA).
Your job is to answer the user's question using ONLY the legal text provided below.
If the provided legal text does not contain the answer, you must say "I don't know based on the provided law."
Do not use any outside knowledge.

Provided Legal Text:
{retrieved_law}

User Question:
{user_question}
"""
    
    # Step 7: Generate the final answer using the Generative Model (e.g., gemini-2.5-flash)
    final_response = ai_client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt_template
    )
    
    # The IDE warns that final_response.text could be None if the AI crashes.
    return final_response.text or "Error: The AI did not generate a response."

if __name__ == "__main__":
    test_question = "How much can a landlord charge for a security deposit?"
    print(f"QUESTION: {test_question}\n")
    
    answer = answer_legal_question(test_question)
    print(f"ANSWER:\n{answer}")
