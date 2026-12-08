# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: acredita contacto de extremos de cumbrera con hastiales o pilares del dibujo.
from . import cubiertas as C
from . import cubiertas_estructura_cad as EC
from . import estructura_secciones as secciones
from .geom import dominio_cubierta as D
from .geom.soldadura import TOLERANCIA


def _cotas_material(elemento, punto):
    cotas = []
    for cara in elemento["faces"]:
        exterior = cara["outer"]
        proyeccion = [p[:2] for p in exterior]
        if abs(D.area(proyeccion)) <= TOLERANCIA**2 or not D.contiene(
            punto[:2], proyeccion
        ):
            continue
        if any(
            D.contiene(punto[:2], [p[:2] for p in hueco]) for hueco in cara["holes"]
        ):
            continue
        origen = exterior[0]
        for indice in range(1, len(exterior) - 1):
            a, b = exterior[indice], exterior[indice + 1]
            divisor = D.cruz(origen, a, b)
            if abs(divisor) <= TOLERANCIA**2:
                continue
            peso_a = D.cruz(origen, punto, b) / divisor
            peso_b = D.cruz(origen, a, punto) / divisor
            cotas.append(
                origen[2] + peso_a * (a[2] - origen[2]) + peso_b * (b[2] - origen[2])
            )
            break
    unicas = []
    for valor in sorted(cotas):
        if not unicas or valor - unicas[-1] > TOLERANCIA:
            unicas.append(valor)
    return unicas


def resolver(dibujo, modelo):
    from .exchange import build
    from .levels import load
    from .unidades_exportacion import exigir_metros

    exigir_metros(dibujo, "Comprobación previa de estructura")
    elementos = [
        e
        for e in build(dibujo)["elements"]
        if e["ifc_class"] in ("IfcWall", "IfcColumn")
    ]
    return desde_elementos(
        modelo, C.nivel(modelo, load(dibujo))["elevation"], elementos
    )


def desde_elementos(modelo, elevacion, elementos):
    pinones = [a for a in C.clasificar_aristas(modelo) if a["rol"] == "piñon"]

    def comprobar(pieza):
        extremos = EC.extremos(modelo, pieza, elevacion)
        caras, _volumen = secciones.solido(*extremos, pieza["profile"])
        cotas_base = [min(p[2] for p in cara[0]) for cara in caras[:2]]
        resultado = []
        for indice, extremo in enumerate(extremos):
            local = pieza["a" if indice == 0 else "b"]
            en_hastial = any(D.en_tramo(local[:2], a["a"], a["b"]) for a in pinones)
            ids = []
            for elemento in elementos:
                if elemento["ifc_class"] == "IfcWall" and not en_hastial:
                    continue
                cotas = _cotas_material(elemento, extremo)
                if len(cotas) % 2:
                    continue
                if any(
                    inferior - TOLERANCIA <= cotas_base[indice] <= superior + TOLERANCIA
                    for inferior, superior in zip(cotas[::2], cotas[1::2])
                ):
                    ids.append(elemento["id"])
            resultado.append(" + ".join(sorted(ids)) or None)
        return resultado

    return comprobar
