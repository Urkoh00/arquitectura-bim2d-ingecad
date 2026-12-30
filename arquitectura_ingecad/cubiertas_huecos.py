# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ventanas de tejado y buhardillas (Python puro): sus datos, el hueco que abren en el
#   faldón y los sólidos que se levantan sobre él.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Ventanas de tejado y buhardillas de una cubierta.

Viven en la propia cubierta (``openings``): no hay una segunda fuente que se
pueda quedar atrás al moverla, copiarla o deshacer. Cada una guarda su punto,
en las coordenadas locales de la cubierta, y sus medidas; el faldón sobre el que
está se averigua siempre, nunca se guarda.

**Sistema de una pieza.** ``s`` corre a lo largo del alero, hacia la derecha
mirando cuesta arriba; ``d`` sube por el faldón, medida en planta; ``z`` es la
cota. El punto es el centro de la ventana o el centro del frente de la
buhardilla, en su cara exterior.

Todo son celdas de suelo y techo planos (``geom/solido_afin.py``), como la
cubierta: las paredes de la buhardilla nacen exactamente en la cara superior del
faldón y mueren en la inferior de su cubierta, sin huecos ni solapes.

Un cambio de la cubierta puede dejar una pieza fuera de su faldón. No se borra
ni se impide el cambio: queda **sin abrir**, con su motivo, hasta que quepa.
"""
from __future__ import annotations

import math
from copy import deepcopy

from . import cubiertas as C
from .geom import dominio_cubierta as D
from .geom import solido_afin as A
from .geom.soldadura import TOLERANCIA

CLAVE = "openings"
TIPOS = {"ventana": "Ventana de tejado", "buhardilla": "Buhardilla"}
APERTURAS = {"proyectante": "Proyectante", "giratoria": "Giratoria", "fija": "Fija"}
REMATES = {"dos_aguas": "A dos aguas", "un_agua": "A un agua", "plana": "Plana"}
PREDEFINIDOS = {"dos_aguas": "GABLE_ROOF", "un_agua": "SHED_ROOF", "plana": "FLAT_ROOF"}

#: valores iniciales, en metros; la pendiente, en m/m
INICIALES = {
    "ventana": {"tipo": "ventana", "name": "", "width": 0.78, "length": 1.18, "operation": "proyectante",
                "frame_width": 0.06, "u_value": None, "air_class": 0, "material": "Madera"},
    "buhardilla": {"tipo": "buhardilla", "name": "", "width": 1.80, "front_height": 1.20, "roof_shape": "dos_aguas",
                   "pitch": 0.50, "overhang": 0.20, "roof_thickness": 0.15, "wall_thickness": 0.15,
                   "win_width": 1.00, "win_height": 0.90, "win_sill": 0.30, "win_leaves": 2,
                   "u_value": None, "air_class": 0, "u_opaque": None,
                   "material": "Sin definir"},
}
MEDIDAS = {"width", "length", "frame_width", "front_height", "roof_thickness", "wall_thickness", "win_width", "win_height"}
NO_NEGATIVAS = {"pitch", "overhang", "win_sill"}
SOBRE_TEJA = 0.04        # m: lo que asoma el marco sobre el faldón
BAJO_TEJA = 0.10         # m: lo que entra el marco en el faldón
HOJA = 0.05              # m: ancho visible de la hoja
VIDRIO = 0.024           # m: espesor del vidrio
MINIMO = 0.20            # m: menor luz que se admite


def lista(modelo):
    return modelo.get(CLAVE) or []


def normalizar(datos):
    """Completa y comprueba una ventana o una buhardilla; el punto es aparte."""
    tipo = datos.get("tipo")
    if tipo not in TIPOS:
        raise ValueError("Pieza de cubierta desconocida: " + str(tipo))
    salida = {**INICIALES[tipo], **{k: v for k, v in datos.items() if k in INICIALES[tipo] or k in ("id", "xy", "mark")}}
    for clave in (MEDIDAS | NO_NEGATIVAS) & salida.keys():
        valor = salida[clave]
        if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
            raise ValueError(f"{TIPOS[tipo]}: medida no válida ({clave})")
        if valor < 0 or (clave in MEDIDAS and valor <= 0):
            raise ValueError(f"{TIPOS[tipo]}: las medidas deben ser positivas ({clave})")
        salida[clave] = float(valor)
    for clave in {"u_value", "u_opaque"} & salida.keys():
        u = salida[clave]
        if u is not None and (isinstance(u, bool) or not isinstance(u, (int, float)) or not 0 < u < 10):
            raise ValueError(f"{TIPOS[tipo]}: la U debe estar entre 0 y 10 W/m²K, o sin fijar")
    if isinstance(salida["air_class"], bool) or salida["air_class"] not in range(5):
        raise ValueError(f"{TIPOS[tipo]}: la clase de permeabilidad al aire es 1, 2, 3, 4 o sin declarar (0)")
    if "mark" in salida:                        # la pone MEMORIACARP
        salida["mark"] = str(salida["mark"] or "").strip()
    for clave in ("name", "material"):
        salida[clave] = str(salida[clave] or "").strip()
    if tipo == "ventana":
        if salida["operation"] not in APERTURAS:
            raise ValueError("Ventana de tejado: apertura desconocida")
        marco = salida["frame_width"] + (0.0 if salida["operation"] == "fija" else HOJA)
        if min(salida["width"], salida["length"]) - 2 * marco < MINIMO:
            raise ValueError("Ventana de tejado: con ese marco no queda vidrio; agrándela o reduzca el marco")
        return salida
    if salida["roof_shape"] not in REMATES:
        raise ValueError("Buhardilla: forma de cubierta desconocida")
    if isinstance(salida["win_leaves"], bool) or salida["win_leaves"] not in (1, 2):
        raise ValueError("Buhardilla: la ventana lleva una o dos hojas")
    if salida["roof_shape"] != "plana" and salida["pitch"] <= 0:
        raise ValueError("Buhardilla: su cubierta inclinada necesita pendiente positiva")
    luz = salida["width"] - 2 * salida["wall_thickness"]
    if luz < MINIMO:
        raise ValueError("Buhardilla: las paredes no dejan espacio dentro; agrande el ancho")
    if salida["win_width"] > luz + TOLERANCIA:
        raise ValueError("Buhardilla: la ventana es más ancha que su interior (%.2f m)" % luz)
    caida = salida["pitch"] * salida["overhang"] if salida["roof_shape"] == "dos_aguas" else 0.0
    if salida["front_height"] <= caida + TOLERANCIA:
        raise ValueError("Buhardilla: con ese vuelo su alero llega al faldón; dé más altura al frente")
    dintel = salida["win_sill"] + salida["win_height"]
    techo = salida["front_height"]
    if salida["roof_shape"] == "dos_aguas":
        techo += salida["pitch"] * (salida["width"] - salida["win_width"]) / 2
    if dintel > techo + TOLERANCIA:
        raise ValueError("Buhardilla: la ventana no cabe en el frente; llega a %.2f m y hay %.2f m" % (dintel, techo))
    return salida


def validar(registros):
    """Comprueba la lista guardada en la cubierta; no exige que las piezas quepan."""
    if not isinstance(registros, list):
        raise ValueError("Las piezas de la cubierta no son una lista")  # noqa: TRY004
    for pieza in registros:
        if not isinstance(pieza, dict):
            raise ValueError("Pieza de cubierta mal formada")  # noqa: TRY004
        punto = pieza.get("xy")
        if (not isinstance(punto, (list, tuple)) or len(punto) != 2
                or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in punto)):
            raise ValueError("Pieza de cubierta sin posición válida")
        completa = normalizar(pieza)
        if set(pieza) - set(completa):
            raise ValueError("Pieza de cubierta con datos desconocidos: " + ", ".join(sorted(set(pieza) - set(completa))))
        if any(completa[clave] != valor for clave, valor in pieza.items()):
            raise ValueError("Pieza de cubierta con datos incompletos")
        # Un dato que añada una versión posterior toma su valor inicial: el dibujo anterior se sigue leyendo.
        pieza.update({clave: valor for clave, valor in completa.items() if clave not in pieza})


# ------------------------------------------------------------------ geometría

class Sitio:
    """Dónde está una pieza: su faldón, sus ejes y la cota de su punto."""

    def __init__(self, faceta, punto):
        self.faceta, self.punto, self.plano = faceta, tuple(punto), faceta["plane"]
        gradiente = self.plano["gradient"]
        self.m = math.hypot(*gradiente)
        if self.m > TOLERANCIA:
            sube = (gradiente[0] / self.m, gradiente[1] / self.m)
        else:
            # Sin pendiente no hay cuesta: se orienta con el lado más largo del contorno.
            a, b = max(D.segmentos(faceta["outer"]), key=lambda lado: math.dist(*lado))
            largo = math.dist(a, b)
            sube = (-(b[1] - a[1]) / largo, (b[0] - a[0]) / largo)
        self.d, self.s = sube, (sube[1], -sube[0])
        self.z = C.cota(self.plano, self.punto)
        self.factor = math.sqrt(1 + self.m * self.m)

    def xy(self, s, d):
        return tuple(self.punto[i] + s * self.s[i] + d * self.d[i] for i in (0, 1))

    def anillo(self, puntos):
        return [self.xy(*p) for p in puntos]

    def techo(self, z, por_s=0.0, por_d=0.0):
        """Plano que pasa a ``z`` sobre el punto y sube ``por_s`` y ``por_d`` en cada eje."""
        return {"point": [*self.punto, self.z + z],
                "gradient": [por_s * self.s[i] + por_d * self.d[i] for i in (0, 1)]}

    def faldon(self, z=0.0):
        return self.techo(z, 0.0, self.m)


def situar(modelo, punto):
    """El ``Sitio`` de un punto local de la cubierta, o un motivo."""
    for faceta in modelo["solution"]["facets"]:
        if D.contiene(punto, faceta["outer"]) and not any(D.contiene(punto, h) for h in faceta["holes"]):
            return Sitio(faceta, punto)
    raise ValueError("está fuera de los faldones")


def donde(poligono, alto, bajo):
    """Parte del polígono en la que el plano ``alto`` no baja de ``bajo``."""
    salida = []
    for a, b in D.segmentos(list(poligono)):
        da, db = (A.altura(alto, p) - A.altura(bajo, p) for p in (a, b))
        if da >= 0:
            salida.append(a)
        if (da < 0) != (db < 0):
            t = da / (da - db)
            salida.append(tuple(a[i] + t * (b[i] - a[i]) for i in (0, 1)))
    salida = D.limpiar(salida)
    return salida if len(salida) >= 3 and D.area(salida) > TOLERANCIA ** 2 else []


def _dentro(sitio, poligonos, que):
    """Exige que los polígonos estén enteros en el faldón."""
    celdas = D.celdas(sitio.faceta["outer"], sitio.faceta["holes"])
    for poligono in poligonos:
        cubierto = math.fsum(abs(D.area(r)) for c in celdas if (r := D.interseccion(c, poligono)))
        perimetro = math.fsum(math.dist(a, b) for a, b in D.segmentos(poligono))
        if D.area(poligono) - cubierto > TOLERANCIA * max(1.0, perimetro) * 10:
            raise ValueError(que)


def _ventana(sitio, v):
    """{'hueco', 'planta', 'piezas'} de una ventana de tejado."""
    ancho, largo = v["width"] / 2, v["length"] / sitio.factor / 2
    rect = lambda q: sitio.anillo([(-ancho + q, -largo + q / sitio.factor), (ancho - q, -largo + q / sitio.factor),
                                   (ancho - q, largo - q / sitio.factor), (-ancho + q, largo - q / sitio.factor)])
    hueco = rect(0.0)
    _dentro(sitio, [hueco], "se sale de su faldón")
    k = sitio.factor

    def aro(fuera, dentro, bajo, alto):
        a, b = rect(fuera), rect(dentro)
        return [([a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]], sitio.faldon(bajo * k), sitio.faldon(alto * k))
                for i in range(4)]

    marco = v["frame_width"]
    piezas = [("Marco", "frame", v["material"] or "Madera", aro(0.0, marco, -BAJO_TEJA, SOBRE_TEJA))]
    borde = marco
    if v["operation"] != "fija":
        borde = marco + HOJA
        piezas.append(("Hoja", "leaf", v["material"] or "Madera", aro(marco, borde, -BAJO_TEJA / 2, SOBRE_TEJA - 0.01)))
    piezas.append(("Vidrio", "glass", "Vidrio", [(rect(borde), sitio.faldon(-VIDRIO * k), sitio.faldon(0.0))]))
    planta = [(hueco, True), (rect(borde), True)]
    esquinas = rect(borde)
    if v["operation"] == "proyectante":
        planta.append(([esquinas[0], sitio.xy(0.0, largo - borde / k), esquinas[1]], False))
    elif v["operation"] == "giratoria":
        planta.append(([sitio.xy(-ancho + borde, 0.0), sitio.xy(ancho - borde, 0.0)], False))
    return {"hueco": hueco, "ocupa": [hueco], "planta": planta, "piezas": piezas}


def _buhardilla(sitio, b):
    """{'hueco', 'planta', 'frente', 'mejillas', 'cubierta'} de una buhardilla."""
    m, alto, e = sitio.m, b["front_height"], b["wall_thickness"]
    if m <= TOLERANCIA:
        raise ValueError("necesita un faldón con pendiente")
    ancho, vuelo, grueso = b["width"] / 2, b["overhang"], b["roof_thickness"]
    forma, p = b["roof_shape"], b["pitch"]
    if forma == "un_agua" and p >= m - 1e-6:
        raise ValueError("su cubierta a un agua debe tener menos pendiente que el faldón")
    if b["win_sill"] < m * e + TOLERANCIA:
        raise ValueError("el antepecho de su ventana queda bajo el faldón por dentro; súbalo a %.2f m" % (m * e + 0.05))
    if forma == "dos_aguas":
        cumbrera = alto + p * ancho
        # lado izquierdo (s < 0) sube hacia s = 0; el derecho baja
        aguas = [(-ancho - vuelo, 0.0, sitio.techo(cumbrera, p, 0.0)), (0.0, ancho + vuelo, sitio.techo(cumbrera, -p, 0.0))]
        fondo = (cumbrera + grueso) / m
    else:
        sube = p if forma == "un_agua" else 0.0
        aguas = [(-ancho - vuelo, ancho + vuelo, sitio.techo(alto, 0.0, sube))]
        fondo = (alto + grueso) / (m - sube)
    fondo += 1.0                                     # sobra: lo recorta el propio faldón
    faldon = sitio.faldon()
    sobre = lambda plano, z: {"point": [*plano["point"][:2], plano["point"][2] + z], "gradient": plano["gradient"]}
    rect = lambda s0, s1, d0, d1: sitio.anillo([(s0, d0), (s1, d0), (s1, d1), (s0, d1)])

    def entre(s0, s1, d0, d1):
        """(polígono, techo interior) de una franja, partida por la cumbrera."""
        for a, c, plano in aguas:
            x0, x1 = max(s0, a), min(s1, c)
            if x1 - x0 > TOLERANCIA:
                yield rect(x0, x1, d0, d1), plano

    cubierta, apoyo = [], []
    for a, c, plano in aguas:
        visible = donde(rect(a, c, -vuelo, fondo), sobre(plano, grueso), faldon)
        if not visible:
            raise ValueError("su cubierta no asoma del faldón")
        libre = donde(visible, plano, faldon)
        apoyada = donde(visible, faldon, plano)
        if libre:
            cubierta.append((libre, plano, sobre(plano, grueso)))
        if apoyada:
            cubierta.append((apoyada, faldon, sobre(plano, grueso)))
        apoyo.append(D.interseccion(visible, rect(a, c, 0.0, fondo)))
    _dentro(sitio, apoyo, "no cabe en su faldón: su cubierta llega más allá de la cumbrera, del alero o de una lima")

    luz, hv = b["win_width"] / 2, (b["win_sill"], b["win_sill"] + b["win_height"])
    frente, entero = [], []
    for s0, s1 in ((-ancho, -luz), (-luz, luz), (luz, ancho)):
        for poligono, plano in entre(s0, s1, 0.0, e):
            entero.append((poligono, faldon, plano))
            if s0 == -luz:
                z0, z1 = (A.horizontal(sitio.z + h) for h in hv)
                frente.append((poligono, faldon, z0))
                if donde(poligono, plano, sobre(z1, TOLERANCIA)):
                    frente.append((poligono, z1, plano))
            else:
                frente.append((poligono, faldon, plano))
    mejillas = []
    for s0, s1 in ((-ancho, -ancho + e), (ancho - e, ancho)):
        mejillas.append([(r, faldon, plano) for poligono, plano in entre(s0, s1, e, fondo)
                         if (r := donde(poligono, plano, faldon))])
    if not all(mejillas):
        raise ValueError("no le quedan paredes laterales: dé más altura al frente")
    dentro = ancho - e
    if forma == "dos_aguas":
        fin = lambda s: (cumbrera - p * abs(s)) / m
        contorno = [(-dentro, e), (dentro, e), (dentro, fin(dentro)), (0.0, fin(0.0)), (-dentro, fin(dentro))]
    else:
        hasta = alto / (m - sube)
        contorno = [(-dentro, e), (dentro, e), (dentro, hasta), (-dentro, hasta)]
    hueco = sitio.anillo(contorno)
    contornos = [(c, True) for c in apoyo]
    planta = [(rect(-ancho, ancho, 0.0, e), True), (hueco, True), *contornos,
              ([sitio.xy(-ancho - vuelo, 0.0), sitio.xy(-ancho - vuelo, -vuelo), sitio.xy(ancho + vuelo, -vuelo),
                sitio.xy(ancho + vuelo, 0.0)], False),
              ([sitio.xy(-luz, 0.0), sitio.xy(-luz, e)], False), ([sitio.xy(luz, 0.0), sitio.xy(luz, e)], False),
              ([sitio.xy(-luz, e / 2), sitio.xy(luz, e / 2)], False)]
    return {"hueco": hueco, "ocupa": apoyo, "planta": planta, "frente": frente, "frente_entero": entero,
            "mejillas": mejillas, "cubierta": cubierta}


def trazar(modelo, pieza):
    """Geometría local de una pieza, o ``ValueError`` con el motivo por el que no cabe."""
    pieza = normalizar(pieza)
    sitio = situar(modelo, pieza["xy"])
    return sitio, (_ventana if pieza["tipo"] == "ventana" else _buhardilla)(sitio, pieza)


def resolver(modelo):
    """[(pieza, sitio, trazado, motivo)]. Con motivo, la pieza no se abre ni se exporta."""
    salida, puestas = [], []
    for pieza in lista(modelo):
        try:
            sitio, trazado = trazar(modelo, pieza)
            for otra, ocupa in puestas:
                if any(abs(D.area(r)) > 1e-6 for a in ocupa for b in trazado["ocupa"] if (r := D.interseccion(a, b))):
                    raise ValueError("se solapa con «%s»" % nombre(otra))
        except ValueError as error:
            salida.append((pieza, None, None, str(error)))
            continue
        puestas.append((pieza, trazado["ocupa"]))
        salida.append((pieza, sitio, trazado, ""))
    return salida


def comprobar(modelo, identificador):
    """Motivo por el que esa pieza no cabe, o cadena vacía.

    Se mira la última: si tropieza con otra, la que sobra es la que se está poniendo."""
    modelo = {**modelo, CLAVE: sorted(lista(modelo), key=lambda pieza: pieza["id"] == identificador)}
    return next((motivo for pieza, _s, _t, motivo in resolver(modelo) if pieza["id"] == identificador), "ya no existe")


def abiertos(modelo):
    """Anillos locales de los huecos que se abren: [(anillo, id del faldón)]."""
    return [(t["hueco"], s.faceta["id"]) for _p, s, t, motivo in resolver(modelo) if not motivo]


def faceta_perforada(faceta, huecos):
    """Copia del faldón cuyos patios incluyen los huecos que tiene abiertos."""
    propios = [list(reversed(h)) for h, ident in huecos if ident == faceta["id"]]
    return {**faceta, "holes": [*faceta["holes"], *propios]} if propios else faceta


def _cm(valor):
    return f"{valor:.2f}".replace(".", ",")


def nombre(pieza):
    """El del usuario o, si no lo hay, el tipo y sus medidas."""
    if pieza.get("name"):
        return pieza["name"]
    alto = pieza["length"] if pieza["tipo"] == "ventana" else pieza["front_height"]
    return f"{TIPOS[pieza['tipo']]} {_cm(pieza['width'])} × {_cm(alto)}"


def perdida(modelo):
    """Lo que los huecos quitan a la cubierta: área inclinada, área en planta y volumen."""
    real = plano = volumen = 0.0
    for _pieza, sitio, trazado, motivo in resolver(modelo):
        if motivo:
            continue
        area = D.area(trazado["hueco"])
        grueso = modelo["thickness"]["value"]
        if modelo["thickness"]["direction"] == "normal":
            grueso *= sitio.factor
        plano += area
        real += area * sitio.factor
        volumen += area * grueso
    return {"area_planta": plano, "area_faldones": real, "volumen": volumen}


def energia(modelo):
    """Lo que cada pieza abierta aporta a la envolvente, en el dibujo:
    {'pieza', 'anillo', 'ventana': área, 'opaco': área} (m² reales, no en planta)."""
    ox, oy = modelo["origin_xy"]
    salida = []
    for pieza, _sitio, trazado, motivo in resolver(modelo):
        if motivo:
            continue
        opaco = 0.0
        if pieza["tipo"] == "ventana":
            vidriera = pieza["width"] * pieza["length"]
        else:
            vidriera, e = pieza["win_width"] * pieza["win_height"], pieza["wall_thickness"]
            volumen = lambda celdas: math.fsum(D.area(p) * (A.altura(t, D.centroide(p)) - A.altura(s, D.centroide(p)))
                                               for p, s, t in celdas)
            opaco = math.fsum(volumen(c) / e for c in (trazado["frente"], *trazado["mejillas"]))
            for poligono, _bajo, alto in trazado["cubierta"]:
                dentro = D.interseccion(poligono, trazado["hueco"])
                if len(dentro) >= 3:
                    opaco += abs(D.area(dentro)) * math.sqrt(1 + math.fsum(g * g for g in alto["gradient"]))
        salida.append({"pieza": pieza, "anillo": [(x + ox, y + oy) for x, y in trazado["hueco"]],
                       "ventana": vidriera, "opaco": opaco})
    return salida


# ---------------------------------------------------------- edición de la lista

def poner(modelo, pieza):
    """Copia de la cubierta con la pieza añadida o cambiada por su ``id``. No toca la solución."""
    nuevo = deepcopy(modelo)
    pieza = normalizar(pieza)
    if not pieza.get("id") or "xy" not in pieza:
        raise ValueError("La pieza necesita identidad y posición")
    pieza["xy"] = [float(v) for v in pieza["xy"]]
    actuales = [dict(p) for p in lista(nuevo)]
    posicion = next((i for i, p in enumerate(actuales) if p["id"] == pieza["id"]), None)
    if posicion is None:
        actuales.append(pieza)
    elif "mark" in actuales[posicion] and any(pieza.get(k) != v for k, v in actuales[posicion].items() if k not in ("xy", "mark")):
        # Ya no es la misma carpintería: su marca la vuelve a dar MEMORIACARP.
        actuales[posicion] = {k: v for k, v in pieza.items() if k != "mark"}
    else:
        actuales[posicion] = pieza
    nuevo[CLAVE] = actuales
    return nuevo


def quitar(modelo, identificador):
    nuevo = deepcopy(modelo)
    restantes = [p for p in lista(nuevo) if p["id"] != identificador]
    if restantes:
        nuevo[CLAVE] = restantes
    else:
        nuevo.pop(CLAVE, None)
    return nuevo


def transformar(nuevo, modelo, afin):
    """Piezas de ``modelo`` llevadas por la misma transformación que su cubierta (en ``nuevo``)."""
    if not lista(modelo):
        return
    alzado = abs(afin.kz - afin.scale) > TOLERANCIA
    salida = []
    for pieza in lista(modelo):
        pieza = deepcopy(pieza)
        punto = afin.point([modelo["origin_xy"][i] + pieza["xy"][i] for i in (0, 1)])
        pieza["xy"] = [punto[i] - nuevo["origin_xy"][i] for i in (0, 1)]
        if abs(afin.scale - 1.0) > TOLERANCIA or alzado:
            if alzado:
                raise ValueError("Una cubierta con ventanas o buhardillas requiere la misma escala en planta y altura")
            for clave in (MEDIDAS | {"overhang", "win_sill"}) & pieza.keys():
                pieza[clave] *= afin.scale
        salida.append(pieza)
    nuevo[CLAVE] = salida
