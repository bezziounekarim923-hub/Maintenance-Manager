"""Maintenance Manager — point d'entrée de l'application de bureau.

Lance le moteur local (base SQLite + API) puis ouvre l'interface :
  - dans une fenêtre native si pywebview est disponible ;
  - sinon dans le navigateur par défaut.

Aucune connexion Internet n'est nécessaire : toutes les données restent sur le poste.
"""
from __future__ import annotations

import argparse
import socket
import threading
import time
import webbrowser

import uvicorn

from app.config import APP_NAME, APP_VERSION, HOST, PORT, ensure_dirs
from app.database import db


def port_libre(host: str, port: int) -> int:
    for essai in range(port, port + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex((host if host != "0.0.0.0" else "127.0.0.1", essai)) != 0:
                return essai
    return port


def demarrer_serveur(host: str, port: int) -> threading.Thread:
    from app.api.serveur import app as application

    config = uvicorn.Config(application, host=host, port=port, log_level="warning")
    serveur = uvicorn.Server(config)
    fil = threading.Thread(target=serveur.run, daemon=True)
    fil.start()
    return fil


def main() -> None:
    parseur = argparse.ArgumentParser(description=f"{APP_NAME} {APP_VERSION}")
    parseur.add_argument("--host", default=HOST, help="Adresse d'écoute (défaut : 127.0.0.1)")
    parseur.add_argument("--port", type=int, default=PORT, help="Port d'écoute (défaut : 8000)")
    parseur.add_argument("--serveur", action="store_true",
                         help="Mode serveur : n'ouvre aucune fenêtre")
    parseur.add_argument("--navigateur", action="store_true",
                         help="Force l'ouverture dans le navigateur")
    args = parseur.parse_args()

    ensure_dirs()
    db.init_db()

    port = port_libre(args.host, args.port)
    url = f"http://{'127.0.0.1' if args.host == '0.0.0.0' else args.host}:{port}/static/index.html"
    print(f"{APP_NAME} {APP_VERSION}")
    print(f"Interface disponible sur : {url}")

    if args.serveur:
        import uvicorn as u
        from app.api.serveur import app as application
        u.run(application, host=args.host, port=port, log_level="info")
        return

    demarrer_serveur(args.host, port)
    time.sleep(1.2)

    if not args.navigateur:
        try:
            import webview  # type: ignore

            webview.create_window(f"{APP_NAME} {APP_VERSION}", url, width=1400, height=900)
            webview.start()
            return
        except Exception:
            pass

    webbrowser.open(url)
    print("Fermez cette fenêtre pour quitter l'application.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Arrêt de l'application.")


if __name__ == "__main__":
    main()
