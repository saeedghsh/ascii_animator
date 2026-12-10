# ASCII Extruder

Give an SVG or PNG drawing a little depth and spin it around its vertical axis
in the terminal. The drawing is rendered with ASCII characters and fits the
terminal as it resizes.

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) to run
the project with Python 3.10 or later. For SVG input, also install the Inkscape
CLI and make sure `inkscape` is on your `PATH`. From the repository root, run
the following with the path to your drawing.

```bash
uv run spin.py drawing.svg
```

Press Ctrl+C to exit. The depth defaults to 14% of the drawing's width and a turn
takes six seconds. Adjust those with `--depth` and `--period`.

To print a single frame, use `--angle` with an angle in degrees.

```bash
uv run spin.py drawing.png --angle 45
```

To save one full rotation as a looping GIF instead of playing it in the
terminal, use `--gif` with an output path.

```bash
uv run spin.py drawing.png --gif rotation.gif --period 4
```

The GIF uses a fixed 80×24 ASCII canvas and works without a terminal. `--depth`
and `--period` apply to the export, but `--gif` and `--angle` cannot be used
together. GIF periods range from 0.08 to 655.35 seconds and are rounded to the
nearest hundredth of a second.

Use artwork on a transparent background or a dark drawing on a light
background. Transparent areas and holes remain open in the extrusion.

## Code quality

Run the same lint and formatting checks locally that CI runs.

```bash
uv run --locked ruff check
uv run --locked ruff format --check
```

# Notice

Made with Codex, GPT-6.2 Sol.
