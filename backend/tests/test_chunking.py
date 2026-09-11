import pytest

from app.rag.chunking import chunk_text


def test_short_text_produces_one_chunk():
    chunks = chunk_text("just a few words here", chunk_size_words=150, overlap_words=20)
    assert len(chunks) == 1


def test_empty_text_produces_no_chunks():
    assert chunk_text("", chunk_size_words=150, overlap_words=20) == []


def test_long_text_produces_multiple_overlapping_chunks():
    text = " ".join(f"word{i}" for i in range(1, 351))
    chunks = chunk_text(text, chunk_size_words=150, overlap_words=20)

    assert len(chunks) == 3
    # Verify the overlap: last 20 words of chunk 0 == first 20 words of chunk 1
    assert chunks[0].split()[-20:] == chunks[1].split()[:20]


def test_no_content_is_lost_across_chunks():
    text = " ".join(f"word{i}" for i in range(1, 351))
    chunks = chunk_text(text, chunk_size_words=150, overlap_words=20)

    all_words_seen = set()
    for c in chunks:
        all_words_seen.update(c.split())
    assert all_words_seen == set(text.split())


def test_overlap_larger_than_chunk_size_raises():
    with pytest.raises(ValueError):
        chunk_text("some text here", chunk_size_words=10, overlap_words=10)
