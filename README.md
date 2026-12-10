# ASCII Extruder

Give an SVG or PNG drawing a little depth and spin it around its vertical axis
in the terminal. The drawing is rendered with ASCII characters and fits the
terminal as it resizes.

Use Python 3.10 or later with Pillow. For SVG input, install the Inkscape CLI and
make sure `inkscape` is on your `PATH`. From the repository root, run

```bash
python3 -m pip install -r requirements.txt
python3 spin.py examples/black.svg
```

Press Ctrl+C to exit. The depth defaults to 14% of the drawing's width and a turn
takes six seconds. Adjust those with `--depth` and `--period`.

To print a single frame, use `--angle` with an angle in degrees.

```bash
python3 spin.py diamond/black.svg --angle 45
```

Use artwork on a transparent background or a dark drawing on a light
background. Transparent areas and holes remain open in the extrusion.

# Notice

Made with Codex, GPT-6.2 Sol.
