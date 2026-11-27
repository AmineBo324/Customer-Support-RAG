from pathlib import Path

import fitz


def load_pdf(file_path: str):
    """
    Load an entire PDF as a single logical document.

    Each page is extracted first, then all pages are combined.
    This allows sections to continue naturally across page boundaries.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    if path.suffix.lower() != ".pdf":
        raise ValueError(f"Unsupported file type: {path.suffix}")

    doc = fitz.open(file_path)

    pages = []

    try:
        for page_number, page in enumerate(doc, start=1):

            text = page.get_text("text")

            if text.strip():
                pages.append({
                    "page": page_number,
                    "text": text,
                })

    finally:
        doc.close()

    combined_text = "\n\n".join(
        page["text"]
        for page in pages
    )

    return [{
        "text": combined_text,
        "metadata": {
            "source": path.name,
            "pages": [page["page"] for page in pages],
        }
    }]


def load_txt(file_path: str):
    """
    Load a plain text document.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    text = path.read_text(
        encoding="utf-8"
    )

    return [{
        "text": text,
        "metadata": {
            "source": path.name,
            "pages": None,
        }
    }]


def load_document(file_path: str):
    """
    Load a supported document based on its extension.
    """

    path = Path(file_path)

    extension = path.suffix.lower()

    if extension == ".pdf":
        return load_pdf(file_path)

    if extension == ".txt":
        return load_txt(file_path)

    raise ValueError(
        f"Unsupported document type: {extension}"
    )