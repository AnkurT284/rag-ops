"""Text chunking strategies for the ingestion pipeline."""

from __future__ import annotations

import re


class UnknownStrategyError(ValueError):
    """Raised when an unknown chunking strategy is requested."""


def _clean(chunks: list[str]) -> list[str]:
    return [c for c in chunks if c.strip()]


def fixed_size(text: str, chunk_size: int, chunk_overlap: int = 0) -> list[str]:
    """Contiguous fixed-size character slices; overlap is ignored."""
    return _clean([text[i:i + chunk_size] for i in range(0, len(text), chunk_size)])


def sliding_window(text: str, chunk_size: int, chunk_overlap: int = 50) -> list[str]:
    """Fixed-size slices where consecutive chunks share ``chunk_overlap`` chars."""
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")
    step = chunk_size - chunk_overlap
    return _clean([text[i:i + chunk_size] for i in range(0, len(text), step)])


_RECURSIVE_SEPARATORS = ["\n\n", "\n", " "]


def recursive(text: str, chunk_size: int, chunk_overlap: int = 0) -> list[str]:
    """Split on the coarsest separator present, recursing into oversized parts."""
    return _clean(_recursive_split(text, chunk_size, _RECURSIVE_SEPARATORS))


def _recursive_split(text: str, chunk_size: int, separators: list[str]) -> list[str]:
    if len(text) <= chunk_size:
        return [text]
    sep = next((s for s in separators if s in text), None)
    if sep is None:
        return fixed_size(text, chunk_size)
    deeper = separators[separators.index(sep) + 1:]

    chunks: list[str] = []
    current = ""
    for part in text.split(sep):
        piece = part if not current else sep + part
        if len(current) + len(piece) <= chunk_size:
            current += piece
            continue
        if current:
            chunks.append(current)
        if len(part) > chunk_size:
            chunks.extend(_recursive_split(part, chunk_size, deeper))
            current = ""
        else:
            current = part
    if current:
        chunks.append(current)
    return chunks


_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")


def _split_sentences(text: str) -> list[str]:
    return [s for s in _SENTENCE_RE.split(text) if s.strip()]


def _pack(units: list[str], chunk_size: int, joiner: str = " ") -> list[str]:
    """Greedily pack text units into chunks no longer than chunk_size."""
    chunks: list[str] = []
    current = ""
    for unit in units:
        if len(unit) > chunk_size:
            if current:
                chunks.append(current)
                current = ""
            chunks.extend(fixed_size(unit, chunk_size))
            continue
        candidate = unit if not current else current + joiner + unit
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            chunks.append(current)
            current = unit
    if current:
        chunks.append(current)
    return chunks


def sentence(text: str, chunk_size: int, chunk_overlap: int = 0) -> list[str]:
    """Pack whole sentences into chunks; overlong sentences are hard-split."""
    return _clean(_pack(_split_sentences(text), chunk_size))


def _word_set(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.lower()))


def semantic(
    text: str, chunk_size: int, chunk_overlap: int = 0, *, threshold: float = 0.1,
) -> list[str]:
    """Group consecutive sentences that share vocabulary into one chunk.

    ponytail: similarity is lexical Jaccard overlap, not embeddings — good
    enough for topic-boundary detection on prose; upgrade path is swapping
    ``_similarity`` for embedding cosine once the embedder is wired in here.
    """
    sentences = _split_sentences(text)
    groups: list[str] = []
    current: list[str] = []
    for sent in sentences:
        if current:
            prev_words, cur_words = _word_set(current[-1]), _word_set(sent)
            union = prev_words | cur_words
            similarity = len(prev_words & cur_words) / len(union) if union else 0.0
            if similarity < threshold:
                groups.append(" ".join(current))
                current = []
        current.append(sent)
    if current:
        groups.append(" ".join(current))
    # Enforce max size by re-packing oversized groups.
    chunks: list[str] = []
    for group in groups:
        if len(group) <= chunk_size:
            chunks.append(group)
        else:
            chunks.extend(_pack(_split_sentences(group), chunk_size))
    return _clean(chunks)


STRATEGIES = {
    "fixed": fixed_size,
    "sliding_window": sliding_window,
    "recursive": recursive,
    "sentence": sentence,
    "semantic": semantic,
}


def chunk_text(
    text: str, strategy: str, chunk_size: int = 500, chunk_overlap: int = 50,
) -> list[str]:
    """Chunk ``text`` using the named strategy."""
    if strategy not in STRATEGIES:
        raise UnknownStrategyError(
            f"Unknown strategy '{strategy}'. Available: {', '.join(sorted(STRATEGIES))}."
        )
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    return STRATEGIES[strategy](text, chunk_size, chunk_overlap)
