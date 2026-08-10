import os
import time
from pathlib import Path
from dotenv import load_dotenv
import voyageai
from langchain_text_splitters import RecursiveCharacterTextSplitter
from ingest import load_all_documents

load_dotenv()

voyage_client = voyageai.Client(api_key=os.getenv("VOYAGE_API_KEY"))

CHUNK_SIZE = 1100
CHUNK_OVERLAP = 150


def chunk_documents(documents):
    """Split each document's pages into overlapping text chunks, keeping track of source and page."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""]
    )

    all_chunks = []

    for doc in documents:
        for page in doc["pages"]:
            page_chunks = splitter.split_text(page["text"])
            for chunk_text in page_chunks:
                all_chunks.append({
                    "text": chunk_text,
                    "source": doc["source"],
                    "page": page["page_number"]
                })

    return all_chunks


def embed_chunks(chunks, batch_size=30):
    """Generate embeddings for all chunks using Voyage AI, throttled to stay within free-tier rate limits (3 RPM, 10K TPM)."""
    texts = [c["text"] for c in chunks]
    all_embeddings = []
    total_batches = (len(texts) + batch_size - 1) // batch_size

    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]
        batch_num = i // batch_size + 1
        print(f"Embedding batch {batch_num}/{total_batches} ({len(batch)} chunks)...")

        result = voyage_client.embed(batch, model="voyage-3", input_type="document")
        all_embeddings.extend(result.embeddings)

        if batch_num < total_batches:
            time.sleep(65)  # stay safely under both 3 RPM and 10K TPM limits

    for chunk, embedding in zip(chunks, all_embeddings):
        chunk["embedding"] = embedding

    return chunks


if __name__ == "__main__":
    print("Loading documents...")
    documents = load_all_documents()

    print("\nChunking documents...")
    chunks = chunk_documents(documents)
    print(f"Total chunks created: {len(chunks)}")
    print(f"Sample chunk: {chunks[0]['text'][:200]}")
    print(f"Source: {chunks[0]['source']}, Page: {chunks[0]['page']}")

    print("\nGenerating embeddings...")
    chunks_with_embeddings = embed_chunks(chunks)
    print(f"\nDone. Each chunk now has an embedding of length {len(chunks_with_embeddings[0]['embedding'])}")