# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: verifica la red con los lectores y escritor oficiales sin modificar anfitriones.
import json
import math
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ["INGETRAZO_SRC"], str(RAIZ / "arquitectura_ingetrazo")]
import arquitectura_bim as extension
import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element
import ifcopenshell.util.shape
import ifcopenshell.validate
from core.ifc_identity import stable_guid
from core.scene import Scene
from formats.ifc import save_ifc
from formats.igz import load_into, save_scene


def verificar(ruta):
    ruta = Path(ruta)
    contrato = extension.read_contract(str(ruta))
    escena = extension.build_scene(contrato)
    extension.check_scene(escena, contrato)
    save_scene(escena, ruta.with_suffix(".igz"))
    releida = Scene()
    load_into(releida, ruta.with_suffix(".igz"))
    extension.check_scene(releida, contrato)
    save_ifc(releida, str(ruta.with_suffix(".ifc")))
    fichero = ifcopenshell.open(str(ruta.with_suffix(".ifc")))
    errores = ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(fichero, errores, express_rules=True)
    fuentes = {e["id"]: e for e in contrato["elements"] if e["params"].get("drainage")}
    nativas = {}
    perdidas = []
    for grupo in releida.groups:
        ident = (grupo.ext or {}).get("arquitectura_ingecad", {}).get("source_id")
        if ident in fuentes:
            nativas[
                stable_guid(releida.ifc_namespace, "element", "group", grupo.uid)
            ] = fuentes[ident]
            assert grupo.ifc["storey"]["id"] == fuentes[ident]["level_id"]
            assert grupo.ifc["psets"] == fuentes[ident]["psets"]
            assert grupo.ifc["material"] == fuentes[ident]["material"]
    volumenes = []
    # Desde la 1.49.53, canalones y bajantes son IfcPipeSegment y cazoletas, IfcWasteTerminal.
    for elemento in [*fichero.by_type("IfcPipeSegment"), *fichero.by_type("IfcWasteTerminal")]:
        fuente = nativas[elemento.GlobalId]
        campos_perdidos = []
        if elemento.Name != fuente["name"]:
            campos_perdidos.append("Name")
        if ifcopenshell.util.element.get_material(elemento) is None:
            campos_perdidos.append("material")
        if "ARQ_Pluviales" not in ifcopenshell.util.element.get_psets(elemento):
            campos_perdidos.append("ARQ_Pluviales")
        if campos_perdidos:
            perdidas.append({"source_id": fuente["id"], "campos": campos_perdidos})
        forma = ifcopenshell.geom.create_shape(ifcopenshell.geom.settings(), elemento)
        volumen = abs(ifcopenshell.util.shape.get_volume(forma.geometry))
        # Cota del error de float32 del anfitrión más STEP con seis decimales.
        tolerancia = extension._float32_volume_tolerance(fuente)
        puntos = [p for f in fuente["faces"] for p in f["outer"]]
        escala = max(1.0, *(abs(c) for p in puntos for c in p))
        tolerancia *= 1 + math.sqrt(3) * 0.5e-6 / (escala * 2**-23)
        assert abs(volumen - fuente["volume"]) <= tolerancia
        volumenes.append(abs(volumen - fuente["volume"]))
    assert len(volumenes) == len(fuentes)
    assert not errores.statements, errores.statements
    resumen = {
        "elementos_pluviales": len(fuentes),
        "errores_express": 0,
        "maximo_error_volumen_m3": max(volumenes),
        "nivel_y_uuid_fuente_en_igz": True,
        "clase_ifc": "IfcBuildingElementProxy",
        "perdidas_de_datos_en_escritor_ifc": perdidas,
        "plantas_ifc": [e.Name for e in fichero.by_type("IfcBuildingStorey")],
    }
    ruta.with_suffix(".r35.json").write_text(json.dumps(resumen, indent=2) + "\n")
    print(json.dumps(resumen))


if __name__ == "__main__":
    verificar(sys.argv[1])
