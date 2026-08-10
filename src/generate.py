import ollama
from retrieve import retrieve_relevant_chunks

MODEL_NAME = "llama3.2:3b"

SYSTEM_PROMPT = """You are a healthcare information assistant that answers questions using only the provided WHO guideline excerpts.

Rules:
1. Answer ONLY using information from the provided context. Do not use outside knowledge.
2. If the context doesn't contain enough information to answer the question, your response must start with exactly this line: INSUFFICIENT_CONTEXT
   Then, on a new line, briefly explain what the context does cover instead.
3. Always cite your sources using the format [Source: filename, page X] after the relevant statement, when you do answer.
4. Be concise and direct. This is a clinical reference tool, not a conversation.
5. This is informational only, not a substitute for professional medical judgment - do not phrase answers as direct medical advice to an individual patient."""


def build_context(chunks):
    """Format retrieved chunks into a context block with citations."""
    context_parts = []
    for chunk in chunks:
        context_parts.append(
            f"[Source: {chunk['source']}, page {chunk['page']}]\n{chunk['text']}"
        )
    return "\n\n---\n\n".join(context_parts)


def answer_question(query, top_k=5):
    """Retrieve relevant chunks and generate a grounded answer using Ollama."""
    chunks = retrieve_relevant_chunks(query, top_k=top_k)
    context = build_context(chunks)

    user_prompt = f"""Context from WHO guidelines:

{context}

Question: {query}

Answer the question using only the context above, with citations."""

    response = ollama.chat(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt}
        ]
    )

    answer_text = response["message"]["content"]
    is_grounded = "INSUFFICIENT" not in answer_text[:50].upper()

    return {
        "answer": answer_text,
        "grounded": is_grounded,
        "sources": [{"source": c["source"], "page": c["page"]} for c in chunks]
    }

if __name__ == "__main__":
    test_query = "What are the recommendations for cervical cancer screening?"
    result = answer_question(test_query)

    print(f"Query: {test_query}\n")
    print(f"Answer:\n{result['answer']}\n")
    print("Sources used for retrieval:")
    for s in result["sources"]:
        print(f"  - {s['source']}, page {s['page']}")