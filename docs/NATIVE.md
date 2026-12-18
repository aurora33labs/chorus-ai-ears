# App nativa (macOS + Arch Linux GNOME / KDE Plasma)

Estado: **no implementado en v1**. Este documento deja la decisión tomada y los pasos listos.

## Enfoque: pywebview sobre el mismo servidor

La interfaz ya es HTML/JS sin build y toda la lógica vive en Python. La forma más barata de tener una app nativa es abrir esa misma interfaz en una ventana del sistema con [pywebview](https://pywebview.flowrl.com/):

```
┌──────────── proceso único (Python) ────────────┐
│  hilo: uvicorn → FastAPI (server.py)           │
│  hilo principal: pywebview → ventana nativa    │
│                    └─ carga http://127.0.0.1:N │
└────────────────────────────────────────────────┘
```

| Plataforma | Backend de pywebview | Motor web |
|---|---|---|
| macOS | Cocoa (`pyobjc`) | WKWebView |
| Arch + GNOME | GTK (`python-gobject`) | WebKitGTK |
| Arch + KDE Plasma | Qt (`pyside6` / `pyqt6`) | QtWebEngine |

Por qué no Tauri/Electron: habría que empaquetar Python como sidecar de todas formas (Whisper es Python), así que se duplica el runtime sin ganar nada.

## Implementación (cuando toque)

1. `uv sync --extra desktop` (añade `pywebview`).
2. Completar `src/chorus/desktop.py` según el boceto que ya contiene:
   - Elegir un puerto libre (`socket.bind(("127.0.0.1", 0))`) para no chocar con `chorus serve`.
   - Arrancar `uvicorn.Server` en un hilo daemon y esperar a que responda `/api/status`.
   - `webview.create_window("Chorus", url, width=1000, height=760, min_size=(480, 600))`.
   - `webview.start(gui=...)`: en Linux, `"gtk"` si `XDG_CURRENT_DESKTOP` contiene GNOME, `"qt"` si contiene KDE; dejar que pywebview autodetecte si no.
3. Añadir el subcomando `chorus desktop` en `cli.py` y el script `chorus-desktop` en `pyproject.toml`.
4. Drag & drop: funciona tal cual (HTML5 dentro del webview). Opcional: `webview.create_window(..., js_api=Api())` para exponer un diálogo nativo de "Abrir archivo" y evitar subir el archivo por HTTP (pasar la ruta directo a `stt.transcribe_file`).
5. Descargas: en webviews, `<a download>` no siempre guarda; usar `window.create_file_dialog(webview.SAVE_DIALOG)` vía `js_api` para "Guardar como…".

## Empaquetado

### macOS (.app / .dmg)
- **Briefcase** (BeeWare): `briefcase create macOS && briefcase build && briefcase package` → `.dmg` firmado/notarizado si hay Apple Developer ID.
- Alternativa: **py2app**.
- Incluir `ffmpeg` (binario estático en `Resources/` y añadirlo al `PATH` al arrancar) o exigir Homebrew.
- Modelos: no empaquetarlos (≈2 GB); se descargan al primer uso en `~/Library/Caches/huggingface` (ajustar `HF_HOME`).
- Solo arm64: mlx-whisper requiere Apple Silicon; en Intel cae a faster-whisper automáticamente.

### Arch Linux
- **PKGBUILD (AUR)**, opción preferida para Arch:
  - `depends=(python ffmpeg webkit2gtk-4.1 python-gobject)` para GNOME; `pyside6` como `optdepends` para Plasma.
  - Instalar el paquete en `/opt/chorus` con su propio venv (`uv venv && uv pip install .`), lanzador en `/usr/bin/chorus`.
  - `chorus.desktop` en `/usr/share/applications/` (Categories=AudioVideo;Utility;) e icono en `/usr/share/icons/hicolor/`.
- **Flatpak** (si se quiere distribuir fuera de Arch): runtime `org.gnome.Platform` (trae WebKitGTK); en Plasma funciona igual. Permiso `--filesystem=home` para leer audios.
- **AppImage**: posible, pero WebKitGTK/QtWebEngine hacen el bundle pesado; menos recomendado.
- STT en Linux: faster-whisper (`int8` en CPU, `float16` con CUDA si hay NVIDIA). Para AMD, `CHORUS_STT_MODEL_FASTER=small` o `medium` si la CPU es lenta.

## Integración con el escritorio (nice to have)
- macOS: "Abrir con…" registrando tipos de documento (`CFBundleDocumentTypes`) para `.opus`, `.m4a`, `.mp4`; Quick Action de Finder que llame `chorus transcribe`.
- GNOME (Nautilus): script en `~/.local/share/nautilus/scripts/Transcribir con Chorus`.
- KDE (Dolphin): service menu en `~/.local/share/kio/servicemenus/chorus.desktop` con `Exec=chorus transcribe %F`.
