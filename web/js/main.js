import { $, $$ } from "./util.js";
import { applyI18n, setLang, t } from "./i18n.js";
import { getJSON } from "./api.js";
import { bindModeSwitch, initFileMode, newTranscription, openHistory, refreshHistory, refreshNewState } from "./file.js";
import { initLiveMode } from "./live.js";
import { installTextures } from "./texture.js";
import { mountAurora } from "./aurora.js";

installTextures();
const aurora = mountAurora($("#aurora"));
applyI18n();
$$(".lang-switch [data-lang]").forEach((b) => b.addEventListener("click", () => {
  setLang(b.dataset.lang);
  setCollapsed(document.documentElement.classList.contains("collapsed"));
  $("#live-text").dataset.empty = t("liveEmpty");
  pollStatus();
}));

function setMode(mode) {
  document.body.dataset.mode = mode;
  $$(".mode").forEach((b) => {
    const on = b.dataset.mode === mode;
    b.classList.toggle("active", on);
    b.setAttribute("aria-selected", on);
  });
  $$(".mode-panel").forEach((p) => p.classList.toggle("active", p.id === `mode-${mode}`));
  if (ready) refreshNewState();
}
let ready = false;
$$(".mode").forEach((b) => b.addEventListener("click", () => setMode(b.dataset.mode)));
setMode("file");
bindModeSwitch(setMode);

// Riel colapsable en escritorio (se recuerda)
const SIDEBAR_KEY = "chorus.sidebar";
function setCollapsed(on) {
  document.documentElement.classList.toggle("collapsed", on);
  $("#collapse-btn").setAttribute("aria-pressed", on);
  $("#collapse-btn").setAttribute("aria-label", t(on ? "expand" : "collapse"));
  $("#collapse-btn").title = t(on ? "expand" : "collapse");
  localStorage.setItem(SIDEBAR_KEY, on ? "1" : "0");
}
setCollapsed((localStorage.getItem(SIDEBAR_KEY) ?? localStorage.getItem("voxlocal.sidebar")) === "1");
$("#collapse-btn").addEventListener("click", () => setCollapsed(!document.documentElement.classList.contains("collapsed")));

// Atajos: N = nueva transcripción · / = filtrar historial
document.addEventListener("keydown", (e) => {
  const typing = e.target.closest?.("input, textarea, select, [contenteditable=true]");
  if (typing || e.metaKey || e.ctrlKey || e.altKey) return;
  if (e.key === "n" || e.key === "N") { e.preventDefault(); newTranscription(); }
  if (e.key === "/") {
    e.preventDefault();
    if (document.documentElement.classList.contains("collapsed")) setCollapsed(false);
    if (matchMedia("(max-width: 860px)").matches) drawer(true);
    $("#history-filter").focus();
  }
});

// Barra lateral en móvil
function drawer(open) {
  $("#sidebar").classList.toggle("open", open);
  $("#scrim").hidden = !open;
  $("#menu-btn").setAttribute("aria-expanded", open);
  if (open) $("#sidebar button")?.focus();
}
$("#menu-btn").addEventListener("click", () => drawer(true));
$("#scrim").addEventListener("click", () => drawer(false));
document.addEventListener("keydown", (e) => { if (e.key === "Escape") drawer(false); });
new MutationObserver(() => {
  if (!$("#sidebar").classList.contains("open")) { $("#scrim").hidden = true; $("#menu-btn").setAttribute("aria-expanded", "false"); }
}).observe($("#sidebar"), { attributes: true, attributeFilter: ["class"] });

initFileMode(aurora);
initLiveMode((id, open) => (open ? openHistory(id) : refreshHistory()));
ready = true;

// Estado del modelo (se precarga al arrancar el servidor)
let statusTimer;
async function pollStatus() {
  clearTimeout(statusTimer);
  try {
    const { model } = await getJSON("/api/status");
    const pill = $("#model-pill");
    pill.className = `pill ${model.state}`;
    const label = { ready: "modelReady", loading: "modelLoading", downloading: "modelDownloading", error: "modelError", idle: "modelIdle" }[model.state];
    $("#model-text").textContent = t(label);
    // GPU NVIDIA presente pero sin librerías CUDA: funciona en CPU, mucho más lento
    pill.title = [model.model, model.device, model.error, model.gpu_error && t("gpuMissing")].filter(Boolean).join(" · ");
    if (model.state !== "ready") statusTimer = setTimeout(pollStatus, 1500);
  } catch {
    statusTimer = setTimeout(pollStatus, 3000);
  }
}
pollStatus();
// Latido: con una pestaña abierta, una app arrancada por el MCP no se cierra sola por inactividad
setInterval(() => fetch("/api/status", { cache: "no-store" }).catch(() => {}), 5 * 60 * 1000);
