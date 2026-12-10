const $ = (id) => document.getElementById(id);
const fileInput = $("file");
const dropzone = $("dropzone");
const depthInput = $("depth");
const periodInput = $("period");
const angleInput = $("angle");
const playButton = $("play");
const sampleButton = $("sample");
const downloadButton = $("download");
const frame = $("frame");
const status = $("status");
const errorNotice = $("error");

const worker = new Worker(new URL("./worker.js", import.meta.url), { type: "module" });
const pending = new Map();
let requestId = 0;
let workerFailed = false;
let drawingName;
let busy = false;
let playing = !matchMedia("(prefers-reduced-motion: reduce)").matches;
let angle = 0;
let previousTick;
let previousFrame = -Infinity;
let framePending = false;
let needsFrame = true;

worker.onmessage = ({ data: { id, result, error } }) => {
  const request = pending.get(id);
  if (!request) return;
  pending.delete(id);
  if (error) request.reject(new Error(error));
  else request.resolve(result);
};

worker.onerror = () => {
  workerFailed = true;
  const error = new Error("The renderer stopped. Reload this page to try again.");
  for (const request of pending.values()) request.reject(error);
  pending.clear();
  showError(error);
  updateControls();
};

function render(action, params = {}, transfer = []) {
  return new Promise((resolve, reject) => {
    const id = ++requestId;
    worker.postMessage({ id, action, ...params }, transfer);
    pending.set(id, { resolve, reject });
  });
}

function showError(error) {
  status.textContent = "";
  errorNotice.textContent = error.message;
  errorNotice.hidden = false;
}

function updateControls() {
  fileInput.disabled = sampleButton.disabled = busy || workerFailed;
  const disabled = busy || workerFailed || !drawingName;
  $("settings").disabled = disabled;
  downloadButton.disabled = playButton.disabled = angleInput.disabled = disabled;
  playButton.textContent = playing ? "Pause" : "Play";
}

function updateAngle(value) {
  const degrees = Math.floor(value);
  angleInput.value = degrees;
  angleInput.setAttribute("aria-valuetext", `${degrees} degrees`);
  $("angle-value").textContent = `${degrees}°`;
}

async function runTask(message, task) {
  if (busy || workerFailed) return;
  busy = true;
  updateControls();
  errorNotice.hidden = true;
  status.textContent = message;
  try {
    await task();
  } catch (error) {
    showError(error);
  } finally {
    busy = false;
    needsFrame = true;
    updateControls();
  }
}

function loadDrawing(name, readBytes) {
  return runTask(`Loading ${name}…`, async () => {
    const file = await readBytes();
    status.textContent = "Preparing the ASCII renderer…";
    await render("load", { file }, [file]);
    drawingName = name;
    $("drawing-name").textContent = name;
    angle = 0;
    updateAngle(angle);
    status.textContent = "Scrub the angle to pause and inspect a frame.";
  });
}

async function rasterizeSvg(file) {
  // Use SVG as an image, not DOM markup: scripts and external resources are inert.
  const url = URL.createObjectURL(new Blob([file], { type: "image/svg+xml" }));
  try {
    const image = new Image();
    image.src = url;
    await image.decode();
    const scale = 1024 / Math.max(image.naturalWidth, image.naturalHeight);
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(image.naturalWidth * scale));
    canvas.height = Math.max(1, Math.round(image.naturalHeight * scale));
    canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
    const png = await new Promise((resolve) => canvas.toBlob(resolve, "image/png"));
    if (!png) throw new Error("PNG conversion failed.");
    return await png.arrayBuffer();
  } catch (error) {
    throw new Error("Could not read the SVG drawing.", { cause: error });
  } finally {
    URL.revokeObjectURL(url);
  }
}

function chooseFile(file) {
  if (!file || busy || workerFailed) return;
  const name = file.name.toLowerCase();
  if (!name.endsWith(".png") && !name.endsWith(".svg")) {
    showError(new Error("Choose an SVG or PNG drawing."));
  } else if (file.size > 10_000_000) {
    showError(new Error("Choose a drawing smaller than 10 MB."));
  } else {
    loadDrawing(file.name, () => name.endsWith(".svg") ? rasterizeSvg(file) : file.arrayBuffer());
  }
}

function loadSample() {
  return loadDrawing("black.png", async () => {
    const response = await fetch(new URL("./examples/black.png", import.meta.url));
    if (!response.ok) throw new Error(`Could not load the sample drawing (${response.status}).`);
    return response.arrayBuffer();
  });
}

fileInput.addEventListener("change", () => {
  chooseFile(fileInput.files[0]);
  fileInput.value = "";
});
sampleButton.addEventListener("click", loadSample);
dropzone.addEventListener("dragover", (event) => {
  event.preventDefault();
  if (!busy && !workerFailed) dropzone.classList.add("over");
});
dropzone.addEventListener("dragleave", () => dropzone.classList.remove("over"));
dropzone.addEventListener("drop", (event) => {
  event.preventDefault();
  dropzone.classList.remove("over");
  chooseFile(event.dataTransfer.files[0]);
});

depthInput.addEventListener("input", () => {
  const depth = depthInput.value;
  $("depth-value").textContent = `${depth}%`;
  depthInput.setAttribute("aria-valuetext", `${depth} percent of drawing width`);
  needsFrame = true;
});
periodInput.addEventListener("input", () => {
  const period = periodInput.value;
  $("period-value").textContent = `${period} s`;
  periodInput.setAttribute("aria-valuetext", `${period} seconds`);
});
playButton.addEventListener("click", () => {
  playing = !playing;
  needsFrame = true;
  updateControls();
});
angleInput.addEventListener("input", () => {
  playing = false;
  angle = angleInput.valueAsNumber;
  updateAngle(angle);
  needsFrame = true;
  updateControls();
});

downloadButton.addEventListener("click", () => runTask("Rendering the GIF…", async () => {
  const bytes = await render("export", {
    depth: depthInput.valueAsNumber / 100,
    period: periodInput.valueAsNumber,
  });
  const url = URL.createObjectURL(new Blob([bytes], { type: "image/gif" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = `${drawingName.replace(/\.[^.]+$/, "")}-rotation.gif`;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
  status.textContent = "GIF download started.";
}));

async function updateFrame(now) {
  const atAngle = angle;
  framePending = true;
  needsFrame = false;
  previousFrame = now;
  try {
    const text = await render("preview", { angle: atAngle, depth: depthInput.valueAsNumber / 100 });
    if (busy) return;
    frame.textContent = text;
    frame.hidden = false;
    $("placeholder").hidden = true;
    if (playing) updateAngle(atAngle);
  } catch (error) {
    playing = false;
    showError(error);
    updateControls();
  } finally {
    framePending = false;
  }
}

function tick(now) {
  const elapsed = now - (previousTick ?? now);
  previousTick = now;
  if (drawingName && !busy && !workerFailed) {
    if (playing) angle = (angle + elapsed * 360 / (1000 * periodInput.valueAsNumber)) % 360;
    // Keep at most one frame in flight and sample near 30 fps on a 60 Hz display.
    if (!framePending && (needsFrame || (playing && now - previousFrame >= 32))) {
      updateFrame(now);
    }
  }
  requestAnimationFrame(tick);
}

loadSample();
requestAnimationFrame(tick);
