import html
import re
from collections import Counter


def clean_text(value: str) -> str:
    value = re.sub(r"<[^>]+>", " ", html.unescape(value or ""))
    return re.sub(r"\s+", " ", value).strip()


def summarize(title: str, content: str, fallback: str = "", max_words: int = 100) -> str:
    text = clean_text(content) or clean_text(fallback)
    if not text:
        return "No public summary was available. Open the original source for details."
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if 7 <= len(s.split()) <= 45]
    if not sentences:
        return " ".join(text.split()[:max_words])
    keywords = Counter(re.findall(r"[a-z]{4,}", (title + " " + text).lower()))
    ranked = sorted(
        enumerate(sentences),
        key=lambda item: sum(keywords[word] for word in set(re.findall(r"[a-z]{4,}", item[1].lower()))),
        reverse=True,
    )
    selected: list[tuple[int, str]] = []
    words = 0
    for index, sentence in ranked:
        normalized = re.sub(r"\W", "", sentence.lower())
        if any(normalized in re.sub(r"\W", "", old.lower()) for _, old in selected):
            continue
        if words + len(sentence.split()) > max_words and selected:
            continue
        selected.append((index, sentence))
        words += len(sentence.split())
        if words >= 50 or len(selected) == 3:
            break
    return " ".join(sentence for _, sentence in sorted(selected))


def truncate_words(value: str, limit: int = 38) -> str:
    words = (value or "").split()
    return " ".join(words[:limit]) + ("…" if len(words) > limit else "")
