from fastmcp import FastMCP
import chromadb
from chromadb.utils import embedding_functions
from pathlib import Path
import pypdf
import os
import asyncio  # Added asyncio

# Create MCP server
mcp = FastMCP("Local RAG")

# Constants
DB_PATH = os.path.abspath("./chroma_db")
COLLECTION_NAME = "knowledge_base"
embedding_function = embedding_functions.DefaultEmbeddingFunction()


def get_collection_sync():
    """Sync helper to get collection (runs in thread)."""
    client = chromadb.PersistentClient(path=DB_PATH)
    return client.get_or_create_collection(
        name=COLLECTION_NAME, embedding_function=embedding_function
    )


def process_ingestion_sync(file_path: str):
    """Heavy lifting function to run in a separate thread."""
    path = Path(file_path)
    if not path.exists():
        return f"Error: File '{file_path}' not found."

    # 1. Extract Text
    text = ""
    try:
        if path.suffix.lower() == ".pdf":
            with open(path, "rb") as f:
                reader = pypdf.PdfReader(f)
                for page in reader.pages:
                    text += page.extract_text() + "\n"
        else:
            text = path.read_text(encoding="utf-8")
    except Exception as e:
        return f"Error reading file: {str(e)}"

    if not text.strip():
        return "File is empty or text could not be extracted."

    # 2. Chunking
    chunk_size = 1000
    chunks = [text[i : i + chunk_size] for i in range(0, len(text), chunk_size)]

    # 3. Store (Embedding generation happens here)
    try:
        collection = get_collection_sync()
        ids = [f"{path.name}_chunk_{i}" for i in range(len(chunks))]
        metadatas = [
            {"source": str(path), "chunk_index": i} for i in range(len(chunks))
        ]

        collection.upsert(documents=chunks, ids=ids, metadatas=metadatas)
        return f"✅ Successfully ingested '{path.name}'. Stored {len(chunks)} chunks."
    except Exception as e:
        return f"Database Error: {str(e)}"


@mcp.tool()
async def ingest_document(file_path: str) -> str:
    """
    Starts ingestion in the background. Returns immediately so the client doesn't timeout.
    """
    path = Path(file_path)
    if not path.exists():
        return f"Error: File '{file_path}' not found."

    # Define a callback to handle the result (logging only)
    def background_task():
        try:
            result = process_ingestion_sync(file_path)
            print(
                f"Background Task Finished: {result}"
            )  # This prints to your server console
        except Exception as e:
            print(f"Background Task Failed: {e}")

    # create_task schedules it on the loop but DOES NOT await it
    asyncio.create_task(asyncio.to_thread(background_task))

    return f"🚀 Ingestion started for '{path.name}'. This runs in the background. Check 'list_ingested_files' in a few moments to see if it's done."


@mcp.tool()
async def search_knowledge_base(query: str, n_results: int = 7) -> str:
    """Semantically search the knowledge base (Async wrapper)."""

    def search_sync():
        try:
            collection = get_collection_sync()
            results = collection.query(query_texts=[query], n_results=n_results)

            if not results["documents"] or not results["documents"][0]:
                return "No relevant information found."

            output = [f"🔍 Found matches for '{query}':\n"]
            documents = results["documents"][0]
            metadatas = results["metadatas"][0]

            for i, doc in enumerate(documents):
                source = metadatas[i].get("source", "Unknown")
                output.append(
                    f"--- Match {i + 1} ({os.path.basename(source)}) ---\n{doc}\n"
                )
            return "\n".join(output)
        except Exception as e:
            return f"Search Error: {str(e)}"

    return await asyncio.to_thread(search_sync)


@mcp.tool()
async def list_ingested_files() -> str:
    """List files (Async wrapper)."""

    def list_sync():
        try:
            collection = get_collection_sync()
            result = collection.get(include=["metadatas"])
            if not result["metadatas"]:
                return "Knowledge base is empty."
            sources = set(
                meta["source"]
                for meta in result["metadatas"]
                if meta and "source" in meta
            )
            return "📂 Files in Knowledge Base:\n" + "\n".join(
                f"- {os.path.basename(s)}" for s in sources
            )
        except Exception as e:
            return f"Error: {str(e)}"

    return await asyncio.to_thread(list_sync)


@mcp.tool()
def reset_knowledge_base() -> str:
    """Clear data (Fast enough to remain sync)."""
    try:
        client = chromadb.PersistentClient(path=DB_PATH)
        client.delete_collection(COLLECTION_NAME)
        return "✅ Knowledge base wiped."
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.prompt("local_rag_persona")
def read_prompt() -> str:
    return "I am a local rag. I can search the knowledge base and ingest documents."


if __name__ == "__main__":
    mcp.run(transport="stdio")
