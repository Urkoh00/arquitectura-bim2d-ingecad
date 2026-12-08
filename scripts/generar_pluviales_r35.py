# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: genera únicamente cubiertas sintéticas propias con su red de pluviales.
import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ["INGECAD_SRC"], str(RAIZ)]
from core.plugins import load_plugin

from tests.escenarios_r27 import modulo
from tests.test_r35_tributarias import modelo
from tests.test_wall_tools import Session


def generar(destino):
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    cargado = load_plugin(RAIZ / "arquitectura_ingecad", bundled=False)
    assert cargado.available, cargado.reason
    plugin = cargado.spec
    cad = modulo(plugin, "cubiertas_cad")
    resumen = []
    for numero, nombre in ((1, "01_cuatro_aguas"), (4, "02_patio_manual")):
        sesion = Session(plugin)
        fuente = modelo(numero)
        fuente["level_id"] = modulo(plugin, "levels").load(sesion.document)["active"]
        fuente["drainage"].update(table_insert=[12, 5])
        orden = cad.crear(fuente)
        modulo(plugin, "transactions").apply_architectural_change(
            sesion.tool("MURO").ctx, orden, kind="roof"
        )
        fuente = cad.leer(orden.entity)
        carpeta = destino / nombre
        carpeta.mkdir(exist_ok=True)
        sesion.document.doc.header["$INSUNITS"] = 6
        sesion.document.save_as(carpeta / "modelo_sintetico.dxf")
        contrato = modulo(plugin, "exchange").build(sesion.document.doc)
        medicion = modulo(plugin, "cubiertas").medir(fuente)
        for archivo, datos in (
            ("fuente_resuelta.json", fuente),
            ("modelo_sintetico.arqbim", contrato),
            ("medicion.json", medicion),
        ):
            (carpeta / archivo).write_text(
                json.dumps(datos, ensure_ascii=False, indent=2) + "\n"
            )
        modulo(plugin, "cubiertas_pluviales_cad").escribir_csv(
            fuente, carpeta / "pluviales.csv"
        )
        resumen.append({"caso": nombre, "medicion": medicion["pluviales"]})
    (destino / "RESULTADOS.json").write_text(
        json.dumps(resumen, ensure_ascii=False, indent=2) + "\n"
    )
    print(
        json.dumps([{k: v for k, v in r.items() if k != "medicion"} for r in resumen])
    )


if __name__ == "__main__":
    generar(sys.argv[1])
