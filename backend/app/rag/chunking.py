"""Text chunking for RAG ingestion. Pure logic, no framework dependency."""


def chunk_text(text: str, chunk_size_words: int = 150, overlap_words: int = 20) -> list[str]:
    """
    Split text into overlapping, word-bounded chunks.

    Overlap preserves context across chunk boundaries so a fact that
    spans the boundary isn't lost from both chunks' retrievable content.
    """
    words = text.split()
    if not words:
        return []

    if overlap_words >= chunk_size_words:
        raise ValueError("overlap_words must be smaller than chunk_size_words")

    chunks = []
    step = chunk_size_words - overlap_words
    for start in range(0, len(words), step):
        chunk_words = words[start : start + chunk_size_words]
        if chunk_words:
            chunks.append(" ".join(chunk_words))
        if start + chunk_size_words >= len(words):
            break

    return chunks
