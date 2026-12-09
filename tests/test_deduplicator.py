from rapidfuzz.fuzz import ratio

from app.services.deduplicator import normalize_title


def test_near_duplicate_titles():
    first = normalize_title("Open-source workflow engine adds approval steps")
    second = normalize_title("Open source workflow engine adds approval steps!")
    assert ratio(first, second) >= 94

