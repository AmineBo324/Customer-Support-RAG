from pathlib import Path

from app.services.document_loader import load_document
from app.services.text_cleaner import clean_text
from app.services.chunker import chunk_document


def determine_document_type(file_path: str) -> str:
    """
    Determine the type of document from its path.
    """

    path = Path(file_path)

    parent_name = path.parent.name.lower()

    if parent_name == "policies":
        return "policy"

    if parent_name == "faqs":
        return "faq"

    return "document"


def determine_category(
    file_path: str,
    section: str | None,
) -> str:
    """
    Determine a simple category for metadata.

    This will be useful later for Qdrant filtering.
    """

    path = Path(file_path)

    file_name = path.stem.lower()

    if "return" in file_name:
        return "returns"

    if "refund" in file_name:
        return "refunds"

    if "shipping" in file_name:
        return "shipping"

    if "faq" in file_name:
        return "faq"

    return "general"


def ingest_document(file_path: str):
    """
    Complete document ingestion pipeline.

    Pipeline:

        File
          ↓
        Loader
          ↓
        Cleaning
          ↓
        Section detection
          ↓
        Chunking
          ↓
        Metadata
    """

    documents = load_document(
        file_path
    )

    all_chunks = []

    document_type = determine_document_type(
        file_path
    )

    for document in documents:

        text = clean_text(
            document["text"]
        )

        chunks = chunk_document(
            text,
            max_chars=1200
        )

        source = document["metadata"].get(
            "source"
        )

        pages = document["metadata"].get(
            "pages"
        )

        for index, chunk in enumerate(chunks):

            section = chunk.get(
                "section"
            )

            metadata = {
                "chunk_id": (
                    f"{Path(source).stem}"
                    f"_c{index + 1}"
                ),
                "source": source,
                "page": None,
                "pages": pages,
                "chunk_index": index,
                "section": section,
                "document_type": document_type,
                "category": determine_category(
                    file_path,
                    section
                ),
            }

            all_chunks.append({
                "text": chunk["text"],
                "metadata": metadata,
            })

    return all_chunks