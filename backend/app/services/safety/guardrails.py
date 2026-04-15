from __future__ import annotations

import re


def apply_domain_safety_prefix(domain: str) -> str:
    if domain == "medical":
        return (
            "Medical safety: Provide general educational information only. "
            "Do not diagnose. Ask clarifying questions when needed. "
            "Include red-flag symptoms and when to seek urgent care. "
            "Recommend consulting a licensed clinician."
        )
    if domain == "legal":
        return (
            "Legal safety: Provide general information, not legal advice. "
            "Ask for jurisdiction and facts if needed. "
            "Encourage consulting a qualified attorney for decisions."
        )
    return ""


def postprocess_safety(domain: str, text: str) -> str:
    if domain == "medical" and "not medical advice" not in text.lower():
        text = text.rstrip() + "\n\n> Not medical advice. For diagnosis or treatment, consult a licensed clinician.\n"
    if domain == "legal" and "not legal advice" not in text.lower():
        text = text.rstrip() + "\n\n> Not legal advice. For guidance on your situation, consult a qualified attorney.\n"

    text = re.sub(r"(system:|developer:)\s*", "", text, flags=re.IGNORECASE)
    return text

