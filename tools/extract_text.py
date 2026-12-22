"""OPTIONAL. How the text in data/docs was produced. You do NOT need this to run the chatbot.

The saved HP support pages (data/source_pdfs) are screenshots: the PDFs have no text layer,
so a normal PDF reader finds no text. This script runs OCR on every page and writes a raw text
file. The raw text was then cleaned by hand (menus and footers removed, OCR typos fixed,
screenshot noise removed) before being saved in data/docs.

Needs: Tesseract OCR and Poppler installed on the computer, and
       pip install pytesseract pdf2image
Usage: python tools/extract_text.py
"""
from pathlib import Path
import pytesseract
from pdf2image import convert_from_path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "ocr_raw"
OUT.mkdir(exist_ok=True)
for pdf in sorted((ROOT / "data" / "source_pdfs").glob("*.pdf")):
    pages = convert_from_path(pdf, dpi=220)
    text = "\n".join(f"=====PAGE {n}=====\n" + pytesseract.image_to_string(im, config="--psm 4")
                     for n, im in enumerate(pages, 1))
    (OUT / f"{pdf.stem}.txt").write_text(text, encoding="utf-8")
    print(pdf.name, len(pages), "pages")
