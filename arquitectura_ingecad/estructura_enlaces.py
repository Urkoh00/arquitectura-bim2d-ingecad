# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: transporta reacciones por enlaces de montaje declarados, sin apoyos por cruces.
import math

from . import cubiertas_estructura as estructura
from . import estructura_calculo as calculo
from . import estructura_secciones as secciones
from .geom import dominio_cubierta as dominio
from .geom.soldadura import TOLERANCIA


def _contacto(punto, pieza):
    return dominio.en_tramo(punto[:2], pieza["a"][:2], pieza["b"][:2])


def _posicion(punto, caso):
    pieza = caso["pieza"]
    for extremo, posicion in ((pieza["a"], 0.0), (pieza["b"], caso["luz"])):
        if math.dist(punto[:2], extremo[:2]) <= TOLERANCIA:
            return posicion
    vector = [pieza["b"][i] - pieza["a"][i] for i in range(2)]
    parametro = math.fsum((punto[i] - pieza["a"][i]) * vector[i] for i in range(2))
    parametro /= math.fsum(valor * valor for valor in vector)
    return max(0.0, min(1.0, parametro)) * caso["luz"]


def transferir(modelo, casos):
    referencias = {
        estructura.clave_referencia(c["pieza"]["reference"]): ident
        for ident, c in casos.items()
    }
    enlaces = {ident: [None, None] for ident in casos}
    for ident, caso in casos.items():
        if caso["papel"] != "brochal":
            continue
        declaracion = caso["pieza"].get("support_declaration", {})
        apoyos = declaracion.get("end_support_references", [[], []])
        for indice, punto in enumerate((caso["pieza"]["a"], caso["pieza"]["b"])):
            destinos = {
                referencias.get(estructura.clave_referencia(ref))
                for ref in apoyos[indice]
            }
            destinos.discard(None)
            destinos.discard(ident)
            if len(destinos) == 1:
                destino = next(iter(destinos))
                if _contacto(punto, casos[destino]["pieza"]):
                    enlaces[ident][indice] = (destino, _posicion(punto, casos[destino]))
            if enlaces[ident][indice] is None:
                caso["motivos"].append(
                    "Brochal de R34 sin enlace resuelto a sus miembros de apoyo"
                )
        caso["apoyos"] = "Enlaces de montaje de R34 en el borde identificado del patio"
        if declaracion.get("kind") == "opening-edge":
            caso["apoyos"] = "Los dos pares enteros a los lados de la ventana o la buhardilla"
            if declaracion.get("dormer"):
                # Su peso llega al brochal y a los pares de los lados: no se da por comprobado.
                receptores = [casos[enlace[0]] for enlace in enlaces[ident] if enlace]
                for afectado in [caso, *receptores]:
                    afectado["motivos"].append("Falta el peso de la buhardilla, que el plugin no calcula")

    from .cubiertas_huecos import resolver

    abiertos = {pieza["id"] for pieza, _s, _t, motivo in resolver(modelo) if not motivo}
    for ident, caso in casos.items():
        if caso["papel"] != "par":
            continue
        # Extremos que nacen del borde de una ventana o una buhardilla.
        en_pieza = sum(bool(abiertos & set(lado["source_edge_ids"]))
                       for borde in caso["pieza"]["reference"]["borders"] for lado in borde)
        for indice, punto in enumerate((caso["pieza"]["a"], caso["pieza"]["b"])):
            en_patio = any(
                dominio.en_tramo(punto[:2], a, b)
                for anillo in modelo["solution"]["holes"]
                for a, b in dominio.segmentos(anillo)
            )
            receptores = [
                c
                for c in casos.values()
                if c["papel"] in ("brochal", "cumbrera", "lima")
                and set(c["pieza"]["facet_ids"]) & set(caso["pieza"]["facet_ids"])
                and _contacto(punto, c["pieza"])
            ]
            if en_patio:
                declarados = [c for c in receptores if c["papel"] == "brochal"]
                # La esquina de patio ya puede ser el extremo acreditado de
                # una lima. No se elimina ese apoyo al retirar el brochal.
                esquinas = [
                    c
                    for c in receptores
                    if c["papel"] == "lima"
                    and min(
                        math.dist(punto[:2], c["pieza"]["a"][:2]),
                        math.dist(punto[:2], c["pieza"]["b"][:2]),
                    )
                    <= TOLERANCIA
                ]
                receptores = declarados or esquinas
            brochales = [c for c in receptores if c["papel"] == "brochal"]
            if en_pieza and brochales:
                receptores = brochales
            if len(receptores) == 1:
                receptor = receptores[0]
                enlaces[ident][indice] = (receptor["id"], _posicion(punto, receptor))
            elif en_patio:
                caso["motivos"].append(
                    "Par interrumpido por hueco sin brochal de R34 enlazado"
                )
            elif len(receptores) > 1:
                for receptor in receptores:
                    receptor["motivos"].append(
                        "Reacción en encuentro ambiguo: falta el enlace resistente"
                    )

        recogidos = sum(casos[e[0]]["papel"] == "brochal" for e in enlaces[ident] if e)
        if en_pieza > recogidos:
            caso["motivos"].append("Par interrumpido por una ventana o una buhardilla, sin brochal que lo recoja")
    pendientes = {ident: 0 for ident in casos}
    for extremos in enlaces.values():
        for enlace in extremos:
            if enlace:
                pendientes[enlace[0]] += 1
    cola = [ident for ident, cantidad in pendientes.items() if cantidad == 0]
    procesados = set()
    while cola:
        ident = cola.pop(0)
        caso = casos[ident]
        procesados.add(ident)
        reaccion_g = calculo.respuesta_biapoyada(
            caso["luz"],
            caso["G"],
            [(x, g) for x, g, _ in caso["puntuales"]],
            caso["gradiente_g"],
        )
        reaccion_q = calculo.respuesta_biapoyada(
            caso["luz"],
            caso["Q"],
            [(x, q) for x, _, q in caso["puntuales"]],
            caso["gradiente_q"],
        )
        for indice, enlace in enumerate(enlaces[ident]):
            if enlace is None:
                continue
            destino, posicion = enlace
            receptor = casos[destino]
            clave = "reaccion_a" if indice == 0 else "reaccion_b"
            carga_g, carga_q = reaccion_g[clave], reaccion_q[clave]
            if caso["papel"] == "par" and receptor["papel"] == "lima":
                # R37 ya integra la cubierta de la lima como medio triángulo.
                # Se añaden el peso del par y las reacciones adicionales,
                # sin contabilizar otra vez su carga uniforme de cubierta.
                peso = secciones.masa_lineal(caso["pieza"]["profile"]) * 0.00981
                carga_g -= (caso["G"] - peso) * caso["luz"] / 2
                carga_q -= caso["Q"] * caso["luz"] / 2
            receptor["puntuales"].append(
                (posicion, max(0.0, carga_g), max(0.0, carga_q))
            )
            pendientes[destino] -= 1
            if pendientes[destino] == 0:
                cola.append(destino)
    bloqueados = set(casos) - procesados
    for ident in bloqueados:
        casos[ident]["motivos"].append(
            "Los enlaces resistentes forman un ciclo sin resolver"
        )
    # La comprobación local del par no exige que el receptor pase su propia
    # comprobación. Sí exige que exista el enlace declarado: no se confunde
    # una incertidumbre de carga en otro nudo con la ausencia del apoyo.
    invalidos = bloqueados | {
        ident
        for ident, caso in casos.items()
        if caso["papel"] == "brochal"
        and any(enlace is None for enlace in enlaces[ident])
    }
    cambio = True
    while cambio:
        cambio = False
        for ident, extremos in enlaces.items():
            if ident not in invalidos and any(
                enlace and enlace[0] in invalidos for enlace in extremos
            ):
                invalidos.add(ident)
                casos[ident]["motivos"].append(
                    "El miembro receptor no tiene sus apoyos enlazados"
                )
                cambio = True
