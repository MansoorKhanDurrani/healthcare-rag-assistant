import os
import chromadb
import voyageai
from dotenv import load_dotenv

load_dotenv()

voyage_client = voyageai.Client(api_key=os.getenv("VOYAGE_API_KEY"))
chroma_client = chromadb.PersistentClient(path="chroma_db")
collection = chroma_client.get_collection("who_guidelines")


def retrieve_relevant_chunks(query, top_k=5):
    """Embed the user's query and retrieve the most relevant chunks from ChromaDB."""
    query_embedding = voyage_client.embed(
        [query], model="voyage-3", input_type="query"
    ).embeddings[0]

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k
    )

    chunks = []
    for i in range(len(results["documents"][0])):
        chunks.append({
            "text": results["documents"][0][i],
            "source": results["metadatas"][0][i]["source"],
            "page": results["metadatas"][0][i]["page"],
            "distance": results["distances"][0][i]
        })

    return chunks


if __name__ == "__main__":
    test_query = "What are the recommendations for HIV service delivery?"
    results = retrieve_relevant_chunks(test_query)

    print(f"Query: {test_query}\n")
    for i, chunk in enumerate(results, 1):
        print(f"--- Result {i} (source: {chunk['source']}, page: {chunk['page']}, distance: {chunk['distance']:.4f}) ---")
        print(chunk["text"][:200])
        print()