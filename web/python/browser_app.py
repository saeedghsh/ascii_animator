"""Adapt the shared ASCII renderer to browser-provided PNG bytes."""

import io
import math

from PIL import Image, UnidentifiedImageError

import spin

MAX_PIXELS = 16_000_000


def load_png(data: bytes | memoryview) -> spin.Drawing:
    """Load a PNG from the browser, including PNGs rasterized from SVG."""
    try:
        with Image.open(io.BytesIO(data), formats=["PNG"]) as image:
            if image.width * image.height > MAX_PIXELS:
                raise ValueError("Choose a drawing smaller than 16 megapixels.")
            return spin.drawing_from_image(image.convert("RGBA"))
    except UnidentifiedImageError as error:
        raise ValueError("Could not read the PNG drawing.") from error
    except Image.DecompressionBombError as error:
        raise ValueError("Choose a drawing smaller than 16 megapixels.") from error


def preview(drawing: spin.Drawing, angle: float, depth: float) -> str:
    """Render an angle in degrees on the same ASCII canvas as the GIF."""
    columns, lines = spin.EXPORT_CANVAS
    return spin.render_frame(drawing, columns, lines, math.radians(angle % 360), depth)


def export_gif(drawing: spin.Drawing, depth: float, period: float) -> bytes:
    """Return the GIF bytes for one revolution."""
    output = io.BytesIO()
    spin.save_gif(drawing, depth, period, output)
    return output.getvalue()
