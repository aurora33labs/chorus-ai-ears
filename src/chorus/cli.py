"""CLI: chorus serve | transcribe | setup | doctor | install-launcher | mcp | mcp-install."""

import argparse
import json
import os
import sys


def _fmt(sec: float) -> str:
    s = int(sec)
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60:02d}:{s % 60:02d}"


def main(argv: list[str] | None = None):
    # La consola de Windows no siempre usa UTF-8
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

    p = argparse.ArgumentParser(prog="chorus", description="Transcripción local de video y audio (español / inglés).")
    p.add_argument("--model", choices=["rapido", "preciso", "ligero"], help="Perfil de modelo (por defecto: rapido)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("serve", help="Abre la interfaz web local")
    s.add_argument("--host", default=None)
    s.add_argument("--port", type=int, default=None)
    s.add_argument("--open", action="store_true", help="Abrir el navegador")
    s.add_argument("--idle-exit", type=float, default=None, metavar="MIN", help="Cerrarse tras MIN minutos sin uso")

    t = sub.add_parser("transcribe", help="Transcribe uno o varios archivos de audio o video")
    t.add_argument("files", nargs="+")
    t.add_argument("-l", "--language", default=None, help="es, en (por defecto autodetecta)")
    t.add_argument("-w", "--words", action="store_true", help="Timestamps por palabra")
    t.add_argument("--json", action="store_true", help="Imprimir el resultado completo en JSON")

    sub.add_parser("setup", help="Descarga el modelo de Whisper (solo la primera vez)")
    d = sub.add_parser("doctor", help="Verifica que todo esté instalado correctamente")
    d.add_argument("--json", action="store_true")
    sub.add_parser("install-launcher", help="Crea un acceso directo en el Escritorio")
    sub.add_parser("mcp", help="Servidor MCP por stdio (puente hacia la app)")
    mi = sub.add_parser("mcp-install", help="Registra el MCP en las apps de IA instaladas (Claude, Codex, Gemini, Cursor…)")
    mi.add_argument("--remove", action="store_true", help="Quitar el registro")
    mi.add_argument("--dry-run", action="store_true", help="Solo mostrar qué cambiaría")

    a = p.parse_args(argv)
    if a.model:
        os.environ["CHORUS_MODEL"] = a.model

    if a.cmd == "serve":
        from . import config, server

        server.run(a.host or config.HOST, a.port or config.PORT, a.open, a.idle_exit)

    elif a.cmd == "transcribe":
        from . import stt

        live = sys.stdout.isatty() and not a.json
        code = 0
        for f in a.files:
            print(f"→ {f}", file=sys.stderr)

            langs: set[str] = set()

            def on_event(ev):
                if ev["type"] == "segment" and live:
                    print(f"[{_fmt(ev['start'])}] {ev['text']}", flush=True)
                elif ev["type"] == "language" and ev["language"] not in langs:
                    langs.add(ev["language"])
                    print(f"  idioma: {ev['language']}", file=sys.stderr)

            try:
                r = stt.transcribe_file(f, a.language, a.words, on_event=on_event)
            except Exception as e:  # noqa: BLE001
                print(f"  error: {e}", file=sys.stderr)
                code = 1
                continue
            if a.json:
                print(json.dumps(r, ensure_ascii=False, indent=2))
            elif not live:
                print(r["text"])
            speed = r["duration"] / r["processing_seconds"] if r["processing_seconds"] else 0
            print(f"  [{r['language']} · {_fmt(r['duration'])} · {r['processing_seconds']}s ({speed:.0f}× tiempo real) · {r['engine']}]", file=sys.stderr)
            print(f"  {os.path.dirname(r['files']['txt'])}", file=sys.stderr)
        sys.exit(code)

    elif a.cmd == "setup":
        from . import stt

        i = stt.info()
        print(f"Motor: {i['engine']} · modelo: {i['model']}")
        print("Descargando y cargando el modelo (la primera vez puede tardar varios minutos)…", flush=True)
        stt.get_engine()
        print(f"Listo ✓ ({stt.info()['device']})")

    elif a.cmd == "doctor":
        from .doctor import run

        sys.exit(run(as_json=a.json))

    elif a.cmd == "install-launcher":
        from .launcher import install

        for path in install(a.model):
            print(f"Acceso directo creado: {path}")

    elif a.cmd == "mcp":
        from . import mcp_server

        mcp_server.run()

    elif a.cmd == "mcp-install":
        from . import mcp_install

        sys.exit(mcp_install.main(remove=a.remove, dry_run=a.dry_run))


if __name__ == "__main__":
    main()
