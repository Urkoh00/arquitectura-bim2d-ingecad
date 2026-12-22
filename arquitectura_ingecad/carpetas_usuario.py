# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: carpetas de configuración y caché del usuario con la identidad del plugin.
"""Carpetas del usuario: ``IngeCAD/arquitectura_ingecad`` y ``.cache/arquitectura_ingecad``.

Hasta la 1.49.59 se llamaban ``arquitectura``. La primera vez que se piden, si
existe la carpeta antigua y no la nueva, se traslada entera: la biblioteca
térmica, el catálogo constructivo y las tipologías del usuario siguen ahí.
Si el traslado no es posible (permisos, otro disco), se usa la carpeta
antigua tal cual. Sin dependencias de Qt ni de IngeCAD.
"""
from __future__ import annotations

import os
from pathlib import Path

NOMBRE = "arquitectura_ingecad"
ANTERIOR = "arquitectura"


def _con_traslado(padre: Path) -> Path:
    nueva, vieja = padre / NOMBRE, padre / ANTERIOR
    if not nueva.exists() and vieja.is_dir():
        try:
            vieja.replace(nueva)
        except OSError:
            return vieja
    return nueva


def configuracion() -> Path:
    """%APPDATA%/IngeCAD/arquitectura_ingecad o ~/.config/IngeCAD/arquitectura_ingecad."""
    base = os.environ.get("APPDATA") if os.name == "nt" else None
    base = Path(base) if base else Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return _con_traslado(base / "IngeCAD")


def cache() -> Path:
    """~/.cache/arquitectura_ingecad (miniaturas y otros datos que se pueden regenerar)."""
    return _con_traslado(Path.home() / ".cache")
