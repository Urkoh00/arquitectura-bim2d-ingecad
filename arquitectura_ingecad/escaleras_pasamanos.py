# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: pasamanos y barandillas de una escalera: recorrido en el espacio, sólidos, planta e IfcRailing.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Pasamanos de los dos lados de una escalera, calculados desde sus contrahuellas.

El pasamanos pasa a ``handrail_height`` sobre el borde de cada peldaño, va
horizontal en las mesetas y se prolonga en los dos extremos. Una barandilla es
lo mismo más sus barrotes, separados 10 cm como mucho.

El lado ``inner`` es el del giro de la escalera (el izquierdo al subir, en el
marco local). Cada lado es un ``IfcRailing`` cuyo ``host`` es la escalera.
"""
from __future__ import annotations

import math

SECCION = 0.045                                # m: pasamanos cuadrado
RETRANQUEO = {"pasamanos": 0.07, "barandilla": 0.05}      # m del borde al eje: deja 4,75 cm de mano a la pared
BARROTE, CLARO = 0.016, 0.10
HOLGURA = 0.0005
JUNTOS = 0.03                                  # m: dos vértices más próximos son uno solo
LADOS = (("handrail_inner", "interior", "-pasamanos-interior"), ("handrail_outer", "exterior", "-pasamanos-exterior"))
NOMBRES = {"pasamanos": "Pasamanos", "barandilla": "Barandilla"}


def _linea(datos, campo):
    """(polilínea en planta, [(abscisa, cota del eje)], [(abscisa, cota pisada)]) de un lado, en el marco local."""
    from . import escaleras as E

    eje, lineas = E.eje_y_lineas(datos)
    c, alto = E.contrahuella(datos), datos["handrail_height"]
    dentro = RETRANQUEO[datos[campo]]
    if 2 * dentro >= datos["width"]:
        raise ValueError("Escalera demasiado estrecha para llevar pasamanos")
    borde = eje.paralela(dentro if campo == "handrail_inner" else datos["width"] - dentro)
    bordes = []
    for linea in lineas:
        v = (linea.izquierda[0] - linea.derecha[0], linea.izquierda[1] - linea.derecha[1])
        largo = math.hypot(*v)
        v = (v[0] / largo, v[1] / largo)
        bordes.append(borde.cortar(linea.derecha, v)[0] if campo == "handrail_inner"
                      else borde.cortar(linea.izquierda, (-v[0], -v[1]))[0])
    huella = E.huella(datos)
    cotas = [(bordes[0], c + alto)]
    for k in range(1, len(bordes)):
        antes, u = bordes[k - 1], bordes[k]
        if u - antes > 1.6 * huella:           # meseta: horizontal hasta un peldaño antes
            cotas.append((u - huella, k * c + alto))
        cotas.append((u, (k + 1) * c + alto))
    return borde, cotas, [(u, (k + 1) * c) for k, u in enumerate(bordes)]


def _interpolar(cotas, u):
    if u <= cotas[0][0]:
        return cotas[0][1]
    for (a, za), (b, zb) in zip(cotas, cotas[1:]):
        if u <= b:
            return za + (zb - za) * (u - a) / max(b - a, 1e-12)
    return cotas[-1][1]


def recorrido(datos, campo):
    """Vértices (x, y, z) del eje del pasamanos en el marco local, con sus prolongaciones."""
    borde, cotas, _pisadas = _linea(datos, campo)
    puntos = [(*borde.punto(u), z, u) for u, z in cotas]
    for u in borde.s[1:-1]:                    # las esquinas mandan sobre el peldaño que tengan al lado
        if cotas[0][0] + 1e-6 < u < cotas[-1][0] - 1e-6:
            puntos = [p for p in puntos if abs(p[3] - u) > JUNTOS or p is puntos[0] or p is puntos[-1]]
            puntos.append((*borde.punto(u), _interpolar(cotas, u), u))
    puntos.sort(key=lambda p: p[3])
    limpios = [puntos[0]]
    for p in puntos[1:]:
        if p[3] - limpios[-1][3] > JUNTOS:
            limpios.append(p)
        elif p is puntos[-1] and len(limpios) > 1:
            limpios[-1] = p
    puntos = [p[:3] for p in limpios]
    largo = datos["handrail_extend"]
    if largo > 1e-6 and len(puntos) > 1:
        from .escaleras import contrahuella

        def fuera(a, b, z):
            d = math.dist(a[:2], b[:2])
            return (a[0] + (a[0] - b[0]) / d * largo, a[1] + (a[1] - b[1]) / d * largo, z)
        puntos = [fuera(puntos[0], puntos[1], puntos[0][2] - contrahuella(datos)), *puntos,
                  fuera(puntos[-1], puntos[-2], puntos[-1][2])]
    return _sin_alineados(puntos)


def _sin_alineados(puntos):
    salida = list(puntos)
    k = 1
    while k < len(salida) - 1:
        a, b, c = salida[k - 1:k + 2]
        u, v = ([q - p for p, q in zip(x, y)] for x, y in ((a, b), (b, c)))
        cruz = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        if math.hypot(*cruz) <= 1e-9 * max(1e-9, math.hypot(*u) * math.hypot(*v)) * 1e3:
            salida.pop(k)
        else:
            k += 1
    return salida


def _lados(puntos):
    """Puntos a izquierda y derecha del eje en cada vértice, con la junta en inglete."""
    direcciones = []
    for a, b in zip(puntos, puntos[1:]):
        d = math.dist(a[:2], b[:2])
        direcciones.append(((b[0] - a[0]) / d, (b[1] - a[1]) / d))
    salida, medio = [], SECCION / 2
    for k, p in enumerate(puntos):
        u, v = direcciones[max(0, k - 1)], direcciones[min(k, len(direcciones) - 1)]
        nx, ny = -(u[1] + v[1]), u[0] + v[0]
        largo = math.hypot(nx, ny)
        nx, ny = nx / largo, ny / largo
        corte = min(3.0, 1.0 / max(1e-6, nx * -u[1] + ny * u[0]))
        salida.append(((p[0] + nx * medio * corte, p[1] + ny * medio * corte),
                       (p[0] - nx * medio * corte, p[1] - ny * medio * corte)))
    return salida


def _tubo(puntos):
    """Caras del pasamanos: cada cara superior e inferior va en dos triángulos, porque puede alabearse."""
    medio, secciones = SECCION / 2, []
    for (izquierda, derecha), p in zip(_lados(puntos), puntos):
        secciones.append(((*derecha, p[2] - medio), (*izquierda, p[2] - medio),
                          (*izquierda, p[2] + medio), (*derecha, p[2] + medio)))
    # El arranque se ve desde atrás: en ese sentido, derecha → izquierda → arriba es horario visto desde delante.
    caras = [[secciones[0][0], secciones[0][3], secciones[0][2], secciones[0][1]], list(secciones[-1])]
    for a, b in zip(secciones, secciones[1:]):
        caras.append([a[0], b[0], b[3], a[3]])                     # derecha
        caras.append([b[1], a[1], a[2], b[2]])                     # izquierda
        caras += [[a[0], a[1], b[1]], [a[0], b[1], b[0]]]          # abajo
        caras += [[a[3], b[3], b[2]], [a[3], b[2], a[2]]]          # arriba
    return caras


def _barrotes(datos, campo):
    """Cajas verticales de una barandilla: [(contorno, z0, z1)]."""
    borde, cotas, pisadas = _linea(datos, campo)
    u0, u1 = pisadas[0][0] + BARROTE, pisadas[-1][0] - BARROTE
    if u1 - u0 < BARROTE:
        return []
    n = max(1, math.ceil((u1 - u0) / (CLARO + BARROTE) - 1e-9))
    medio, salida = BARROTE / 2, []
    for k in range(n + 1):
        u = u0 + (u1 - u0) * k / n
        # En una esquina el barrote se corre hasta dejar de pisarla: su planta es un cuadrado.
        for esquina in borde.s[1:-1]:
            if abs(u - esquina) < medio:
                u = esquina + medio if u >= esquina else esquina - medio
        a, b = borde.punto(u - medio), borde.punto(u + medio)
        d = math.dist(a, b)
        v = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        esquinas = [(p[0] + lado * v[1] * medio, p[1] - lado * v[0] * medio)
                    for p, lado in ((a, 1), (b, 1), (b, -1), (a, -1))]
        pisa = max(z for s, z in pisadas if s <= u + medio + 1e-9)
        arriba = min(_interpolar(cotas, u - medio), _interpolar(cotas, u + medio)) - SECCION / 2 - HOLGURA
        if arriba - pisa > 0.05:
            salida.append((esquinas, pisa, arriba))
    return salida


def solidos(datos, campo):
    """(caras, longitud) de un lado, en coordenadas del dibujo. Cada pieza es un sólido cerrado."""
    from . import escaleras as E

    base, puntos = datos["base"], recorrido(datos, campo)
    caras = _tubo(puntos)
    for contorno, z0, z1 in _barrotes(datos, campo) if datos[campo] == "barandilla" else ():
        abajo, arriba = [(*p, z0) for p in contorno], [(*p, z1) for p in contorno]
        caras += [abajo[::-1], arriba]
        caras += [[abajo[i], abajo[(i + 1) % 4], arriba[(i + 1) % 4], arriba[i]] for i in range(4)]
    salida = []
    for cara in caras:
        cara = [(*E.a_planta(datos, v[:2]), base + v[2]) for v in cara]
        salida.append((cara[::-1] if datos.get("mirrored") else cara, []))
    return salida, math.fsum(math.dist(a, b) for a, b in zip(puntos, puntos[1:]))


def puestos(datos):
    return [(campo, lado, sufijo) for campo, lado, sufijo in LADOS if datos.get(campo, "ninguno") != "ninguno"]


def planta(datos):
    """Líneas del símbolo: el eje de cada pasamanos."""
    return [[p[:2] for p in _sin_alineados([(*p[:2], 0.0) for p in recorrido(datos, campo)])]
            for campo, _lado, _sufijo in puestos(datos)]


def elementos(datos):
    """``IfcRailing`` de cada lado, derivados de la escalera."""
    from .exchange import caras_a_json as _faces_json, ifc_guid
    from .geom.solids import face_volume

    salida = []
    for campo, lado, sufijo in puestos(datos):
        clase = datos[campo]
        caras, largo = solidos(datos, campo)
        volumen = face_volume(caras)
        xs, ys = ([v[eje] for cara, _h in caras for v in cara] for eje in (0, 1))
        ident = datos["id"] + sufijo
        salida.append({
            "id": ident, "guid": ifc_guid(ident), "ifc_class": "IfcRailing",
            "name": f"{NOMBRES[clase]} {lado} de {datos['name']}", "level": datos.get("level", "Planta baja"),
            "material": "Acero", "type_name": f"{NOMBRES[clase]} de escalera", "host": datos["id"],
            "params": {"base": datos["base"], "height": datos["handrail_height"], "railing_of": datos["id"],
                       "handrail_type": clase, "length": largo},
            "enums": {"PredefinedType": "HANDRAIL" if clase == "pasamanos" else "GUARDRAIL"},
            "psets": {"Pset_RailingCommon": {"Reference": f"{NOMBRES[clase]} de escalera", "Height": datos["handrail_height"],
                                             "IsExternal": False},
                      "ARQ_Pasamanos": {"Escalera": datos["id"], "Lado": lado, "Prolongacion": datos["handrail_extend"]}},
            "volume": volumen, "plan_area": (max(xs) - min(xs)) * (max(ys) - min(ys)),
            "quantities": {"Length": largo}, "faces": _faces_json(caras), "footprint": [],
        })
    return salida


# API compartida: un solo algoritmo; el nombre privado se conserva
# temporalmente para las llamadas internas y las pruebas existentes.
sin_puntos_alineados = _sin_alineados
caras_de_tubo = _tubo
