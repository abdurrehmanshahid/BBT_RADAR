import argparse
import asyncio
import logging
import os
import re
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

from app.config import ROOT, get_settings
from app.services.summarizer import clean_text

logger = logging.getLogger(__name__)


def _prepare_article(title: str, text: str) -> str:
    cleaned = clean_text(text)
    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    useful: list[str] = []
    for sentence in sentences:
        words = sentence.split()
        if not 6 <= len(words) <= 55:
            continue
        if "http://127.0.0.1" in sentence or "localhost" in sentence:
            continue
        if sum("_" in word or "(" in word for word in words) > 3:
            continue
        useful.append(sentence)
        if len(" ".join(useful)) >= 5_000:
            break
    article = " ".join(useful) or cleaned[:5_000]
    return f"summarize: Title: {title}. Article: {article}"


class TensorFlowLocalSummarizer:
    def __init__(self, *, allow_download: bool = False) -> None:
        settings = get_settings()
        os.environ.setdefault("TF_USE_LEGACY_KERAS", "1")
        os.environ.setdefault("HF_HOME", str(ROOT / ".model-cache"))
        from transformers import AutoTokenizer, TFAutoModelForSeq2SeqLM

        self.settings = settings
        model_options = {"local_files_only": not allow_download}
        self.tokenizer = AutoTokenizer.from_pretrained(
            settings.local_summarizer_model, **model_options
        )
        self.model = TFAutoModelForSeq2SeqLM.from_pretrained(
            settings.local_summarizer_model, **model_options
        )

    def summarize(self, title: str, text: str) -> str:
        prompt = _prepare_article(title, text)
        inputs = self.tokenizer(
            prompt,
            return_tensors="tf",
            max_length=self.settings.local_summarizer_max_input_tokens,
            truncation=True,
        )
        output = self.model.generate(
            **inputs,
            max_new_tokens=self.settings.local_summarizer_max_new_tokens,
            min_new_tokens=35,
            num_beams=2,
            no_repeat_ngram_size=3,
            length_penalty=1.1,
            early_stopping=True,
        )
        summary = clean_text(self.tokenizer.decode(output[0], skip_special_tokens=True))
        if len(summary.split()) < 20:
            raise ValueError("Local model returned an unusably short summary")
        return summary


@lru_cache
def get_local_summarizer() -> TensorFlowLocalSummarizer:
    return TensorFlowLocalSummarizer()


_worker: ProcessPoolExecutor | None = None


async def generate_local_summary_async(title: str, text: str) -> str | None:
    """Summarise in a separate worker process. The model's generation loop is
    Python-heavy; running it inside the web server (even on a thread) competes
    with page rendering and makes pages slow while ingestion runs."""
    global _worker
    if not get_settings().local_summarizer_enabled or not text.strip():
        return None
    if _worker is None:
        _worker = ProcessPoolExecutor(max_workers=1)
    try:
        return await asyncio.get_running_loop().run_in_executor(_worker, generate_local_summary, title, text)
    except Exception:
        logger.exception("Summarizer worker failed; using extractive fallback")
        _worker = None  # a broken pool is replaced on the next call
        return None


def generate_local_summary(title: str, text: str) -> str | None:
    if not get_settings().local_summarizer_enabled or not text.strip():
        return None
    try:
        return get_local_summarizer().summarize(title, text)
    except Exception:
        logger.exception("TensorFlow summarization failed; using extractive fallback")
        return None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    if args.download:
        TensorFlowLocalSummarizer(allow_download=True)
        print(f"Cached local summarization model: {get_settings().local_summarizer_model}")


if __name__ == "__main__":
    main()
