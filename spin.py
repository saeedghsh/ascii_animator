"""Spin an extruded SVG or PNG drawing as ASCII in a terminal or GIF."""

import argparse
import io
import math
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from PIL import Image, ImageDraw, ImageFont, ImageOps

SHADES = " .:-=+*#%@"
SAMPLES_PER_CELL = 2
CELL_ASPECT = 2
MASK_SIZE = 512
FRAME_INTERVAL = 1 / 30
EXPORT_CANVAS = (80, 24)


@dataclass(frozen=True)
class Drawing:
    width: int
    rows: tuple[tuple[tuple[int, int], ...], ...]


def read_image(path: Path) -> Image.Image:
    if path.suffix.lower() == ".png":
        with Image.open(path) as image:
            if image.format != "PNG":
                raise ValueError(f"{path} is not a PNG image")
            return image.convert("RGBA")

    if path.suffix.lower() != ".svg":
        raise ValueError("use an SVG or PNG drawing")
    try:
        result = subprocess.run(
            [
                "inkscape",
                "--export-type=png",
                "--export-filename=-",
                str(path.resolve()),
            ],
            check=True,
            capture_output=True,
        )
    except FileNotFoundError as error:
        raise ValueError("SVG input requires Inkscape on PATH") from error
    except subprocess.CalledProcessError as error:
        details = error.stderr.decode(errors="replace").strip()
        raise ValueError(f"Inkscape could not render {path}: {details}") from error

    with Image.open(io.BytesIO(result.stdout)) as image:
        return image.convert("RGBA")


def load_drawing(path: Path) -> Drawing:
    """Read an SVG or PNG drawing from disk."""
    return drawing_from_image(read_image(path), str(path))


def drawing_from_image(image: Image.Image, name: str = "This drawing") -> Drawing:
    """Extract the horizontal spans of an RGBA image's silhouette."""
    coverage = image.getchannel("A")
    if coverage.getextrema()[0] == 255:
        coverage = ImageOps.invert(image.convert("L"))

    bounds = coverage.getbbox()
    if bounds:
        coverage = coverage.crop(bounds)
    coverage.thumbnail((MASK_SIZE, MASK_SIZE), Image.Resampling.LANCZOS)
    mask = coverage.point([0] * 128 + [255] * 128)
    bounds = mask.getbbox()
    if bounds is None:
        raise ValueError(f"{name} contains no visible foreground")

    mask = mask.crop(bounds)
    pixels = mask.tobytes()
    span_pattern = re.compile(b"\xff+")
    rows = tuple(
        tuple(
            match.span()
            for match in span_pattern.finditer(pixels[offset : offset + mask.width])
        )
        for offset in range(0, len(pixels), mask.width)
    )
    return Drawing(mask.width, rows)


def render_frame(
    drawing: Drawing, columns: int, lines: int, angle: float, depth_ratio: float
) -> str:
    """Render a frame at the given angle in radians."""
    cosine, sine = math.cos(angle), math.sin(angle)
    height = len(drawing.rows)
    depth = depth_ratio * drawing.width
    sample_columns = SAMPLES_PER_CELL * columns
    sample_lines = SAMPLES_PER_CELL * lines
    scale = min(
        sample_columns / math.hypot(drawing.width, depth),
        sample_lines * CELL_ASPECT / height,
    )
    center_x = (sample_columns - 1) / 2
    center_y = (sample_lines - 1) / 2
    x_scale = cosine * scale
    face_offset = math.copysign(depth / 2, cosine) * sine * scale
    face_shade = bytes([round(170 + 85 * abs(cosine))])
    wall_shade = bytes([round(75 + 65 * abs(sine))])

    samples = []
    for sample_y in range(sample_lines):
        shades = bytearray(sample_columns)
        row = math.floor((sample_y - center_y) * CELL_ASPECT / scale + height / 2)
        if 0 <= row < height:
            # At a fixed screen x, depth increases monotonically toward one
            # end of the source row. Paint each solid span from far to near.
            spans = drawing.rows[row]
            for left, right in reversed(spans) if sine > 0 else spans:
                left_x = center_x + (left - drawing.width / 2) * x_scale
                right_x = center_x + (right - drawing.width / 2) * x_scale
                wall_x = left_x if sine > 0 else right_x
                face_start, face_end = sorted(
                    (math.ceil(left_x + face_offset), math.ceil(right_x + face_offset))
                )
                wall_start, wall_end = sorted(
                    (math.ceil(wall_x - face_offset), math.ceil(wall_x + face_offset))
                )
                shades[face_start:face_end] = face_shade * (face_end - face_start)
                shades[wall_start:wall_end] = wall_shade * (wall_end - wall_start)
        samples.append(shades)

    # Average four subcell samples before choosing a glyph for each cell.
    ramp_scale = (len(SHADES) - 1) / (4 * 255)
    return "\n".join(
        "".join(
            SHADES[round(sum(cell) * ramp_scale)]
            for cell in zip(top[::2], top[1::2], bottom[::2], bottom[1::2], strict=True)
        ).rstrip()
        for top, bottom in zip(samples[::2], samples[1::2], strict=True)
    )


def terminal_canvas() -> tuple[int, int]:
    size = shutil.get_terminal_size()
    return max(1, size.columns - 1), max(1, size.lines - 1)


def animate(drawing: Drawing, depth_ratio: float, period: float) -> None:
    """Play one revolution every period seconds until interrupted."""
    start = time.monotonic()
    try:
        sys.stdout.write("\x1b[?1049h\x1b[?25l")
        while True:
            frame_start = time.monotonic()
            angle = (frame_start - start) % period / period * math.tau
            columns, lines = terminal_canvas()
            frame = render_frame(drawing, columns, lines, angle, depth_ratio)
            sys.stdout.write("\x1b[H" + frame.replace("\n", "\x1b[K\n") + "\x1b[J")
            sys.stdout.flush()
            remaining = FRAME_INTERVAL - (time.monotonic() - frame_start)
            if remaining > 0:
                time.sleep(remaining)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()


def save_gif(
    drawing: Drawing, depth_ratio: float, period: float, output: Path | BinaryIO
) -> None:
    """Export one revolution as a looping GIF to a file or binary stream."""
    # GIF stores delays in centiseconds. Allow at least four 20 ms frames,
    # and keep the total delay representable even if Pillow merges frames.
    if not 0.08 <= period <= 655.35:
        raise ValueError("--gif requires --period between 0.08 and 655.35 seconds")
    ticks = round(period * 100)
    # Cap sampling to bound the number of images kept in memory.
    frame_count = min(180, max(4, round(period / FRAME_INTERVAL)))

    columns, lines = EXPORT_CANVAS
    cell_width = 10
    cell_height = cell_width * CELL_ASPECT
    font = ImageFont.load_default()
    glyphs = {}
    for glyph in SHADES[1:]:
        tile = Image.new("L", (cell_width, cell_height))
        glyph_width = font.getmask(glyph).size[0]
        ImageDraw.Draw(tile).text(
            ((cell_width - glyph_width) // 2, 4), glyph, fill=255, font=font
        )
        glyphs[glyph] = tile

    frames = []
    durations = []
    for index in range(frame_count):
        angle = math.tau * index / frame_count
        frame = render_frame(drawing, columns, lines, angle, depth_ratio)
        image = Image.new("L", (columns * cell_width, lines * cell_height))
        for row, line in enumerate(frame.split("\n")):
            for column, glyph in enumerate(line):
                if glyph != " ":
                    image.paste(glyphs[glyph], (column * cell_width, row * cell_height))
        frames.append(image)
        start = round(ticks * index / frame_count)
        end = round(ticks * (index + 1) / frame_count)
        durations.append(10 * (end - start))

    frames[0].save(
        output,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drawing", type=Path, help="SVG or PNG file")
    parser.add_argument(
        "--depth", type=float, default=0.14, help="depth as a fraction of drawing width"
    )
    parser.add_argument(
        "--period", type=float, default=6, help="seconds per revolution"
    )
    output = parser.add_mutually_exclusive_group()
    output.add_argument(
        "--angle", type=float, help="print one frame at this angle in degrees"
    )
    output.add_argument("--gif", type=Path, help="save one full revolution as a GIF")
    args = parser.parse_args()
    if not 0 < args.depth <= 1:
        parser.error("--depth must be greater than 0 and at most 1")
    if not math.isfinite(args.period) or args.period <= 0:
        parser.error("--period must be a positive finite number")
    if args.angle is not None and not math.isfinite(args.angle):
        parser.error("--angle must be finite")
    if args.gif is None and args.angle is None and not sys.stdout.isatty():
        parser.error("animation requires a terminal. Use --angle or --gif instead.")

    try:
        drawing = load_drawing(args.drawing)
        if args.gif is not None:
            save_gif(drawing, args.depth, args.period, args.gif)
            return
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        parser.error(str(error))

    if args.angle is None:
        animate(drawing, args.depth, args.period)
    else:
        columns, lines = terminal_canvas()
        angle = math.radians(args.angle % 360)
        print(render_frame(drawing, columns, lines, angle, args.depth).rstrip())


if __name__ == "__main__":
    main()
