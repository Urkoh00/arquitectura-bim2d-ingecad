# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ejecuta la aceptación y la batería completa sin certificar otro sistema como Windows.
"""Puerta de aceptación; los resultados exploratorios nunca autorizan publicar."""
import argparse
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as XML
from pathlib import Path


def plataforma_admitida(plataforma, exploratorio=False):
    return plataforma == "win32" or exploratorio


def contar(ruta):
    raiz = XML.parse(ruta).getroot()
    casos = list(raiz.iter("testcase"))
    return {
        "correctas": sum(not any(c.find(n) is not None for n in ("failure", "error", "skipped"))
                         for c in casos),
        "omitidas": sum(c.find("skipped") is not None for c in casos),
        "fallos": sum(c.find("failure") is not None or c.find("error") is not None for c in casos),
    }


def ejecutar(argumentos=None):
    analizador = argparse.ArgumentParser(description=__doc__)
    analizador.add_argument("--salida", type=Path, required=True)
    analizador.add_argument("--exploratorio", action="store_true",
                            help="Permite otro sistema, sin dar por comprobado Windows.")
    opciones = analizador.parse_args(argumentos)
    salida = opciones.salida.resolve()
    salida.mkdir(parents=True, exist_ok=True)
    informe = {
        "sistema": sys.platform,
        "windows": sys.platform == "win32",
        "exploratorio": opciones.exploratorio,
        "aceptacion": {},
        "bateria": {},
        "resultado": "PENDIENTE",
    }

    def guardar():
        (salida / "resultado.json").write_text(
            json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    if not plataforma_admitida(sys.platform, opciones.exploratorio):
        informe["motivo"] = "La instalación en Windows sigue pendiente: ejecute aquí solo con --exploratorio."
        guardar()
        print(informe["motivo"])
        return 2
    raiz = Path(__file__).resolve().parents[1]
    for nombre, pruebas in (("aceptacion", ["tests/test_r40_aceptacion_planos2d.py"]),
                           ("bateria", ["tests"])):
        entorno = dict(os.environ, ARQ_PERFIL="termico")
        ruta_xml = salida / (nombre + ".xml")
        orden = [sys.executable, "-X", "utf8", "-m", "pytest", *pruebas, "-q", "--tb=short",
                 "--junitxml=" + str(ruta_xml)]
        with (salida / (nombre + ".log")).open("w", encoding="utf-8") as registro:
            proceso = subprocess.run(orden, cwd=raiz, env=entorno, stdout=registro,
                                     stderr=subprocess.STDOUT, check=False)
        informe[nombre] = contar(ruta_xml) if ruta_xml.is_file() else {}
        informe[nombre]["codigo"] = proceso.returncode
        if proceso.returncode != 0 or not informe[nombre].get("correctas"):
            informe["resultado"] = "NO CONFORME"
            guardar()
            return 1
    informe["resultado"] = "PRUEBAS CORRECTAS" if informe["windows"] else "EXPLORATORIO CORRECTO"
    informe["publicacion_autorizada"] = False
    guardar()
    print(json.dumps(informe, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(ejecutar())
