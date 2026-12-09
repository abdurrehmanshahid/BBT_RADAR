import re
from dataclasses import dataclass
from datetime import UTC, datetime

from app.config import get_settings
from app.constants import (
    BUILD_CATEGORIES,
    BUILD_INTENT,
    CATEGORY_LABELS,
    GEOGRAPHY,
    LEARN_CATEGORIES,
    LEARN_INTENT,
    NEGATIVE_PHRASES,
)


@dataclass
class Classification:
    audience: str
    primary_category: str | None
    secondary_categories: list[str]
    relevance_score: int
    build_score: int
    learn_score: int
    freshness_score: int
    actionability_score: int
    status: str
    rejection_reason: str | None
    positive_terms: list[str]
    negative_terms: list[str]
    why_bbt_cares: str
    suggested_action: str


def _matches(text: str, terms: list[str]) -> list[str]:
    return [term for term in terms if re.search(rf"(?<!\w){re.escape(term)}(?!\w)", text)]


def _freshness(published_at: datetime | None) -> int:
    if not published_at:
        return 0
    if published_at.tzinfo is None:
        published_at = published_at.replace(tzinfo=UTC)
    age = max(0, (datetime.now(UTC) - published_at).days)
    return 10 if age <= 2 else 8 if age <= 7 else 6 if age <= 14 else 4 if age <= 30 else 2 if age <= 90 else 0


def classify(title: str, summary: str = "", body: str = "", source_scope: str = "both", trust: int = 5, published_at: datetime | None = None) -> Classification:
    settings = get_settings()
    title_l, rest = title.lower(), f"{summary} {body}".lower()
    negative: list[str] = []
    reason = None
    for candidate, terms in NEGATIVE_PHRASES.items():
        found = _matches(title_l + " " + rest, terms)
        if found:
            reason, negative = candidate, found
            break
    build_terms: list[str] = []
    learn_terms: list[str] = []
    category_scores: dict[str, int] = {}
    for category, terms in BUILD_CATEGORIES.items():
        title_hits, body_hits = _matches(title_l, terms), _matches(rest, terms)
        category_scores[category] = len(title_hits) * 6 + len(body_hits) * 2
        build_terms.extend(title_hits + body_hits)
    for category, terms in LEARN_CATEGORIES.items():
        title_hits, body_hits = _matches(title_l, terms), _matches(rest, terms)
        category_scores[category] = len(title_hits) * 6 + len(body_hits) * 2
        learn_terms.extend(title_hits + body_hits)
    learn_action = _matches(title_l, LEARN_INTENT)
    build_action = _matches(title_l, BUILD_INTENT)
    geo = _matches(title_l, GEOGRAPHY)
    build_raw = sum(category_scores[k] for k in BUILD_CATEGORIES) + len(build_action) * 8 + len(geo) * 3
    learn_raw = sum(category_scores[k] for k in LEARN_CATEGORIES) + len(learn_action) * 8 + len(geo) * 3
    if source_scope == "build":
        build_raw += 5
    elif source_scope == "learn":
        learn_raw += 5
    freshness = _freshness(published_at)
    actionability = min(10, (len(build_action) + len(learn_action)) * 3)
    shared = min(20, max(0, trust) + freshness + actionability)
    build_score = min(100, build_raw * 3 + shared + (15 if build_terms else 0))
    learn_score = min(100, learn_raw * 3 + shared + (15 if learn_terms else 0))
    if reason:
        build_score = max(0, build_score - 45)
        learn_score = max(0, learn_score - 45)
    relevance = max(build_score, learn_score)
    threshold = settings.min_visible_score
    if not reason and build_score >= threshold and learn_score >= threshold:
        audience = "both"
    elif not reason and build_score >= threshold:
        audience = "build"
    elif not reason and learn_score >= threshold:
        audience = "learn"
    else:
        audience = "none"
    status = "rejected" if reason or relevance < 40 else "archive" if relevance < threshold else "visible"
    if status == "rejected" and not reason:
        reason = "Insufficient BBT relevance"
    ranked = sorted(category_scores, key=category_scores.get, reverse=True)
    primary = ranked[0] if ranked and category_scores[ranked[0]] > 0 else None
    secondary = [key for key in ranked[1:4] if category_scores[key] > 0]
    positive = list(dict.fromkeys(build_terms + learn_terms + build_action + learn_action + geo))[:12]
    label = CATEGORY_LABELS.get(primary or "", "technology")
    evidence = ", ".join(positive[:3]) or label.lower()
    if audience == "both":
        why = f"This can inform a BBT service or proof project while supporting practical training in {evidence}."
    elif audience == "build":
        why = f"This is relevant to BBT Build because it covers {evidence}; review it for a service or proof-of-concept opportunity."
    elif audience == "learn":
        why = f"This is relevant to BBT Learn as practical material covering {evidence}; consider it for a lab or course module."
    else:
        why = "This item did not provide enough actionable evidence for BBT Build or BBT Learn."
    action = (
        "Convert into a proof-of-concept idea" if audience in {"build", "both"} and actionability >= 3
        else "Review for a new course module" if audience == "learn"
        else "Monitor this technology" if status == "archive"
        else "Ignore unless the topic grows"
    )
    return Classification(audience, primary, secondary, relevance, build_score, learn_score, freshness, actionability, status, reason, positive, negative, why, action)
