import pytest

from app.services.url_normalizer import normalize_url, validate_public_url


def test_tracking_and_fragment_removed():
    assert normalize_url("HTTPS://Example.COM/story/?utm_source=x&id=2#top") == "https://example.com/story?id=2"


@pytest.mark.parametrize("url", ["file:///etc/passwd", "http://localhost/test", "http://127.0.0.1/test", "http://169.254.169.254/latest/meta-data"])
def test_unsafe_source_urls_rejected(url):
    with pytest.raises(ValueError): validate_public_url(url)

