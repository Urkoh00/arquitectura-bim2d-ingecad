# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: proyecta los movimientos de límites virtuales sobre sus recintos mediante la API pública.
import hashlib
import json
import logging
import math
from copy import deepcopy


def firma_geometria(grupo):
    """Huella de contenido para proteger ediciones manuales; no identifica objetos ni redondea puntos."""

    def punto(vertice):
        posicion = vertice.position
        if grupo.xform is not None:
            posicion = grupo.xform.map(posicion)
        return tuple(float(x) for x in posicion.toTuple())

    vertices = sorted(punto(v) for v in grupo.mesh.vertices)
    aristas = sorted(
        tuple(sorted((punto(e.v0), punto(e.v1)))) for e in grupo.mesh.edges
    )
    caras = sorted(
        tuple(sorted(tuple(float(x) for x in p.toTuple()) for p in f.vertices))
        for f in grupo.mesh.faces
    )
    return hashlib.sha256(
        json.dumps([vertices, aristas, caras], allow_nan=False).encode()
    ).hexdigest()


def _cadena(grupo):
    vecinos = {}
    vertices = {}
    for arista in grupo.mesh.edges:
        a, b = id(arista.v0), id(arista.v1)
        vertices[a], vertices[b] = arista.v0, arista.v1
        vecinos.setdefault(a, []).append(b)
        vecinos.setdefault(b, []).append(a)
    extremos = [v for v in vecinos if len(vecinos[v]) == 1]
    if len(extremos) != 2 or any(len(v) > 2 for v in vecinos.values()):
        raise ValueError("La partición debe ser una cadena abierta sin ramificaciones")
    orden = {id(v): i for i, v in enumerate(grupo.mesh.vertices)}
    actual = min(extremos, key=orden.get)
    anterior = None
    resultado = []
    while actual is not None:
        posicion = vertices[actual].position
        if grupo.xform is not None:
            posicion = grupo.xform.map(posicion)
        resultado.append(tuple(float(v) for v in posicion.toTuple()))
        siguientes = [v for v in vecinos[actual] if v != anterior]
        anterior, actual = actual, siguientes[0] if siguientes else None
        if len(resultado) > len(vertices):
            raise ValueError("La partición contiene un ciclo")
    if len(resultado) != len(vertices):
        raise ValueError("La partición contiene tramos desconectados")
    return resultado


def _coincide(puntos, registro, offset, tolerancia_soldadura):
    from PySide6.QtGui import QVector3D

    if len(puntos) != len(registro["points"]):
        return False
    esperados = [
        QVector3D(
            p[0] - offset[0], p[1] - offset[1], registro["base"] - offset[2]
        ).toTuple()
        for p in registro["points"]
    ]
    # La representación nativa es float32. La tolerancia se mide en las
    # coordenadas locales, nunca sobre las grandes coordenadas topográficas.
    tolerancia = max(
        tolerancia_soldadura,
        4 * 2**-23 * max(1.0, *(abs(x) for p in esperados for x in p)),
    )
    return any(
        all(math.dist(a, b) <= tolerancia for a, b in zip(puntos, orden))
        for orden in (esperados, list(reversed(esperados)))
    )


def _registro(grupo, vigente, original, offset, tolerancia):
    puntos = _cadena(grupo)
    if any(not all(math.isfinite(x) for x in p) for p in puntos):
        raise ValueError("La partición contiene coordenadas no finitas")
    for referencia in (original, vigente):
        if referencia is not None and _coincide(puntos, referencia, offset, tolerancia):
            return deepcopy(referencia)
    if max(p[2] for p in puntos) - min(p[2] for p in puntos) > 1e-6:
        raise ValueError("La partición virtual debe permanecer horizontal")
    return {
        **deepcopy(vigente),
        "points": [[p[0] + offset[0], p[1] + offset[1]] for p in puntos],
        "base": puntos[0][2] + offset[2],
    }


def actualizar(app, api, reserva=None):
    """Derivación de la edición nativa: no añade otro paso al historial.

    IngeTrazo llama a esta función en cada cambio del documento
    (``on_document_changed``: una edición, un Deshacer, un Rehacer). Los recintos
    virtuales, su marca de pendiente y su error se recalculan siempre a partir
    del estado nativo, que sí está en el historial. Por eso se escriben fuera de
    ``History``: un comando aquí crearía un paso nuevo en cada Deshacer y
    vaciaría el Rehacer. Deshacer la edición nativa deshace también esto, porque
    el recálculo siguiente parte del estado anterior.
    """
    escena = app.scene
    lectura = api.leer(app)
    datos = None                    # la copia solo se pide si hay algo que escribir
    if reserva is None:
        reserva = {}
    offset = tuple(lectura.get("survey_offset") or (0, 0, 0))
    aplicados = []
    for clave, modelo in lectura.get("models", {}).items():
        raices = [
            g
            for g in escena.groups
            if ((g.ext or {}).get("arquitectura_import") or {}).get("model_key")
            == clave
        ]
        if len(raices) != 1:
            continue
        raiz = raices[0]
        edicion = modelo.get("editing")
        if not edicion:
            continue
        contrato = edicion["contract"]
        vigentes = {p["id"]: p for p in modelo.get("virtual_partitions", [])}
        origen = {
            p["id"]: p
            for p in modelo.get(
                "virtual_partitions_origen", contrato.get("virtual_partitions", [])
            )
        }
        grupos = list(api.recorrer(raiz.children or []))
        ayudas = [
            g
            for g in grupos
            if ((g.ext or {}).get("arquitectura_ingecad") or {}).get("kind")
            == "virtual_partition"
        ]
        try:
            nuevos = []
            vistos = set()
            for grupo in ayudas:
                identidad = grupo.ext["arquitectura_ingecad"]["source_id"]
                if identidad in vistos or identidad not in vigentes:
                    raise ValueError(
                        "Partición virtual duplicada o sin procedencia; revise la copia"
                    )
                vistos.add(identidad)
                nuevos.append(
                    _registro(
                        grupo,
                        vigentes[identidad],
                        origen.get(identidad),
                        offset,
                        api.tolerancia,
                    )
                )
            if nuevos == modelo.get("virtual_partitions", []) and not modelo.get(
                "virtual_partitions_error"
            ):
                continue
            datos = datos if datos is not None else app.document_data({})
            modelo = datos["models"][clave]
            edicion = modelo["editing"]
            contrato = edicion["contract"]
            if edicion.get("pending"):
                raise ValueError(
                    "Hay cambios de Arquitectura pendientes; resuélvalos antes de mover el límite"
                )
            for grupo in grupos:
                info = (grupo.ext or {}).get("arquitectura_ingecad") or {}
                if (
                    info.get("kind") != "virtual_partition"
                    and info.get("virtual_geometry")
                    and firma_geometria(grupo) != info["virtual_geometry"]
                ):
                    raise ValueError(
                        "Un elemento dependiente se editó manualmente; revise el modelo antes de recalcular"
                    )
            calculado = api.recalcular(contrato, edicion["current"], nuevos)
            elementos = {e["id"]: e for e in calculado["elements"]}
            anteriores = {e["id"]: e for e in contrato["elements"]}
            modificados = {
                identidad: elemento
                for identidad, elemento in elementos.items()
                if (
                    elemento["ifc_class"] == "IfcSpace"
                    or elemento.get("psets", {}).get("ARQ_IngeCAD", {}).get("Recinto")
                )
                and elemento != anteriores.get(identidad)
            }
            # Solo se construyen las mallas derivadas que han cambiado. Los
            # muros, la carpintería y los recintos de otra planta conservan sus mallas.
            preparados = api.build_scene(
                {**calculado, "elements": list(modificados.values())}, offset=offset
            )
            plan = api.escena.preparar(
                escena,
                raiz,
                grupos,
                anteriores,
                elementos,
                preparados,
                ayudas,
                nuevos,
                reserva,
                api.digest,
            )
            actualizado = {
                **modelo,
                **api.definition(calculado, modelo.get("source", "")),
            }
            actualizado["virtual_partitions_origen"] = deepcopy(list(origen.values()))
            actualizado["editing"] = {**deepcopy(edicion), "contract": calculado}
            actualizado.pop("virtual_partitions_error", None)
            api.escena.aplicar(escena, plan, reserva)
            datos["models"][clave] = actualizado
            aplicados.append(clave)
        except (ValueError, KeyError, TypeError, RuntimeError) as error:
            mensaje = str(error)
            if modelo.get("virtual_partitions_error") == mensaje:
                continue
            datos = datos if datos is not None else app.document_data({})
            datos["models"][clave]["virtual_partitions_error"] = mensaje
            for grupo in ayudas:
                grupo.ext["arquitectura_virtual_pending"] = True
            logging.getLogger(__name__).warning("Recintos de %s: %s", clave, mensaje)
            app.window.statusBar().showMessage("Recintos pendientes: " + mensaje, 15000)
            aplicados.append(clave)
    if aplicados:
        escena.plugin_data["arquitectura_ingecad"] = datos
        escena.version += 1
    return aplicados


def instalar(app, api):
    if getattr(app, "_arquitectura_virtuales_instalado", False):
        return
    app._arquitectura_virtuales_instalado = True
    ocupado = [False]
    reservas = {}

    def refrescar():
        if ocupado[0]:
            return
        ocupado[0] = True
        try:
            reserva = reservas.setdefault(app.scene.document_id, {})
            if actualizar(app, api, reserva):
                app.viewport.notify_scene_changed()
        finally:
            ocupado[0] = False

    app.on_document_changed(refrescar)
    app.on_document_closed(lambda escena: reservas.pop(escena.document_id, None))
    refrescar()
