# ASCII Extruder

Give an SVG or PNG drawing a little depth and spin it around its vertical axis
in ASCII. Preview the rotation in your browser or terminal, or save it as a GIF.

## Browser app

Try the sample drawing or choose your own SVG or PNG. Adjust the depth and
rotation time, pause or scrub to a particular angle, and download a looping GIF.
Processing stays on your device. The browser downloads Pyodide and Pillow from
jsDelivr on first use; it uses the same Python renderer as the CLI. Browser SVG
rendering does not use Inkscape and does not load external assets referenced by
an SVG, so use self-contained files.

Build and serve the static site locally:

```bash
uv run --locked python scripts/build_pages.py
uv run --locked python -m http.server 8000 --directory _site
```

Open <http://localhost:8000>. Serve the generated `_site/` over HTTP rather
than opening `index.html` directly.

For GitHub Pages, set the source to **GitHub Actions** under **Settings → Pages**.
The [Pages workflow](.github/workflows/pages.yml) builds the site on pull requests
and deploys it from the default branch.

## Terminal

The ASCII rendering fits the terminal as it resizes. Install
[uv](https://docs.astral.sh/uv/getting-started/installation/) to run the project
with Python 3.10 or later. For SVG input, also install the Inkscape CLI and make
sure `inkscape` is on your `PATH`. From the repository root, run the following
with the path to your drawing.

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

Run the same lint, formatting, and test checks locally that CI runs.

```bash
uv run --locked ruff check
uv run --locked ruff format --check
uv run --locked python -m pytest
```

# Notice

Made with Codex, GPT-6.2 Sol.
