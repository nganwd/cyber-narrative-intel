"""
Near-duplicate detection using SimHash.

SimHash produces a 64-bit fingerprint where similar documents have
similar fingerprints. The Hamming distance (number of differing bits)
between two SimHash values indicates how similar the texts are.

Thresholds (64-bit):
  distance = 0      → identical text
  distance <= 10    → near-duplicate (e.g., same press release, minor edits)
  distance > 10     → different enough to keep
"""

import logging
import re
from html import unescape

from simhash import Simhash
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import NormalizedDocument

logger = logging.getLogger(__name__)

NEAR_DUP_THRESHOLD = 10
_SIGN_BOUNDARY = 2**63
_UNSIGNED_RANGE = 2**64


def _to_signed(value: int) -> int:
    """Convert unsigned 64-bit SimHash to signed 64-bit for SQLite storage."""
    if value >= _SIGN_BOUNDARY:
        return value - _UNSIGNED_RANGE
    return value


def _to_unsigned(value: int) -> int:
    """Convert signed 64-bit back to unsigned for SimHash comparison."""
    if value < 0:
        return value + _UNSIGNED_RANGE
    return value

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")


def _clean_for_hash(text: str) -> str:
    """Strip HTML and normalize whitespace before hashing."""
    text = _HTML_TAG_RE.sub(" ", text)
    text = unescape(text)
    text = _WHITESPACE_RE.sub(" ", text)
    return text.strip().lower()


def compute_simhash(title: str, text: str | None = None) -> int:
    """Compute a 64-bit SimHash value from title + body text."""
    combined = title or ""
    if text:
        combined = f"{title}. {text[:2000]}"
    combined = _clean_for_hash(combined)

    if not combined:
        return 0

    return _to_signed(Simhash(combined).value)


async def find_near_duplicate(
    db: AsyncSession,
    simhash_value: int,
    threshold: int = NEAR_DUP_THRESHOLD,
) -> str | None:
    """
    Check if a document with a similar SimHash already exists.
    Returns the doc_id of the near-duplicate, or None if no match.

    For performance: loads all existing simhash values and compares in-memory.
    Fine for <50k documents. Use SimhashIndex for larger datasets.
    """
    if simhash_value == 0:
        return None

    result = await db.execute(
        select(NormalizedDocument.doc_id, NormalizedDocument.simhash_value).where(
            NormalizedDocument.simhash_value.isnot(None),
            NormalizedDocument.simhash_value != 0,
        )
    )
    existing = result.all()

    new_hash = Simhash(_to_unsigned(simhash_value))
    for doc_id, existing_value in existing:
        distance = new_hash.distance(Simhash(_to_unsigned(existing_value)))
        if distance <= threshold:
            return doc_id

    return None
