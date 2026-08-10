# Healthcare RAG Assistant

A production-quality Retrieval-Augmented Generation (RAG) system for querying WHO health guidelines. Ask a question in natural language, get an answer grounded strictly in official WHO documentation, with citations back to the exact source and page — and an honest "I don't know" when the documents don't cover it.

## Problem Statement

WHO publishes hundreds of detailed clinical guideline documents, but finding a specific recommendation inside a 100+ page PDF is slow and error-prone. This assistant lets a user ask a question in plain language and get a direct, cited answer pulled from the actual guideline text — not a generic or hallucinated response.

## Scope

Focused on two health domains, 6 documents total, to keep the system high-quality and fully testable within the project timeline rather than attempting shallow coverage of WHO's entire, unbounded guidelines library:

**Infectious Disease:**
- Consolidated HIV guidelines: service delivery
- WHO guidelines on the management of advanced HIV disease
- Guidelines for the prevention of bloodstream infections (central venous catheters)

**Reproductive Health:**
- WHO guideline for screening and treatment of cervical pre-cancer lesions
- Selected practice recommendations for contraceptive use
- Medical eligibility criteria for contraceptive use

## Architecture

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

## Architecture Decisions

| Component | Choice | Reasoning |
|---|---|---|
| **LLM** | Ollama (local, Llama 3.2 3B) | Zero cost, no API key/payment required, keeps health-query data on-device; narrow task (cite from context) doesn't need frontier-model reasoning |
| **Embedding model** | Voyage AI (voyage-3) | Purpose-built for retrieval; distinguishes query vs. document embeddings for better match quality; free tier easily covers this project's usage |
| **Vector database** | ChromaDB | Local, persistent, built-in metadata support (powers citations); right-sized for ~2,300 chunks vs. Pinecone/FAISS which are overkill or missing metadata support |
| **Chunk size** | 1,100 characters, 150 overlap | Keeps multi-sentence clinical recommendations intact; overlap prevents context loss at boundaries; tuned empirically after starting at 700 |
| **UI** | Streamlit | Fast to build, Python-native, sufficient for demoing the assistant |

Full reasoning, alternatives considered, and trade-offs for each decision are in [`docs/report.md`](docs/report.md).

## Key Findings

- **Grounding and refusal both verified by testing** — the assistant correctly answers in-scope questions with citations, and explicitly declines out-of-scope questions (tested with "What is the capital of France?") instead of hallucinating.
- **A data quality bug was caught through retrieval testing, not assumed away** — one source PDF initially contained the wrong document's content due to a mismatched download; this was only discovered because a targeted retrieval test returned zero relevant results from that file.
- **Tables extract poorly with plain-text PDF parsing** — a recommendations table lost its structure during extraction; flagged as a known limitation and future improvement.

Full findings and results in [`docs/report.md`](docs/report.md).

## Tech Stack

- **LLM:** Ollama (local)
- **Embeddings:** Voyage AI
- **Vector DB:** ChromaDB
- **Document processing:** pypdf, PyMuPDF (fallback), pikepdf (repair), LangChain text splitters
- **UI:** Streamlit
- **Version control:** Git, GitHub (feature-branch workflow: feature branches → `dev` → `main`)

## Project Structure

- `data/raw_pdfs/` — source WHO guideline PDFs (gitignored)
- `src/ingest.py` — PDF text extraction (with PyMuPDF fallback)
- `src/repair_pdf.py` — PDF structural repair utility (pikepdf)
- `src/chunk_and_embed.py` — chunking + rate-limit-aware embedding generation
- `src/store_embeddings.py` — ChromaDB vector storage
- `src/reingest_single.py` — utility to re-process a single document without rebuilding the full corpus
- `src/retrieve.py` — query embedding + similarity search
- `src/generate.py` — grounded generation with citation and refusal logic
- `chroma_db/` — persistent vector store (gitignored)
- `app/streamlit_app.py` — Streamlit UI
- `docs/report.md` — full project report (design decisions, architecture, findings, conclusion)

## How to Run

**1. Clone and install dependencies**

git clone https://github.com/MansoorKhanDurrani/healthcare-rag-assistant.git
cd healthcare-rag-assistant
pip install -r requirements.txt


**2. Set up environment variables**

Create a `.env` file in the project root:

VOYAGE_API_KEY=your_voyage_key_here


**3. Install and run Ollama locally**

ollama pull llama3.2:3b

(Download Ollama itself from [ollama.com](https://ollama.com) if not already installed.)

**4. Add source documents**

Place the 6 WHO guideline PDFs into `data/raw_pdfs/` (see Scope section above for the exact documents).

**5. Build the vector store**

python src/store_embeddings.py

(Takes roughly 75-90 minutes due to free-tier API rate limits — a one-time step; embeddings persist afterward.)

**6. Run the app**

streamlit run app/streamlit_app.py


## Report

See [`docs/report.md`](docs/report.md) for the full write-up: introduction, detailed design decision reasoning (with alternatives considered and trade-offs), architecture diagram, findings, and conclusion.

## Author

**Mansoor Khan**

BS Software Engineering Student
