import chromadb
from chunk_and_embed import chunk_documents, embed_chunks
from ingest import load_all_documents

CHROMA_PATH = "chroma_db"
COLLECTION_NAME = "who_guidelines"


def store_in_chromadb(chunks):
    """Store chunks and their embeddings in a persistent ChromaDB collection."""
    client = chromadb.PersistentClient(path=CHROMA_PATH)

    # Delete old collection if it exists, so re-runs don't duplicate data
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass

    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"description": "WHO health guidelines - HIV, TB, malaria, reproductive/maternal health"}
    )

    ids = [f"chunk_{i}" for i in range(len(chunks))]
    documents = [c["text"] for c in chunks]
    embeddings = [c["embedding"] for c in chunks]
    metadatas = [{"source": c["source"], "page": c["page"]} for c in chunks]

    # Chroma has a max batch size for adds, so we insert in batches
    batch_size = 500
    for i in range(0, len(chunks), batch_size):
        collection.add(
            ids=ids[i:i + batch_size],
            documents=documents[i:i + batch_size],
            embeddings=embeddings[i:i + batch_size],
            metadatas=metadatas[i:i + batch_size]
        )
        print(f"Stored {min(i + batch_size, len(chunks))}/{len(chunks)} chunks")

    print(f"\nDone. Collection '{COLLECTION_NAME}' now has {collection.count()} chunks.")
    return collection


if __name__ == "__main__":
    print("Loading and chunking documents...")
    documents = load_all_documents()
    chunks = chunk_documents(documents)
    print(f"Total chunks: {len(chunks)}")

    print("\nGenerating embeddings (this will take a while due to rate limiting)...")
    chunks = embed_chunks(chunks)

    print("\nStoring in ChromaDB...")
    store_in_chromadb(chunks)