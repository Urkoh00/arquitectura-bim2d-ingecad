# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: salidas de representación de la cubierta derivadas del modelo resuelto
#   (cuadro de superficies real/proyectada, flechas de pendiente con %, cotas de
#   cumbrera y nombres de faldón). No recalcula geometría: lee la solución del
#   motor (`cubiertas`) y nunca usa round() para identificar faldones.
import math

from . import cubiertas as C

D = C.D


def _factor_inclinacion(plano):
    """√(1+|gradiente|²): pasa de superficie proyectada a superficie real."""
    return math.sqrt(1.0 + math.fsum(v * v for v in plano["gradient"]))


def _pendiente_pct(plano):
    gx, gy = plano["gradient"]
    return math.hypot(gx, gy) * 100.0


def _facetas(modelo):
    C.validar_solucion(modelo)
    return modelo["solution"]["facets"]


def nombrar_faldones(modelo):
    """Nombre estable ``F1, F2…`` por faldón, en el orden determinista de la
    solución. La clave es el ``id`` del faldón, no su geometría redondeada."""
    return {faceta["id"]: f"F{indice}"
            for indice, faceta in enumerate(_facetas(modelo), start=1)}


def cuadro_superficies(modelo):
    """Cuadro de superficies por faldón (real inclinada y proyectada en planta)
    con sus totales. Reutiliza el factor de inclinación de ``medir``."""
    nombres = nombrar_faldones(modelo)
    filas = []
    for faceta in _facetas(modelo):
        plano = faceta["plane"]
        factor = _factor_inclinacion(plano)
        proyectada = math.fsum(D.area(pieza)
                               for pieza in D.celdas(faceta["outer"], faceta["holes"]))
        filas.append({
            "nombre": nombres[faceta["id"]],
            "faldon_id": faceta["id"],
            "area_proyectada": proyectada,
            "area_real": proyectada * factor,
            "pendiente_pct": _pendiente_pct(plano),
        })
    return {
        "faldones": filas,
        "total_proyectada": math.fsum(f["area_proyectada"] for f in filas),
        "total_real": math.fsum(f["area_real"] for f in filas),
    }


def escribir_csv(modelo, ruta):
    """Exporta el mismo cuadro del dibujo, conservando el archivo previo si falla."""
    import csv
    from .escritura import abrir_atomico

    cuadro = cuadro_superficies(modelo)
    columnas = ("roof_id", "faldon_id", "nombre", "pendiente_pct", "area_proyectada", "area_real")
    with abrir_atomico(ruta) as fichero:
        escritor = csv.DictWriter(fichero, fieldnames=columnas, delimiter=";")
        escritor.writeheader()
        for fila in cuadro["faldones"]:
            escritor.writerow({"roof_id": modelo["id"], **fila})
        escritor.writerow({
            "roof_id": modelo["id"], "nombre": "TOTAL",
            "area_proyectada": cuadro["total_proyectada"], "area_real": cuadro["total_real"],
        })


def flechas_pendiente(modelo):
    """Una flecha por faldón en la dirección de **máxima pendiente descendente**
    (hacia el alero), con el porcentaje de pendiente. Un paño horizontal no da
    flecha (dirección nula)."""
    nombres = nombrar_faldones(modelo)
    flechas = []
    for faceta in _facetas(modelo):
        base = C.base_local(faceta)
        subida = base["eje_d"]
        if math.hypot(subida[0], subida[1]) <= C.TOLERANCIA:
            continue  # faldón horizontal: sin dirección de pendiente
        flechas.append({
            "nombre": nombres[faceta["id"]],
            "faldon_id": faceta["id"],
            "origen": base["origen"],
            "direccion": [-subida[0], -subida[1]],  # descendente
            "pendiente_pct": _pendiente_pct(faceta["plane"]),
        })
    return flechas


def _aristas_anillo(anillo):
    """Pares (vi, vj) consecutivos de un anillo cerrado."""
    for indice in range(len(anillo)):
        yield anillo[indice], anillo[(indice + 1) % len(anillo)]


def _corte_isocota(faceta, h):
    """Segmentos de la isocota ``cota = h`` recortados al faldón (contorno menos
    patios). Cruza cada arista donde la cota pasa por ``h`` y empareja los cruces
    ordenados a lo largo de la isocota (regla par-impar). Devuelve lista de
    pares de puntos 2D."""
    plano = faceta["plane"]
    gx, gy = plano["gradient"]
    tangente = (-gy, gx)  # dirección de la isocota (perpendicular al gradiente)
    cruces = []
    anillos = [faceta["outer"], *faceta["holes"]]
    for anillo in anillos:
        for vi, vj in _aristas_anillo(anillo):
            ci = C.cota(plano, vi)
            cj = C.cota(plano, vj)
            if (ci < h) == (cj < h):
                continue  # la arista no cruza el nivel
            t = (h - ci) / (cj - ci)
            cruces.append((vi[0] + t * (vj[0] - vi[0]), vi[1] + t * (vj[1] - vi[1])))
    cruces.sort(key=lambda p: tangente[0] * p[0] + tangente[1] * p[1])
    segmentos = []
    for indice in range(0, len(cruces) - 1, 2):
        segmentos.append([cruces[indice], cruces[indice + 1]])
    return segmentos


def curvas_nivel(modelo, equidistancia):
    """Curvas de nivel por faldón a la ``equidistancia`` pedida (m). Cada curva
    es la isocota del plano del faldón recortada a su contorno; los puntos llevan
    su cota como z. Un faldón horizontal no produce curvas."""
    paso = float(equidistancia)
    if not math.isfinite(paso) or paso <= C.TOLERANCIA:
        raise ValueError("La equidistancia de curvas de nivel debe ser positiva")
    nombres = nombrar_faldones(modelo)
    paneles = []
    for faceta in _facetas(modelo):
        gx, gy = faceta["plane"]["gradient"]
        panel = {"faldon_id": faceta["id"], "nombre": nombres[faceta["id"]], "curvas": []}
        if math.hypot(gx, gy) > C.TOLERANCIA:
            cotas_vertices = [C.cota(faceta["plane"], v) for v in faceta["outer"]]
            minima, maxima = min(cotas_vertices), max(cotas_vertices)
            primero = math.floor(minima / paso) + 1
            ultimo = math.ceil(maxima / paso) - 1
            for k in range(primero, ultimo + 1):
                h = k * paso
                if h <= minima + C.TOLERANCIA or h >= maxima - C.TOLERANCIA:
                    continue
                segmentos = _corte_isocota(faceta, h)
                if segmentos:
                    panel["curvas"].append({
                        "cota": h,
                        "segmentos": [[(a[0], a[1], h), (b[0], b[1], h)]
                                      for a, b in segmentos],
                    })
        paneles.append(panel)
    return paneles


def cotas_cumbrera(modelo, roles=("cumbrera",)):
    """Cota de las aristas de cumbrera (por defecto) u otros roles pedidos. La
    cota sale del plano del faldón incidente, no se inventa."""
    planos = {faceta["id"]: faceta["plane"] for faceta in _facetas(modelo)}
    cotas = []
    for arista in C.clasificar_aristas(modelo):
        if arista["rol"] not in roles:
            continue
        faldon = arista["facet_ids"][0]
        plano = planos[faldon]
        cota_a = C.cota(plano, arista["a"][:2])
        cota_b = C.cota(plano, arista["b"][:2])
        cotas.append({
            "rol": arista["rol"],
            "a": arista["a"],
            "b": arista["b"],
            "cota": cota_a,
            "cota_b": cota_b,
        })
    return cotas
