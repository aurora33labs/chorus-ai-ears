"""Ventana nativa — NO implementado en v1. Ver docs/NATIVE.md.

Idea: levantar el mismo FastAPI en un hilo y abrir una ventana pywebview apuntando a él.
pywebview usa Cocoa/WebKit en macOS, GTK/WebKit2GTK en GNOME y Qt/QtWebEngine en KDE Plasma.

Boceto:

    import threading, webview
    from . import config, server

    def run():
        threading.Thread(target=server.run, daemon=True).start()
        webview.create_window("Chorus", f"http://{config.HOST}:{config.PORT}", width=1000, height=760)
        webview.start()  # gui="gtk" | "qt" para forzar backend en Linux
"""
