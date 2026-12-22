# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: dibuja en el documento las salidas de representación de la cubierta
#   (curvas de nivel, flechas de pendiente con %, cotas de cumbrera, nombres de
#   faldón y cuadro de superficies) como entidades derivadas y etiquetadas, al
#   estilo del LISP. Solo actúa cuando el modelo las tiene activadas; así no
#   cambia el dibujo de las cubiertas que no las piden.

import math

from . import cubiertas as C
from . import cubiertas_representacion as R
from .architectural import _xdata

CURVA = "roof_level_curve"
FLECHA = "roof_slope_arrow"
COTA = "roof_ridge_level"
NOMBRE = "roof_facet_name"
CUADRO = "roof_area_schedule"
TEJAS = "roof_tiles"
DERIVADOS = (CURVA, FLECHA, COTA, NOMBRE, CUADRO, TEJAS)
#: Cómo se ven las tejas en planta: nada, líneas en el sentido de la pendiente o la trama de tejas.
ACABADOS = {"ninguna": "Sin representación de tejas", "rayado": "Rayado en el sentido de la pendiente",
            "tejas": "Trama de tejas"}
RAYADO = 0.20                  # m entre las líneas del rayado
TRAMA = "AR-RSHKE"             # trama de tejas de ezdxf (en mm): filas de 0,30 m con ESCALA_TRAMA
ESCALA_TRAMA = 0.001

CAPAS = {
    CURVA: ("ARQ-CUB-NIVEL", 8),
    FLECHA: ("ARQ-CUB-PENDIENTE", 4),
    COTA: ("ARQ-CUB-COTA", 1),
    NOMBRE: ("ARQ-CUB-NOMBRE", 3),
    CUADRO: ("ARQ-CUB-CUADRO", 7),
    TEJAS: ("ARQ-CUB-TEJAS", 8),
}


def opciones_por_defecto():
    """Opciones de representación. Nace **desactivada**: el diálogo la enciende.
    La unidad de pendiente por defecto es el porcentaje (como el LISP)."""
    return {
        "enabled": False,
        "equidistancia": 0.20,
        "curvas": True,
        "flechas": True,
        "cotas": True,
        "nombres": True,
        "cuadro": False,
        "pluviales": True,
        "cuadro_insert": None,      # punto local [x, y] donde situar el cuadro
        "pendiente_unidad": "%",
        "tejas": "ninguna",
        "rotulo_material": False,   # el material delante de la pendiente: «TEJA CERÁMICA · 30 %»
    }


def capas_activas(modelo):
    """Capas de las salidas solicitadas, para crearlas dentro del diario de la cubierta."""
    opciones = modelo.get("representation") or {}
    if not opciones.get("enabled"):
        return []
    salidas = (("curvas", CURVA), ("flechas", FLECHA), ("cotas", COTA),
               ("nombres", NOMBRE), ("cuadro", CUADRO))
    capas = [CAPAS[tipo] for clave, tipo in salidas
             if opciones.get(clave, clave != "cuadro")
             and (clave != "cuadro" or opciones.get("cuadro_insert") is not None)]
    if opciones.get("tejas", "ninguna") != "ninguna":
        capas.append(CAPAS[TEJAS])
    return capas


def rayado(anillo, direccion, paso=RAYADO):
    """Segmentos paralelos a ``direccion`` cada ``paso`` m, recortados al polígono ``anillo``
    (aunque no sea convexo): pares de cortes ordenados a lo largo de cada línea."""
    largo = math.hypot(*direccion)
    if largo <= 0:
        return []
    u = (direccion[0] / largo, direccion[1] / largo)
    n = (-u[1], u[0])
    offs = [p[0] * n[0] + p[1] * n[1] for p in anillo]
    salida = []
    k = math.floor(min(offs) / paso) + 1
    while k * paso < max(offs):
        c = k * paso
        cortes = []
        for a, b in zip(anillo, anillo[1:] + anillo[:1]):
            oa, ob = a[0] * n[0] + a[1] * n[1], b[0] * n[0] + b[1] * n[1]
            # semiabierto: un vértice justo en la línea cuenta una sola vez
            if (oa <= c < ob) or (ob <= c < oa):
                t = (c - oa) / (ob - oa)
                p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                cortes.append((p[0] * u[0] + p[1] * u[1], p))
        cortes.sort()
        salida += [(cortes[i][1], cortes[i + 1][1]) for i in range(0, len(cortes) - 1, 2)]
        k += 1
    return salida


def _capa(documento, kind):
    nombre, color = CAPAS[kind]
    if nombre not in documento.layers:
        documento.layers.add(nombre, color=color)
    return nombre


def _mundo(modelo, punto):
    return [punto[0] + modelo["origin_xy"][0], punto[1] + modelo["origin_xy"][1]]


def _rotulo(modelo, opciones, pct):
    texto = _texto_pendiente(pct, opciones.get("pendiente_unidad", "%"))
    if opciones.get("rotulo_material") and str(modelo.get("material", "")).strip():
        return f"{modelo['material'].strip().upper()} · {texto}"
    return texto


def _texto_pendiente(pct, unidad):
    from .pendientes import mostrar

    # Una sola presentación de la pendiente (ficha, esquema y plano); el rótulo es corto.
    return mostrar(pct / 100.0, unidad, cifras=3)


def dibujar(espacio, fuente, modelo, elevacion):
    """Devuelve las entidades de representación creadas. Vacío si el modelo no
    activa la representación. Reutiliza la capa de cálculo (`cubiertas_representacion`)."""
    opciones = modelo.get("representation") or {}
    if not opciones.get("enabled"):
        return []
    documento = espacio.doc
    creadas = []

    def etiqueta(entidad, kind, extra=None):
        registro = {
            "kind": kind, "schema": 1, "roof_id": modelo["id"],
            "level_id": modelo["level_id"], "derived": True,
        }
        if extra:
            registro.update(extra)
        creadas.append(_xdata(espacio, entidad, registro))

    if opciones.get("curvas", True):
        capa = _capa(documento, CURVA)
        for panel in R.curvas_nivel(modelo, opciones.get("equidistancia", 0.20)):
            for curva in panel["curvas"]:
                for (a, b) in curva["segmentos"]:
                    linea = espacio.add_line(
                        _mundo(modelo, a), _mundo(modelo, b), dxfattribs={"layer": capa})
                    etiqueta(linea, CURVA,
                             {"faldon_id": panel["faldon_id"], "cota": curva["cota"]})

    if opciones.get("flechas", True):
        capa = _capa(documento, FLECHA)
        unidad = opciones.get("pendiente_unidad", "%")
        for flecha in R.flechas_pendiente(modelo):
            ox, oy, _oz = flecha["origen"]
            dx, dy = flecha["direccion"]
            largo = 0.8
            cola = _mundo(modelo, (ox, oy))
            punta = _mundo(modelo, (ox + dx * largo, oy + dy * largo))
            linea = espacio.add_line(cola, punta, dxfattribs={"layer": capa})
            etiqueta(linea, FLECHA, {"faldon_id": flecha["faldon_id"]})
            # Punta de flecha: dos trazos cortos hacia atrás.
            perp = (-dy, dx)
            for signo in (1, -1):
                ala = _mundo(modelo, (
                    ox + dx * (largo - 0.18) + perp[0] * 0.09 * signo,
                    oy + dy * (largo - 0.18) + perp[1] * 0.09 * signo))
                ala_linea = espacio.add_line(punta, ala, dxfattribs={"layer": capa})
                etiqueta(ala_linea, FLECHA, {"faldon_id": flecha["faldon_id"]})
            texto = espacio.add_text(
                _rotulo(modelo, opciones, flecha["pendiente_pct"]),
                dxfattribs={"layer": capa, "height": 0.15,
                            # Nombre y pendiente ocupan bandas distintas: ambos nacían
                            # en el centroide y resultaban ilegibles en el plano.
                            "insert": _mundo(modelo, (ox + 0.15, oy - 0.30))})
            etiqueta(texto, FLECHA, {"faldon_id": flecha["faldon_id"], "role": "rotulo"})

    if opciones.get("cotas", True):
        capa = _capa(documento, COTA)
        for cota in R.cotas_cumbrera(modelo):
            medio = [(cota["a"][i] + cota["b"][i]) / 2 for i in range(2)]
            absoluta = cota["cota"] + modelo["base_offset"] + elevacion
            texto = espacio.add_text(
                f"{absoluta:+.2f}",
                dxfattribs={"layer": capa, "height": 0.15, "insert": _mundo(modelo, medio)})
            etiqueta(texto, COTA, {"cota": absoluta})

    if opciones.get("nombres", True):
        capa = _capa(documento, NOMBRE)
        nombres = R.nombrar_faldones(modelo)
        for faceta in modelo["solution"]["facets"]:
            centro = R.D.centroide(faceta["outer"])
            texto = espacio.add_text(
                nombres[faceta["id"]],
                dxfattribs={"layer": capa, "height": 0.20,
                            "insert": _mundo(modelo, (centro[0] + 0.15, centro[1] + 0.20))})
            etiqueta(texto, NOMBRE, {"faldon_id": faceta["id"]})
        for arista in C.clasificar_aristas(modelo):
            if arista["rol"] != "medianera":
                continue
            medio = [(arista["a"][i] + arista["b"][i]) / 2 for i in range(2)]
            texto = espacio.add_text(
                "Medianera",
                dxfattribs={"layer": capa, "height": 0.15, "insert": _mundo(modelo, medio)},
            )
            etiqueta(texto, NOMBRE, {
                "role": "medianera", "source_edge_ids": arista["source_edge_ids"],
            })

    acabado = opciones.get("tejas", "ninguna")
    if acabado != "ninguna":
        capa = _capa(documento, TEJAS)
        for faceta in modelo["solution"]["facets"]:
            subida = C.base_local(faceta)["eje_d"]
            if math.hypot(subida[0], subida[1]) <= C.TOLERANCIA:
                continue                               # paño horizontal: sin tejas
            anillo = [tuple(p[:2]) for p in faceta["outer"]]
            if acabado == "rayado":
                for a, b in rayado(anillo, subida):
                    linea = espacio.add_line(_mundo(modelo, a), _mundo(modelo, b), dxfattribs={"layer": capa})
                    etiqueta(linea, TEJAS, {"faldon_id": faceta["id"]})
            else:
                trama = espacio.add_hatch(color=256, dxfattribs={"layer": capa})
                # las filas de tejas, paralelas al alero: perpendiculares a la pendiente
                angulo = math.degrees(math.atan2(subida[1], subida[0])) + 90.0
                trama.set_pattern_fill(TRAMA, color=256, angle=angulo, scale=ESCALA_TRAMA)
                trama.paths.add_polyline_path([_mundo(modelo, p) for p in anillo], is_closed=True)
                etiqueta(trama, TEJAS, {"faldon_id": faceta["id"]})

    if opciones.get("cuadro") and opciones.get("cuadro_insert") is not None:
        capa = _capa(documento, CUADRO)
        cuadro = R.cuadro_superficies(modelo)
        lineas = ["CUADRO DE SUPERFICIES DE CUBIERTA",
                  "Faldón | pend. (%) | proyectada (m²) | real (m²)"]
        for fila in cuadro["faldones"]:
            lineas.append(
                f"{fila['nombre']} | {fila['pendiente_pct']:.0f} | "
                f"{fila['area_proyectada']:.2f} | {fila['area_real']:.2f}")
        lineas.append(
            f"TOTAL | | {cuadro['total_proyectada']:.2f} | {cuadro['total_real']:.2f}")
        x, y = opciones["cuadro_insert"]
        for indice, contenido in enumerate(lineas):
            texto = espacio.add_text(
                contenido,
                dxfattribs={"layer": capa, "height": 0.15,
                            "insert": _mundo(modelo, (x, y - 0.25 * indice))})
            etiqueta(texto, CUADRO, {"role": "fila"})

    return creadas
