"""
PDF Parsing & Extraction Utilities (`utils.py`)

Provides PDF text extraction via PyMuPDF (fitz), OCR fallback via RapidOCR,
and semantic text chunking for optimal AI processing.
"""
import fitz
import re
import numpy as np
from PIL import Image

# ─────────────────────────────────────────────────────────────────────────────
# 1. OPTICAL CHARACTER RECOGNITION (OCR) FALLBACK ENGINE
# Lazy-loads RapidOCR (PP-OCR architecture) to process scanned PDFs & image notes
# ─────────────────────────────────────────────────────────────────────────────

_ocr_engine = None


def get_ocr_engine():
    """Step 1: Lazy-load RapidOCR (PP-OCR engine) instance."""
    global _ocr_engine
    if _ocr_engine is None:
        # pyrefly: ignore [missing-import]
        from rapidocr import RapidOCR
        _ocr_engine = RapidOCR()
    return _ocr_engine

def extract_text_from_image_array(img_array):
    """Step 2 & 3: Run PP-OCR detection, orientation, recognition & layout sorting on image array."""
    ocr_engine = get_ocr_engine()
    try:
        # Run RapidOCR engine (detection -> orientation -> recognition -> sorting)
        ocr_output = ocr_engine(img_array)
    except Exception as e:
        print(f"Error executing OCR: {e}")
        return ""
        
    lines = []
    # Parse RapidOCR structured output object
    if hasattr(ocr_output, 'txts') and hasattr(ocr_output, 'scores'):
        texts = ocr_output.txts
        scores = ocr_output.scores
        if texts and scores:
            for text, score in zip(texts, scores):
                # Step 3: Confidence Filtering (> 0.1) & non-empty check
                if text.strip() and score > 0.1:
                    lines.append(text)
    elif isinstance(ocr_output, (list, tuple)) and ocr_output:
        result = ocr_output[0]
        if result:
            for item in result:
                if len(item) >= 3:
                    text = str(item[1])
                    confidence = float(item[2])
                    # Step 3: Confidence Filtering (> 0.1) & non-empty check
                    if text.strip() and confidence > 0.1:
                        lines.append(text)
    # Return top-to-bottom assembled page text
    return "\n".join(lines)

def extract_text_from_pixmap(pix):
    """Step 4: Convert PyMuPDF Pixmap to NumPy RGB array for OCR processing."""
    try:
        mode = "RGBA" if pix.alpha else "RGB"
        img = Image.frombytes(mode, [pix.width, pix.height], pix.samples)
        rgb_img = img.convert("RGB")
        img_array = np.array(rgb_img)
        return extract_text_from_image_array(img_array)
    except Exception as e:
        print(f"Error converting page to image for OCR: {e}")
        return ""


# ─────────────────────────────────────────────────────────────────────────────
# 2. PDF & IMAGE TEXT EXTRACTION PIPELINE
# Extracts native text via PyMuPDF (fitz) with automatic OCR fallback for scanned pages
# ─────────────────────────────────────────────────────────────────────────────

def extract_text_from_pdf(pdf_path):
    """Steps 5-8: Extract native PDF/image text with automatic high-res OCR fallback for scanned pages."""
    text = ""
    lower_path = pdf_path.lower()
    
    # Step 5: Direct Image Upload Handling (.png, .jpg, .jpeg)
    if lower_path.endswith(('.png', '.jpg', '.jpeg')):
        try:
            with Image.open(pdf_path) as img:
                rgb_img = img.convert("RGB")
                img_array = np.array(rgb_img)
                text = extract_text_from_image_array(img_array)
        except Exception as e:
            print("Image reading/OCR error:", e)
            return ""
            
    # Step 6: PDF Document & Page Splitting
    elif lower_path.endswith('.pdf'):
        try:
            # Open PDF document
            doc = fitz.open(pdf_path)
            # Loop through each page (Page Splitting)
            for page in doc:
                # Fast path: Extract digital selectable text
                page_text = page.get_text()
                
                # Step 7: Scanned Page Check & OCR Fallback Threshold (< 50 chars)
                if len(page_text.strip()) < 50:
                    # Render page as high-res image (2x zoom matrix) for clear OCR accuracy
                    zoom = 2
                    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom))
                    # Perform OCR conversion and detection
                    ocr_text = extract_text_from_pixmap(pix)
                    page_text = ocr_text if ocr_text.strip() else page_text
                
                # Append page text
                text += page_text + "\n"
            doc.close()
        except Exception as e:
            print("PDF reading error:", e)
            return ""
    else:
        print(f"Unsupported file type: {pdf_path}")
        return ""

    # Step 8: Document Text Joining & Whitespace Normalization
    text = re.sub(r"\s+", " ", text).strip()
    return text


# ─────────────────────────────────────────────────────────────────────────────
# 3. TEXT CHUNKING ENGINE FOR LLM PROCESSING
# Splits long document text into optimal character window chunks for AI MCQ generation
# ─────────────────────────────────────────────────────────────────────────────

def chunk_text(text, max_chars=3000):
    """Step 9: Split extracted document text into character-window chunks for AI model prompts."""
    chunks = []
    for i in range(0, len(text), max_chars):
        chunks.append(text[i:i+max_chars])
    return chunks

