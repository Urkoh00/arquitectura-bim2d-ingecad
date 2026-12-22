# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: contrasta plantas, cantidades y rechazo de capas con el escritor publicado, sin modificarlo.
import argparse
import hashlib
import json
import math
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ["INGETRAZO_SRC"], str(RAIZ / "arquitectura_ingetrazo")]

import arquitectura_bim as extension
import ifcopenshell
import ifcopenshell.util.element
import ifcopenshell.validate
from core.bim import collect_objects
from core.ifc_identity import element_guids
from core.scene import Scene
from core.takeoff import takeoff
from core.turkiye_delivery import layer_issues, object_issues
from core.version import __version__
from arq_shared.version_ingetrazo import VERSION_ENSAYADA
from formats.ifc import save_ifc
from formats.igz import load_into, save_scene

argumentos = argparse.ArgumentParser(description=__doc__)
argumentos.add_argument("contrato", type=Path)
argumentos.add_argument("--version-ingetrazo", default=VERSION_ENSAYADA)
opciones = argumentos.parse_args()
# El objetivo se declara al lanzar el ensayo: cambiar de publicación no debe
# saltarse ninguna comprobación geométrica ni confundirla con la versión del editor.
assert __version__ == opciones.version_ingetrazo, (
    "Este ensayo requiere IngeTrazo " + opciones.version_ingetrazo
)
ruta = opciones.contrato
contrato = extension.read_contract(ruta)
escena = extension.build_scene(contrato)
extension.check_scene(escena, contrato)
save_scene(escena, ruta.with_suffix(".igz"))
leida = Scene()
load_into(leida, ruta.with_suffix(".igz"))
extension.check_scene(leida, contrato)
save_ifc(leida, str(ruta.with_suffix(".ifc")))
modelo = ifcopenshell.open(str(ruta.with_suffix(".ifc")))
registro = ifcopenshell.validate.json_logger()
ifcopenshell.validate.validate(modelo, registro, express_rules=True)
assert not registro.statements, registro.statements

plantas_esperadas = {
    elemento["level"] for elemento in contrato["elements"] if elemento.get("level")
}
plantas = {planta.Name: planta for planta in modelo.by_type("IfcBuildingStorey")}
assert set(plantas) == plantas_esperadas
for nivel in contrato["levels"]:
    if nivel["name"] in plantas:
        assert math.isclose(plantas[nivel["name"]].Elevation, nivel["elevation"], abs_tol=1e-9)

objetos = collect_objects(leida)
fuentes = {elemento["id"]: elemento for elemento in contrato["elements"]}
por_guid = {
    guid: fuentes[objeto["group"].ext["arquitectura_ingecad"]["source_id"]]
    for objeto, guid in zip(objetos, element_guids(leida, objetos))
}
metrado = takeoff(leida, contrato.get("project", {}).get("name", "Ensayo R48"))
comparadas = 0
comparadas_plugin = 0
for elemento in metrado["elements"]:
    entidad = modelo.by_guid(elemento["global_id"])
    fuente = por_guid[elemento["global_id"]]
    assert entidad.is_a() == elemento["ifc_class"]
    if fuente.get("level"):
        assert entidad.ContainedInStructure[0].RelatingStructure.Name == fuente["level"]
    juegos = ifcopenshell.util.element.get_psets(entidad, qtos_only=True)
    cantidades = {
        nombre: valor
        for valores in juegos.values()
        for nombre, valor in valores.items()
        if nombre != "id"
    }
    for nombre, dato in elemento["quantities"].items():
        assert nombre in cantidades, (elemento["ifc_class"], nombre)
        assert math.isclose(dato["value"], cantidades[nombre], rel_tol=1e-6, abs_tol=1e-6)
        comparadas += 1
        esperado = fuente.get("quantities", {}).get(nombre)
        if esperado is not None:
            tolerancia = 2e-5
            if nombre.endswith("Volume"):
                tolerancia = extension._float32_volume_tolerance(fuente) + 1e-6
            assert math.isclose(dato["value"], esperado, rel_tol=1e-5, abs_tol=tolerancia), (
                fuente["ifc_class"],
                nombre,
                dato["value"],
                esperado,
            )
            comparadas_plugin += 1

muros = [grupo for grupo in leida.groups if (grupo.ifc or {}).get("class") == "IfcWall"]
assert muros
muro = next(grupo for grupo in muros if grupo.ifc.get("material_layers"))
etiqueta = muro.ifc
candidato = {**etiqueta["delivery"], "layer": etiqueta["layer"], "layers": etiqueta["layers"]}
assert not layer_issues(candidato)
original = etiqueta["delivery"]
etiqueta["delivery"] = candidato
objeto = next(objeto for objeto in collect_objects(leida) if objeto["group"] is muro)
rechazos = object_issues(objeto, schema="IFC4", required=False)
assert any("IfcCovering" in rechazo["message"] for rechazo in rechazos)
rechazado = ruta.with_suffix(".rechazado.ifc")
try:
    save_ifc(leida, str(rechazado))
except ValueError as error:
    assert "IfcCovering" in str(error)
else:
    raise AssertionError(
        "El escritor publicado ya no presenta el rechazo documentado; revisar la guarda"
    )
finally:
    etiqueta["delivery"] = original
assert not rechazado.exists()
assert all(not grupo.ifc["delivery"].get("layers") for grupo in muros)

resumen = {
    "version": __version__,
    "plantas": sorted(plantas),
    "elementos": len(metrado["elements"]),
    "cantidades_ifc_takeoff": comparadas,
    "cantidades_plugin": comparadas_plugin,
    "errores_express": 0,
    "capas_forma_valida": True,
    "capas_rechazadas_por_escritor": rechazos,
    "ifc_sha256": hashlib.sha256(ruta.with_suffix(".ifc").read_bytes()).hexdigest(),
}
ruta.with_suffix(".verificacion.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2))
print(json.dumps(resumen, ensure_ascii=False))
