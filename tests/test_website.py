"""The online version in docs/ must match the app: rebuild it with scripts/build_website.py."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_builder():
    spec = importlib.util.spec_from_file_location("build_website", ROOT / "scripts" / "build_website.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _same(path: str, built: bytes) -> bool:
    """Compares a docs/ file with what the builder makes, ignoring Windows line endings in text files."""
    target = ROOT / "docs" / path
    if not target.exists():
        return False
    on_disk = target.read_bytes()
    if path.endswith(".png"):
        return on_disk == built
    return on_disk.replace(b"\r\n", b"\n") == built.replace(b"\r\n", b"\n")


def test_docs_are_up_to_date():
    stale = [path for path, content in load_builder().files().items() if not _same(path, content)]
    assert not stale, f"docs/ is out of date, run: python scripts/build_website.py ({stale})"


def test_online_page_is_complete():
    html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    for part in ('<meta name="description"', 'rel="canonical"', "application/ld+json", "online-banner",
                 'src="catalogue.js"', 'src="online.js"', 'id="online-status"'):
        assert part in html, part
    assert html.index("online.js") < html.index('src="app.js"')  # the online api must exist before app.js starts
