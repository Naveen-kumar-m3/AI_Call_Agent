def chunk_text(
    text: str,
    chunk_size_words: int = 350,
    overlap_words: int = 50,
) -> list[str]:
    """Split text into overlapping chunks, preferring paragraph boundaries."""
    if not text.strip():
        return []

    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current_words: list[str] = []

    for para in paragraphs:
        para_words = para.split()

        # If adding this paragraph stays within chunk_size, append it
        if len(current_words) + len(para_words) <= chunk_size_words:
            current_words.extend(para_words)
            continue

        # Save the current chunk if non-empty
        if current_words:
            chunks.append(" ".join(current_words))
            # Carry over the last overlap_words for context continuity
            current_words = current_words[-overlap_words:] if overlap_words > 0 else []

        # If a single paragraph is larger than chunk_size, slice it safely
        if len(para_words) > chunk_size_words:
            step = max(1, chunk_size_words - overlap_words)
            for i in range(0, len(para_words), step):
                part = para_words[i : i + chunk_size_words]
                if part:
                    chunks.append(" ".join(part))
            current_words = []
        else:
            current_words.extend(para_words)

    if current_words:
        chunks.append(" ".join(current_words))

    return chunks


def chunk_blocks(
    blocks: list[dict],
    chunk_size_words: int = 350,
    overlap_words: int = 50,
) -> list[dict]:
    """Chunk a list of cleaned blocks while preserving each block's metadata."""
    chunked: list[dict] = []
    for block in blocks:
        pieces = chunk_text(block["text"], chunk_size_words, overlap_words)
        for idx, piece in enumerate(pieces):
            chunked.append({
                "content": piece,
                "metadata": {**block.get("metadata", {}), "chunk_index": idx},
            })
    return chunked