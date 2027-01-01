# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: protección frente al rayo (DB-SUA 8): superficie de captura del modelo, riesgo y nivel exigido.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""DB-SUA 8 sin interfaz.

La superficie de captura sale del modelo: cada planta, forjado y cubierta extiende
su contorno tres veces su altura, y se mide la unión. La densidad de impactos Ng
se lee en el mapa de la figura 1.1 y la declara el técnico: no hay una lista por
municipios ni se deduce de la zona climática.
"""
from __future__ import annotations
from .indice_orden import entidades as entidades_de_orden

import math

from .cumplimiento import numero_comprobado as _num, detalle, fila
from .incendio_instalaciones import COMERCIAL, DOCENTE, HOSPITAL, PUBLICO

ARTICULO = "DB-SUA 8, 1 y 2"
ALTURA_SIEMPRE, EFICIENCIA_SIEMPRE = 43.0, 0.98           # 1.2
VECES_ALTURA = 3.0                                        # Ae
BASE_NA = 5.5e-3                                          # expresión 1.2
NG = (0.5, 6.0)                                           # valores extremos de la figura 1.1
ENTORNO = (("Sin declarar", ""), ("Próximo a edificios o árboles de la misma altura o más altos", "proximo"),
           ("Rodeado de edificios más bajos", "rodeado"), ("Aislado", "aislado"),
           ("Aislado sobre una colina o promontorio", "colina"))
C1 = {"proximo": 0.5, "rodeado": 0.75, "aislado": 1.0, "colina": 2.0}
ESTRUCTURA = (("Sin declarar", ""), ("Metálica", "metal"), ("Hormigón o fábrica", "hormigon"), ("Madera", "madera"))
#: {estructura: {estructura de la cubierta: C2}}
C2 = {"metal": {"metal": 0.5, "hormigon": 1.0, "madera": 2.0}, "hormigon": {"metal": 1.0, "hormigon": 1.0, "madera": 2.5},
      "madera": {"metal": 2.0, "hormigon": 2.5, "madera": 3.0}}
C3 = {"si": 3.0, "no": 1.0}
C4 = {"vacio": 0.5, "publico": 3.0, "resto": 1.0}
C5 = {"si": 5.0, "no": 1.0}
USOS_C4 = (PUBLICO, HOSPITAL, COMERCIAL, DOCENTE)
NIVELES = ((0.98, 1), (0.95, 2), (0.80, 3))
INSTALACION = (("Sin declarar", ""), ("No prevista", "no"), ("Prevista, nivel 1", "1"), ("Prevista, nivel 2", "2"),
               ("Prevista, nivel 3", "3"), ("Prevista, nivel 4", "4"))
DEFECTOS = {"ng": None, "entorno": "", "estructura": "", "cubierta": "", "inflamable": "", "peligrosas": "",
            "imprescindible": "", "desocupado": False, "instalacion": ""}
LINEAS = 1500                                             # franjas de la integración de Ae


def superficie_de_captura(piezas):
    """m² de la unión de los contornos ampliados: ``piezas`` son (contorno, radio)."""
    mayores = {}                                          # plantas iguales: basta la más alta
    for lazo, r in piezas:
        clave = tuple(map(tuple, lazo))
        mayores[clave] = max(r, mayores.get(clave, 0.0))
    piezas = [(lazo, r) for lazo, r in mayores.items() if len(lazo) >= 3 and r > 0]
    if not piezas:
        return 0.0
    x0, y0 = piezas[0][0][0]                              # origen local: en UTM no se pierde precisión
    piezas = [([(x - x0, y - y0) for x, y in lazo], r) for lazo, r in piezas]
    abajo = min(min(y for _x, y in lazo) - r for lazo, r in piezas)
    arriba = max(max(y for _x, y in lazo) + r for lazo, r in piezas)
    paso, total = (arriba - abajo) / LINEAS, 0.0
    for k in range(LINEAS):
        y = abajo + (k + 0.5) * paso
        tramos = []
        for lazo, r in piezas:
            cortes = []
            for (ax, ay), (bx, by) in zip(lazo, lazo[1:] + lazo[:1]):
                if (ay > y) != (by > y):
                    cortes.append(ax + (y - ay) * (bx - ax) / (by - ay))
                tramo = _capsula(ax, ay, bx, by, r, y)
                if tramo:
                    tramos.append(tramo)
            cortes.sort()
            tramos += list(zip(cortes[::2], cortes[1::2]))
        tramos.sort()
        fin = -math.inf
        for a, b in tramos:
            if b > fin:
                total += (b - max(a, fin)) * paso
                fin = b
    return total


def _capsula(ax, ay, bx, by, r, y):
    """Intervalo de x a menos de ``r`` del segmento en la horizontal ``y``, o None."""
    extremos = []
    for px, py in ((ax, ay), (bx, by)):
        if abs(y - py) <= r:
            d = math.sqrt(r * r - (y - py) ** 2)
            extremos += [px - d, px + d]
    dx, dy = bx - ax, by - ay
    largo = math.hypot(dx, dy)
    if largo > 1e-12:
        nx, ny = -dy / largo * r, dx / largo * r
        lazo = [(ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny), (ax - nx, ay - ny)]
        for (px, py), (qx, qy) in zip(lazo, lazo[1:] + lazo[:1]):
            if (py > y) != (qy > y):
                extremos.append(px + (y - py) * (qx - px) / (qy - py))
    return (min(extremos), max(extremos)) if extremos else None


def volumenes(dibujo, modelo, cota):
    """([(contorno, altura sobre la calle)], avisos) de plantas, forjados y cubiertas del edificio."""
    from .architectural import metadata
    from .cubiertas import celdas_cubierta, nivel
    from .cubiertas_cad import leer
    from .geom import polygon as P
    from .geom import spaces as SP
    from .levels import load

    salida, avisos = [], []
    for planta in modelo["construida"]:
        red = SP.network_at(modelo["red"], planta["base"])
        muros = [m for m in modelo["muros"].values() if float(m.get("base", 0.0)) <= planta["base"] + 0.30
                 and float(m.get("base", 0.0)) + float(m["height"]) > planta["base"] + 0.30]
        techo = max((float(m.get("base", 0.0)) + float(m["height"]) for m in muros), default=planta["base"])
        interiores = [r["sala"]["pieces"] for r in modelo["recintos"] if r["interior"]
                      and abs(r["base"] - planta["base"]) <= 0.30]
        for lazo, _huecos in SP.components(red):
            # Un cercado sin recintos interiores no es edificio.
            if any(P.overlap_area(piezas, P.convex_parts(lazo)) > 1e-6 for piezas in interiores):
                salida.append((list(lazo), techo - cota))
    if not salida:
        return [], avisos
    for forjado in modelo["forjados"]:
        salida += [(list(pieza), forjado["arriba"] - cota) for pieza in forjado["piezas"]]
    catalogo = load(dibujo)
    for entidad in entidades_de_orden(dibujo):
        if (metadata(entidad) or {}).get("kind") != "roof":
            continue
        try:
            cubierta = leer(entidad, catalogo)
            celdas = celdas_cubierta(cubierta, nivel(cubierta, catalogo)["elevation"])
        except ValueError as error:
            avisos.append(f"Cubierta ({entidad.dxf.handle}): {error}; no entra en la superficie de captura")
            continue
        for poligono, _inferior, superior in celdas:
            (px, py, pz), (gx, gy) = superior["point"], superior["gradient"]
            alto = max(pz + gx * (x - px) + gy * (y - py) for x, y in poligono)
            salida.append((poligono, alto - cota))
    return [(lazo, h) for lazo, h in salida if h > 0.01], avisos


def nivel_exigido(eficiencia):
    """Nivel de la tabla 2.1; el 4 no es obligatorio."""
    return next((n for desde, n in NIVELES if eficiencia >= desde), 4)


def coeficiente_uso(usos, desocupado):
    """(C4, motivo). Con varios usos, el más desfavorable."""
    if desocupado:
        return C4["vacio"], "no ocupado normalmente"
    publicos = [u for u in usos if u in USOS_C4]
    return (C4["publico"], publicos[0].lower()) if publicos else (C4["resto"], "resto de edificios")


def calcular(ng, ae, c1, c2, c3, c4, c5):
    """(Ne, Na) en impactos al año."""
    return ng * ae * c1 * 1e-6, BASE_NA / (c2 * c3 * c4 * c5)


def filas(dibujo, modelo, usos, cota, datos):
    """La fila del panel."""
    comun = ("sua8", "DB-SUA", "SUA 8 · Protección frente al rayo", ARTICULO)
    alcance = ("Un solo edificio, con el contorno y la altura del modelo. Ng se lee en el mapa de la figura 1.1 y se declara en "
               "DATOSCTE, como los coeficientes. No comprueba el diseño de la instalación")
    piezas, avisos = volumenes(dibujo, modelo, cota)
    if not piezas:
        return fila(*comun, "NO APLICA", alcance="No hay ningún edificio con recintos interiores en el modelo")
    altura = max(h for _l, h in piezas)
    aviso = [detalle(a, "PENDIENTE") for a in avisos]
    if altura > ALTURA_SIEMPRE or datos["peligrosas"] == "si":
        motivo = (f"{_num(altura)} m de altura, más de 43" if altura > ALTURA_SIEMPRE
                  else "sustancias tóxicas, radiactivas, muy inflamables o explosivas")
        return _con_nivel(comun, 1, f"Siempre hace falta, con eficiencia de 0,98 o más: {motivo}", f"altura {_num(altura)} m",
                          datos, aviso, alcance)
    faltan = [titulo for clave, titulo in (
        ("ng", "Ng, del mapa de la figura 1.1"), ("entorno", "situación del edificio (C1)"), ("estructura", "estructura (C2)"),
        ("cubierta", "estructura de la cubierta (C2)"), ("inflamable", "contenido inflamable (C3)"),
        ("imprescindible", "servicio imprescindible o riesgo ambiental (C5)"),
        ("peligrosas", "sustancias peligrosas")) if datos[clave] in ("", None)]
    if faltan:
        return fila(*comun, "PENDIENTE", valor=f"altura {_num(altura)} m",
                    detalle=[*aviso, detalle("Declare en DATOSCTE: " + ", ".join(faltan), "PENDIENTE")], alcance=alcance)
    ae = superficie_de_captura([(lazo, VECES_ALTURA * h) for lazo, h in piezas])
    c4, motivo = coeficiente_uso(usos, datos["desocupado"])
    c = (C1[datos["entorno"]], C2[datos["estructura"]][datos["cubierta"]], C3[datos["inflamable"]], c4,
         C5[datos["imprescindible"]])
    ne, na = calcular(datos["ng"], ae, *c)
    cuenta = detalle(f"Ae {_num(ae, 0)} m²; C1 {_num(c[0])}; C2 {_num(c[1], 1)}; C3 {_num(c[2], 0)}; C4 {_num(c4, 1)} "
                     f"({motivo}); C5 {_num(c[4], 0)}", "CUMPLE")
    valor = f"Ne {_num(ne, 5)} y Na {_num(na, 5)} impactos al año"
    if ne <= na:
        return fila(*comun, "PENDIENTE" if aviso else "CUMPLE", valor=valor, limite="Ne no mayor que Na",
                    detalle=[*aviso, cuenta, detalle("No hace falta instalación", "CUMPLE")], alcance=alcance)
    eficiencia = 1 - na / ne
    return _con_nivel(comun, nivel_exigido(eficiencia), f"Ne supera a Na: eficiencia requerida {_num(eficiencia, 3)}", valor,
                      datos, [*aviso, cuenta], alcance)


def _con_nivel(comun, nivel, motivo, valor, datos, lineas, alcance):
    if nivel == 4:
        estado, texto = "CUMPLE", f"{motivo}. Con menos de 0,80 la instalación no es obligatoria (nivel 4)"
    else:
        prevista = datos["instalacion"]
        estado = ("PENDIENTE" if not prevista else "INCUMPLE" if prevista == "no" or int(prevista) > nivel else "CUMPLE")
        texto = f"{motivo}. Exige una instalación de nivel {nivel}" + (
            "" if not prevista else "; no está prevista" if prevista == "no" else f"; prevista, nivel {prevista}")
    if estado == "CUMPLE" and any(d["estado"] == "PENDIENTE" for d in lineas):
        estado_fila = "PENDIENTE"
    else:
        estado_fila = estado
    return fila(*comun, estado_fila, valor=valor, limite="no obligatoria" if nivel == 4 else f"nivel {nivel}",
                detalle=[*lineas, detalle(texto, estado)], alcance=alcance)
