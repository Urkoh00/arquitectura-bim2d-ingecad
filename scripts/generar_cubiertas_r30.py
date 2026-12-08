# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: genera solo modelos sintéticos B0 con cubierta, muros dependientes y contrato para las capturas.
import json
import os
import sys
from copy import deepcopy
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ["INGECAD_SRC"], str(RAIZ)]
from core.plugins import load_plugin

from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session


def generar(destino):
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    cargado = load_plugin(RAIZ / "arquitectura_ingecad", bundled=False)
    assert cargado.available, cargado.reason
    plugin = cargado.spec
    fuentes = sorted((RAIZ / "tests/datos/cubiertas_b0").glob("*.json"))
    resumen = []
    for numero, ruta in enumerate(fuentes, 1):
        referencia = json.loads(ruta.read_text())
        modelo = referencia["model"]
        sesion = Session(plugin)
        contexto = sesion.tool("MURO").ctx
        catalogo = modulo(plugin, "levels").load(sesion.document)
        modelo["level_id"] = catalogo["active"]
        modelo["base_offset"] = 3.0
        C = modulo(plugin, "cubiertas")
        CAD = modulo(plugin, "cubiertas_cad")
        transaccion = modulo(plugin, "transactions").apply_architectural_change
        if numero in (4, 6):
            modelo["manual_facets"] = deepcopy(modelo["solution"]["facets"])
        else:
            modelo["mode"] = "automatic"
        if numero == 8:
            try:
                C.resolver(modelo)
            except ValueError as error:
                assert "tolerancia" in str(error)
                resumen.append({"caso": "08-T/2", "rechazado": str(error)})
            else:
                raise AssertionError("Se aceptó el lado T/2")
            modelo["outer"]["vertices"][-1]["xy"][1] = 6 - 2 * C.TOLERANCIA
        if modelo.get("support_slab_id"):
            soporte = modulo(plugin, "slabs").apply_new(
                contexto,
                [v["xy"] for v in modelo["outer"]["vertices"]],
                top_offset=3.0,
                thickness=0.2,
            )
            modelo["support_slab_id"] = sesion.meta(soporte.entity)["id"]
        orden = CAD.crear(modelo)
        transaccion(contexto, orden, kind="roof")
        cubierta = orden.entity
        datos = CAD.leer(cubierta)
        puntos = [v["xy"] for v in modelo["outer"]["vertices"]]
        # El lado 2T se conserva en la cubierta; el generador de muros tiene su
        # longitud mínima propia y usa aquí la recta de apoyo completa.
        puntos_muro = list(puntos)
        if numero == 8:
            puntos_muro.pop()
        for inicio, final in C.D.segmentos(puntos_muro):
            cambio = modulo(plugin, "architectural_v10").create_wall(
                inicio,
                final,
                0.2,
                reference="izquierda",
                wall_category="fachada",
                height_constraint="roof",
                roof_id=datos["id"],
            )
            transaccion(contexto, cambio)
        carpeta = destino / referencia["case_id"]
        carpeta.mkdir(exist_ok=True)
        sesion.document.doc.header["$INSUNITS"] = 6
        sesion.document.save_as(carpeta / "modelo_sintetico.dxf")
        datos = CAD.leer(cubierta)
        (carpeta / "fuente_resuelta.json").write_text(
            json.dumps(datos, ensure_ascii=False, indent=2) + "\n"
        )
        contrato = modulo(plugin, "exchange").build(sesion.document.doc)
        (carpeta / "modelo_sintetico.arqbim").write_text(
            json.dumps(contrato, ensure_ascii=False, indent=2) + "\n"
        )
        medicion = C.medir(datos)
        assert (
            abs(
                medicion["volumen_bajo_cota_cero_local"]
                - (27.0 if numero == 8 else referencia["expected"]["volume_below_local_zero"])
            )
            < 1e-7
        )
        resumen.append(
            {
                "caso": referencia["case_id"],
                "modo": datos["mode"],
                "medicion": medicion,
                "muros_hasta_cubierta": len(sesion.walls()),
                "carpeta": carpeta.name,
                "incidencias_contrato": contrato.get("issues", []),
            }
        )
    (destino / "RESULTADOS.json").write_text(
        json.dumps(resumen, ensure_ascii=False, indent=2) + "\n"
    )
    print(json.dumps(resumen, ensure_ascii=False))


if __name__ == "__main__":
    generar(sys.argv[1])
