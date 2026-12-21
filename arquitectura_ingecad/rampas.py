# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: rampa BIM recta: datos, tramos y mesetas, símbolo en planta, sólido, DB-SUA 1, 4.3 y contrato IfcRamp.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Rampa BIM: un solo juego de datos del que salen la planta, el sólido y las
comprobaciones del DB-SUA 1, 4.3.

Sigue el patrón de ``escaleras``: los datos van en el XDATA de un INSERT cuyo
bloque son los trazos de la planta, y la identidad BIM es un UUID. Sin Qt.

Marco local: el origen es el arranque del primer tramo, en el eje de la rampa;
+x es el sentido de subida y la rampa ocupa |y| ≤ anchura/2. La meseta de
arranque queda en x < 0 y la de llegada tras el último tramo.

La pendiente manda: la longitud en planta es el desnivel dividido entre la
pendiente. Si pasa de la longitud máxima de tramo (9 m en itinerario
accesible, 15 m en los demás casos), la rampa se parte en tramos iguales con
mesetas intermedias. Ninguna medida se redondea.

Esta versión hace rampas rectas (``STRAIGHT_RUN_RAMP``; con mesetas
intermedias, ``TWO_STRAIGHT_RUN_RAMP`` en IFC si son dos tramos). Las rampas
con giro y las curvas quedan para más adelante. Los pasamanos se declaran
(``handrails``) y se comprueban, pero no se modelan en 3D.
"""
from __future__ import annotations

import hashlib
import json
import math
import uuid

from .geom.polygon import area
from .geom.soldadura import TOLERANCIA

CAPA = "ARQ-RAMPAS"
KIND = "ramp"
TIPOS = {"recta": "Recta"}
USOS = {"personas": "Personas", "vehiculos": "Aparcamiento: vehículos y personas"}
PASAMANOS = {"ninguno": "Ninguno", "un_lado": "En un lado", "ambos": "En ambos lados"}
#: Presupuesto del editor, no un límite del CTE: evita miles de tramos por un dato erróneo.
MAX_TRAMOS = 200

POR_DEFECTO = {
    "ramp_type": "recta",
    "width": 1.20,
    "rise": 0.50,
    "slope": 6.0,             # %
    "accessible": True,       # en un itinerario accesible
    "use": "personas",
    "max_run": 0.0,           # m; 0 = la longitud máxima de tramo de la norma
    "landing": 1.50,          # meseta entre tramos
    "start_landing": 1.20,    # superficie horizontal al principio
    "end_landing": 1.20,      # y al final
    "waist": 0.20,            # espesor de la losa, medido en vertical
    "handrails": "ambos",
    "rotation": 0.0,
    "mirrored": False,
    "base": 0.0,
    "name": "Rampa",
}
NUMERICOS = ("width", "rise", "slope", "max_run", "landing", "start_landing", "end_landing", "waist",
             "rotation", "base")
#: Nombre de cada dato en los mensajes (el usuario no ve las claves internas).
TITULOS = {"width": "anchura", "rise": "desnivel", "slope": "pendiente", "max_run": "longitud máxima de tramo",
           "landing": "meseta entre tramos", "start_landing": "superficie horizontal al principio",
           "end_landing": "superficie horizontal al final", "waist": "espesor de la losa", "rotation": "giro",
           "base": "cota", "x": "x", "y": "y", "accessible": "itinerario accesible", "mirrored": "simetría"}
LISTAS = {"ramp_type": (TIPOS, "tipo recta"), "use": (USOS, "uso personas o vehiculos"),
          "handrails": (PASAMANOS, "pasamanos ninguno, un_lado o ambos")}


def _real(valor, campo):
    campo = TITULOS.get(campo, campo)
    if isinstance(valor, bool):
        raise ValueError(f"Rampa: «{campo}» no es un número")
    try:
        numero = float(valor)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"Rampa: «{campo}» no es un número") from None
    if not math.isfinite(numero):
        raise ValueError(f"Rampa: «{campo}» no es finito")
    return numero


def tramo_maximo_norma(datos):
    """Longitud máxima de tramo del DB-SUA 1, 4.3.2 (m); None si no se limita."""
    if datos["use"] == "vehiculos" and not datos["accessible"]:
        return None
    return 9.0 if datos["accessible"] else 15.0


def normalizar(valores):
    """Datos completos y válidos; ValueError con un mensaje para el usuario."""
    datos = {**POR_DEFECTO, **(valores or {})}
    for campo in NUMERICOS:
        datos[campo] = _real(datos[campo], campo)
    for campo, (tabla, motivo) in LISTAS.items():
        if datos[campo] not in tabla:
            raise ValueError("Rampa: " + motivo)
    for campo in ("accessible", "mirrored"):
        if type(datos[campo]) is not bool:
            raise ValueError(f"Rampa: {TITULOS[campo]}: Sí o No")
    for campo in ("width", "rise", "slope", "waist", "landing"):
        if datos[campo] <= 0:
            raise ValueError(f"Rampa: {TITULOS[campo]} mayor que cero")
    for campo in ("max_run", "start_landing", "end_landing"):
        if datos[campo] < 0:
            raise ValueError(f"Rampa: {TITULOS[campo]} no menor que cero")
    if datos["slope"] > 100:
        raise ValueError("Rampa: pendiente de más del 100 %; para eso, una escalera")
    if 0 < datos["max_run"] < 0.5:
        raise ValueError("Rampa: un tramo de menos de 0,50 m no es un tramo")
    if datos["rise"] / (datos["slope"] / 100) / max(datos["max_run"] or math.inf, 0.5) > MAX_TRAMOS:
        raise ValueError(f"Rampa: más de {MAX_TRAMOS} tramos; revise el desnivel y la pendiente")
    datos["name"] = str(datos["name"]).strip() or "Rampa"
    return datos


# --- disposición ---------------------------------------------------------------

def longitud_inclinada(datos):
    """Longitud en planta de la parte en pendiente (todos los tramos), m."""
    return datos["rise"] / (datos["slope"] / 100.0)


def tramos(datos):
    """Número de tramos: los iguales y mínimos que caben en la longitud máxima."""
    maximo = datos["max_run"] or tramo_maximo_norma(datos)
    largo = longitud_inclinada(datos)
    if not maximo:
        return 1
    return max(1, math.ceil(largo / maximo - TOLERANCIA))


def disposicion(datos):
    """Tramos y mesetas en el marco local: [{"x0", "x1", "z0", "z1", "tipo"}] de abajo
    arriba; "tipo" es "tramo", "meseta" (entre tramos), "arranque" o "llegada".

    El arranque y la llegada son las superficies horizontales al principio y al
    final que pide la norma: suelo de la planta, no parte del sólido de la rampa."""
    n = tramos(datos)
    largo = longitud_inclinada(datos) / n
    sube = datos["rise"] / n
    piezas = []
    if datos["start_landing"] > TOLERANCIA:
        piezas.append({"tipo": "arranque", "x0": -datos["start_landing"], "x1": 0.0, "z0": 0.0, "z1": 0.0})
    x = 0.0
    for k in range(n):
        piezas.append({"tipo": "tramo", "x0": x, "x1": x + largo, "z0": k * sube, "z1": (k + 1) * sube})
        x += largo
        if k < n - 1:
            piezas.append({"tipo": "meseta", "x0": x, "x1": x + datos["landing"],
                           "z0": (k + 1) * sube, "z1": (k + 1) * sube})
            x += datos["landing"]
    if datos["end_landing"] > TOLERANCIA:
        piezas.append({"tipo": "llegada", "x0": x, "x1": x + datos["end_landing"],
                       "z0": datos["rise"], "z1": datos["rise"]})
    return piezas


def cuerpo(datos):
    """Las piezas que forman el sólido: tramos y mesetas intermedias."""
    return [p for p in disposicion(datos) if p["tipo"] in ("tramo", "meseta")]


def longitud_total(datos):
    """Longitud en planta de la rampa (tramos y mesetas intermedias), m."""
    piezas = cuerpo(datos)
    return piezas[-1]["x1"] - piezas[0]["x0"]


def perfil(datos):
    """Sección longitudinal (x, z) cerrada y antihoraria: la cara de pisada y, debajo,
    la losa de ``waist`` en vertical, sin bajar de la cota de arranque."""
    piezas = cuerpo(datos)
    superior = [(piezas[0]["x0"], piezas[0]["z0"])] + [(p["x1"], p["z1"]) for p in piezas]
    t = datos["waist"]
    inferior = []
    for (xa, za), (xb, zb) in zip(superior, superior[1:]):
        ya, yb = za - t, zb - t
        inferior.append((xa, max(0.0, ya)))
        if (ya < 0) != (yb < 0) and abs(yb - ya) > 0:
            xc = xa + (xb - xa) * (0.0 - ya) / (yb - ya)       # donde la losa toca el suelo
            if xa + TOLERANCIA < xc < xb - TOLERANCIA:
                inferior.append((xc, 0.0))
    inferior.append((superior[-1][0], max(0.0, superior[-1][1] - t)))
    contorno = inferior + superior[::-1]
    limpio = []
    for p in contorno:
        if not limpio or math.dist(p, limpio[-1]) > TOLERANCIA:
            limpio.append(p)
    if math.dist(limpio[0], limpio[-1]) <= TOLERANCIA:
        limpio.pop()
    # Vértices alineados en la base (z = 0) o en la pisada no se quitan: los comparten las caras.
    if area(limpio) < 0:
        limpio.reverse()
    return limpio


# --- planta --------------------------------------------------------------------

def _simetria(datos, punto):
    return (punto[0], -punto[1]) if datos.get("mirrored") else (punto[0], punto[1])


def a_planta(datos, punto):
    """Del marco local a planta: simetría, giro y posición guardados en la rampa."""
    x, y = _simetria(datos, punto)
    angulo = math.radians(datos["rotation"])
    coseno, seno = math.cos(angulo), math.sin(angulo)
    px, py = datos["position"]
    return (px + x * coseno - y * seno, py + x * seno + y * coseno)


def _rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def simbolo(datos):
    """Trazos locales del bloque: contorno, juntas entre tramos y mesetas, una diagonal
    por tramo (lo distingue de una meseta), la flecha de subida por el eje y los
    pasamanos declarados."""
    piezas = cuerpo(datos)
    w = datos["width"] / 2
    x0, x1 = piezas[0]["x0"], piezas[-1]["x1"]
    trazos = [{"points": _rect(x0, -w, x1, w), "closed": True}]
    for pieza in piezas[1:]:
        trazos.append({"points": [(pieza["x0"], -w), (pieza["x0"], w)], "closed": False})
    # Superficies horizontales de arranque y llegada (suelo de la planta), con una cruz.
    for zona in disposicion(datos):
        if zona["tipo"] in ("arranque", "llegada"):
            trazos.append({"points": _rect(zona["x0"], -w, zona["x1"], w), "closed": True})
            trazos.append({"points": [(zona["x0"], -w), (zona["x1"], w)], "closed": False})
            trazos.append({"points": [(zona["x0"], w), (zona["x1"], -w)], "closed": False})
    for pieza in piezas:
        if pieza["tipo"] != "tramo":
            continue
        a, b = pieza["x0"] + min(0.10, (pieza["x1"] - pieza["x0"]) / 4), pieza["x1"]
        punta = min(0.15, w / 2, (b - a) / 3)
        trazos.append({"points": [(a, 0.0), (b, 0.0)], "closed": False})
        trazos.append({"points": [(b - punta, punta / 2), (b, 0.0), (b - punta, -punta / 2)], "closed": False})
        # Tramo en pendiente: diagonales finas, como en los planos (distinguen tramo de meseta).
        trazos.append({"points": [(pieza["x0"], -w), (pieza["x1"], w)], "closed": False})
    if datos["handrails"] != "ninguno":
        lado = (w - 0.05,) if datos["handrails"] == "un_lado" else (w - 0.05, -(w - 0.05))
        for y in lado:
            trazos.append({"points": [(x0, y), (x1, y)], "closed": False})
    return [{"points": [[float(v) for v in p] for p in t["points"]], "closed": t["closed"]} for t in trazos]


def nombre_bloque(datos):
    contenido = json.dumps(simbolo(datos), sort_keys=True, separators=(",", ":"),
                           allow_nan=False).encode("utf-8")
    return "ARQ_RAM_" + hashlib.sha256(contenido).hexdigest()


def registro(punto, angulo, valores):
    """Datos para guardar: UUID nuevo, posición y giro del clic."""
    datos = normalizar(valores)
    x, y = (_real(punto[0], "x"), _real(punto[1], "y"))
    datos.update(kind=KIND, schema=1, id=uuid.uuid4().hex, ifc_class="IfcRamp",
                 position=[x, y], rotation=_real(angulo, "rotation"))
    return datos


def huella_planta(datos):
    """Polígono en planta de la rampa, sin arranque ni llegada (para el contrato)."""
    piezas = cuerpo(datos)
    w = datos["width"] / 2
    contorno = [a_planta(datos, p) for p in _rect(piezas[0]["x0"], -w, piezas[-1]["x1"], w)]
    return [contorno if area(contorno) > 0 else contorno[::-1]]


# --- sólido --------------------------------------------------------------------

def caras(datos):
    """Caras del sólido en coordenadas del dibujo: la sección longitudinal extruida a lo
    ancho. Un único cuerpo cerrado y orientado hacia fuera."""
    seccion = perfil(datos)
    w = datos["width"] / 2
    base = datos["base"]

    def vertice(x, y, z):
        px, py = a_planta(datos, (x, y))
        return (px, py, base + z)

    # La sección (x, z) es antihoraria vista desde -y; su cara en y = -w/2 mira a -y.
    izquierda = [vertice(x, -w, z) for x, z in seccion]
    derecha = [vertice(x, w, z) for x, z in seccion]
    salida = [(izquierda, []), (derecha[::-1], [])]
    n = len(seccion)
    for i in range(n):
        j = (i + 1) % n
        salida.append(([izquierda[j], izquierda[i], derecha[i], derecha[j]], []))
    if datos.get("mirrored"):
        # La simetría invierte la orientación de todas las caras.
        salida = [(cara[::-1], huecos) for cara, huecos in salida]
    return salida


def volumen(datos):
    return abs(area(perfil(datos))) * datos["width"]


def superficie_pisada(datos):
    """Superficie de la cara de pisada (en verdadera magnitud), m²."""
    return math.fsum(math.hypot(p["x1"] - p["x0"], p["z1"] - p["z0"]) for p in cuerpo(datos)) \
        * datos["width"]


# --- DB-SUA 1, 4.3 -------------------------------------------------------------

def pendiente_maxima(datos):
    """(pendiente máxima en %, texto del apartado) del DB-SUA 1, 4.3.1."""
    if datos["accessible"]:
        largo = longitud_inclinada(datos) / tramos(datos)
        if largo < 3.0 - TOLERANCIA:
            return 10.0, "itinerario accesible, tramo de menos de 3 m"
        if largo < 6.0 - TOLERANCIA:
            return 8.0, "itinerario accesible, tramo de menos de 6 m"
        return 6.0, "itinerario accesible, tramo de 6 m o más"
    if datos["use"] == "vehiculos":
        return 16.0, "aparcamiento, vehículos y personas"
    return 12.0, "caso general"


def pasamanos_exigido(datos):
    """'ninguno', 'un_lado' o 'ambos' según el DB-SUA 1, 4.3.4."""
    if datos["accessible"] and datos["slope"] >= 6.0 - 1e-9 and datos["rise"] > 0.185 + TOLERANCIA:
        return "ambos"
    if datos["slope"] >= 6.0 - 1e-9 and datos["rise"] > 0.55 + TOLERANCIA:
        return "un_lado"
    return "ninguno"


def comprobaciones(datos):
    """[(criterio, valor, límite, estado)] del DB-SUA 1, 4.3. El estado es CUMPLE,
    INCUMPLE o REVISAR (lo que depende de datos que el plugin no conoce, como la
    anchura de evacuación del DB-SI 3)."""
    salida = []

    def regla(criterio, valor, limite, cumple, revisar=False):
        salida.append((criterio, valor, limite, "CUMPLE" if cumple else ("REVISAR" if revisar else "INCUMPLE")))

    def m(valor):
        return f"{valor:.2f}".replace(".", ",") + " m"

    def pc(valor):
        return f"{valor:g}".replace(".", ",") + " %"

    maxima, caso = pendiente_maxima(datos)
    regla("Pendiente", pc(datos["slope"]), f"≤ {pc(maxima)} ({caso})", datos["slope"] <= maxima + 1e-9)
    n = tramos(datos)
    largo = longitud_inclinada(datos) / n
    limite = tramo_maximo_norma(datos)
    if limite is not None:
        regla("Longitud de cada tramo", m(largo), f"≤ {m(limite)}", largo <= limite + TOLERANCIA)
    a = datos["width"]
    if datos["accessible"]:
        regla("Anchura", m(a), "≥ 1,20 m (itinerario accesible)", a >= 1.20 - TOLERANCIA)
    else:
        regla("Anchura", m(a), "Según evacuación: DB-SI 3 y tabla 4.1 del DB-SUA 1",
              False, revisar=a >= 1.00 - TOLERANCIA)
    if n > 1:
        regla("Longitud de las mesetas intermedias", m(datos["landing"]), "≥ 1,50 m",
              datos["landing"] >= 1.50 - TOLERANCIA)
    if datos["accessible"]:
        for criterio, valor in (("Superficie horizontal al principio", datos["start_landing"]),
                                ("Superficie horizontal al final", datos["end_landing"])):
            regla(criterio, m(valor), "≥ 1,20 m", valor >= 1.20 - TOLERANCIA)
    exigido = pasamanos_exigido(datos)
    orden = ("ninguno", "un_lado", "ambos")
    if exigido != "ninguno":
        regla("Pasamanos", PASAMANOS[datos["handrails"]].lower(),
              ("continuo en ambos lados, incluidas las mesetas" if exigido == "ambos"
               else "continuo al menos en un lado"),
              orden.index(datos["handrails"]) >= orden.index(exigido))
    return salida


def estado(datos):
    """Estado peor de las comprobaciones (INCUMPLE > REVISAR > CUMPLE)."""
    estados = {e for *_r, e in comprobaciones(datos)}
    for candidato in ("INCUMPLE", "REVISAR"):
        if candidato in estados:
            return candidato
    return "CUMPLE"


def tipo_ifc(datos):
    """IfcRampTypeEnum (común a IFC4 e IFC4X3): uno o dos tramos rectos."""
    return {1: "STRAIGHT_RUN_RAMP", 2: "TWO_STRAIGHT_RUN_RAMP"}.get(tramos(datos), "USERDEFINED")


def nombre_tipo(datos):
    n = tramos(datos)
    return "Recta" + ("" if n == 1 else f", {n} tramos con mesetas")


# --- contrato .arqbim ------------------------------------------------------------

def leer(entidad):
    """Datos de una rampa del dibujo, con lo que IngeCAD le haya hecho (DESPLAZA, GIRA...)."""
    from .architectural import metadata
    from .frame import reconcile

    registro_ = metadata(entidad) or {}
    if registro_.get("kind") != KIND:
        raise ValueError("La entidad no es una rampa BIM")
    return normalizar(reconcile(entidad, registro_))


def elementos(dibujo, omitir=()):
    """Elementos IfcRamp del contrato: sólido, huella y cantidades."""
    from .architectural import metadata
    from .exchange import _faces_json, ifc_guid

    salida = []
    for entidad in dibujo.modelspace():
        if (metadata(entidad) or {}).get("kind") != KIND or entidad.dxf.handle in omitir:
            continue
        datos = leer(entidad)
        v = volumen(datos)
        if v <= 0:
            raise ValueError("Rampa sin geometría física: " + datos["name"])
        n = tramos(datos)
        tipo = tipo_ifc(datos)
        salida.append({
            "id": datos["id"],
            "guid": ifc_guid(datos["id"]),
            "ifc_class": "IfcRamp",
            "name": datos["name"],
            "level": datos.get("level", "Planta baja"),
            "material": "Hormigón armado",
            "type_name": nombre_tipo(datos),
            "params": dict(datos),
            "enums": {"PredefinedType": tipo},
            "attributes": {"ObjectType": nombre_tipo(datos)} if tipo == "USERDEFINED" else {},
            "psets": {
                "Pset_RampCommon": {
                    # IfcPlaneAngleMeasure: el ángulo, en la unidad del proyecto (radianes).
                    "RequiredSlope": math.atan(datos["slope"] / 100.0),
                    "HandicapAccessible": datos["accessible"],
                },
                "ARQ_Rampa": {
                    "Tipo": nombre_tipo(datos),
                    "Uso": USOS[datos["use"]],
                    "Anchura": datos["width"],
                    "Desnivel": datos["rise"],
                    "PendientePorcentaje": datos["slope"],
                    "Tramos": n,
                    "LongitudTramo": longitud_inclinada(datos) / n,
                    "Pasamanos": PASAMANOS[datos["handrails"]],
                    "ItinerarioAccesible": datos["accessible"],
                    "DBSUA": estado(datos),
                },
            },
            "volume": v,
            "plan_area": math.fsum(abs(area(p)) for p in huella_planta(datos)),
            "quantities": {"Length": longitud_total(datos), "Width": datos["width"],
                           "GrossArea": superficie_pisada(datos), "NetVolume": v},
            "faces": _faces_json(caras(datos)),
            "footprint": [[[list(p) for p in poligono], []] for poligono in huella_planta(datos)],
        })
    return salida
