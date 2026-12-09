import pytest

from app.services.classifier import classify

REJECTED = [
    "Best Samsung phones under Rs 100,000 in Pakistan",
    "iPhone camera comparison and battery test",
    "Celebrity reveals how she uses AI for social media",
    "Top laptop deals and discount codes this week",
    "Bitcoin price prediction for tomorrow",
    "PlayStation console review and buying guide",
]
BUILD = [
    "How enterprises are automating invoice approvals with AI agents",
    "Open-source workflow engine adds human approval steps",
    "Kubernetes platform engineering case study for financial services",
    "New API helps e-commerce teams automate warehouse operations",
    "Saudi SMEs increase investment in cloud cybersecurity",
]
LEARN = [
    "Build a FastAPI application step by step",
    "Hands-on Kubernetes lab for beginners",
    "A practical web security testing tutorial",
    "How technical institutes are designing short AI credentials",
    "New cloud certification learning path for developers",
]


@pytest.mark.parametrize("title", REJECTED)
def test_rejects_noise(title):
    result = classify(title, trust=7)
    assert result.audience == "none" and result.status == "rejected" and result.rejection_reason


@pytest.mark.parametrize("title", BUILD)
def test_build_signals(title):
    result = classify(title, source_scope="build", trust=9)
    assert result.audience in {"build", "both"} and result.status == "visible" and result.primary_category and result.why_bbt_cares


@pytest.mark.parametrize("title", LEARN)
def test_learn_signals(title):
    result = classify(title, source_scope="learn", trust=9)
    assert result.audience in {"learn", "both"} and result.status == "visible"


@pytest.mark.parametrize("title", ["Building secure mobile applications with Flutter", "Mobile application penetration testing guide", "Using game-based projects to teach Python"])
def test_context_is_not_blanket_rejected(title):
    assert classify(title, source_scope="learn", trust=9).rejection_reason not in {"Gadget or mobile-phone shopping content", "Celebrity or entertainment content"}

