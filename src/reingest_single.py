import os
from pathlib import Path
from dotenv import load_dotenv
import chromadb
import voyageai
from ingest import extract_text_from_pdf
from chunk_and_embed import chunk_documents, embed_chunks

load_dotenv()

TARGET_FILE = "hiv_service_delivery.pdf"
RAW_PDF_DIR = Path("data/raw_pdfs")

chroma_client = chromadb.PersistentClient(path="chroma_db")
collection = chroma_client.get_collection("who_guidelines")


def reingest_file(filename):
    print(f"Removing old chunks for '{filename}' from ChromaDB...")
    collection.delete(where={"source": filename})
    print(f"Remaining chunks in collection: {collection.count()}")

    print(f"\nRe-extracting text from '{filename}'...")
    pdf_path = RAW_PDF_DIR / filename
    pages = extract_text_from_pdf(pdf_path)
    print(f"Extracted {len(pages)} pages")

    document = [{"source": filename, "pages": pages}]

    print("\nChunking...")
    chunks = chunk_documents(document)
    print(f"Total new chunks: {len(chunks)}")
    print(f"Sample: {chunks[0]['text'][:200]}")

    print("\nEmbedding (throttled)...")
    chunks = embed_chunks(chunks)

    print("\nAdding to ChromaDB...")
    ids = [f"hivservice_chunk_{i}" for i in range(len(chunks))]
    documents = [c["text"] for c in chunks]
    embeddings = [c["embedding"] for c in chunks]
    metadatas = [{"source": c["source"], "page": c["page"]} for c in chunks]

    collection.add(ids=ids, documents=documents, embeddings=embeddings, metadatas=metadatas)
    print(f"\nDone. Collection now has {collection.count()} total chunks.")


if __name__ == "__main__":
    reingest_file(TARGET_FILE)