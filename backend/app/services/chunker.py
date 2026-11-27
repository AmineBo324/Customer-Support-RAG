import re


# These are common process steps that can appear inside
# a larger section.
#
# Example:
#
# 6. Refund Processing
#
#   1. Request
#   2. Ship
#   3. Inspect
#   4. Approve
#   5. Refund
#
# These should NOT become new document sections.
PROCESS_STEPS = {
    "request",
    "ship",
    "inspect",
    "approve",
    "refund",
    "return sent",
    "received",
    "inspected",
    "approved",
    "processed",
    "funds appear",
    "order placed",
    "processing",
    "shipped",
    "in transit",
    "delivered",
}


def is_section_heading(line: str) -> bool:
    """
    Detect logical document section headings.

    Examples detected:
        1. Return Period
        2. Product Condition
        3. Damaged Products

    Examples intentionally ignored:
        1. Request
        2. Ship
        3. Inspect
        4. Approve
        5. Refund
    """

    line = line.strip()

    if not line:
        return False

    # Markdown headings:
    # # Introduction
    # ## Return Policy
    if re.match(
        r"^#{1,6}\s+.+",
        line
    ):
        return True

    # Numbered headings:
    #
    # 1. Return Period
    # 2. Product Condition
    #
    numbered_heading = re.match(
        r"^(\d+)\.\s+(.+)$",
        line
    )

    if numbered_heading:

        title = numbered_heading.group(2).strip()

        # Ignore process steps.
        if title.lower() in PROCESS_STEPS:
            return False

        return True

    # Uppercase headings:
    #
    # RETURN POLICY
    # REFUND INFORMATION
    #
    # We only consider relatively short lines.
    if (
        len(line) < 100
        and line.isupper()
        and len(line.split()) >= 2
    ):
        return True

    return False


def split_into_sections(text: str):
    """
    Split a complete document into logical sections.

    The important point is that sections are detected across
    page boundaries. A section can therefore continue from
    page 2 to page 3.
    """

    lines = text.split("\n")

    sections = []

    current_section_lines = []
    current_heading = None

    for line in lines:

        stripped = line.strip()

        if is_section_heading(stripped):

            # Save the previous section.
            if current_section_lines:

                section_text = "\n".join(
                    current_section_lines
                ).strip()

                if section_text:
                    sections.append({
                        "heading": current_heading,
                        "text": section_text,
                    })

            # Start a new section.
            current_heading = stripped

            current_section_lines = [
                stripped
            ]

        else:

            if stripped:
                current_section_lines.append(
                    stripped
                )

    # Save the final section.
    if current_section_lines:

        section_text = "\n".join(
            current_section_lines
        ).strip()

        if section_text:
            sections.append({
                "heading": current_heading,
                "text": section_text,
            })

    return sections


def split_large_section(
    text: str,
    max_chars: int = 1200,
):
    """
    Split a section only when it becomes too large.

    Splitting priority:

        1. Paragraphs
        2. Sentences
        3. Words

    This prevents arbitrary cuts in the middle of
    semantic content.
    """

    if len(text) <= max_chars:
        return [text]

    # First attempt: split by paragraphs.
    paragraphs = re.split(
        r"\n\n+",
        text
    )

    chunks = []
    current_chunk = ""

    for paragraph in paragraphs:

        paragraph = paragraph.strip()

        if not paragraph:
            continue

        candidate = (
            f"{current_chunk}\n\n{paragraph}"
            if current_chunk
            else paragraph
        )

        if len(candidate) <= max_chars:

            current_chunk = candidate

        else:

            # Save the current chunk.
            if current_chunk:
                chunks.append(
                    current_chunk
                )

            # If this individual paragraph is too large,
            # split it by sentences.
            if len(paragraph) > max_chars:

                sentence_chunks = split_by_sentences(
                    paragraph,
                    max_chars
                )

                # All complete sentence chunks except the
                # last one can immediately be saved.
                if sentence_chunks:

                    chunks.extend(
                        sentence_chunks[:-1]
                    )

                    current_chunk = (
                        sentence_chunks[-1]
                    )

            else:

                current_chunk = paragraph

    # Save remaining text.
    if current_chunk:
        chunks.append(
            current_chunk
        )

    return chunks


def split_by_sentences(
    text: str,
    max_chars: int,
):
    """
    Split long text by sentences.
    """

    sentences = re.split(
        r"(?<=[.!?])\s+",
        text
    )

    chunks = []
    current_chunk = ""

    for sentence in sentences:

        sentence = sentence.strip()

        if not sentence:
            continue

        candidate = (
            f"{current_chunk} {sentence}"
            if current_chunk
            else sentence
        )

        if len(candidate) <= max_chars:

            current_chunk = candidate

        else:

            if current_chunk:
                chunks.append(
                    current_chunk
                )

            # If a single sentence is itself too large,
            # fall back to word-based splitting.
            if len(sentence) > max_chars:

                word_chunks = split_by_words(
                    sentence,
                    max_chars
                )

                if word_chunks:

                    chunks.extend(
                        word_chunks[:-1]
                    )

                    current_chunk = (
                        word_chunks[-1]
                    )

            else:

                current_chunk = sentence

    if current_chunk:
        chunks.append(
            current_chunk
        )

    return chunks


def split_by_words(
    text: str,
    max_chars: int,
):
    """
    Final fallback for extremely long text.
    """

    words = text.split()

    chunks = []
    current_chunk = ""

    for word in words:

        candidate = (
            f"{current_chunk} {word}"
            if current_chunk
            else word
        )

        if len(candidate) <= max_chars:

            current_chunk = candidate

        else:

            if current_chunk:
                chunks.append(
                    current_chunk
                )

            current_chunk = word

    if current_chunk:
        chunks.append(
            current_chunk
        )

    return chunks


def chunk_document(
    text: str,
    max_chars: int = 1200,
):
    """
    Main section-aware chunking function.

    Pipeline:

        cleaned document
              ↓
        logical sections
              ↓
        split only large sections
              ↓
        final chunks
    """

    sections = split_into_sections(text)

    final_chunks = []

    for section in sections:

        heading = section["heading"]
        section_text = section["text"]

        chunks = split_large_section(
            section_text,
            max_chars=max_chars
        )

        for chunk in chunks:

            final_chunks.append({
                "text": chunk,
                "section": heading,
            })

    return final_chunks