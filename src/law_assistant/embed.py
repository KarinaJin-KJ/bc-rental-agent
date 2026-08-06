"""
File: src/law_assistant/embed.py
Purpose: Takes the raw text chunks of the BC RTA and converts them into
         mathematical vectors (embeddings) using Gemini. Stores them in ChromaDB.
"""
import os
import chromadb
from google import genai
from google.genai import types
from src.law_assistant.ingest import load_or_create_chunks
from dotenv import load_dotenv

load_dotenv()

# I define the path where ChromaDB will save the database files locally.
CHROMA_DB_DIR = "data/chroma_db"
COLLECTION_NAME = "bc_rta_collection"

def build_vector_db():
    """
    Initializes ChromaDB, fetches the text chunks, and embeds them.
    """
    print("Connecting to local ChromaDB...")
    # Step 1: Connect to the Database
    # I use PersistentClient so the database saves to my hard drive.
    # If I used Client(), it would erase itself every time the script stops!
    db_client = chromadb.PersistentClient(path=CHROMA_DB_DIR)
    
    # I get or create a specific "folder" (collection) in the database for the RTA.
    # I explicitly specify cosine similarity for text semantic search.
    collection = db_client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"}
    )
    
    # Step 2: Load the Chunks
    # I call my orchestrator function from ingest.py.
    # It returns a list of dictionaries.
    chunks = load_or_create_chunks()
    
    # Step 3: Check if already embedded
    # I don't want to waste API calls and money if the database is already full.
    if collection.count() >= len(chunks):
        print(f"Database already contains {collection.count()} vectors. Skipping embedding.")
        return collection
        
    print(f"Embedding {len(chunks)} chunks using Gemini...")
    
    # Step 4: Setup Gemini Client
    ai_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    
    # Step 5: Extract Data for ChromaDB
    # ChromaDB expects three separate lists: one for IDs, one for text, one for metadata.
    # I will loop through my chunks and separate them into these lists.
    ids = []
    documents = []
    metadatas = []
    
    for chunk in chunks:
        ids.append(chunk["id"])
        documents.append(chunk["text"])
        metadatas.append(chunk["metadata"])
        
    # Step 6: Generate Embeddings (The Math)
    # The new Gemini SDK treats a list of strings as a single document!
    # So we must loop through our documents and embed them one by one to get 8 separate math vectors.
    embeddings = []
    for doc in documents:
        res = ai_client.models.embed_content(
            model='gemini-embedding-2',
            contents=doc,
            config=types.EmbedContentConfig(task_type="RETRIEVAL_DOCUMENT")
        )
        if res.embeddings and res.embeddings[0].values:
            embeddings.append(res.embeddings[0].values)
        else:
            embeddings.append([0.0] * 768) # Fallback if API fails on a chunk
    
    # Step 7: Save to ChromaDB
    # I add everything into the database. Chroma handles the actual storage.
    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings  # type: ignore
    )
    
    print(f"Successfully embedded and saved {collection.count()} chunks to ChromaDB!")
    return collection

if __name__ == "__main__":
    build_vector_db()
