import pymupdf


class PdfError(Exception):
    pass


def extract_pages(path):
    try:
        doc = pymupdf.open(path)
    except Exception:
        raise PdfError("The file could not be opened as a PDF")
    pages = []
    try:
        for i, page in enumerate(doc):
            text = page.get_text("text")
            pages.append((i + 1, " ".join(text.split())))
    except Exception:
        raise PdfError("The PDF is damaged and its text could not be read")
    finally:
        doc.close()
    if not any(text for _, text in pages):
        raise PdfError("No text was found in the PDF (it may be a scanned image)")
    return pages
