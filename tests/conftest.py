import pytest

from mutatio import i18n


@pytest.fixture(autouse=True)
def french_by_default(monkeypatch):
    """Tests always start in French, whatever the machine's language."""
    monkeypatch.setattr(i18n, "system_language", lambda: "fr")
    i18n.choose("fr")
    yield
    i18n.choose("fr")
