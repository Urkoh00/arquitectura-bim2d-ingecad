# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: contrasta cantidades del contrato con el metrado nativo sin corregir ni mutar el modelo.
import csv
import math
from collections import Counter
from datetime import datetime, timezone
from itertools import chain
from pathlib import Path
from tempfile import TemporaryDirectory

UNIDADES = {
    **dict.fromkeys(
        (
            "Length",
            "Width",
            "Depth",
            "Height",
            "Perimeter",
            "GrossPerimeter",
            "NetPerimeter",
            "FinishCeilingHeight",
            "Diameter",
            "OuterDiameter",
        ),
        "m",
    ),
    **dict.fromkeys(
        (
            "Area",
            "GrossArea",
            "NetArea",
            "GrossFloorArea",
            "NetFloorArea",
            "GrossSurfaceArea",
            "NetSurfaceArea",
            "GrossSideArea",
            "NetSideArea",
            "CrossSectionArea",
            "GrossFootprintArea",
            "NetFootprintArea",
        ),
        "m2",
    ),
    **dict.fromkeys(("Volume", "GrossVolume", "NetVolume"), "m3"),
    **dict.fromkeys(("Weight", "GrossWeight", "NetWeight"), "kg"),
    "Count": "und",
}
COLUMNAS = (
    "modelo",
    "source_id",
    "global_id",
    "nombre",
    "planta",
    "clase",
    "cantidad",
    "unidad",
    "referencia",
    "nativo",
    "diferencia",
    "tolerancia",
    "estado",
    "detalle",
)


def _numero(valor):
    return type(valor) in (int, float) and math.isfinite(valor) and valor >= 0


def comparar_cantidades(referencia, nativas, tolerancia_volumen=0.0):
    """Las unidades de referencia son las de los campos QTO conocidos en metros.

    Ausencia y unidad desconocida no equivalen a cero. La tolerancia se publica
    con el resultado; no se redondean datos para decidir si coinciden.
    """
    salida = []
    for nombre, esperado in sorted(referencia.items()):
        medida = nativas.get(nombre) or {}
        real = medida.get("value")
        unidad = UNIDADES.get(nombre)
        fila = {
            "cantidad": nombre,
            "unidad": unidad,
            "referencia": esperado if _numero(esperado) else None,
            "nativo": real if _numero(real) else None,
            "diferencia": None,
            "tolerancia": None,
            "estado": "coincide",
            "detalle": "",
        }
        if not _numero(esperado):
            fila["estado"] = "referencia_no_valida"
        elif unidad is None:
            fila["estado"] = "cantidad_no_comparable"
        elif not _numero(real):
            fila["estado"] = "sin_medida_nativa"
        elif unidad != medida.get("unit"):
            fila["estado"] = "unidad_distinta"
            fila["detalle"] = "Unidad nativa: " + str(medida.get("unit"))
        else:
            tolerancia = 0 if unidad == "und" else max(1e-5, abs(esperado) * 1e-5)
            if unidad == "m3":
                tolerancia = max(tolerancia, tolerancia_volumen)
            fila["diferencia"] = real - esperado
            fila["tolerancia"] = tolerancia
            if abs(fila["diferencia"]) > tolerancia:
                fila["estado"] = "diferente"
        salida.append(fila)
    return salida


def _propietarios(scene, modelos):
    salida = {}
    inicial = next(iter(modelos)) if len(modelos) == 1 else ""

    def recorrer(grupo, modelo):
        marca = (getattr(grupo, "ext", None) or {}).get("arquitectura_import") or {}
        modelo = marca.get("model_key", modelo)
        salida[id(grupo)] = modelo
        for hijo in getattr(grupo, "children", None) or ():
            recorrer(hijo, modelo)

    for grupo in scene.groups:
        recorrer(grupo, inicial)
    return salida


def _tolerancia_volumen(objeto):
    """Cota superficie × resolución float32, como en la comprobación del importador.

    Se usan las caras en su posición actual para contemplar las transformaciones
    del anfitrión. No se sustituye un volumen ni se oculta el margen utilizado.
    """
    from core.bim import object_faces

    superficie = 0.0
    coordenada = 1.0
    for cara in object_faces(objeto):
        for a, b, c in cara.triangulate():
            puntos = [(float(p.x()), float(p.y()), float(p.z())) for p in (a, b, c)]
            coordenada = max(coordenada, *(abs(v) for p in puntos for v in p))
            u = [puntos[1][i] - puntos[0][i] for i in range(3)]
            v = [puntos[2][i] - puntos[0][i] for i in range(3)]
            cruz = (
                u[1] * v[2] - u[2] * v[1],
                u[2] * v[0] - u[0] * v[2],
                u[0] * v[1] - u[1] * v[0],
            )
            superficie += math.sqrt(math.fsum(k * k for k in cruz)) / 2
    return 2 * superficie * coordenada * 2**-23


def revisar(scene, documento=""):
    """Una lectura de los mismos objetos, cantidades y GlobalIds del escritor IFC."""
    from core.bim import collect_objects, object_faces
    from core.ifc_identity import element_guids
    from core.takeoff import takeoff
    from core.version import __version__

    objetos = [o for o in collect_objects(scene) if object_faces(o)]
    nativo = takeoff(scene, documento, objects=objetos)
    por_guid = dict(zip(element_guids(scene, objetos), objetos))
    modelos = ((scene.plugin_data or {}).get("arquitectura_ingecad") or {}).get("models") or {}
    propietarios = _propietarios(scene, modelos)
    filas = []
    incidencias = []
    presentes = Counter()
    for elemento in nativo["elements"]:
        objeto = por_guid[elemento["global_id"]]
        grupo = objeto.get("group")
        datos = (getattr(grupo, "ext", None) or {}).get("arquitectura_ingecad") or {}
        if not datos.get("source_id"):
            continue
        clave = propietarios.get(id(grupo), "")
        identidad = datos["source_id"]
        presentes[clave, identidad] += 1
        comun = {
            "modelo": clave,
            "source_id": identidad,
            "global_id": elemento["global_id"],
            "nombre": elemento["name"],
            "planta": datos.get("level", ""),
            "clase": elemento["ifc_class"],
        }
        referencias = datos.get("quantities") or {}
        comparadas = comparar_cantidades(referencias, elemento["quantities"])
        # Solo se recorre otra vez la malla cuando el margen básico de volumen
        # no basta; revisar cientos de objetos no debe repetir todos sus cálculos.
        if any(f["estado"] == "diferente" and f["unidad"] == "m3" for f in comparadas):
            comparadas = comparar_cantidades(
                referencias, elemento["quantities"], _tolerancia_volumen(objeto)
            )
        if not comparadas:
            comparadas = [
                {
                    "cantidad": "",
                    "unidad": None,
                    "referencia": None,
                    "nativo": None,
                    "diferencia": None,
                    "tolerancia": None,
                    "estado": "sin_referencia",
                    "detalle": "El contrato no declara cantidades comparables",
                }
            ]
        filas.extend({**comun, **f} for f in comparadas)
        etiqueta = getattr(grupo, "ifc", None) or {}
        if etiqueta.get("layer_warning"):
            incidencias.append(
                {
                    **comun,
                    "estado": "capas_pendientes",
                    "detalle": etiqueta["layer_warning"],
                }
            )
        if (getattr(grupo, "ext", None) or {}).get("arquitectura_pending"):
            incidencias.append(
                {
                    **comun,
                    "estado": "sincronizacion_pendiente",
                    "detalle": "Hay una propuesta pendiente de reconstruir en IngeCAD",
                }
            )
        if datos.get("ifc_class") != elemento["ifc_class"]:
            incidencias.append(
                {
                    **comun,
                    "estado": "clase_distinta",
                    "detalle": "Clase declarada: " + str(datos.get("ifc_class")),
                }
            )
    try:
        from ._arqbim_sync import movidos
    except ImportError:          # cargado suelto, sin paquete
        from _arqbim_sync import movidos

    for raiz in scene.groups:
        clave = propietarios.get(id(raiz), "")
        if not ((raiz.ext or {}).get("arquitectura_import") or {}).get("model_key"):
            continue
        for grupo in movidos(raiz):
            incidencias.append(
                {
                    "modelo": clave,
                    "source_id": grupo.ext["arquitectura_ingecad"]["source_id"],
                    "nombre": grupo.name,
                    "estado": "movido_o_editado",
                    "detalle": f"{grupo.name}: movido o editado en IngeTrazo; no coincide con IngeCAD. "
                    "Al reimportar vuelve a su sitio",
                }
            )
    for (clave, identidad), cantidad in presentes.items():
        if cantidad > 1:
            incidencias.append(
                {
                    "modelo": clave,
                    "source_id": identidad,
                    "estado": "varias_instancias",
                    "detalle": f"{cantidad} instancias conservan esta referencia de origen",
                }
            )
    for clave, modelo in modelos.items():
        contrato = (modelo.get("editing") or {}).get("contract") or modelo
        for dato in contrato.get("elements", []):
            if presentes[clave, dato["id"]]:
                continue
            fila = {
                "modelo": clave,
                "source_id": dato["id"],
                "global_id": "",
                "nombre": dato.get("name", ""),
                "planta": dato.get("level", ""),
                "clase": dato.get("ifc_class", ""),
                "cantidad": "",
                "unidad": None,
                "referencia": None,
                "nativo": None,
                "diferencia": None,
                "tolerancia": None,
                "estado": "objeto_ausente",
                "detalle": "La referencia no tiene un objeto BIM medible",
            }
            filas.append(fila)
    return {
        "schema": "arq.comparacion-metrado/v1",
        "fecha": datetime.now(timezone.utc).isoformat(),
        "version_ingetrazo": __version__,
        "documento": documento,
        "objetos_nativos": len(nativo["elements"]),
        "objetos_arquitectura": sum(presentes.values()),
        "filas": filas,
        "incidencias": incidencias,
        "resumen": dict(Counter(f["estado"] for f in filas)),
    }


def seleccionar(scene, global_ids):
    """Selecciona con los identificadores del IFC; nunca por nombre o coordenadas."""
    from core.takeoff import find_objects

    objetos, ausentes = find_objects(scene, global_ids)
    scene.select(
        [o["group"] for o in objetos if o.get("group") is not None], mode="replace"
    )
    return ausentes


def guardar_csv(informe, ruta):
    """El CSV conserva los dos valores: no se vende el nativo como corrección del contrato."""
    destino = Path(ruta)
    # Un error no debe truncar un CSV anterior que el usuario ya estaba usando.
    with TemporaryDirectory(prefix="arq_csv_", dir=destino.parent) as carpeta:
        temporal = Path(carpeta) / destino.name
        with temporal.open("w", encoding="utf-8-sig", newline="") as archivo:
            escritor = csv.DictWriter(
                archivo, fieldnames=COLUMNAS, extrasaction="ignore"
            )
            escritor.writeheader()
            # También se exportan los avisos: una cantidad puede coincidir
            # aunque haya una copia adicional o una sincronización pendiente.
            for fila in chain(informe["filas"], informe.get("incidencias", ())):
                datos = {}
                for clave in COLUMNAS:
                    valor = fila.get(clave)
                    if isinstance(valor, str) and valor.startswith(
                        ("=", "+", "-", "@", "\t", "\r")
                    ):
                        valor = "'" + valor
                    datos[clave] = "" if valor is None else valor
                escritor.writerow(datos)
        temporal.replace(destino)
