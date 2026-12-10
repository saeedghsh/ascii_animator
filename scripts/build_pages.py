"""Assemble the static site for GitHub Pages or a local HTTP server."""

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build_pages(output: Path = ROOT / "_site") -> Path:
    """Copy the app, shared renderer, and sample into a dedicated `_site`."""
    source = ROOT / "web"
    output_path = output.resolve()
    if (
        output.name != "_site"
        or output.is_symlink()
        or output_path == ROOT
        or output_path in ROOT.parents
        or source in output_path.parents
    ):
        raise ValueError("Build into a dedicated directory named _site outside web/.")
    if output.exists():
        shutil.rmtree(output)
    shutil.copytree(source, output, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copyfile(ROOT / "spin.py", output / "python" / "spin.py")
    (output / "examples").mkdir()
    shutil.copyfile(ROOT / "examples" / "black.png", output / "examples" / "black.png")
    (output / ".nojekyll").touch()
    return output


if __name__ == "__main__":
    print(f"Built {build_pages()}")
