# -*- coding: utf-8 -*-
"""Crée un raccourci « LibreTranslate ES-FR » sur le Bureau."""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
PYW = HERE / "LibreTranslate.pyw"
LNK = Path.home() / "Desktop" / "LibreTranslate ES-FR.lnk"

ps = (
    "$ws = New-Object -ComObject WScript.Shell\n"
    f"$s = $ws.CreateShortcut('{LNK}')\n"
    f"$s.TargetPath = '{sys.executable}'\n"
    f"$s.Arguments = '\"' + '{PYW}' + '\"'\n"
    f"$s.WorkingDirectory = '{HERE}'\n"
    "$s.Save()\n"
)
subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
print(f"Raccourci créé : {LNK}")
