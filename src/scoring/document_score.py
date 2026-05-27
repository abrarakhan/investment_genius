import logging
from typing import List, Dict

logger = logging.getLogger(__name__)

# Keyword lists for simple sentiment scoring
POSITIVE_KEYWORDS = {
    "order",
    "contract",
    "expansion",
    "approval",
    "upgrade",
    "profit",
    "growth",
}

NEGATIVE_KEYWORDS = {
    "resignation",
    "default",
    "penalty",
    "fraud",
    "downgrade",
    "loss",
    "pledge",
}


def _count_keywords(text: str, keywords: set) -> int:
    """Count occurrences of any keyword (case‑insensitive) in the supplied text.

    Parameters
    ----------
    text: str
        Text to scan.
    keywords: set
        Set of lower‑case keywords.
    Returns
    -------
    int
        Number of keyword matches.
    """
    if not text:
        return 0
    lowered = text.lower()
    return sum(lowered.count(word) for word in keywords)


def calculate_document_score(filings: List[Dict]) -> Dict:
    """Calculate a very simple document‑analysis score based on keyword hits.

    Parameters
    ----------
    filings: list[dict]
        Each dict should contain at least a ``text`` field with the full announcement
        body. The placeholder ``get_recent_filings`` currently returns an empty list.

    Returns
    -------
    dict
        ``{"document_score": int, "document_reasons": list[str]}``
        * If there are no filings, a neutral score of 50 is returned with a single
          reason "No recent filings analysed".
        * Otherwise, we count positive and negative keyword occurrences across all
          filings. The score starts at 50; each positive hit adds 5 points, each
          negative hit subtracts 5 points. The final score is clamped to the range
          0‑100.
        * ``document_reasons`` contains textual explanations of what contributed
          to the score.
    """
    if not filings:
        return {
            "document_score": 50,
            "document_reasons": ["No recent filings analysed"],
        }

    pos_hits = 0
    neg_hits = 0
    reasons = []

    for filing in filings:
        text = filing.get("text", "") or filing.get("title", "")
        if not text:
            continue
        p = _count_keywords(text, POSITIVE_KEYWORDS)
        n = _count_keywords(text, NEGATIVE_KEYWORDS)
        if p:
            pos_hits += p
            reasons.append(f"Positive match ({p}) in filing: {filing.get('title', 'N/A')}")
        if n:
            neg_hits += n
            reasons.append(f"Negative match ({n}) in filing: {filing.get('title', 'N/A')}")

    # Simple linear scoring: start at 50, +/-5 per hit
    score = 50 + (pos_hits - neg_hits) * 5
    # Clamp to 0‑100
    score = max(0, min(100, score))

    if not reasons:
        reasons.append("Filings present but no keyword matches detected")

    return {
        "document_score": int(score),
        "document_reasons": reasons,
    }
