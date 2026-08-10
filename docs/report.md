# Healthcare RAG Assistant — Project Report

**Author:** Mansoor Khan
**Date:** August 2026
**Repository:** healthcare-rag-assistant

---

## 1. Introduction and Problem Statement

WHO publishes hundreds of detailed clinical guideline documents covering a wide range of health topics. While comprehensive, these documents are long (often 100+ pages), and finding a specific recommendation buried inside one requires manual searching and domain familiarity.

This project builds a Retrieval-Augmented Generation (RAG) assistant that lets a user ask a health-related question in plain language and receive a direct answer grounded strictly in official WHO guideline text, with citations back to the exact source document and page. The goal is not to replace the guidelines, but to make their content faster and easier to query accurately - while explicitly refusing to answer when the underlying documents don't cover a topic, rather than guessing.

**Scope:** Given WHO's guidelines library spans hundreds of documents with no fixed boundary, the project was deliberately scoped to 6 documents across two health domains - infectious disease (HIV, bloodstream infections) and reproductive health (cervical cancer screening, contraceptive use) - to keep the system high-quality and fully testable within the project timeline, rather than attempting shallow coverage of an unbounded corpus.

## 2. Design Decisions

### 2.1 LLM: Ollama (local, Llama 3.2 3B)

**Options considered:** Claude API, OpenAI API, local models via Ollama.

**Why not Claude/OpenAI:** Both require a payment method attached to generate an API key. For a project with no budget and a hard deadline, this introduced unnecessary risk (billing setup delays, dependency on an external paid service for a health-information tool). A local model removes that dependency entirely.

**Why Ollama specifically:** Ollama is the simplest way to run open-weight LLMs locally with a clean Python API, no server management, and no internet dependency once the model is downloaded.

**Why OLlama 3.2 3B specifically:** It's small enough to run on a standard laptop CPU with reasonable latency, while still being instruction-tuned well enough to reliably follow a strict system prompt (grounding rules, citation format, refusal behavior). Larger local models (e.g. OLlama 3.1 8B) were also tested and work, but 3B was sufficient for this task and faster to iterate with.

**Trade-off I can defend:** A 3B model has less general reasoning capability than Claude or GPT-4-class models. This matters less here than it would in an open-ended chat assistant, because **the task itself is narrow and constrained** - "summarize and cite only what's in this context" is a much easier task than open-domain reasoning, and the system prompt does most of the work by removing the need for the model to decide *what* to do, only *how* to phrase it. If asked "would a bigger model do better?" - yes, likely more fluent and nuanced answers, but the core grounding/citation behavior is enforced by the prompt design, not the model's scale, and was validated empirically (see Section 4).

### 2.2 Embedding Model: Voyage AI (voyage-3)

**Options considered:** OpenAI embeddings, open-source sentence-transformers (local), Voyage AI.

**Why not OpenAI embeddings:** Same payment-method barrier as OpenAI's LLM API.

**Why not local sentence-transformers:** Genuinely competitive on cost (free) and would have been a reasonable choice. Voyage was preferred because it's purpose-built and benchmarked specifically for retrieval/RAG tasks (not a general-purpose embedding repurposed for search), and its free tier (200M tokens) covers this project's usage many times over (this project used roughly ~350K-450K tokens total across ~2,300 chunks) - so the "cost" argument for the local alternative doesn't actually apply here.

**Why voyage-3 specifically, and the query/document distinction:** Voyage's API distinguishes `input_type="document"` (used when embedding the corpus once, at ingestion time) from `input_type="query"` (used when embedding the user's question at search time). This asymmetric embedding is a deliberate retrieval-quality feature - documents and queries are phrased very differently (a guideline paragraph vs. a short question), so embedding them with awareness of that role improves how well a query vector aligns with the document vectors it should match. If asked "why not just embed everything the same way?" - that's the standard/older approach, and it works, but this asymmetric approach is a specific advantage of choosing a retrieval-focused embedding provider over a general-purpose one.

### 2.3 Vector Database: ChromaDB

**Options considered:** ChromaDB, FAISS, Pinecone, Weaviate.

**Why not Pinecone/Weaviate (cloud-hosted):** Both are built for production workloads at a scale (millions of vectors, multi-user, high availability) far beyond this project's ~2,300 chunks. They also introduce a network dependency and, for Pinecone, billing - unnecessary complexity for a project this size. If asked "wouldn't Pinecone be more 'production quality'?" - production-quality means matching the tool to the actual scale and requirements, not defaulting to the most powerful option; over-engineering the storage layer for a 6-document corpus would be a worse design decision, not a better one.

**Why not FAISS:** FAISS is a similarity-search *library*, not a database - it doesn't natively store metadata (source filename, page number) alongside vectors. Since citations are a hard requirement, I would have had to build a separate metadata-tracking layer myself. ChromaDB provides this out of the box.

**Why ChromaDB specifically:** It's local (no network dependency, no cost), persists to disk (embeddings survive between runs, so the ~80-minute rate-limited embedding step only had to be done once per document), and its metadata filtering was used directly to fix a data-quality bug during development (deleting and re-ingesting just one corrupted document's chunks via `collection.delete(where={"source": filename})`, without touching the other five documents).

### 2.4 Chunk Size: 1,100 characters, 150-character overlap

**How this was decided:** Started at 700 characters (a common default), then increased to 1,100 after observing during testing that WHO clinical recommendations are frequently multi-sentence and sometimes span what would have been two separate 700-character chunks - fragmenting a single recommendation reduces the chance that a query retrieves the *complete* recommendation in one chunk.

**Why not larger (e.g. 2,000+):** Larger chunks reduce retrieval precision - a chunk covering multiple unrelated points dilutes the similarity signal for any one of them, and increases the chance of pulling in irrelevant text alongside the relevant sentence. It also directly increases embedding cost/time per chunk, which mattered given free-tier rate limits (10K tokens/minute).

**Why 150-character overlap:** Prevents context loss exactly at a chunk boundary - without overlap, a sentence split across two chunks can lose meaning in both halves. 150 characters (roughly one to two sentences) is enough to preserve that boundary context without meaningfully increasing storage/embedding cost.

**If asked "how would you validate this is the right number?":** The honest answer - this was tuned empirically by inspecting sample chunks and retrieval results (see Section 4's table-extraction finding, which was caught this way), not through a formal grid search, which would be a reasonable next step with more time (see Section 6).

### 2.5 Document Loader: pypdf with a PyMuPDF fallback, repaired via pikepdf when needed

**Why pypdf as the primary tool:** Lightweight, pure-Python, no external binary dependencies, and successfully parsed 5 of the 6 source documents without issue.

**Why a fallback instead of switching entirely to a different library:** One document (`hiv_service_delivery.pdf`) failed with a zlib decompression error under pypdf specifically - this is a known class of issue where some PDF generators produce a technically valid file that not every parser's decompression handling agrees with. Rather than assume PyMuPDF would be strictly better for *all* documents (it has its own trade-offs, like Different text ordering in complex layouts), a fallback preserves pypdf's simplicity for the documents it handles fine, and only invokes a heavier alternative when needed.

**Why pikepdf was needed on top of that:** Even PyMuPDF failed on this specific file with the same underlying zlib error, confirming the issue was in the file's internal structure, not a library limitation. `pikepdf` re-writes the PDF's internal object structure cleanly (this is the same category of fix as "open in a PDF editor and re-save"), which resolved the parsing failure for both other libraries afterward. This was diagnosed methodically - confirmed the file opened fine in a normal PDF viewer (ruling out actual corruption) before concluding it was a structural/parser-compatibility issue rather than a bad download.

## 3. Architecture

```mermaid
flowchart TD
    A[WHO Guideline PDFs] -->|pypdf / PyMuPDF| B[Text Extraction<br/>page-tracked]
    B -->|RecursiveCharacterTextSplitter| C[Chunking<br/>1100 chars, 150 overlap]
    C -->|Voyage AI embed - document| D[Embeddings]
    D --> E[(ChromaDB<br/>persistent vector store)]

    F[User Question] -->|Voyage AI embed - query| G[Query Embedding]
    G -->|similarity search| E
    E -->|top-5 relevant chunks + metadata| H[Retrieved Context]
    H --> I[Ollama - Llama 3.2 3B<br/>system prompt enforces:<br/>grounding, citations, refusal]
    I --> J[Answer + Citations]
    J --> K[Streamlit UI]
```

**Pipeline stages:**
1. **Ingestion:** PDFs are read page-by-page, preserving page numbers for later citation.
2. **Chunking:** Page text is split into overlapping chunks.
3. **Embedding + Storage:** Each chunk is embedded (Voyage AI) and stored in ChromaDB along with its source filename and page number as metadata.
4. **Retrieval:** A user's question is embedded the same way and compared against stored chunk embeddings via similarity search; the top 5 most relevant chunks are returned.
5. **Generation:** Retrieved chunks are assembled into a context block and passed to the LLM along with a system prompt that enforces answering only from context, citing sources, and explicitly signaling when the context is insufficient.
6. **UI:** A Streamlit interface takes the question, displays the generated answer, and lists sources - only when the model actually used them to answer.

## 4. Findings and Results

- **Grounding works reliably.** Tested against both in-scope questions (HIV service delivery, cervical cancer screening) and an intentionally out-of-scope question ("What is the capital of France?"). In every case, the model either answered using cited context or explicitly stated the context was insufficient - it did not hallucinate an answer in the out-of-scope case.
- **A data quality issue was caught via testing, not assumed.** One source PDF (`hiv_service_delivery.pdf`) initially contained the wrong document's content entirely (traced to a mismatched download). This was only discovered because a retrieval test for an HIV service-delivery question returned zero results from that file - a reminder that RAG output quality is only as good as the underlying corpus, and that testing retrieval, not just generation, matters.
- **Tables extract poorly with simple text-based PDF parsing.** A recommendations summary table lost its row/column structure during extraction, collapsing into a repeated column of status labels ("Revalidated") with the actual recommendation text lost. This is a known limitation of plain-text PDF extraction and is flagged as a future improvement (see Section 6).
- **Rate-limited embedding is workable but slow at scale.** Voyage AI's free tier (3 RPM / 10K TPM) required careful batching and throttling; the full 6-document corpus (2,284 chunks) took roughly 75-90 minutes to embed under these constraints. This is a real cost/time trade-off worth being explicit about when choosing to stay on a free tier for a time-boxed project.

## 5. Conclusion

The system meets all stated requirements: it ingests documents, retrieves relevant content for a question, generates answers grounded in that retrieved context, cites sources, and provides a usable interface. Testing specifically targeted the hardest requirement - grounding and refusal - rather than only demonstrating "happy path" queries, and confirmed the system behaves correctly in both cases.

The most significant lesson from this project was that RAG quality depends heavily on the ingestion pipeline, not just the retrieval/generation logic - a single mis-ingested document silently degraded answers for an entire topic area until caught by deliberate testing.

## 6. Future Improvements

- Dedicated table extraction (e.g. `camelot`, `pdfplumber`) for documents with structured recommendation tables
- Expand corpus beyond the current 6-document scope once not time/rate-limit constrained
- Add a similarity-score threshold to suppress retrieval of clearly irrelevant chunks, rather than always returning top-5
- Swap in a larger LLM (e.g. via a paid API) for comparison against the local model's answer quality