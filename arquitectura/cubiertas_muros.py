# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorta los muros por la superficie inferior de la misma solución de cubierta.
import math

from . import cubiertas as C
from .geom import dominio_cubierta as D
from .geom import solido_afin as A
from .geom.soldadura import TOLERANCIA


def planos_inferiores(modelo, elevacion):
    return [(poligono, bajo) for poligono, bajo, _alto in C.celdas_cubierta(modelo, elevacion)]


def altura_derivada(registro, modelo, elevacion):
    from .geom.junctions import walls_from_records

    especificacion = walls_from_records([(registro["id"], registro)])[0]
    huella = especificacion.strip()
    if D.area(huella) < 0:
        huella.reverse()
    base = float(registro.get("base", 0.0))
    medidas = []
    cubierta = planos_inferiores(modelo, elevacion)
    superficie = 0.0
    for triangulo in D.triangulos(huella):
        for contorno, plano in cubierta:
            recorte = D.interseccion(triangulo, contorno)
            if recorte:
                superficie += D.area(recorte)
                medidas.extend(C.cota(plano, p) for p in recorte)
    margen = TOLERANCIA * max(1.0, sum(math.dist(a, b) for a, b in D.segmentos(huella)))
    if not medidas or abs(superficie - D.area(huella)) > margen:
        raise ValueError("La cubierta no cubre toda la huella del muro")
    if min(medidas) <= base + TOLERANCIA:
        raise ValueError("La cubierta no deja altura positiva en toda la huella del muro")
    return max(medidas) - base


def _partir(regiones, inicio, final):
    return [
        recorte
        for region in regiones
        for izquierda in (True, False)
        if (recorte := D.recortar(region, inicio, final, izquierda))
    ]


def _restar_intervalo(intervalos, bajo, alto):
    resultado = []
    for inicio, final in intervalos:
        if alto <= inicio or bajo >= final:
            resultado.append((inicio, final))
        else:
            if bajo > inicio:
                resultado.append((inicio, bajo))
            if alto < final:
                resultado.append((alto, final))
    return resultado


def _huecos(geometria, especificacion, base, bajo, alto, huecos):
    regiones = [list(p) for p in geometria["pieces"]]
    huecos = [h for h in huecos if h.get("cabinet_mode") != "adosado"]
    for hueco in huecos:
        for distancia in (float(hueco["offset"]), float(hueco["offset"]) + float(hueco["width"])):
            punto = especificacion.point(distancia, 0.0)
            tangente = especificacion.tangent(distancia)
            regiones = _partir(regiones, punto, (punto[0] - tangente[1], punto[1] + tangente[0]))
        if hueco.get("cabinet"):
            from .openings import cut_band

            for transversal in cut_band(especificacion, hueco):
                punto = especificacion.point(0, transversal)
                regiones = _partir(
                    regiones,
                    punto,
                    (punto[0] + especificacion.u[0], punto[1] + especificacion.u[1]),
                )
    resultado = []
    for region in regiones:
        centro = D.centroide(region)
        longitudinal, transversal = especificacion.local(centro)
        intervalos = [(bajo, alto)]
        for hueco in huecos:
            inicio = float(hueco["offset"])
            if not inicio < longitudinal < inicio + float(hueco["width"]):
                continue
            if hueco.get("cabinet"):
                from .openings import cut_band

                izquierdo, derecho = cut_band(especificacion, hueco)
                if not izquierdo < transversal < derecho:
                    continue
            inferior = base + float(hueco["sill"])
            intervalos = _restar_intervalo(intervalos, inferior, inferior + float(hueco["height"]))
        resultado.extend(
            (region, inferior, superior)
            for inferior, superior in intervalos
            if superior - inferior > TOLERANCIA
        )
    return resultado


def _recortar_por_cota(poligono, plano, cota, inferior):
    gradiente = plano["gradient"]
    modulo2 = math.fsum(v * v for v in gradiente)
    if modulo2 <= 1e-28:
        cumple = (
            C.cota(plano, poligono[0]) >= cota if inferior else C.cota(plano, poligono[0]) <= cota
        )
        return poligono if cumple else []
    origen = plano["point"]
    punto = [origen[i] + gradiente[i] * (cota - origen[2]) / modulo2 for i in range(2)]
    # La izquierda de esta dirección apunta a cotas crecientes del plano.
    final = (punto[0] + gradiente[1], punto[1] - gradiente[0])
    return D.recortar(poligono, punto, final, izquierda=inferior)


def celdas_muro(bandas, especificacion, registro, modelo, elevacion, huecos=()):
    cubierta = planos_inferiores(modelo, elevacion)
    base = float(registro.get("base", 0.0))
    resultado = []
    for bajo, alto, geometria in bandas:
        for region, piso, techo in _huecos(geometria, especificacion, base, bajo, alto, huecos):
            superficie = 0.0
            for contorno, plano in cubierta:
                recorte = D.interseccion(region, contorno)
                if not recorte:
                    continue
                superficie += D.area(recorte)
                variable = _recortar_por_cota(recorte, plano, techo, inferior=False)
                if variable:
                    variable = _recortar_por_cota(variable, plano, piso, inferior=True)
                    if variable:
                        resultado.append((variable, A.horizontal(piso), plano))
                fijo = _recortar_por_cota(recorte, plano, techo, inferior=True)
                if fijo:
                    # Si ambos planos son el mismo horizontal solo hay una celda.
                    if variable and all(abs(C.cota(plano, p) - techo) <= TOLERANCIA for p in fijo):
                        continue
                    resultado.append((fijo, A.horizontal(piso), A.horizontal(techo)))
            margen = TOLERANCIA * max(
                1.0, math.fsum(math.dist(a, b) for a, b in D.segmentos(region))
            )
            if abs(superficie - D.area(region)) > margen:
                raise ValueError("Un encuentro del muro sale de la cubierta elegida")
    return resultado


def solido_muro(bandas, especificacion, registro, modelo, elevacion, huecos=()):
    return A.frontera(celdas_muro(bandas, especificacion, registro, modelo, elevacion, huecos))


def validar_huecos(registro, modelo, elevacion, huecos):
    from .geom.junctions import walls_from_records
    from .openings import cut_band

    especificacion = walls_from_records([(registro["id"], registro)])[0]
    cubierta = planos_inferiores(modelo, elevacion)
    base = float(registro.get("base", 0.0))
    for hueco in huecos:
        if hueco.get("cabinet_mode") == "adosado":
            continue
        inicio = float(hueco["offset"])
        final = inicio + float(hueco["width"])
        izquierdo, derecho = cut_band(especificacion, hueco)
        contorno = especificacion.run(
            izquierdo,
            especificacion.point(inicio, izquierdo),
            especificacion.point(final, izquierdo),
        )
        contorno += especificacion.run(
            derecho, especificacion.point(final, derecho), especificacion.point(inicio, derecho)
        )
        if D.area(contorno) < 0:
            contorno.reverse()
        cotas = []
        for triangulo in D.triangulos(contorno):
            for huella, plano in cubierta:
                recorte = D.interseccion(triangulo, huella)
                if recorte:
                    cotas.extend(C.cota(plano, p) for p in recorte)
        coronacion = base + float(hueco["sill"]) + float(hueco["height"])
        if not cotas or coronacion > min(cotas) + TOLERANCIA:
            raise ValueError(
                "La carpintería o el hueco supera la superficie inferior de la cubierta"
            )
