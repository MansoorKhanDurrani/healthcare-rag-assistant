import fitz  # PyMuPDF
import os
from pathlib import Path
from pypdf import PdfReader

RAW_PDF_DIR = Path("data/raw_pdfs")

SELECTED_FILES = [
    "hiv_service_delivery.pdf",
    "advance_HIV_desiase.pdf",
    "bloodstream_infections.pdf",
    "cervical pre-cancer lesions.pdf",
    "recommendations for contraceptive.pdf",
    "criteria for contraceptive.pdf",
]




def extract_text_from_pdf(pdf_path):
    """Extract all text from a single PDF, page by page. Tries pypdf first, falls back to PyMuPDF for problematic files."""
    pages_text = []

    try:
        reader = PdfReader(pdf_path)
        for page_num, page in enumerate(reader.pages):
            text = page.extract_text()
            if text and text.strip():
                pages_text.append({
                    "page_number": page_num + 1,
                    "text": text
                })
    except Exception:
        pages_text = []

    # Fallback if pypdf extracted nothing (corrupted/unusual PDF structure)
    if not pages_text:
        print(f"  pypdf failed or extracted 0 pages, trying PyMuPDF fallback...")
        doc = fitz.open(pdf_path)
        for page_num, page in enumerate(doc):
            text = page.get_text()
            if text and text.strip():
                pages_text.append({
                    "page_number": page_num + 1,
                    "text": text
                })
        doc.close()

    return pages_text


def load_all_documents():
    """Load and extract text from the selected PDFs in data/raw_pdfs."""
    documents = []

    for filename in SELECTED_FILES:
        pdf_file = RAW_PDF_DIR / filename
        print(f"Processing: {pdf_file.name}")
        pages = extract_text_from_pdf(pdf_file)

        documents.append({
            "source": pdf_file.name,
            "pages": pages
        })

        print(f"  -> Extracted {len(pages)} pages")

    return documents


if __name__ == "__main__":
    docs = load_all_documents()
    print(f"\nTotal documents processed: {len(docs)}")
    total_pages = sum(len(d["pages"]) for d in docs)
    print(f"Total pages extracted: {total_pages}")

    if docs:
        print(f"\nSample from '{docs[0]['source']}':")
        print(docs[0]["pages"][0]["text"][:300])