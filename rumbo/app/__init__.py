"""Rumbo. Al importarse carga el archivo .env (si existe) para no tener que repetir la API key en cada terminal."""
import os
from pathlib import Path

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"


def _leer_texto(p: Path) -> str:
    raw = p.read_bytes()
    for enc in ("utf-8-sig", "utf-16"):  # PowerShell a veces guarda en UTF-16
        try:
            t = raw.decode(enc)
            if "=" in t:
                return t
        except UnicodeDecodeError:
            pass
    return raw.decode("latin-1", "ignore")


def cargar_env(path: Path = ENV_PATH) -> None:
    if not path.is_file():
        return
    for linea in _leer_texto(path).splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        k, v = linea.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and v and k not in os.environ:  # lo que pongas en la terminal tiene prioridad
            os.environ[k] = v


cargar_env()
