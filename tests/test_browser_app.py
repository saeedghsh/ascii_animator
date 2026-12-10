import io
from pathlib import Path

import pytest
from PIL import Image, ImageSequence

from spin import load_drawing
from web.python import browser_app

SAMPLE = Path(__file__).resolve().parents[1] / "examples" / "black.png"


def test_preview_uses_the_cli_silhouette_and_wraps_angles() -> None:
    drawing = browser_app.load_png(memoryview(SAMPLE.read_bytes()))
    front = browser_app.preview(drawing, 0, 0.14)
    side = browser_app.preview(drawing, 90, 0.14)
    assert front == browser_app.preview(load_drawing(SAMPLE), 360, 0.14)
    assert front.strip() and side.strip() and front != side
    assert len(front.split("\n")) == 24
    assert max(map(len, front.split("\n"))) <= 80


def test_export_returns_one_looping_revolution() -> None:
    drawing = browser_app.load_png(SAMPLE.read_bytes())
    result = browser_app.export_gif(drawing, 0.14, 0.51)
    with Image.open(io.BytesIO(result)) as gif:
        assert gif.format == "GIF"
        assert gif.size == (800, 480)
        assert gif.info["loop"] == 0
        assert gif.n_frames > 4
        assert (
            sum(frame.info["duration"] for frame in ImageSequence.Iterator(gif)) == 510
        )


def test_load_rejects_non_png_and_empty_silhouettes() -> None:
    with pytest.raises(ValueError, match="Could not read the PNG"):
        browser_app.load_png(b"<svg></svg>")

    output = io.BytesIO()
    Image.new("RGBA", (10, 10)).save(output, format="PNG")
    with pytest.raises(ValueError, match="no visible foreground"):
        browser_app.load_png(output.getvalue())
