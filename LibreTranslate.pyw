# -*- coding: utf-8 -*-
"""LibreTranslate ES-FR — lanceur avec fenêtre d'application native.

Ouvre une fenêtre type application (sans barre d'URL) affichant le
traducteur local, et éteint le serveur quand on ferme cette fenêtre.
"""
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import webview

URL = "http://localhost:5001"
CREATE_NO_WINDOW = 0x08000000

SPLASH = """<!doctype html><html><head><meta charset="utf-8">
<style>
  body { font-family: 'Segoe UI', sans-serif; background:#1e2530; color:#eee;
         display:flex; align-items:center; justify-content:center; height:100vh;
         flex-direction:column; }
  .spinner { border:5px solid #3a4656; border-top-color:#4a9eff; border-radius:50%;
             width:48px; height:48px; animation:spin 1s linear infinite; }
  @keyframes spin { to { transform: rotate(360deg); } }
  p { margin-top:20px; font-size:16px; }
</style></head><body>
<div class="spinner"></div><p>Démarrage du serveur de traduction…</p>
</body></html>"""

ERROR = """<!doctype html><html><head><meta charset="utf-8">
<style>body { font-family:'Segoe UI',sans-serif; background:#1e2530; color:#eee;
display:flex; align-items:center; justify-content:center; height:100vh; }</style>
</head><body><div><h2>❌ Le serveur n'a pas démarré</h2>
<p>Fermez cette fenêtre et réessayez.</p></div></body></html>"""


def server_is_up() -> bool:
    try:
        with urllib.request.urlopen(f"{URL}/languages", timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def find_server_command() -> list[str]:
    """Trouve libretranslate.exe, avec repli sur python -m libretranslate."""
    exe = shutil.which("libretranslate")
    if exe:
        return [exe]
    scripts_exe = Path(sys.executable).parent / "Scripts" / "libretranslate.exe"
    if scripts_exe.exists():
        return [str(scripts_exe)]
    return [sys.executable, "-m", "libretranslate"]


class App:
    def __init__(self) -> None:
        self.proc: subprocess.Popen | None = None
        self.owns_server = False
        self.window = webview.create_window(
            "LibreTranslate (traduction locale)",
            html=SPLASH,
            width=1050,
            height=720,
            background_color="#1e2530",
        )

    def start_server(self) -> None:
        if server_is_up():
            self.owns_server = False  # déjà lancé ailleurs : on ne le gère pas
        else:
            try:
                self.proc = subprocess.Popen(
                    find_server_command()
                    + ["--load-only", "es,fr,en,el,la", "--port", "5001"],
                    creationflags=CREATE_NO_WINDOW,
                )
                self.owns_server = True
            except Exception:
                self.window.load_html(ERROR)
                return
        self.wait_ready()

    def wait_ready(self) -> None:
        for _ in range(240):  # 2 minutes max
            if self.proc is not None and self.proc.poll() is not None:
                self.window.load_html(ERROR)
                return
            if server_is_up():
                self.window.load_url(URL)
                return
            time.sleep(0.5)
        self.window.load_html(ERROR)

    def stop_server(self) -> None:
        if self.proc is not None and self.owns_server and self.proc.poll() is None:
            subprocess.run(
                ["taskkill", "/PID", str(self.proc.pid), "/T", "/F"],
                creationflags=CREATE_NO_WINDOW,
                capture_output=True,
            )

    def run(self) -> None:
        try:
            webview.start(self.start_server, debug=False)
        finally:
            self.stop_server()


if __name__ == "__main__":
    sys.exit(App().run())
