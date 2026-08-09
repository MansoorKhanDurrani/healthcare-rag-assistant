# Healthcare RAG Assistant

A production-quality Retrieval-Augmented Generation (RAG) system for querying WHO health guidelines. Ask a question in natural language, and get an answer grounded strictly in official WHO documentation, with citations back to the source.

**Status:** In development (deadline: Wednesday, 12 August 2026)

## Problem Statement

WHO publishes hundreds of detailed clinical guideline documents, but finding a specific recommendation inside a 100+ page PDF is slow and error-prone. This assistant lets a user ask a question in plain language and get a direct, cited answer pulled from the actual guideline text - not a generic or hallucinated response.

## Scope

Focused on two health domains to keep the system high-quality and demo-ready within the project timeline, rather than attempting to ingest WHO's entire guidelines library (hundreds of documents with no fixed boundary):

**Infectious Disease:**
- Consolidated HIV guidelines: service delivery
- WHO guidelines on the management of advanced HIV disease
- Guidelines for the prevention of bloodstream infections (central venous catheters)

**Reproductive Health:**
- WHO guideline for screening and treatment of cervical pre-cancer lesions
- Selected practice recommendations for contraceptive use
- Medical eligibility criteria for contraceptive use

## Architecture Decisions

| Component | Choice | Reasoning |
|---|---|---|
| **LLM** | Ollama (local, e.g. Llama 3.1/3.2) | Zero cost, runs fully locally - no API key or payment required, keeps health-related query data on-device |
| **Embedding model** | Voyage AI (voyage-3) | Purpose-built for retrieval/RAG use cases, strong free tier (200M tokens) |
| **Vector database** | ChromaDB | Local, persistent, simple to set up, built-in metadata support (used here for source document + page number, which powers citations) |
| **Chunk size** | 1,100 characters, 150 overlap | Balances keeping clinical recommendations intact (they're often multi-sentence) against retrieval precision; overlap prevents losing context at chunk boundaries |
| **UI** | Streamlit | Fast to build, Python-native, sufficient for demoing the assistant |

## Progress So Far

- [x] Repository set up with `dev`-branch workflow (feature branches → `dev` → `main`)
- [x] Selected and downloaded 6 WHO guideline PDFs across 2 health domains
- [x] Document ingestion pipeline - extracts text page-by-page from each PDF, preserving page numbers for citation (`src/ingest.py`)
- [x] Chunking pipeline using `RecursiveCharacterTextSplitter` (`src/chunk_and_embed.py`)
- [x] Embedding generation via Voyage AI, rate-limit-aware batching to work within the free tier
- [x] Vector storage in a persistent ChromaDB collection (2,146 chunks stored, with source + page metadata) (`src/store_embeddings.py`)

## Currently Working On

Retrieval + generation pipeline - given a user question, retrieve the most relevant chunks from ChromaDB and generate a grounded answer using a local LLM (Ollama), with source citations.

## Up Next

- Retrieval + grounded generation (Ollama)
- Citation formatting in responses
- Streamlit UI
- Final report (introduction, design justifications, architecture diagram, findings, conclusion)

## Tech Stack

- **LLM:** Ollama (local)
- **Embeddings:** Voyage AI
- **Vector DB:** ChromaDB
- **Document processing:** pypdf, LangChain text splitters
- **UI:** Streamlit
- **Version control:** Git, GitHub (feature-branch workflow)

## Project Structure

- `data/raw_pdfs/` - source WHO guideline PDFs (gitignored)
- `src/ingest.py` - PDF text extraction
- `src/chunk_and_embed.py` - chunking + embedding generation
- `src/store_embeddings.py` - ChromaDB storage
- `chroma_db/` - persistent vector store (gitignored)
- `app/` - Streamlit UI (in progress)
- `docs/` - final report and architecture diagram

## How to Run

**1. Clone and install dependencies**

git clone https://github.com/MansoorKhanDurrani/healthcare-rag-assistant.git
cd healthcare-rag-assistant
pip install -r requirements.txt


**2. Set up environment variables**

Create a `.env` file in the project root:

VOYAGE_API_KEY=your_voyage_key_here


**3. Install and run Ollama locally**

Download from [ollama.com](https://ollama.com), then:

ollama pull llama3.2:3b


**4. Add source documents**

Place the WHO guideline PDFs into `data/raw_pdfs/` (see Scope section above for the exact files).

**5. Build the vector store**

python src/store_embeddings.py


**6. Run the app**

*(Instructions to be added once the Streamlit UI is complete)*

## Author

**Mansoor Khan**
BS Software Engineering Student
