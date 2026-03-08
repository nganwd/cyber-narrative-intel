"""
Named Entity Recognition for cybersecurity articles.

Combines spaCy general NER (ORG, GPE, PERSON, PRODUCT) with
cyber-specific pattern matching (threat actors, attack types, CVEs, sectors).

Output schema:
{
    "organizations": [...],
    "locations": [...],
    "persons": [...],
    "threat_actors": [...],
    "attack_types": [...],
    "products": [...],
    "cves": [...],
    "sectors": [...]
}
"""

import re
import json
import logging
from functools import lru_cache
from html import unescape

import spacy
from spacy.language import Language

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Cyber-specific dictionaries
# ---------------------------------------------------------------------------

KNOWN_THREAT_ACTORS = {
    "lazarus group", "lazarus", "apt28", "apt29", "apt38", "apt41",
    "fancy bear", "cozy bear", "sandworm", "turla", "equation group",
    "darkside", "revil", "conti", "lockbit", "blackcat", "alphv",
    "cl0p", "clop", "scattered spider", "lapsus$", "lapsus",
    "mustang panda", "hafnium", "nobelium", "volt typhoon",
    "charming kitten", "kimsuky", "andariel", "bluenoroff",
    "ragnar locker", "hive", "black basta", "royal", "akira",
    "rhysida", "play", "bianlian", "medusa", "8base",
    "TA505", "ta505", "fin7", "fin11", "fin12",
    "wizard spider", "gold southfield", "ember bear",
    "star blizzard", "midnight blizzard", "salt typhoon",
    "flax typhoon", "brass typhoon",
}

ATTACK_TYPE_PATTERNS = [
    r"\bransomware\b", r"\bphishing\b", r"\bspear[- ]?phishing\b",
    r"\bddos\b", r"\bdenial[- ]of[- ]service\b",
    r"\bmalware\b", r"\btrojan\b", r"\bworm\b", r"\bbackdoor\b",
    r"\bzero[- ]?day\b", r"\b0[- ]?day\b",
    r"\bsupply[- ]?chain attack\b", r"\bsupply chain\b",
    r"\bdata breach\b", r"\bdata leak\b", r"\bdata exfiltration\b",
    r"\bcredential stuffing\b", r"\bbrute[- ]?force\b",
    r"\bsql injection\b", r"\bsqli\b",
    r"\bcross[- ]?site scripting\b", r"\bxss\b",
    r"\bremote code execution\b", r"\brce\b",
    r"\bprivilege escalation\b",
    r"\bman[- ]?in[- ]?the[- ]?middle\b", r"\bmitm\b",
    r"\bbusiness email compromise\b", r"\bbec\b",
    r"\bwatering hole\b",
    r"\bcryptojacking\b", r"\bcryptomining\b",
    r"\bwiper\b", r"\binfo[- ]?stealer\b", r"\binfostealer\b",
    r"\bkeylogger\b", r"\brootkit\b", r"\bexploit kit\b",
    r"\bapt\b",
]

SECTOR_KEYWORDS = {
    "healthcare": ["healthcare", "hospital", "medical", "pharma", "health"],
    "finance": ["banking", "bank", "financial", "fintech", "payment", "insurance"],
    "government": ["government", "federal", "ministry", "agency", "public sector"],
    "energy": ["energy", "oil", "gas", "utility", "power grid", "electricity"],
    "telecom": ["telecom", "telecommunications", "telco", "mobile operator"],
    "education": ["university", "school", "education", "academic"],
    "retail": ["retail", "e-commerce", "ecommerce", "shopping"],
    "manufacturing": ["manufacturing", "industrial", "factory"],
    "transportation": ["aviation", "airline", "maritime", "shipping", "transport", "railway"],
    "technology": ["tech company", "software vendor", "cloud provider", "saas"],
    "defense": ["defense", "defence", "military", "armed forces"],
    "critical infrastructure": ["critical infrastructure", "water treatment", "scada", "ics", "ot security"],
}

CVE_PATTERN = re.compile(r"CVE-\d{4}-\d{4,}", re.IGNORECASE)

ATTACK_TYPE_COMPILED = [re.compile(p, re.IGNORECASE) for p in ATTACK_TYPE_PATTERNS]


@lru_cache(maxsize=1)
def _load_spacy_model() -> Language:
    """Load spaCy model once and cache it."""
    try:
        nlp = spacy.load("en_core_web_sm", disable=["parser", "lemmatizer"])
        logger.info("spaCy model 'en_core_web_sm' loaded")
        return nlp
    except OSError:
        logger.error(
            "spaCy model 'en_core_web_sm' not found. "
            "Run: python -m spacy download en_core_web_sm"
        )
        raise


_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")


def _strip_html(text: str) -> str:
    """Remove HTML tags and decode entities so NER sees clean text."""
    text = _HTML_TAG_RE.sub(" ", text)
    text = unescape(text)
    text = _WHITESPACE_RE.sub(" ", text)
    return text.strip()


def _dedupe_preserve_order(items: list[str]) -> list[str]:
    seen = set()
    result = []
    for item in items:
        key = item.lower().strip()
        if key and key not in seen:
            seen.add(key)
            result.append(item.strip())
    return result


def extract_entities(title: str, text: str | None = None) -> dict:
    """
    Extract structured entities from an article's title and body text.

    Returns dict with keys: organizations, locations, persons,
    threat_actors, attack_types, products, cves, sectors.
    """
    clean_title = _strip_html(title) if title else ""
    clean_text = _strip_html(text[:3000]) if text else ""

    combined = clean_title
    if clean_text:
        combined = f"{clean_title}. {clean_text}"

    combined_lower = combined.lower()

    nlp = _load_spacy_model()
    doc = nlp(combined)

    organizations = []
    locations = []
    persons = []
    products = []

    for ent in doc.ents:
        label = ent.label_
        text_val = ent.text.strip()
        if len(text_val) < 2:
            continue
        if label in ("ORG", "NORP"):
            organizations.append(text_val)
        elif label in ("GPE", "LOC"):
            locations.append(text_val)
        elif label == "PERSON":
            persons.append(text_val)
        elif label == "PRODUCT":
            products.append(text_val)

    # --- Cyber-specific extraction ---

    threat_actors = []
    for actor in KNOWN_THREAT_ACTORS:
        if actor in combined_lower:
            threat_actors.append(actor.title() if not actor.startswith("apt") else actor.upper())

    attack_types = []
    for pattern in ATTACK_TYPE_COMPILED:
        match = pattern.search(combined)
        if match:
            attack_types.append(match.group(0).lower())

    cves = CVE_PATTERN.findall(combined)
    cves = [c.upper() for c in cves]

    sectors = []
    for sector_name, keywords in SECTOR_KEYWORDS.items():
        for kw in keywords:
            if kw in combined_lower:
                sectors.append(sector_name)
                break

    # Remove threat actor names from organizations to avoid double-counting
    ta_lower = {ta.lower() for ta in threat_actors}
    organizations = [o for o in organizations if o.lower() not in ta_lower]

    return {
        "organizations": _dedupe_preserve_order(organizations),
        "locations": _dedupe_preserve_order(locations),
        "persons": _dedupe_preserve_order(persons),
        "threat_actors": _dedupe_preserve_order(threat_actors),
        "attack_types": _dedupe_preserve_order(attack_types),
        "products": _dedupe_preserve_order(products),
        "cves": _dedupe_preserve_order(cves),
        "sectors": _dedupe_preserve_order(sectors),
    }


def entities_to_json(entities: dict) -> str:
    """Serialize entity dict to JSON string for storage."""
    return json.dumps(entities, ensure_ascii=False)


def has_meaningful_entities(entities: dict) -> bool:
    """Check if extraction found anything useful (for logging/filtering)."""
    return any(len(v) > 0 for v in entities.values())
