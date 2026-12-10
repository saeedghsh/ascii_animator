from pathlib import Path

from scripts.build_pages import build_pages


def test_build_bundles_the_app_with_the_shared_renderer(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    site = build_pages(tmp_path / "_site")
    assert (site / ".nojekyll").is_file()
    for path in ("index.html", "app.js", "worker.js", "styles.css", "favicon.svg"):
        assert (site / path).is_file()
    assert (site / "python" / "browser_app.py").is_file()
    assert (site / "python" / "spin.py").read_bytes() == (root / "spin.py").read_bytes()
    assert (site / "examples" / "black.png").read_bytes() == (
        root / "examples" / "black.png"
    ).read_bytes()

    stale = site / "obsolete.js"
    stale.touch()
    assert not (build_pages(site) / stale.name).exists()
