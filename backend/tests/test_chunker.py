import pytest

from app.core.chunker import STRATEGIES, UnknownStrategyError, chunk_text

SAMPLE = (
    "Retrieval-augmented generation grounds model answers in retrieved documents. "
    "It combines a retriever with a generator.\n\n"
    "Chunking splits documents into pieces. Good chunk sizes improve retrieval precision. "
    "Overlap preserves context across boundaries.\n\n"
    "Vector stores index embeddings for nearest-neighbor search. "
    "Redis caching avoids re-embedding identical text!"
)


@pytest.mark.parametrize("strategy", sorted(STRATEGIES))
def test_all_strategies_produce_valid_chunks(strategy):
    chunks = chunk_text(SAMPLE, strategy, chunk_size=120, chunk_overlap=20)

    assert chunks, f"{strategy} produced no chunks"
    assert all(c.strip() for c in chunks), f"{strategy} produced empty chunks"
    assert all(len(c) <= 120 for c in chunks), f"{strategy} exceeded chunk_size"


def test_fixed_respects_chunk_size():
    chunks = chunk_text("a" * 250, "fixed", chunk_size=100, chunk_overlap=0)
    assert [len(c) for c in chunks] == [100, 100, 50]


def test_sliding_window_overlap():
    chunks = chunk_text("abcdefghij", "sliding_window", chunk_size=4, chunk_overlap=2)
    assert chunks[0][-2:] == chunks[1][:2]


def test_sliding_window_rejects_overlap_ge_size():
    with pytest.raises(ValueError):
        chunk_text(SAMPLE, "sliding_window", chunk_size=10, chunk_overlap=10)


def test_recursive_prefers_paragraph_boundaries():
    chunks = chunk_text(SAMPLE, "recursive", chunk_size=200, chunk_overlap=0)
    assert all("\n\n" not in c for c in chunks)


def test_sentence_keeps_sentences_whole():
    chunks = chunk_text(SAMPLE, "sentence", chunk_size=200, chunk_overlap=0)
    assert all(c.rstrip().endswith((".", "!", "?")) for c in chunks)


def test_semantic_groups_related_sentences():
    text = "Dogs bark loudly. Dogs bark at cats. Quantum physics describes particles."
    chunks = chunk_text(text, "semantic", chunk_size=500, chunk_overlap=0)
    assert "Dogs bark loudly. Dogs bark at cats." in chunks[0]
    assert any("Quantum" in c for c in chunks[1:])


def test_unknown_strategy_raises():
    with pytest.raises(UnknownStrategyError):
        chunk_text(SAMPLE, "nope")


def test_empty_text_returns_no_chunks():
    for strategy in STRATEGIES:
        assert chunk_text("", strategy, chunk_size=100, chunk_overlap=10) == []
