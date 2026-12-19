import re


def clean_text(raw_text: str) -> str:
    """Normalize whitespace and remove control chars while preserving English, Tamil, and symbols."""
    if not raw_text:
        return ""

    # Normalize Windows/old Mac line endings
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")

    # Remove non-printable control characters (keep newline and tab)
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)

    # Collapse multiple spaces/tabs inside each line
    cleaned_lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]

    # Collapse 3+ consecutive blank lines into a single blank line
    text = "\n".join(cleaned_lines)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def clean_blocks(blocks: list[dict]) -> list[dict]:
    """Apply clean_text to every block returned by load_document."""
    cleaned = []
    for block in blocks:
        text = clean_text(block.get("text", ""))
        if text:
            cleaned.append({"text": text, "metadata": block.get("metadata", {})})
    return cleaned