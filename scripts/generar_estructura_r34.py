# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: genera dos modelos propios, despiece y contrato desde la cubierta única.
import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ["INGECAD_SRC"], str(RAIZ)]
from core.plugins import load_plugin

from tests import test_r30_cubiertas_cad as casos
from tests.escenarios_r27 import modulo


def generar(destino):
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    cargado = load_plugin(RAIZ / "arquitectura_ingecad", bundled=False)
    assert cargado.available, cargado.reason
    plugin = cargado.spec
    cad = modulo(plugin, "cubiertas_cad")
    estructura = modulo(plugin, "cubiertas_estructura")
    resumen = []
    for numero, nombre in ((1, "01_cuatro_aguas"), (3, "02_cubierta_L")):
        sesion, techo = casos.crear_caso(plugin, numero)
        modelo = cad.leer(techo)
        modelo["structure"] = estructura.configuracion()
        modelo["structure"].update(spacing_s=1.0, spacing_d=1.5, table_insert=[10, 5])
        modelo["structure"]["profiles"]["cumbrera"].update(
            material="acero", density=7850.0
        )
        modulo(plugin, "transactions").apply_architectural_change(
            sesion.tool("MURO").ctx, cad.editar(techo, modelo), kind="roof"
        )
        carpeta = destino / nombre
        carpeta.mkdir(exist_ok=True)
        sesion.document.doc.header["$INSUNITS"] = 6
        sesion.document.save_as(carpeta / "modelo_sintetico.dxf")
        fuente = cad.leer(techo)
        contrato = modulo(plugin, "exchange").build(sesion.document.doc)
        for archivo, datos in (
            ("fuente_resuelta.json", fuente),
            ("modelo_sintetico.arqbim", contrato),
            ("medicion.json", modulo(plugin, "cubiertas").medir(fuente)),
        ):
            (carpeta / archivo).write_text(
                json.dumps(datos, ensure_ascii=False, indent=2) + "\n"
            )
        modulo(plugin, "cubiertas_estructura_cad").escribir_csv(
            fuente, carpeta / "despiece.csv"
        )
        resumen.append({"caso": nombre, "medicion": estructura.medir(fuente)})
    (destino / "RESULTADOS.json").write_text(json.dumps(resumen, indent=2) + "\n")
    print(json.dumps(resumen, ensure_ascii=False))


if __name__ == "__main__":
    generar(sys.argv[1])
