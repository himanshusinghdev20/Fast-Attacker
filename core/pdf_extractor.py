"""
PDF Text Extractor
Handles text extraction from PDFs using multiple strategies.
"""

import io
import re
from pathlib import Path


def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extract text from a PDF file using multiple strategies.
    Falls back gracefully if one method fails.
    """
    text = ""
    
    # Strategy 1: pdfplumber (best for text-heavy docs)
    try:
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            pages_text = []
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    pages_text.append(page_text)
            text = "\n\n".join(pages_text)
        
        if text.strip():
            return _clean_text(text)
    except Exception:
        pass
    
    # Strategy 2: pypdf fallback
    try:
        from pypdf import PdfReader
        reader = PdfReader(pdf_path)
        pages_text = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                pages_text.append(page_text)
        text = "\n\n".join(pages_text)
        
        if text.strip():
            return _clean_text(text)
    except Exception:
        pass
    
    # Strategy 3: PyMuPDF as last resort
    try:
        import fitz
        doc = fitz.open(pdf_path)
        pages_text = []
        for page in doc:
            pages_text.append(page.get_text())
        text = "\n\n".join(pages_text)
        doc.close()
        
        if text.strip():
            return _clean_text(text)
    except Exception:
        pass
    
    if not text.strip():
        raise ValueError(
            "Could not extract text from PDF. The file may be scanned/image-only. "
            "Please ensure the PDF contains selectable text."
        )
    
    return _clean_text(text)


def _clean_text(text: str) -> str:
    """Clean and normalize extracted text."""
    # Remove excessive whitespace
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r' {2,}', ' ', text)
    
    # Fix common PDF extraction artifacts
    text = text.replace('\x00', '')
    text = re.sub(r'[^\x09\x0A\x0D\x20-\x7E\x80-\xFF]', ' ', text)
    
    # Remove page numbers patterns like "Page 1 of 10"
    text = re.sub(r'Page \d+ of \d+', '', text, flags=re.IGNORECASE)
    
    return text.strip()
