const $ = (selector) => document.querySelector(selector);
const toast = $("#toast");
let toastTimer;
let mediaSegments = [];

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("show"), 4200);
}

async function requestJson(url, options) {
  const response = await fetch(url, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "The local request failed.");
  return data;
}

async function refreshStatus() {
  try {
    const status = await requestJson("/api/status");
    const installed = [];
    if (status.translation_model) installed.push("translation");
    if (status.speech_model) installed.push("speech");
    $("#model-status").textContent = installed.length
      ? `${installed.join(" + ")} model ready`
      : "Models not installed";
  } catch {
    $("#model-status").textContent = "Local service unavailable";
  }
}

function setBusy(button, busy, busyText) {
  button.disabled = busy;
  if (busy) {
    button.dataset.originalText = button.innerHTML;
    button.textContent = busyText;
  } else if (button.dataset.originalText) {
    button.innerHTML = button.dataset.originalText;
    delete button.dataset.originalText;
  }
}

$("#text-tab").addEventListener("click", () => {
  $("#text-tab").classList.add("active");
  $("#media-tab").classList.remove("active");
  $("#text-tab").setAttribute("aria-selected", "true");
  $("#media-tab").setAttribute("aria-selected", "false");
  $("#text-panel").hidden = false;
  $("#media-panel").hidden = true;
});

$("#media-tab").addEventListener("click", () => {
  $("#media-tab").classList.add("active");
  $("#text-tab").classList.remove("active");
  $("#media-tab").setAttribute("aria-selected", "true");
  $("#text-tab").setAttribute("aria-selected", "false");
  $("#media-panel").hidden = false;
  $("#text-panel").hidden = true;
});

for (const prefix of ["text", "media"]) {
  $(`#swap-${prefix}`).addEventListener("click", () => {
    const source = $(`#${prefix}-source`);
    const target = $(`#${prefix}-target`);
    [source.value, target.value] = [target.value, source.value];
  });
}

$("#source-text").addEventListener("input", (event) => {
  $("#char-count").textContent = `${event.target.value.length.toLocaleString()} / 5,000`;
});

$("#clear-text").addEventListener("click", () => {
  $("#source-text").value = "";
  $("#char-count").textContent = "0 / 5,000";
  $("#source-text").focus();
});

$("#translate-button").addEventListener("click", async () => {
  const text = $("#source-text").value.trim();
  if (!text) {
    showToast("Enter text to translate first.");
    return;
  }
  const button = $("#translate-button");
  setBusy(button, true, "Translating…");
  $("#result-state").textContent = "Working locally…";
  try {
    const result = await requestJson("/api/translate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text,
        source: $("#text-source").value,
        target: $("#text-target").value,
      }),
    });
    $("#translation-result").textContent = result.translation;
    $("#translation-result").classList.remove("empty");
    $("#copy-result").disabled = !result.translation;
    $("#result-state").textContent = "Translated on this device";
  } catch (error) {
    $("#result-state").textContent = "Translation unavailable";
    showToast(error.message);
  } finally {
    setBusy(button, false);
  }
});

$("#copy-result").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText($("#translation-result").textContent);
    showToast("Translation copied.");
  } catch {
    showToast("Could not access the clipboard.");
  }
});

const fileInput = $("#media-file");
const uploadZone = $("#upload-zone");
fileInput.addEventListener("change", () => {
  const file = fileInput.files[0];
  $("#selected-file").textContent = file ? `${file.name} · ${(file.size / 1024 / 1024).toFixed(1)} MB` : "";
  $("#selected-file").classList.toggle("hidden", !file);
  $("#media-button").disabled = !file;
  $("#segments").classList.add("hidden");
});

for (const eventName of ["dragenter", "dragover"]) {
  uploadZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    uploadZone.style.borderColor = "#245c46";
  });
}
for (const eventName of ["dragleave", "drop"]) {
  uploadZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    uploadZone.style.borderColor = "";
  });
}
uploadZone.addEventListener("drop", (event) => {
  const file = event.dataTransfer.files[0];
  if (!file) return;
  const transfer = new DataTransfer();
  transfer.items.add(file);
  fileInput.files = transfer.files;
  fileInput.dispatchEvent(new Event("change"));
});

$("#media-button").addEventListener("click", async () => {
  const file = fileInput.files[0];
  if (!file) return;
  if (file.size > 500 * 1024 * 1024) {
    showToast("Media files must be 500 MB or smaller.");
    return;
  }
  const button = $("#media-button");
  const form = new FormData();
  form.append("file", file);
  form.append("source", $("#media-source").value);
  form.append("target", $("#media-target").value);
  setBusy(button, true, "Processing locally…");
  try {
    const result = await requestJson("/api/media", { method: "POST", body: form });
    mediaSegments = result.segments;
    renderSegments(mediaSegments);
  } catch (error) {
    showToast(error.message);
  } finally {
    setBusy(button, false);
    button.disabled = !fileInput.files[0];
  }
});

function renderSegments(segments) {
  const container = $("#segments");
  container.replaceChildren();
  if (!segments.length) {
    showToast("No speech was detected in this file.");
    return;
  }
  for (const segment of segments) {
    const row = document.createElement("div");
    row.className = "segment";
    const time = document.createElement("span");
    time.className = "segment-time";
    time.textContent = formatClock(segment.start);
    const source = document.createElement("span");
    source.textContent = segment.text;
    const translation = document.createElement("span");
    translation.className = "segment-translation";
    translation.textContent = segment.translation;
    row.append(time, source, translation);
    container.append(row);
  }
  const downloadRow = document.createElement("div");
  downloadRow.className = "download-row";
  const download = document.createElement("button");
  download.className = "download-button";
  download.textContent = "Download translated subtitles (.srt)";
  download.addEventListener("click", () => downloadSrt(mediaSegments));
  downloadRow.append(download);
  container.append(downloadRow);
  container.classList.remove("hidden");
}

function formatClock(seconds) {
  const minutes = Math.floor(seconds / 60);
  const remainder = Math.floor(seconds % 60);
  return `${String(minutes).padStart(2, "0")}:${String(remainder).padStart(2, "0")}`;
}

function srtTime(seconds) {
  const milliseconds = Math.max(0, Math.round(seconds * 1000));
  const hours = Math.floor(milliseconds / 3600000);
  const minutes = Math.floor((milliseconds % 3600000) / 60000);
  const wholeSeconds = Math.floor((milliseconds % 60000) / 1000);
  const fraction = milliseconds % 1000;
  return `${String(hours).padStart(2, "0")}:${String(minutes).padStart(2, "0")}:${String(wholeSeconds).padStart(2, "0")},${String(fraction).padStart(3, "0")}`;
}

function downloadSrt(segments) {
  const contents = segments.map((segment, index) =>
    `${index + 1}\n${srtTime(segment.start)} --> ${srtTime(segment.end)}\n${segment.translation.replace(/[\r\n]/g, " ")}`
  ).join("\n\n") + "\n";
  const url = URL.createObjectURL(new Blob([contents], { type: "text/plain;charset=utf-8" }));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "aikh2eng-subtitles.srt";
  anchor.click();
  URL.revokeObjectURL(url);
}

refreshStatus();
