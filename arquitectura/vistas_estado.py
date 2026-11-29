# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: huella de solo lectura del modelo que entra en cada sección o alzado.
"""La vista consume las caras del contrato; su estado no modifica esas caras.

No se persiste una bandera de obsolescencia: comparar las entradas permite que
Deshacer del modelo recupere también el estado, sin un segundo historial.
"""

import hashlib
import json

from .architectural import metadata
from .geom import vistas as geometria


def contexto(dibujo, modelo=None):
    """Una lectura compartida por la auditoría o la actualización de varias vistas."""
    from .exchange import build
    from .levels import load

    fuentes = {}
    for entidad in dibujo.modelspace():
        registro = metadata(entidad) or {}
        if registro.get("kind") in ("wall", "opening", "column", "slab", "roof", "furniture"):
            fuentes[registro["id"]] = registro
    modelo = build(dibujo) if modelo is None else modelo
    return {"elementos": modelo["elements"], "fuentes": fuentes, "niveles": load(dibujo)["levels"]}


def camara(datos):
    return geometria.Camara(
        datos["p"],
        datos["q"],
        datos["lado"],
        seccion=datos["tipo"] == "seccion",
        profundidad=datos.get("profundidad"),
    )


def dentro_del_alcance(elemento, cam):
    """Intersección conservadora del sólido con los semiespacios de la cámara.

    Se incluyen elementos ocultos por otros: retirarlos podría descubrirlos.
    La selección usa las caras reales, no las coordenadas de inserción de su
    entidad ni la proximidad a la marca dibujada de la vista.
    """
    if elemento.get("ifc_class") not in geometria.CLASES:
        return False
    for cara in elemento.get("faces", []):
        exterior = cara["outer"] if isinstance(cara, dict) else cara[0]
        recortado = [cam.local(punto) for punto in exterior]
        for eje, valor, signo in cam.planos():
            recortado = geometria._recortar(recortado, eje, valor, signo)
            if not recortado:
                break
        if recortado:
            return True
    return False


def entrada(dibujo, datos, lectura=None, resultado=None):
    """Fuente canónica y dependencias actuales; un elemento nuevo también cuenta."""
    lectura = contexto(dibujo) if lectura is None else lectura
    cam = camara(datos)
    elementos = sorted(
        (elemento for elemento in lectura["elementos"] if dentro_del_alcance(elemento, cam)),
        key=lambda elemento: elemento["id"],
    )
    identificadores = {elemento["id"] for elemento in elementos}
    fuentes = [
        registro
        for ident, registro in sorted(lectura["fuentes"].items())
        if ident in identificadores
    ]
    # Las cotas de nivel impresas son también entradas de la vista. Se usa
    # exactamente la misma visibilidad que al dibujarlas, incluidos los niveles
    # sin elementos propios cuya cota aparece entre los extremos del alzado.
    if resultado is None:
        resultado = geometria.vista(elementos, cam)
    minimo, maximo = resultado["cotas"]
    hay_geometria = bool(resultado["vistos"] or resultado["cortes"])
    nombres = {elemento.get("level") for elemento in elementos}
    niveles = sorted(
        (
            nivel
            for nivel in lectura["niveles"]
            if nivel["name"] in nombres
            or not hay_geometria
            or minimo - 1e-6 <= nivel["elevation"] <= maximo + 1e-6
        ),
        key=lambda nivel: nivel["id"],
    )
    instantanea = {
        "schema": "arq.vista.entrada/v1",
        "camara": {clave: datos.get(clave) for clave in ("tipo", "p", "q", "lado", "profundidad")},
        "fuentes": fuentes,
        "elementos": [
            {"id": elemento["id"], "ifc_class": elemento["ifc_class"], "faces": elemento["faces"]}
            for elemento in elementos
        ],
        "niveles": niveles,
    }
    canonico = json.dumps(
        instantanea, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).encode("utf-8")
    niveles_ids = [nivel["id"] for nivel in niveles]
    return {
        "input_fingerprint": hashlib.sha256(canonico).hexdigest(),
        "dependency_ids": sorted(identificadores | set(niveles_ids)),
        "scope": {"element_ids": sorted(identificadores), "level_ids": niveles_ids},
    }


def estado(dibujo, datos, lectura=None):
    """Devuelve el diagnóstico sin escribir el registro ni tocar el documento."""
    try:
        actual = entrada(dibujo, datos, lectura)
    except (ValueError, KeyError, TypeError, ArithmeticError) as error:
        return {"estado": "obsoleta", "motivo": f"No se puede comprobar el modelo: {error}"}
    obsoleta = actual["input_fingerprint"] != datos.get("input_fingerprint")
    return {"estado": "obsoleta" if obsoleta else "al día", "motivo": "", **actual}


def estados(dibujo):
    """Comparte el contrato entre vistas; no calcula nada si no hay ninguna."""
    from .vistas_arq import vistas

    existentes = vistas(dibujo)
    if not existentes:
        return []
    try:
        lectura = contexto(dibujo)
    except (ValueError, KeyError, TypeError, ArithmeticError) as error:
        return [
            (
                entidad,
                datos,
                {"estado": "obsoleta", "motivo": f"No se puede comprobar el modelo: {error}"},
            )
            for entidad, datos in existentes
        ]
    return [(entidad, datos, estado(dibujo, datos, lectura)) for entidad, datos in existentes]
