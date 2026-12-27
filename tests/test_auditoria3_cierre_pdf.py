# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: exige salida PDF nativa con dos plantas, vistas y memoria del modelo completo.
import json
import os
import subprocess
import sys
from pathlib import Path


def test_recorrido_completo_hasta_pdf(tmp_path):
    entorno = dict(
        os.environ,
        ARQ_PERFIL="planos",
        QT_QPA_PLATFORM="offscreen",
        XDG_CONFIG_HOME=str(tmp_path / "config"),
        XDG_CACHE_HOME=str(tmp_path / "cache"),
        XDG_DATA_HOME=str(tmp_path / "datos"),
    )
    proceso = subprocess.run(
        [
            sys.executable,
            "-X",
            "utf8",
            "-I",
            str(Path(__file__).with_name("ventana_cierre_pdf.py")),
            str(tmp_path),
            "--sin-mostrar",
        ],
        env=entorno,
        text=True,
        encoding="utf-8",
        capture_output=True,
        timeout=240,
        check=False,
    )
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
    resultado = json.loads((tmp_path / "RESULTADO_PDF.json").read_text())
    assert resultado["correcto"] and resultado["edicion_deshacer_rehacer"]
    assert resultado["perfil"] == "planos"
    assert len(resultado["pdf"]) == 4
    assert all(hoja["selector_real"] for hoja in resultado["pdf"])
