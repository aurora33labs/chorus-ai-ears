![VoxLocal: de video y audio a texto, 100% en tu computadora](docs/img/voxlocal-hero.jpg)

<p align="center"><a href="README.md">English</a> · <b>Español</b></p>

# VoxLocal

[![tests](https://github.com/aurora33labs/voxlocal/actions/workflows/tests.yml/badge.svg)](https://github.com/aurora33labs/voxlocal/actions/workflows/tests.yml)

Transcribe **video y audio en español e inglés, 100% en tu computadora**. Arrastras un archivo, empieza a reproducirse al instante y el texto aparece mientras se procesa, con subtítulos sobre el video. También dicta en vivo desde el micrófono. Nada se sube a internet: sin nube, sin cuenta y sin claves de API.

![VoxLocal transcribiendo un video: reproductor con subtítulos y la transcripción sincronizada](docs/img/voxlocal-app.jpg)

- **Streaming:** el primer texto aparece ~1 s después de soltar el archivo. En una Mac M-series procesa a 10–25× tiempo real.
- **Video primero:** reproductor con subtítulos en vivo, clic en una frase para saltar a ella, resaltado palabra por palabra y búsqueda.
- **En vivo:** texto provisional mientras hablas, se fija al hacer una pausa; párrafos automáticos.
- **Exporta:** SRT, VTT, TXT, Markdown y JSON (con tiempos por segmento y por palabra). Todo queda en el historial.
- **Español, inglés o detección automática**, también videos que mezclan ambos.
- **Funciona con agentes de IA:** un servidor MCP deja que Claude (o cualquier cliente MCP) transcriba tus archivos locales.
- **Windows, macOS y Linux.** Usa la GPU cuando puede: Apple Silicon o NVIDIA.

## Instálalo con un prompt

Lo más fácil: pídele a un agente de IA que lo instale por ti. Copia este prompt y pégalo en una de las apps de abajo:

```text
Instala VoxLocal en mi computadora siguiendo paso a paso https://github.com/aurora33labs/voxlocal/blob/main/INSTALL.md. Ejecuta tú los comandos, explícame en palabras sencillas qué hace cada paso y detente solo si algo necesita mi contraseña o mi aprobación. Háblame en español. Al terminar, abre la app y dime cómo abrirla la próxima vez.
```

Tarda de 5 a 10 minutos; casi todo es descargar el modelo de voz (~1.6 GB). Al final tendrás un icono **VoxLocal** en tu Escritorio.

> **Dónde pegarlo:** en una app de IA que pueda ejecutar comandos en tu computadora.
>
> - **Claude:** la app de escritorio de Claude en modo Code, o [Claude Code](https://claude.com/claude-code) en la terminal.
> - **ChatGPT:** la app de escritorio de ChatGPT con su agente de código (Codex), o Codex CLI.
> - **Gemini:** [Gemini CLI](https://github.com/google-gemini/gemini-cli).
>
> **No** funciona en el chat del navegador (claude.ai, chatgpt.com, gemini.google.com) ni en el celular: desde ahí no se pueden instalar programas en tu computadora. El prompt sirve para cualquier agente que ejecute comandos; por ahora lo hemos probado con Claude Code. Si usas otro, [cuéntanos cómo te fue](https://github.com/aurora33labs/voxlocal/issues).

## Instálalo con un comando

macOS / Linux:

```bash
curl -LsSf https://raw.githubusercontent.com/aurora33labs/voxlocal/main/scripts/install.sh | bash
```

Windows (PowerShell):

```powershell
powershell -ExecutionPolicy Bypass -c "irm https://raw.githubusercontent.com/aurora33labs/voxlocal/main/scripts/install.ps1 | iex"
```

El script instala [uv](https://docs.astral.sh/uv/) (que trae su propio Python), descarga VoxLocal en `~/VoxLocal`, descarga el modelo, crea el acceso directo en el Escritorio y abre la app. No hace falta instalar Python ni ffmpeg. Paso a paso y solución de problemas: [INSTALL.md](INSTALL.md) (en inglés, pensado para que lo siga un agente).

## Uso

Doble clic en **VoxLocal** en tu Escritorio. La app se abre en el navegador en `http://localhost:8765`; deja abierta su ventana de terminal mientras la uses.

- **Archivo:** arrastra un video o audio (MP4, MOV, MKV, WEBM, MP3, M4A, WAV, OPUS…). Al terminar, usa **Copiar** o **Exportar**.
- **En vivo:** pulsa *Empezar a dictar* y permite el micrófono.

Desde la terminal, dentro de la carpeta `VoxLocal`:

```bash
uv run voxlocal serve --open                    # interfaz web en http://localhost:8765
uv run voxlocal transcribe video.mp4 nota.opus  # imprime el texto según se transcribe
uv run voxlocal transcribe clase.mov -l es -w   # idioma fijo + tiempos por palabra
uv run voxlocal doctor                          # comprobar la instalación
uv run voxlocal --model ligero serve            # equipos modestos (rapido | preciso | ligero)
```

Los archivos se guardan en `outputs/` como `.txt`, `.srt`, `.vtt`, `.md` y `.json`.

### Conectarlo a Claude (MCP)

```bash
claude mcp add voxlocal -- uv --directory ~/VoxLocal run voxlocal mcp
```

| Tool | Qué hace |
|---|---|
| `transcribe(path, language?, word_timestamps?)` | Transcribe un archivo local. Devuelve texto, idioma, duración y rutas a txt/srt/vtt/md/json. |
| `status()` | Motor, modelo y dispositivo. |

## Cómo funciona

![Cómo funciona VoxLocal: tu archivo, ffmpeg, Whisper en tu computadora y los archivos exportados](docs/img/voxlocal-how-it-works.png)

- **Motor:** Whisper *large-v3-turbo*: [mlx-whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper) en Apple Silicon y [faster-whisper](https://github.com/SYSTRAN/faster-whisper) en Windows, Linux y Mac Intel (GPU NVIDIA si hay, si no CPU).
- **Archivos:** ffmpeg (incluido) decodifica a memoria; el audio se divide en ventanas de ≤28 s cortadas en silencios (la primera de ≤12 s para que el texto aparezca rápido). Cada ventana se transcribe y sus segmentos se envían al navegador por Server-Sent Events. Si Whisper omite el final de una ventana (p. ej. un cambio de idioma), ese tramo se vuelve a procesar aislado. Con faster-whisper los segmentos salen directamente de su generador.
- **En vivo:** el navegador envía audio PCM por WebSocket (AudioWorklet). El servidor re-transcribe la frase en curso ~1 vez por segundo (texto provisional) y la fija al detectar una pausa de 0.7 s o a los 12 s.
- **Sin conexión:** una vez descargado el modelo, la app no hace ninguna conexión de red.

## Configuración (variables de entorno)

| Variable | Default | |
|---|---|---|
| `VOXLOCAL_MODEL` | `rapido` | `rapido` (large-v3-turbo, ~1.6 GB), `preciso` (large-v3, ~3 GB), `ligero` (small, ~480 MB) |
| `VOXLOCAL_OUTPUT_DIR` | `./outputs` | Dónde se guardan las transcripciones |
| `VOXLOCAL_PORT` / `VOXLOCAL_HOST` | `8765` / `127.0.0.1` | Servidor web (solo local) |
| `VOXLOCAL_STT_ENGINE` | auto | `mlx` o `faster` |
| `VOXLOCAL_DEVICE` | auto | `cpu` para no usar la GPU NVIDIA |
| `VOXLOCAL_STT_MODEL_MLX` / `_FASTER` | — | Repo/modelo exacto (sobrescribe el perfil) |

## Para desarrolladores

```bash
git clone https://github.com/aurora33labs/voxlocal.git && cd voxlocal
uv sync                  # incluye pytest
uv run pytest -q         # pruebas con un motor falso, sin modelo
uv run voxlocal serve    # http://localhost:8765
```

```
src/voxlocal/
  media.py         ffmpeg → audio en memoria
  stt/             motores (mlx, faster), chunker, live (dictado), carga del modelo
  jobs.py          cola + eventos para SSE
  server.py        FastAPI (SSE, WebSocket, historial)
  cli.py           serve | transcribe | setup | doctor | install-launcher | mcp
  doctor.py        verificación de la instalación
  launcher.py      acceso directo en el Escritorio
  mcp_server.py    servidor MCP
web/               interfaz (HTML/CSS/JS sin build)
scripts/           instaladores (sh / ps1)
tests/             pytest (sin modelo)
.github/workflows/ CI: las pruebas en Linux, Windows y macOS (Apple Silicon)
```

App nativa (ventana propia en vez del navegador): ver [docs/NATIVE.md](docs/NATIVE.md).

## Licencia

[GNU AGPL-3.0](LICENSE) © Aurora33 Labs.

Puedes usar, estudiar, modificar y compartir VoxLocal libremente. Si distribuyes una versión modificada **o la ofreces como servicio a través de una red** (por ejemplo, una web de transcripción), estás obligado a publicar su código fuente completo bajo la misma licencia AGPL-3.0. Esto impide que terceros la conviertan en un producto cerrado.

Las fuentes incluidas en `web/fonts/` (Space Grotesk, Oxygen y Oxygen Mono) se distribuyen bajo la [SIL Open Font License 1.1](web/fonts/); sus licencias acompañan a los archivos.

El video de la captura es el discurso de John F. Kennedy en la Universidad Rice (1962), de dominio público, tomado de [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:President_Kennedy%27s_Speech_at_Rice_University.ogv).
