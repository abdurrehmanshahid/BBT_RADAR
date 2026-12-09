import re
from dataclasses import dataclass, field
from datetime import UTC, datetime

from app.config import get_settings
from app.constants import (
    BUILD_CATEGORIES,
    BUILD_INTENT,
    CATEGORY_LABELS,
    EDU_CATEGORIES,
    EDU_INTENT,
    GEOGRAPHY,
    LEARN_CATEGORIES,
    LEARN_INTENT,
    NEGATIVE_PHRASES,
    TECH_CATEGORIES,
    TECH_INTENT,
)

SIGNAL_RULES = {
    "build": (BUILD_CATEGORIES, BUILD_INTENT),
    "learn": (LEARN_CATEGORIES, LEARN_INTENT),
    "edu": (EDU_CATEGORIES, EDU_INTENT),
    "tech": (TECH_CATEGORIES, TECH_INTENT),
}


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
    edu_score: int = 0
    tech_score: int = 0
    signals: list[str] = field(default_factory=list)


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
    geo = _matches(title_l, GEOGRAPHY)
    category_scores: dict[str, int] = {}
    terms_by_signal: dict[str, list[str]] = {}
    intent_by_signal: dict[str, list[str]] = {}
    raw: dict[str, int] = {}
    for signal, (categories, intent) in SIGNAL_RULES.items():
        hits: list[str] = []
        for category, terms in categories.items():
            title_hits, body_hits = _matches(title_l, terms), _matches(rest, terms)
            # A category shared by two signals keeps its strongest score.
            category_scores[category] = max(category_scores.get(category, 0), len(title_hits) * 6 + len(body_hits) * 2)
            hits.extend(title_hits + body_hits)
        terms_by_signal[signal] = hits
        intent_by_signal[signal] = _matches(title_l, intent)
        raw[signal] = (
            sum(category_scores[k] for k in categories) + len(intent_by_signal[signal]) * 8 + len(geo) * 3
        )
        if source_scope == signal:
            raw[signal] += 5
    freshness = _freshness(published_at)
    actionability = min(10, (len(intent_by_signal["build"]) + len(intent_by_signal["learn"])) * 3)
    shared = min(20, max(0, trust) + freshness + actionability)
    scores = {
        signal: min(100, raw[signal] * 3 + shared + (15 if terms_by_signal[signal] else 0))
        for signal in SIGNAL_RULES
    }
    if reason:
        scores = {signal: max(0, score - 45) for signal, score in scores.items()}
    build_score, learn_score = scores["build"], scores["learn"]
    relevance = max(scores.values())
    threshold = settings.min_visible_score
    signals = [] if reason else [signal for signal, score in scores.items() if score >= threshold]
    if "build" in signals and "learn" in signals:
        audience = "both"
    elif "build" in signals:
        audience = "build"
    elif "learn" in signals:
        audience = "learn"
    else:
        audience = "none"
    status = "rejected" if reason or relevance < 40 else "archive" if relevance < threshold else "visible"
    if status == "rejected" and not reason:
        reason = "Insufficient BBT relevance"
    ranked = sorted(category_scores, key=category_scores.get, reverse=True)
    primary = ranked[0] if ranked and category_scores[ranked[0]] > 0 else None
    secondary = [key for key in ranked[1:4] if category_scores[key] > 0]
    ordered_terms = (
        terms_by_signal["build"] + terms_by_signal["learn"] + terms_by_signal["edu"] + terms_by_signal["tech"]
        + intent_by_signal["build"] + intent_by_signal["learn"] + geo
    )
    positive = list(dict.fromkeys(ordered_terms))[:12]
    label = CATEGORY_LABELS.get(primary or "", "technology")
    evidence = ", ".join(positive[:3]) or label.lower()
    if audience == "both":
        why = f"This can inform a BBT service or proof project while supporting practical training in {evidence}."
    elif audience == "build":
        why = f"This is relevant to BBT Build because it covers {evidence}; review it for a service or proof-of-concept opportunity."
    elif audience == "learn":
        why = f"This is relevant to BBT Learn as practical material covering {evidence}; consider it for a lab or course module."
    elif "edu" in signals:
        why = f"This is a BBT Edu signal on {evidence}: a question students, parents and professionals are asking. Use it as inspiration for a BBT blog post or webinar."
    elif "tech" in signals:
        why = f"This is a BBT Tech news signal on {evidence}; worth a short AI/tech news post or commentary for BBT's audience."
    else:
        why = "This item did not provide enough actionable evidence for BBT Build, Learn, Edu or Tech."
    if audience in {"build", "both"} and actionability >= 3:
        action = "Convert into a proof-of-concept idea"
    elif audience == "learn":
        action = "Review for a new course module"
    elif "edu" in signals:
        action = "Draft a BBT blog post or career explainer"
    elif "tech" in signals:
        action = "Turn into a tech-news blog or social update"
    elif status == "archive":
        action = "Monitor this technology"
    else:
        action = "Ignore unless the topic grows"
    return Classification(
        audience, primary, secondary, relevance, build_score, learn_score, freshness, actionability,
        status, reason, positive, negative, why, action,
        edu_score=scores["edu"], tech_score=scores["tech"], signals=signals,
    )
