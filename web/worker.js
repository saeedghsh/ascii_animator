const indexURL = "https://cdn.jsdelivr.net/pyodide/v314.0.7/full/";
let engine;
let drawing;

async function startEngine() {
  const { loadPyodide } = await import(`${indexURL}pyodide.mjs`);
  const pyodide = await loadPyodide({ indexURL });
  pyodide.FS.mkdir("/app");
  await Promise.all([
    pyodide.loadPackage("pillow"),
    ...["spin.py", "browser_app.py"].map(async (name) => {
      const response = await fetch(new URL(`./python/${name}`, import.meta.url));
      if (!response.ok) throw new Error(`Could not load ${name} (${response.status}).`);
      pyodide.FS.writeFile(`/app/${name}`, new Uint8Array(await response.arrayBuffer()));
    }),
  ]);
  pyodide.runPython("import sys; sys.path.insert(0, '/app')");
  return { pyodide, app: pyodide.pyimport("browser_app") };
}

self.onmessage = async ({ data: { id, action, file, angle, depth, period } }) => {
  try {
    // Retry an interrupted startup on the next request, without sharing a broken runtime.
    engine ??= startEngine().catch((error) => {
      engine = undefined;
      throw new Error(`Could not start the Python renderer. ${error.message}`);
    });
    const { pyodide, app } = await engine;

    switch (action) {
      case "load": {
        const input = pyodide.toPy(new Uint8Array(file));
        try {
          const next = app.load_png(input);
          drawing?.destroy();
          drawing = next;
        } finally {
          input.destroy();
        }
        self.postMessage({ id });
        break;
      }
      case "preview":
        self.postMessage({ id, result: app.preview(drawing, angle, depth) });
        break;
      case "export": {
        const gif = app.export_gif(drawing, depth, period);
        try {
          const result = gif.toJs();
          self.postMessage({ id, result }, [result.buffer]);
        } finally {
          gif.destroy();
        }
        break;
      }
      default:
        throw new Error(`Unknown renderer request: ${action}`);
    }
  } catch (error) {
    const message = error.name === "PythonError"
      ? error.message.trim().split("\n").at(-1)
      : error.message;
    self.postMessage({ id, error: message });
  }
};
