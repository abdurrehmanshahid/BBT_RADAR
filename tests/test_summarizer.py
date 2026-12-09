from app.services.summarizer import summarize


def test_extractive_clean_summary():
    text = "<p>FastAPI makes typed Python web APIs practical for small teams.</p> Teams can build a service in focused stages without a separate frontend. This tutorial demonstrates routing, validation, persistence, and automated testing with complete working examples. The approach keeps operational complexity low while retaining production-friendly structure and readable code."
    result = summarize("FastAPI tutorial", text)
    assert result and "<" not in result and len(result.split()) <= 100
    assert all(sentence in text.replace("<p>", "").replace("</p>", "") for sentence in result.split(". "))


def test_feed_fallback():
    assert "feed description" in summarize("Title", "", "A useful feed description with enough technical context for readers.")

