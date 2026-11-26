import pytest

from mutatio import langues


@pytest.fixture(autouse=True)
def francais_par_defaut(monkeypatch):
    """Les tests partent toujours du français, quelle que soit la langue de la machine."""
    monkeypatch.setattr(langues, "langue_systeme", lambda: "fr")
    langues.choisir("fr")
    yield
    langues.choisir("fr")
