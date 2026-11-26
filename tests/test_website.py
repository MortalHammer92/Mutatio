"""The online version in docs/ must match the app: rebuild it with scripts/build_website.py."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_builder():
    spec = importlib.util.spec_from_file_location("build_website", ROOT / "scripts" / "build_website.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_docs_are_up_to_date():
    stale = [path for path, content in load_builder().files().items()
             if not (ROOT / "docs" / path).exists() or (ROOT / "docs" / path).read_bytes() != content]
    assert not stale, f"docs/ is out of date, run: python scripts/build_website.py ({stale})"


def test_online_page_is_complete():
    html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    for part in ('<meta name="description"', 'rel="canonical"', "application/ld+json", "online-banner",
                 'src="catalogue.js"', 'src="online.js"', 'id="online-status"'):
        assert part in html, part
    assert html.index("online.js") < html.index('src="app.js"')  # the online api must exist before app.js starts
