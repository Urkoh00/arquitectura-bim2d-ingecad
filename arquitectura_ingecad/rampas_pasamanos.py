# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: pasamanos de una rampa: recorrido por sus bordes, tubos en 3D, planta e IfcRailing.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Pasamanos de los lados de una rampa (DB-SUA 1, 4.3.4).

Cada pasamanos sigue el borde de la pisada, metido ``RETRANQUEO`` hacia dentro,
a ``handrail_height`` sobre ella (también en las mesetas), y se prolonga
``handrail_extend`` en horizontal en los dos extremos. En un itinerario
accesible lleva además un segundo pasamanos a ``SEGUNDO`` m. La sección y la
junta en inglete son las del pasamanos de la escalera
(``escaleras_pasamanos._tubo``). «En un lado» pone el del lado izquierdo al
subir, que es el interior del giro.

Lo sostienen montantes, separados ``PASO_SOPORTE`` como mucho, o, en una
barandilla, barrotes con ``CLARO`` libre entre ellos. Unos y otros van de la
pisada, junto al zócalo si lo hay, a la cara inferior de cada pasamanos, sin
atravesarlo. El zócalo de protección es una banda de ``ZOCALO_ANCHO`` de ancho
y ``kerb_height`` de alto pegada al borde, por encima de la pisada; es un
``IfcRailing`` propio, porque puede ir sin pasamanos.
"""
from __future__ import annotations

import math

from . import escaleras_pasamanos as EP

RETRANQUEO = 0.07          # m del borde al eje del pasamanos, como en la escalera
SEGUNDO = 0.70             # m: segundo pasamanos de un itinerario accesible (65–75 cm)
LADOS = {"izquierdo": "-pasamanos-izquierdo", "derecho": "-pasamanos-derecho"}
ZOCALOS = {"izquierdo": "-zocalo-izquierdo", "derecho": "-zocalo-derecho"}
MONTANTE = 0.04            # m: montante cuadrado
PASO_SOPORTE = 1.50        # m entre ejes de montantes, como mucho
BARROTE, CLARO = EP.BARROTE, EP.CLARO
HOLGURA = EP.HOLGURA
ZOCALO_ANCHO = 0.05        # m: espesor del zócalo, desde el borde hacia dentro


def bordes(datos):
    """{"izquierdo": [(x, y, z)], "derecho": [...]} de la pisada, en el marco local."""
    from . import rampas as RA
    from . import rampas_trazado as T

    if datos["ramp_type"] != "recta":
        return T.disposicion(datos)["bordes"]
    piezas = RA.cuerpo(datos)
    w = datos["width"] / 2
    return {lado: [(piezas[0]["x0"], y, piezas[0]["z0"])] + [(p["x1"], y, p["z1"]) for p in piezas]
            for lado, y in (("izquierdo", w), ("derecho", -w))}


def puestos(datos, campo="handrails"):
    return {"ninguno": [], "un_lado": ["izquierdo"], "ambos": ["izquierdo", "derecho"]}[datos[campo]]


def alturas(datos):
    return [datos["handrail_height"]] + ([SEGUNDO] if datos["accessible"] else [])


def recorrido(datos, lado, altura, borde=None):
    """Vértices (x, y, z) del eje de un pasamanos en el marco local, con sus prolongaciones."""
    from . import rampas_trazado as T

    if 2 * RETRANQUEO >= datos["width"]:
        raise ValueError("Rampa demasiado estrecha para llevar pasamanos")
    borde = borde if borde is not None else bordes(datos)[lado]
    puntos = T.desplazar(borde, -RETRANQUEO if lado == "izquierdo" else RETRANQUEO)
    puntos = [(x, y, z + altura) for x, y, z in puntos]
    largo = datos["handrail_extend"]
    if largo > 1e-6 and len(puntos) > 1:
        def fuera(a, b):
            d = math.dist(a[:2], b[:2])
            return (a[0] + (a[0] - b[0]) / d * largo, a[1] + (a[1] - b[1]) / d * largo, a[2])
        puntos = [fuera(puntos[0], puntos[1]), *puntos, fuera(puntos[-1], puntos[-2])]
    return EP.sin_puntos_alineados(puntos)


# --- montantes y barrotes ------------------------------------------------------

def _abscisas(puntos):
    s = [0.0]
    for a, b in zip(puntos, puntos[1:]):
        s.append(s[-1] + math.dist(a[:2], b[:2]))
    return s


def _en(puntos, s, u):
    """Punto (x, y, z) a la abscisa ``u`` de la polilínea."""
    for k in range(1, len(puntos)):
        if u <= s[k] + 1e-12 or k == len(puntos) - 1:
            largo = s[k] - s[k - 1]
            t = 0.0 if largo <= 0 else min(1.0, max(0.0, (u - s[k - 1]) / largo))
            a, b = puntos[k - 1], puntos[k]
            return tuple(p + (q - p) * t for p, q in zip(a, b))
    return puntos[0]


def soportes(datos, lado, borde=None):
    """Cajas verticales que sostienen los pasamanos de un lado: [(contorno, z0, z1)],
    en el marco local. Montantes o barrotes, según ``railing_type``."""
    borde = borde if borde is not None else bordes(datos)[lado]
    eje = _desplazar(borde, -RETRANQUEO if lado == "izquierdo" else RETRANQUEO)
    s = _abscisas(eje)
    barrotes = datos["railing_type"] == "barandilla"
    ancho = BARROTE if barrotes else MONTANTE
    medio = ancho / 2
    u0, u1 = medio + HOLGURA, s[-1] - medio - HOLGURA
    if u1 - u0 < ancho:
        return []
    paso = (CLARO + BARROTE) if barrotes else PASO_SOPORTE
    n = max(1, math.ceil((u1 - u0) / paso - 1e-9))
    pasos = sorted(alturas(datos))
    salida = []
    for k in range(n + 1):
        u = u0 + (u1 - u0) * k / n
        # Un soporte no pisa una esquina del recorrido: se corre hasta dejarla a un lado.
        for esquina in s[1:-1]:
            if abs(u - esquina) < medio:
                u = esquina + medio if u >= esquina else esquina - medio
        a, b = _en(eje, s, u - medio), _en(eje, s, u + medio)
        d = math.dist(a[:2], b[:2])
        if d <= 1e-9:
            continue
        v = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        contorno = [(p[0] + lado_ * v[1] * medio, p[1] - lado_ * v[0] * medio)
                    for p, lado_ in ((a, 1), (b, 1), (b, -1), (a, -1))]
        bajo, alto = min(a[2], b[2]), max(a[2], b[2])
        z0 = alto
        for altura in pasos:
            z1 = bajo + altura - EP.SECCION / 2 - HOLGURA
            if z1 - z0 > 0.02:
                salida.append((contorno, z0, z1))
            z0 = alto + altura + EP.SECCION / 2 + HOLGURA
    return salida


def _desplazar(puntos, d):
    from . import rampas_trazado as T

    return T.desplazar(puntos, d)


def _cajas(cajas):
    caras = []
    for contorno, z0, z1 in cajas:
        abajo, arriba = [(*p, z0) for p in contorno], [(*p, z1) for p in contorno]
        caras += [abajo[::-1], arriba]
        caras += [[abajo[i], abajo[(i + 1) % 4], arriba[(i + 1) % 4], arriba[i]] for i in range(4)]
    return caras


def _al_dibujo(datos, caras):
    from . import rampas as RA

    salida = []
    for cara in caras:
        cara = [(*RA.a_planta(datos, v[:2]), datos["base"] + v[2]) for v in cara]
        salida.append((cara[::-1] if datos.get("mirrored") else cara, []))
    return salida


def solidos(datos, lado):
    """(caras en coordenadas del dibujo, longitud) de los pasamanos de un lado, con sus soportes."""
    borde = bordes(datos)[lado]
    caras, largo = [], 0.0
    for altura in alturas(datos):
        puntos = recorrido(datos, lado, altura, borde)
        caras += EP.caras_de_tubo(puntos)
        largo += math.fsum(math.dist(a, b) for a, b in zip(puntos, puntos[1:]))
    caras += _cajas(soportes(datos, lado, borde))
    return _al_dibujo(datos, caras), largo


# --- zócalo de protección -------------------------------------------------------

def zocalo_local(datos, lado, borde=None):
    """(caras del zócalo en el marco local, borde interior). Un sólido cerrado."""
    from .geom.solids import face_volume

    borde = borde if borde is not None else bordes(datos)[lado]
    if 2 * ZOCALO_ANCHO >= datos["width"]:
        raise ValueError("Rampa demasiado estrecha para llevar zócalo")
    fuera = [tuple(p) for p in borde]
    dentro = _desplazar(borde, -ZOCALO_ANCHO if lado == "izquierdo" else ZOCALO_ANCHO)
    h = datos["kerb_height"]
    secciones = [((*f[:2], f[2]), (*d[:2], d[2]), (*d[:2], d[2] + h), (*f[:2], f[2] + h))
                 for f, d in zip(fuera, dentro)]
    # Las tapas recorren la sección al revés que las caras laterales: todas, en el mismo sentido.
    caras = [list(secciones[0]), list(secciones[-1][::-1])]
    for a, b in zip(secciones, secciones[1:]):
        for i in range(4):
            j = (i + 1) % 4
            # Dos triángulos: con el borde en inglete y en pendiente, el cuadrilátero se alabea.
            caras += [[a[i], b[i], b[j]], [a[i], b[j], a[j]]]
    if face_volume([(c, []) for c in caras]) < 0:
        caras = [c[::-1] for c in caras]
    return caras, [p[:2] for p in dentro]


def planta(datos):
    """Líneas del símbolo: el eje del pasamanos superior de cada lado y la cara interior
    de cada zócalo."""
    salida = []
    for lado in puestos(datos):
        try:
            salida.append([p[:2] for p in recorrido(datos, lado, datos["handrail_height"])])
        except ValueError:
            continue
    for lado in puestos(datos, "kerb"):
        try:
            salida.append(zocalo_local(datos, lado)[1])
        except ValueError:
            continue
    return salida


def elementos(datos):
    """``IfcRailing`` de cada lado, derivados de la rampa."""
    from . import rampas as RA
    from .exchange import caras_a_json as _faces_json, ifc_guid
    from .geom.solids import face_volume

    salida = []
    for lado in puestos(datos):
        caras, largo = solidos(datos, lado)
        xs, ys = ([v[eje] for cara, _h in caras for v in cara] for eje in (0, 1))
        ident = datos["id"] + LADOS[lado]
        salida.append({
            "id": ident, "guid": ifc_guid(ident), "ifc_class": "IfcRailing",
            "name": f"Pasamanos {lado} de {datos['name']}", "level": datos.get("level", "Planta baja"),
            "material": "Acero", "type_name": "Pasamanos de rampa", "host": datos["id"],
            "params": {"base": datos["base"], "height": datos["handrail_height"], "railing_of": datos["id"],
                       "handrail_type": "pasamanos", "length": largo},
            "enums": {"PredefinedType": "BALUSTRADE" if datos["railing_type"] == "barandilla" else "HANDRAIL"},
            "psets": {"Pset_RailingCommon": {"Reference": "Pasamanos de rampa", "Height": datos["handrail_height"],
                                             "IsExternal": False},
                      "ARQ_Pasamanos": {"Rampa": datos["id"], "Lado": lado,
                                        "Prolongacion": datos["handrail_extend"],
                                        "Alturas": " y ".join(f"{a:.2f}" for a in alturas(datos)).replace(".", ",")}},
            "volume": face_volume(caras), "plan_area": (max(xs) - min(xs)) * (max(ys) - min(ys)),
            "quantities": {"Length": largo}, "faces": _faces_json(caras), "footprint": [],
        })
        salida[-1]["psets"]["ARQ_Pasamanos"].update(
            {"Soporte": RA.SOPORTES[datos["railing_type"]], "PiezasDeSoporte": len(soportes(datos, lado))})
    for lado in puestos(datos, "kerb"):
        locales, _dentro = zocalo_local(datos, lado)
        caras = _al_dibujo(datos, locales)
        largo = math.fsum(math.dist(a[:2], b[:2]) for a, b in zip(bordes(datos)[lado], bordes(datos)[lado][1:]))
        xs, ys = ([v[eje] for cara, _h in caras for v in cara] for eje in (0, 1))
        ident = datos["id"] + ZOCALOS[lado]
        salida.append({
            "id": ident, "guid": ifc_guid(ident), "ifc_class": "IfcRailing",
            "name": f"Zócalo {lado} de {datos['name']}", "level": datos.get("level", "Planta baja"),
            "material": "Hormigón armado", "type_name": "Zócalo de protección de rampa", "host": datos["id"],
            "params": {"base": datos["base"], "height": datos["kerb_height"], "railing_of": datos["id"],
                       "handrail_type": "zocalo", "length": largo},
            "enums": {"PredefinedType": "USERDEFINED"},
            "attributes": {"ObjectType": "Zócalo de protección"},
            "psets": {"Pset_RailingCommon": {"Reference": "Zócalo de rampa", "Height": datos["kerb_height"],
                                             "IsExternal": False},
                      "ARQ_Zocalo": {"Rampa": datos["id"], "Lado": lado, "Altura": datos["kerb_height"],
                                     "Espesor": ZOCALO_ANCHO}},
            "volume": face_volume(caras), "plan_area": (max(xs) - min(xs)) * (max(ys) - min(ys)),
            "quantities": {"Length": largo}, "faces": _faces_json(caras), "footprint": [],
        })
    return salida
