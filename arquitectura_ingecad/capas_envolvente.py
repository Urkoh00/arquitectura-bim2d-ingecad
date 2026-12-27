# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: coloca capas desde el exterior físico y clasifica el aislamiento por el catálogo.
"""Reglas constructivas puras, compartibles con la extensión de IngeTrazo."""
import math

from .geom.soldadura import TOLERANCIA
from .wall_categories import category


ORDENES = ("cara-dibujada", "exterior-interior")
CARAS = ("auto", "izquierda", "derecha")
CLASES_MATERIAL = ("aislante", "fabrica", "hoja", "revestimiento", "trasdosado", "camara")
ENVOLVENTES = ("fachada", "medianera", "sotano")


def datos_de_colocacion(registro):
    """Solo los controles de origen; no copia resultados calculados ni identidades."""
    return {campo: registro[campo] for campo in ('orden_capas', 'cara_exterior') if campo in registro}


def validar_orden_y_cara(registro):
    """Validación común de las fichas, la creación y el intercambio editable."""
    if registro.get('cara_exterior', 'auto') not in CARAS:
        raise ValueError('Cara exterior: auto, izquierda o derecha')
    if 'orden_capas' in registro and registro['orden_capas'] not in ORDENES:
        raise ValueError('Orden de capas no válido')


def lado_exterior(registro, lados):
    """La anulación explícita prevalece; auto conserva lo indeterminado."""
    cara = registro.get("cara_exterior", "auto")
    if cara not in CARAS:
        raise ValueError("Cara exterior: auto, izquierda o derecha")
    if cara != "auto":
        return cara
    return lados.get(registro["id"])


def colocar(registro, muro, lados):
    """Bandas físicas de material o None si no deben reinterpretarse sus capas."""
    capas = registro.get("layers") or []
    if not capas:
        return None, []
    orden = registro.get("orden_capas")
    if orden is None:
        if category(registro) in ENVOLVENTES:
            tipo = registro.get("type_name") or "Sin nombre"
            return None, [f"Tipo «{tipo}»: revise el orden de capas; conserva el significado anterior"]
        return None, []
    if orden not in ORDENES:
        raise ValueError("Orden de capas no válido")
    if orden == "cara-dibujada":
        return None, []
    lado = lado_exterior(registro, lados)
    if lado not in ("izquierda", "derecha"):
        return None, [f"Muro {registro['id']}: cara exterior indeterminada; indique izquierda o derecha"]
    total = math.fsum(float(espesor) for espesor, _material in capas)
    if abs(total - muro.thickness) > TOLERANCIA:
        return None, [f"Muro {registro['id']}: las capas no suman su espesor"]
    posicion = muro.hi if lado == "izquierda" else muro.lo
    sentido = -1 if lado == "izquierda" else 1
    resultado = []
    for espesor, material in capas:
        siguiente = posicion + sentido * float(espesor)
        resultado.append({"min": min(posicion, siguiente), "max": max(posicion, siguiente),
                          "material": material, "espesor": float(espesor)})
        posicion = siguiente
    return resultado, []


def aislamiento(capas, catalogo):
    """Posición, material y espesor según clases explícitas, nunca según nombres."""
    if not capas:
        return None, ["muro en contacto sin capas: no se deduce aislamiento automático"]
    materiales = {nombre.strip().casefold(): datos for nombre, datos
                  in catalogo.get("materiales", {}).items()}
    clases = []
    avisos = []
    for espesor, material in capas:
        if isinstance(espesor, bool) or not math.isfinite(float(espesor)) or float(espesor) <= 0:
            return None, ["espesor de capa no válido"]
        clase = materiales.get(str(material).strip().casefold(), {}).get("clase_constructiva")
        if clase not in CLASES_MATERIAL:
            avisos.append(f"Material «{material}» sin clasificación constructiva: no se resuelve")
        clases.append(clase)
    if avisos:
        return None, avisos
    aislantes = [indice for indice, clase in enumerate(clases) if clase == "aislante"]
    if not aislantes:
        return None, []
    if len(aislantes) != 1:
        return None, ["varias capas aislantes: seleccione el aislamiento del pilar"]
    indice = aislantes[0]
    fuera = clases[:indice]
    dentro = clases[indice + 1:]
    hoja_fuera = any(clase in ("fabrica", "hoja") for clase in fuera)
    hoja_dentro = any(clase in ("fabrica", "hoja") for clase in dentro)
    if hoja_fuera and hoja_dentro:
        posicion = "camara"
    elif not hoja_fuera and hoja_dentro and all(clase == "revestimiento" for clase in fuera):
        posicion = "exterior"
    elif hoja_fuera and not hoja_dentro and all(clase in ("revestimiento", "trasdosado") for clase in dentro):
        posicion = "interior"
    else:
        return None, ["posición del aislamiento indeterminada entre las hojas y los acabados"]
    espesor, material = capas[indice]
    return {"posicion": posicion, "espesor": float(espesor), "material": str(material)}, []

def lados_del_modelo(resultado, recintos=()):
    """Resuelve por franjas de altura, sin escribir metadatos en el dibujo."""
    from .geom import spaces as espacios
    from .space_envelope import outline

    regiones = []
    for _identificador, registro, entidad in recintos:
        # Un valor desconocido no demuestra que el espacio sea exterior.
        if registro.get('enclosure') not in ('exterior_cubierto', 'exterior_descubierto'):
            continue
        region, _motivo = outline(registro, resultado, entidad)
        if region is not None:
            base = float(registro.get('base', 0))
            cima = base + float(registro['height'])
            regiones.append((base, cima, region))
    franjas = getattr(resultado, 'vertical_networks', None)
    if franjas is None:
        franjas = [((-math.inf, math.inf), resultado)]
    candidatos = {}
    for (base, cima), parcial in franjas:
        exteriores = [region for inferior, superior, region in regiones
                      if inferior < cima - TOLERANCIA and superior > base + TOLERANCIA]
        lados = espacios.external_walls(parcial, exteriores=exteriores, con_lados=True)
        for identificador, lado in lados.items():
            candidatos.setdefault(identificador, set()).add(lado)
    # Un mismo muro puede exponer lados distintos en plantas diferentes.
    # La colocación única solo es válida si las franjas son coherentes.
    return {identificador: next(iter(opciones)) if len(opciones) == 1 else None
            for identificador, opciones in candidatos.items()}


# --- Cara exterior: resolución con motivo (v1.49.02) --------------------------

#: Distancia de las sondas a cada cara del muro (m): dentro de un recinto
#: contiguo y fuera del grueso de cualquier revestimiento razonable.
SONDA_RECINTO = 0.05
#: Posiciones relativas a lo largo del muro donde se sondean sus dos caras.
ESTACIONES = (0.25, 0.5, 0.75)

METODOS = {"explicita": "fijada en el muro", "geometria": "por la geometría (cara expuesta)",
           "recintos": "por los recintos contiguos"}


def es_de_envolvente(registro):
    """Muro cuya cara exterior importa: categoría de envolvente o capas ordenadas
    desde el exterior."""
    return (category(registro) in ENVOLVENTES
            or (bool(registro.get("layers")) and registro.get("orden_capas") == "exterior-interior"))


def _regiones(recintos, resultado, exteriores):
    from .space_envelope import outline

    salida = []
    for _identificador, registro, entidad in recintos:
        es_exterior = registro.get('enclosure') in ('exterior_cubierto', 'exterior_descubierto')
        if es_exterior != exteriores:
            continue
        try:
            region, _motivo = outline(registro, resultado, entidad)
        except ValueError:
            continue
        if region is not None:
            base = float(registro.get('base', 0))
            salida.append((base, base + float(registro['height']), region))
    return salida


def _en_region(punto, region):
    from .geom.spaces import punto_interior as _inside

    return _inside(punto, region['outer']) and not any(
        _inside(punto, isla) for isla in region.get('holes', ()))


def _lado_por_recintos(muro, interiores):
    """'izquierda'/'derecha' (la cara exterior) si solo una cara da a un recinto
    interior; si no, (None, motivo)."""
    caras = {}
    for lado, desplazamiento in (("izquierda", muro.hi + SONDA_RECINTO),
                                 ("derecha", muro.lo - SONDA_RECINTO)):
        caras[lado] = any(_en_region(muro.point(muro.length * f, desplazamiento), region)
                          for f in ESTACIONES for region in interiores)
    if caras["izquierda"] and not caras["derecha"]:
        return "derecha", ""
    if caras["derecha"] and not caras["izquierda"]:
        return "izquierda", ""
    if caras["izquierda"]:
        return None, "las dos caras dan a recintos interiores (¿es una partición?)"
    return None, "ninguna cara da al exterior ni a un recinto interior"


def _solapa(inferior, superior, base, cima):
    return inferior < cima - TOLERANCIA and superior > base + TOLERANCIA


def diagnostico_lados(resultado, recintos, registros):
    """{id: {'lado', 'metodo', 'motivo'}} de cada muro de envolvente.

    Orden de decisión: valor fijado en el muro; cara expuesta al exterior (la
    misma regla que ``lados_del_modelo``); recintos contiguos (solo una cara
    da a un recinto interior: la otra es la exterior, p. ej. una medianera).
    Se resuelve por franjas de altura; si las franjas no coinciden o alguna no
    decide, el muro queda sin resolver con el motivo. Nunca escribe en el dibujo."""
    from .geom import spaces as espacios

    objetivo = {identificador: registro for identificador, registro in registros
                if es_de_envolvente(registro)}
    salida = {}
    for identificador, registro in objetivo.items():
        cara = registro.get("cara_exterior", "auto")
        if cara in ("izquierda", "derecha"):
            salida[identificador] = {"lado": cara, "metodo": "explicita", "motivo": ""}
    pendientes = set(objetivo) - set(salida)
    if not pendientes:
        return salida
    exteriores = _regiones(recintos, resultado, True)
    interiores = _regiones(recintos, resultado, False)
    franjas = getattr(resultado, 'vertical_networks', None)
    if franjas is None:
        franjas = [((-math.inf, math.inf), resultado)]
    opciones = {identificador: [] for identificador in pendientes}
    for (base, cima), parcial in franjas:
        lados = espacios.external_walls(
            parcial, exteriores=[r for i, s, r in exteriores if _solapa(i, s, base, cima)],
            con_lados=True)
        cercanos = [r for i, s, r in interiores if _solapa(i, s, base, cima)]
        especificaciones = getattr(parcial, 'specs', {})
        for identificador in pendientes:
            muro = especificaciones.get(identificador)
            if muro is None:
                continue
            lado = lados.get(identificador)
            if lado is not None:
                opciones[identificador].append((lado, "geometria", ""))
                continue
            por_recintos, motivo = _lado_por_recintos(muro, cercanos)
            if por_recintos is not None:
                opciones[identificador].append((por_recintos, "recintos", ""))
            elif identificador in lados:
                opciones[identificador].append((None, None, "las dos caras están expuestas al exterior"))
            else:
                opciones[identificador].append((None, None, motivo))
    for identificador in pendientes:
        lista = opciones[identificador]
        fallo = next((motivo for lado, _m, motivo in lista if lado is None), None)
        distintos = {lado for lado, _m, _x in lista if lado is not None}
        if not lista:
            salida[identificador] = {"lado": None, "metodo": None, "motivo": "el muro no se ha podido analizar"}
        elif fallo is not None:
            salida[identificador] = {"lado": None, "metodo": None, "motivo": fallo}
        elif len(distintos) > 1:
            salida[identificador] = {"lado": None, "metodo": None,
                                     "motivo": "la cara exterior cambia según la planta"}
        else:
            metodo = "geometria" if all(m == "geometria" for _l, m, _x in lista) else "recintos"
            salida[identificador] = {"lado": distintos.pop(), "metodo": metodo, "motivo": ""}
    return salida


def lados_para_capas(resultado, recintos, registros, diagnostico=None):
    """Lados de ``lados_del_modelo`` completados con los recintos contiguos de los
    muros de envolvente. Sirve para colocar capas y orientar huecos; el carácter
    exterior del muro (IsExternal) sigue saliendo solo de ``lados_del_modelo``."""
    lados = dict(lados_del_modelo(resultado, recintos))
    if diagnostico is None:
        diagnostico = diagnostico_lados(resultado, recintos, registros)
    for identificador, fila in diagnostico.items():
        if fila["metodo"] in ("geometria", "recintos") and lados.get(identificador) is None:
            lados[identificador] = fila["lado"]
    return lados
