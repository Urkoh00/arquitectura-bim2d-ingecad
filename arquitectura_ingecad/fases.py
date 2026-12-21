# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fases de reforma (existente, a demoler, nuevo): dato del elemento,
#   capa de su representación en planta, vista por fases y estado IFC.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Fases de reforma, sin Qt.

Cada elemento BIM puede llevar en su registro la clave ``fase``:

* ``existente``: lo que hay y se conserva. Se dibuja en su capa de siempre;
* ``demoler``: lo que hay y se derriba. Su planta va a ``ARQ-FASE-DEMOLER``
  (amarillo, trazos);
* ``nuevo``: lo que se construye. Su planta va a ``ARQ-FASE-NUEVO`` (rojo).

Sin la clave el elemento no tiene fase: el dibujo de un proyecto que no es una
reforma no cambia en nada. Una carpintería sin fase propia sigue la de su muro.

Las **vistas** se apoyan solo en el estado nativo de las capas: la comparativa
enciende las dos capas de fase; el estado actual apaga lo nuevo; el reformado
apaga lo que se demuele. Con capas por nivel (``@P00``) se tratan todas las
capas de la fase.

En el contrato la fase viaja como ``status`` (PEnum_ElementStatus: EXISTING,
DEMOLISH, NEW), que IngeTrazo escribe en el ``Status`` del ``Pset_*Common``.
"""
from __future__ import annotations

FASES = ("existente", "demoler", "nuevo")
NOMBRES = {"existente": "Existente", "demoler": "A demoler", "nuevo": "Nuevo"}
ESTADO_IFC = {"existente": "EXISTING", "demoler": "DEMOLISH", "nuevo": "NEW"}
CAPAS = {"demoler": "ARQ-FASE-DEMOLER", "nuevo": "ARQ-FASE-NUEVO"}
COLORES = {"demoler": 2, "nuevo": 1}
TIPOS_LINEA = {"demoler": "DASHED", "nuevo": "Continuous"}
DESCRIPCIONES = {"demoler": "Fase de reforma: a demoler",
                 "nuevo": "Fase de reforma: obra nueva"}
# Fases que cada vista oculta.
VISTAS = {"comparativa": frozenset(), "actual": frozenset({"nuevo"}),
          "reformado": frozenset({"demoler"})}
NOMBRES_VISTA = {"comparativa": "Comparativa", "actual": "Estado actual",
                 "reformado": "Estado reformado"}
# Clases de elemento que admiten fase.
KINDS = ("wall", "opening", "column", "slab", "roof", "stair", "ramp", "elevator", "drain", "furniture")
# Capa de partida de los elementos que se dibujan con su propia entidad (el
# muro y la carpintería se dibujan con sus contornos y símbolos derivados).
CAPAS_PROPIAS = {"column": "ARQ-PILARES", "slab": "ARQ-FORJADOS", "roof": "ARQ-CUBIERTAS",
                 "stair": "ARQ-ESCALERAS", "ramp": "ARQ-RAMPAS", "elevator": "ARQ-ASCENSORES", "drain": "ARQ-SANEAMIENTO",
                 "furniture": "ARQ-MOBILIARIO"}
# Un tramo de contorno compartido por muros de fases distintas se dibuja con
# la que permanece: lo existente antes que lo nuevo, y esto antes que lo demolido.
_PRIORIDAD = ("existente", "nuevo", "demoler")


def fase(registro, *, estricta=True):
    """La fase del registro, o None si no tiene. Un valor ajeno es un error;
    con ``estricta=False`` se trata como sin fase (el dibujo de la planta no se
    detiene por un dato editado a mano: ARQVALIDAR ya lo señala)."""
    valor = (registro or {}).get("fase")
    if valor is None:
        return None
    if valor not in FASES:
        if not estricta:
            return None
        raise ValueError(f"fase {valor!r}: se admite {', '.join(FASES)}")
    return valor


def problemas(registro):
    """Para la validación de fuentes: lista vacía si la fase es válida o no hay."""
    try:
        fase(registro)
    except ValueError as exc:
        return [str(exc)]
    return []


def fase_efectiva(registro, anfitrion=None, *, estricta=True):
    """La fase propia o, en una carpintería sin ella, la de su muro."""
    propia = fase(registro, estricta=estricta)
    if propia is None and (registro or {}).get("kind") == "opening" and anfitrion:
        return fase(anfitrion, estricta=estricta)
    return propia


def fase_comun(fases_):
    """La fase de un trazo de varios elementos; None si ninguno la tiene."""
    presentes = {f for f in fases_ if f is not None}
    return next((f for f in _PRIORIDAD if f in presentes), None)


def capa(prefijo, fase_):
    """La capa de la representación: la de fase, o ``prefijo`` sin ella."""
    return CAPAS.get(fase_, prefijo)


def es_capa_de_fase(nombre, fase_):
    """¿Es ``nombre`` la capa de la fase o una de sus capas de nivel?"""
    base = CAPAS.get(fase_)
    return base is not None and (nombre == base or nombre.startswith(base + "@"))


def capa_propia(capa_actual, registro):
    """La capa de la entidad propia de un elemento con la fase de su registro.

    Conserva el sufijo de nivel (``@P00``) de ``capa_actual``. Al quitar la
    fase, la entidad vuelve a la capa de partida de su clase."""
    base, arroba, sufijo = capa_actual.partition("@")
    if any(base == nombre for nombre in CAPAS.values()):
        base = CAPAS_PROPIAS.get((registro or {}).get("kind"), base)
    destino = capa(base, fase(registro, estricta=False))
    return destino + arroba + sufijo


def capas_por_estado(nombres, vista):
    """``{capa: encendida}`` de las capas de fase presentes en ``nombres``."""
    if vista not in VISTAS:
        raise ValueError(f"vista {vista!r}: se admite {', '.join(VISTAS)}")
    resultado = {}
    for nombre in nombres:
        for fase_ in CAPAS:
            if es_capa_de_fase(nombre, fase_):
                resultado[nombre] = fase_ not in VISTAS[vista]
    return resultado


def vista_actual(estados):
    """La vista que corresponde a ``{capa: encendida}``; None si no es ninguna."""
    for vista in VISTAS:
        esperado = capas_por_estado(estados, vista)
        if esperado and esperado == {n: estados[n] for n in esperado}:
            return vista
    return None


def estado_ifc(fase_):
    return ESTADO_IFC.get(fase_)


def aplicar_al_contrato(registros, elementos):
    """Pone ``status`` en los elementos del contrato cuyo registro tiene fase.

    ``registros``: ``{id: registro}`` de las fuentes del dibujo. Un elemento
    derivado (relleno de un hueco, por ejemplo) lleva el id de su registro; el
    hueco de un muro (``<id>`` o ``<id>-hueco``) sigue a su carpintería o, si
    no tiene fase, al muro."""
    for elemento in elementos:
        # Una persiana sigue la fase de su carpintería; un pasamanos, la de su escalera; una
        # ventana de tejado o una buhardilla, la de su cubierta.
        propios = elemento.get("params") or {}
        registro = registros.get(propios.get("shading_of") or propios.get("railing_of") or propios.get("dormer_of") or elemento.get("id"))
        if registro is None:
            continue
        anfitrion = registros.get(registro.get("wall_id")) if registro.get("kind") == "opening" else None
        estado = estado_ifc(fase_efectiva(registro, anfitrion))
        if estado is not None:
            elemento["status"] = estado
        for hueco in elemento.get("openings") or ():
            fuente = registros.get(str(hueco.get("id", "")).removesuffix("-hueco"))
            estado_hueco = estado_ifc(fase_efectiva(fuente, registro)) if fuente else estado
            if estado_hueco is not None:
                hueco["status"] = estado_hueco
    return elementos


def coexisten(estado_a, estado_b):
    """¿Pueden estar a la vez dos elementos? Lo que se demuele y lo nuevo no."""
    return {estado_a, estado_b} != {"DEMOLISH", "NEW"}


def resumen(registros):
    """``{fase: cuántos}`` de los registros con fase (para la línea de órdenes)."""
    cuenta = {}
    for registro in registros:
        f = fase(registro)
        if f is not None:
            cuenta[f] = cuenta.get(f, 0) + 1
    return cuenta
