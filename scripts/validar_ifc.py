# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: validación independiente de un IFC con IfcOpenShell (esquema, plantas, geometría, volúmenes y contrato).
"""Valida un IFC con IfcOpenShell, que no usan ni IngeCAD ni IngeTrazo.

Uso::

    python scripts/validar_ifc.py MODELO.arqbim [--ifc SALIDA.ifc]
    python scripts/validar_ifc.py FICHERO.ifc [--contrato MODELO.arqbim]

Con un ``.arqbim`` se genera antes el IFC con el escritor oficial de IngeTrazo
(``INGETRAZO_SRC``), pasando por la escena y su IGZ como en el programa, y se
valida contra ese mismo contrato. Escribe un informe JSON en la salida estándar y
termina con código 1 si hay errores.

Comprobaciones (cada una es un error salvo las indicadas como aviso):

* esquema IFC y reglas EXPRESS;
* GlobalId únicos;
* cada elemento constructivo está en una planta (IfcBuildingStorey);
* su geometría se construye, con los huecos restados, y tiene volumen;
* el volumen geométrico coincide con NetVolume (o GrossVolume si no tiene huecos)
  de sus cantidades;
* ``Status`` de los Pset_*Common es un valor de PEnum_ElementStatus;
* con contrato: cada elemento del contrato está en el IFC con su clase, y el
  volumen geométrico es el del contrato (con la tolerancia del float32 de IngeTrazo).
  IngeTrazo da su propio GlobalId a cada objeto: al generar el IFC se guarda la
  correspondencia en ``<ifc>.correspondencia.json``, que se lee al validar un IFC;
* con contrato: la fase de reforma (``status``) llega como el ``Status`` del
  Pset_*Common (aviso si la clase no lo tiene en IngeTrazo);
* aviso: elemento sin tipo, o recinto cuyo NetVolume no es NetFloorArea × Height
  (un techo inclinado lo justifica).
"""
import argparse
import json
import math
import os
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

#: Clases que deben estar en una planta y tener geometría.
CONSTRUCTIVOS = ("IfcWall", "IfcColumn", "IfcBeam", "IfcMember", "IfcSlab", "IfcRoof", "IfcStair", "IfcRamp",
                 "IfcRailing", "IfcDoor", "IfcWindow", "IfcCovering", "IfcBuildingElementProxy", "IfcTransportElement",
                 "IfcPipeSegment", "IfcShadingDevice")
ESTADOS = {"NEW", "EXISTING", "DEMOLISH", "TEMPORARY", "OTHER", "NOTKNOWN", "UNSET"}
#: Tolerancia de volumen frente a las cantidades del propio IFC (seis decimales en STEP).
TOLERANCIA_CANTIDAD = 1e-3


def generar_ifc(contrato_ruta, ifc_ruta):
    """IFC de IngeTrazo desde el contrato: escena, IGZ, relectura y escritor oficial."""
    sys.path[:0] = [os.environ["INGETRAZO_SRC"], str(RAIZ / "arquitectura_ingetrazo")]
    import arquitectura_bim as extension
    from core.ifc_identity import stable_guid
    from core.scene import Scene
    from formats.ifc import save_ifc
    from formats.igz import load_into, save_scene

    contrato = extension.read_contract(str(contrato_ruta))
    escena = extension.build_scene(contrato, extension.survey_offset(contrato))   # como la importación real
    extension.check_scene(escena, contrato)
    igz = Path(ifc_ruta).with_suffix(".igz")
    save_scene(escena, igz)
    releida = Scene()
    load_into(releida, igz)
    extension.check_scene(releida, contrato)
    save_ifc(releida, str(ifc_ruta))
    # IngeTrazo da a cada grupo su propio GlobalId; la correspondencia con el
    # contrato pasa por el id de origen que guarda el grupo.
    por_id = {e["id"]: e["guid"] for e in contrato["elements"]}
    correspondencia = {}

    def recorrer(grupos):
        for grupo in grupos:
            origen = ((grupo.ext or {}).get("arquitectura_ingecad") or {}).get("source_id")
            if origen in por_id:
                correspondencia[por_id[origen]] = stable_guid(releida.ifc_namespace, "element", "group", grupo.uid)
            recorrer(getattr(grupo, "children", ()) or ())

    recorrer(releida.groups)
    ruta_correspondencia(ifc_ruta).write_text(json.dumps(correspondencia, indent=1), encoding="utf-8")
    return contrato, correspondencia, extension._float32_volume_tolerance


def ruta_correspondencia(ifc_ruta):
    """Fichero junto al IFC: {GlobalId del contrato: GlobalId en el IFC}."""
    return Path(ifc_ruta).with_suffix(".correspondencia.json")


def _tolerancia_contrato(elemento, tolerancia_float32):
    if tolerancia_float32 is None:
        return max(TOLERANCIA_CANTIDAD, TOLERANCIA_CANTIDAD * elemento["volume"])
    # Cota del float32 del anfitrión más el redondeo de STEP a seis decimales.
    puntos = [p for cara in elemento["faces"] for p in cara["outer"]]
    escala = max(1.0, *(abs(c) for p in puntos for c in p))
    return tolerancia_float32(elemento) * (1 + math.sqrt(3) * 0.5e-6 / (escala * 2**-23))


def _estados(valor):
    """Los valores de un Status: IfcOpenShell da una lista para un enumerado."""
    valores = valor if isinstance(valor, (list, tuple)) else [valor]
    return {str(v).upper() for v in valores}


def validar(ifc_ruta, contrato=None, correspondencia=None, tolerancia_float32=None):
    import ifcopenshell
    import ifcopenshell.geom
    import ifcopenshell.util.element as U
    import ifcopenshell.util.shape as SH
    import ifcopenshell.validate

    fichero = ifcopenshell.open(str(ifc_ruta))
    errores, avisos = [], []

    registro = ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(fichero, registro, express_rules=True)
    for mensaje in registro.statements:
        errores.append("Esquema: " + str(mensaje.get("message", mensaje))[:300])

    repetidos = [g for g, n in Counter(e.GlobalId for e in fichero.by_type("IfcRoot")).items() if n > 1]
    errores += [f"GlobalId repetido: {g}" for g in repetidos]

    ajustes = ifcopenshell.geom.settings()
    elementos = [e for clase in CONSTRUCTIVOS for e in fichero.by_type(clase, include_subtypes=False)]
    volumenes = {}
    for e in elementos:
        quien = f"{e.is_a()} {e.Name or e.GlobalId}"
        contenedor = U.get_container(e)
        if contenedor is None or not contenedor.is_a("IfcBuildingStorey"):
            errores.append(f"{quien}: no está en ninguna planta")
        if U.get_type(e) is None:
            avisos.append(f"{quien}: sin tipo")
        try:
            forma = ifcopenshell.geom.create_shape(ajustes, e)
        except RuntimeError as error:
            errores.append(f"{quien}: la geometría no se construye ({error})")
            continue
        volumen = abs(SH.get_volume(forma.geometry))
        volumenes[e.GlobalId] = volumen
        if volumen <= 0:
            errores.append(f"{quien}: sin volumen")
        conjuntos = U.get_psets(e, psets_only=True)
        cantidades = {k: v for qto in U.get_psets(e, qtos_only=True).values()
                      for k, v in qto.items() if k in ("NetVolume", "GrossVolume")}
        declarado = cantidades.get("NetVolume")
        if declarado is None and not getattr(e, "HasOpenings", ()):
            declarado = cantidades.get("GrossVolume")
        if declarado is not None and abs(volumen - declarado) > max(TOLERANCIA_CANTIDAD,
                                                                    TOLERANCIA_CANTIDAD * declarado):
            errores.append(f"{quien}: volumen {volumen:.6f} m³ y cantidades {declarado:.6f} m³")
        for nombre, propiedades in conjuntos.items():
            estado = propiedades.get("Status")
            if nombre.startswith("Pset_") and estado is not None and not _estados(estado) <= ESTADOS:
                errores.append(f"{quien}: Status {estado!r} fuera de PEnum_ElementStatus")

    for espacio in fichero.by_type("IfcSpace"):
        qto = U.get_psets(espacio, qtos_only=True).get("Qto_SpaceBaseQuantities", {})
        if all(k in qto for k in ("NetFloorArea", "Height", "NetVolume")):
            esperado = qto["NetFloorArea"] * qto["Height"]
            if abs(qto["NetVolume"] - esperado) > max(TOLERANCIA_CANTIDAD, TOLERANCIA_CANTIDAD * esperado):
                avisos.append(f"IfcSpace {espacio.Name}: NetVolume distinto de superficie × altura")

    resumen = {"archivo": Path(ifc_ruta).name, "elementos": len(elementos),
               "por_clase": dict(sorted(Counter(e.is_a() for e in elementos).items())),
               "plantas": [p.Name for p in fichero.by_type("IfcBuildingStorey")],
               "recintos": len(fichero.by_type("IfcSpace"))}
    if contrato is not None:
        por_guid = {e.GlobalId: e for e in fichero.by_type("IfcRoot")}
        diferencias = []
        fases = 0
        correspondencia = correspondencia or {}
        for elemento in contrato["elements"]:
            quien = f"{elemento['ifc_class']} {elemento.get('name') or elemento['id']}"
            guid = correspondencia.get(elemento["guid"], elemento["guid"])
            if guid not in por_guid:
                errores.append(f"{quien}: falta en el IFC (GlobalId {elemento['guid']})")
                continue
            if por_guid[guid].is_a() != elemento["ifc_class"]:
                errores.append(f"{quien}: llega como {por_guid[guid].is_a()}")
            estado = elemento.get("status")
            if estado:
                fases += 1
                escritos = set().union(*(_estados(v["Status"]) for n, v in
                                         U.get_psets(por_guid[guid], psets_only=True).items()
                                         if n.startswith("Pset_") and v.get("Status") is not None))
                if not escritos:
                    avisos.append(f"{quien}: la fase {estado} no llega a ningún Pset_*Common.Status")
                elif escritos != {estado}:
                    errores.append(f"{quien}: Status {sorted(escritos)} en el IFC y {estado} en el contrato")
            if guid in volumenes:
                diferencia = abs(volumenes[guid] - elemento["volume"])
                diferencias.append(diferencia)
                if diferencia > _tolerancia_contrato(elemento, tolerancia_float32):
                    errores.append(f"{quien}: volumen {volumenes[guid]:.6f} m³ en el IFC "
                                   f"y {elemento['volume']:.6f} m³ en el contrato")
        resumen["contrato"] = len(contrato["elements"])
        resumen["con_fase"] = fases
        resumen["maximo_error_volumen_m3"] = max(diferencias, default=0.0)
    resumen["errores"] = errores
    resumen["avisos"] = avisos
    return resumen


def main(argumentos=None):
    analizador = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analizador.add_argument("fichero", help="modelo .arqbim o fichero .ifc")
    analizador.add_argument("--ifc", help="IFC generado desde el .arqbim (por defecto, junto a él)")
    analizador.add_argument("--contrato", help="contrato .arqbim con el que comparar un .ifc")
    opciones = analizador.parse_args(argumentos)
    ruta = Path(opciones.fichero)
    tolerancia, correspondencia = None, None
    if ruta.suffix.lower() == ".arqbim":
        ifc = Path(opciones.ifc) if opciones.ifc else ruta.with_suffix(".ifc")
        contrato, correspondencia, tolerancia = generar_ifc(ruta, ifc)
    else:
        ifc = ruta
        contrato = (json.loads(Path(opciones.contrato).read_text(encoding="utf-8"))
                    if opciones.contrato else None)
        if contrato is not None and ruta_correspondencia(ifc).exists():
            correspondencia = json.loads(ruta_correspondencia(ifc).read_text(encoding="utf-8"))
    resumen = validar(ifc, contrato, correspondencia, tolerancia)
    print(json.dumps(resumen, ensure_ascii=False, indent=1))
    return 1 if resumen["errores"] else 0


if __name__ == "__main__":
    sys.exit(main())
