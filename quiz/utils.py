import fitz
import re
import numpy as np
from PIL import Image

# Lazy load OCR engine to avoid startup delay if not used
_ocr_engine = None

def get_ocr_engine():
    global _ocr_engine
    if _ocr_engine is None:
        # pyrefly: ignore [missing-import]
        from rapidocr import RapidOCR
        _ocr_engine = RapidOCR()
    return _ocr_engine

def extract_text_from_image_array(img_array):
    ocr_engine = get_ocr_engine()
    try:
        ocr_output = ocr_engine(img_array)
    except Exception as e:
        print(f"Error executing OCR: {e}")
        return ""
        
    lines = []
    if hasattr(ocr_output, 'txts') and hasattr(ocr_output, 'scores'):
        texts = ocr_output.txts
        scores = ocr_output.scores
        if texts and scores:
            for text, score in zip(texts, scores):
                if text.strip() and score > 0.1:
                    lines.append(text)
    elif isinstance(ocr_output, (list, tuple)) and ocr_output:
        result = ocr_output[0]
        if result:
            for item in result:
                if len(item) >= 3:
                    text = str(item[1])
                    confidence = float(item[2])
                    if text.strip() and confidence > 0.1:
                        lines.append(text)
    return "\n".join(lines)

def extract_text_from_pixmap(pix):
    try:
        mode = "RGBA" if pix.alpha else "RGB"
        img = Image.frombytes(mode, [pix.width, pix.height], pix.samples)
        rgb_img = img.convert("RGB")
        img_array = np.array(rgb_img)
        return extract_text_from_image_array(img_array)
    except Exception as e:
        print(f"Error converting page to image for OCR: {e}")
        return ""

def extract_text_from_pdf(pdf_path):
    text = ""
    lower_path = pdf_path.lower()
    
    # Handle direct image files
    if lower_path.endswith(('.png', '.jpg', '.jpeg')):
        try:
            with Image.open(pdf_path) as img:
                rgb_img = img.convert("RGB")
                img_array = np.array(rgb_img)
                text = extract_text_from_image_array(img_array)
        except Exception as e:
            print("Image reading/OCR error:", e)
            return ""
            
    # Handle PDF files
    elif lower_path.endswith('.pdf'):
        try:
            doc = fitz.open(pdf_path)
            for page in doc:
                page_text = page.get_text()
                # If page text is empty or very short (likely scanned image page)
                if len(page_text.strip()) < 10:
                    # Render page as a high-res image and apply OCR
                    zoom = 2
                    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom))
                    ocr_text = extract_text_from_pixmap(pix)
                    page_text = ocr_text if ocr_text.strip() else page_text
                text += page_text + "\n"
            doc.close()
        except Exception as e:
            print("PDF reading error:", e)
            return ""
    else:
        print(f"Unsupported file type: {pdf_path}")
        return ""

    # Clean text to avoid huge newline gaps and multiple spaces
    text = re.sub(r"\s+", " ", text).strip()
    return text

def chunk_text(text, max_chars=3000):
    chunks = []
    # simple chunking by characters for minor project needs
    for i in range(0, len(text), max_chars):
        chunks.append(text[i:i+max_chars])
    return chunks

