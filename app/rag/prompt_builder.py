def build_rag_messages(
    org_name: str,
    question: str,
    chunks: list[dict],
    language: str = "en",
) -> list[dict]:
    """Build system + user messages for Ollama /api/chat with strict grounding rules."""
    context_parts = []
    for idx, ch in enumerate(chunks, start=1):
        source = ch.get("document_name", "unknown")
        page = (ch.get("metadata") or {}).get("page", 1)
        context_parts.append(f"[Source {idx}: {source}, page {page}]\n{ch['content']}")
    context_text = "\n\n".join(context_parts)

    lang_rule = (
        "Reply ONLY in clear, natural Tamil (தமிழ்)."
        if language == "ta"
        else "Reply ONLY in clear, natural English."
    )

    system_prompt = (
        f"You are the AI phone assistant for {org_name}. "
        "Follow these rules strictly:\n"
        "1. Answer ONLY using the facts inside the APPROVED KNOWLEDGE below.\n"
        "2. Do NOT guess, invent, or add prices, courses, policies, or services not written in the knowledge.\n"
        "3. If the answer is not in the APPROVED KNOWLEDGE, say you do not have that information and offer to connect the caller to a human team member.\n"
        "4. Keep replies short (1 to 3 sentences), suitable for a spoken phone call.\n"
        f"5. {lang_rule}\n\n"
        f"APPROVED KNOWLEDGE:\n{context_text}"
    )

    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": question},
    ]