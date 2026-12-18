const STRINGS = {
  es: {
    docTitle: "Chorus · Transcribe video y audio en local", uiLanguage: "Idioma de la interfaz", spokenIn: "Idioma del audio",
    nfTitle: "Esta página se salió del espectro.",
    nfText: "Esa dirección no existe en este Chorus. Tus transcripciones están a salvo: viven en tu computadora.",
    nfHome: "Volver a Chorus",
    newLong: "Nueva transcripción", newShort: "Nueva", filterHistory: "Filtrar historial",
    collapse: "Contraer barra lateral", expand: "Expandir barra lateral",
    skip: "Saltar al contenido", privateShort: "Procesado en este equipo",
    eyebrow: "Transcripción local", heroTitle: "Del video al texto, sin salir de tu máquina.",
    heroLede: "Empieza a sonar al instante y la transcripción se escribe mientras la escuchas.",
    choose: "Elegir archivo", autoShort: "Auto", exportShort: "Exportar",
    fact1t: "Privado", fact1: "Nada sale de tu computadora.",
    fact2t: "En streaming", fact2: "El primer texto llega en un segundo.",
    fact3t: "Listo para editar", fact3: "SRT, VTT, TXT, Markdown y JSON.",
    liveEyebrow: "Dictado", liveTitle: "Habla. El texto aparece mientras lo dices.",
    kindVideo: "Video", kindAudio: "Audio",
    modeFile: "Archivo", modeLive: "En vivo", history: "Historial", new: "+ Nuevo",
    historyEmpty: "Tus transcripciones aparecerán aquí.",
    dropTitle: "Suelta un video o audio",
    dropSub: "o haz clic para elegir · MP4, MOV, MKV, WebM, MP3, M4A, WAV, notas de WhatsApp…",
    private: "100% local · nada sale de tu computadora",
    language: "Idioma", auto: "Detectar automáticamente", wordTs: "Resaltar palabra por palabra",
    copy: "Copiar", copied: "Copiado", export: "Exportar ▾", delete: "Eliminar", confirmDelete: "¿Eliminar? Clic otra vez",
    deleted: "Eliminado", cancel: "Cancelar", cancelled: "Cancelado",
    attach: "Vincula el archivo original para reproducirlo junto al texto",
    search: "Buscar en la transcripción", follow: "Seguir",
    micStart: "Empezar a dictar", micStop: "Detener",
    liveHint: "Una pausa larga empieza un párrafo nuevo. Puedes editar el texto.",
    clear: "Limpiar", openSaved: "Ver en historial", liveSaved: "Dictado guardado en el historial",
    liveEmpty: "Pulsa «Empezar a dictar» y habla con normalidad…",
    listening: "Escuchando…", connecting: "Conectando…", micDenied: "No se pudo usar el micrófono",
    uploading: "Subiendo", queued: "En cola", queuedPos: "En cola · posición", decoding: "Preparando audio…",
    loadingModel: "Cargando el modelo…", downloadingModel: "Descargando el modelo (solo la primera vez, ~1.6 GB)…",
    transcribing: "Transcribiendo", realtime: "× tiempo real", remaining: "quedan", done: "Listo",
    processedIn: "procesado en", error: "Error",
    waiting: "El texto irá apareciendo aquí mientras se procesa…", noSpeech: "No se detectó voz.",
    modelReady: "Modelo listo", modelLoading: "Cargando modelo", modelDownloading: "Descargando modelo",
    modelError: "Error del modelo", modelIdle: "Modelo en espera",
    gpuMissing: "Hay GPU NVIDIA pero faltan sus librerías CUDA: se usa la CPU (unas 10 veces más lento). Para usar la GPU: uv sync --no-dev --extra gpu",
    exportTxt: "Texto", exportSrt: "Subtítulos", exportVtt: "Subtítulos web", exportMd: "Markdown", exportJson: "Datos + tiempos",
    matches: "resultados", inProgress: "en proceso", dictation: "Dictado",
  },
  en: {
    docTitle: "Chorus · Local video & audio transcription", uiLanguage: "Interface language", spokenIn: "Spoken in",
    nfTitle: "This page drifted out of range.",
    nfText: "The address doesn’t exist on this Chorus. Your transcripts are safe — they live on your computer.",
    nfHome: "Back to Chorus",
    newLong: "New transcription", newShort: "New", filterHistory: "Filter history",
    collapse: "Collapse sidebar", expand: "Expand sidebar",
    skip: "Skip to content", privateShort: "Processed on this device",
    eyebrow: "Local transcription", heroTitle: "From video to text, without leaving your machine.",
    heroLede: "It starts playing instantly and the transcript writes itself while you listen.",
    choose: "Choose file", autoShort: "Auto", exportShort: "Export",
    fact1t: "Private", fact1: "Nothing leaves your computer.",
    fact2t: "Streaming", fact2: "The first words arrive within a second.",
    fact3t: "Ready to edit", fact3: "SRT, VTT, TXT, Markdown and JSON.",
    liveEyebrow: "Dictation", liveTitle: "Speak. The text appears as you say it.",
    kindVideo: "Video", kindAudio: "Audio",
    modeFile: "File", modeLive: "Live", history: "History", new: "+ New",
    historyEmpty: "Your transcripts will show up here.",
    dropTitle: "Drop a video or audio file",
    dropSub: "or click to choose · MP4, MOV, MKV, WebM, MP3, M4A, WAV, WhatsApp voice notes…",
    private: "100% local · nothing leaves your computer",
    language: "Language", auto: "Detect automatically", wordTs: "Word-by-word highlight",
    copy: "Copy", copied: "Copied", export: "Export ▾", delete: "Delete", confirmDelete: "Delete? Click again",
    deleted: "Deleted", cancel: "Cancel", cancelled: "Cancelled",
    attach: "Attach the original file to play it alongside the text",
    search: "Search the transcript", follow: "Follow",
    micStart: "Start dictating", micStop: "Stop",
    liveHint: "A long pause starts a new paragraph. You can edit the text.",
    clear: "Clear", openSaved: "Open in history", liveSaved: "Dictation saved to history",
    liveEmpty: "Press “Start dictating” and speak normally…",
    listening: "Listening…", connecting: "Connecting…", micDenied: "Could not use the microphone",
    uploading: "Uploading", queued: "Queued", queuedPos: "Queued · position", decoding: "Preparing audio…",
    loadingModel: "Loading the model…", downloadingModel: "Downloading the model (first time only, ~1.6 GB)…",
    transcribing: "Transcribing", realtime: "× real time", remaining: "left", done: "Done",
    processedIn: "processed in", error: "Error",
    waiting: "Text will appear here as it is processed…", noSpeech: "No speech detected.",
    modelReady: "Model ready", modelLoading: "Loading model", modelDownloading: "Downloading model",
    modelError: "Model error", modelIdle: "Model idle",
    gpuMissing: "NVIDIA GPU found but its CUDA libraries are missing: using the CPU (about 10× slower). To use the GPU: uv sync --no-dev --extra gpu",
    exportTxt: "Text", exportSrt: "Subtitles", exportVtt: "Web subtitles", exportMd: "Markdown", exportJson: "Data + timings",
    matches: "matches", inProgress: "in progress", dictation: "Dictation",
  },
};

// Inglés por defecto; la elección del usuario se recuerda
const KEY = "chorus.lang";
let lang = localStorage.getItem(KEY) ?? localStorage.getItem("voxlocal.lang"); // nombre anterior de la app
if (!STRINGS[lang]) lang = "en";

export const t = (key) => STRINGS[lang][key] ?? STRINGS.en[key] ?? key;
export const uiLang = () => lang;

export function applyI18n(root = document) {
  document.documentElement.lang = lang;
  root.querySelectorAll("[data-i18n]").forEach((n) => (n.textContent = t(n.dataset.i18n)));
  root.querySelectorAll("[data-i18n-ph]").forEach((n) => (n.placeholder = t(n.dataset.i18nPh)));
  root.querySelectorAll("[data-i18n-aria]").forEach((n) => n.setAttribute("aria-label", t(n.dataset.i18nAria)));
  document.title = t("docTitle");
  root.querySelectorAll(".lang-switch [data-lang]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.lang === lang));
}

export function setLang(next) {
  if (!STRINGS[next]) return lang;
  lang = next;
  localStorage.setItem(KEY, lang);
  applyI18n();
  return lang;
}
