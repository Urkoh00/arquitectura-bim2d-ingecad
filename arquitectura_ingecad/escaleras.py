# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: escalera BIM (recta, en L, en U o por su recorrido): datos, trazado en planta, sólido y DB-SUA 1, 4.
"""Escalera BIM: un solo juego de datos del que salen la planta, el sólido y las
comprobaciones del DB-SUA.

Sin dependencias de Qt. Los datos se guardan en el XDATA de un INSERT (como el
mobiliario): sus trazos son un bloque compartido por geometría y la identidad
BIM es un UUID. Ninguna medida se redondea; la contrahuella es el desnivel
dividido entre el número de peldaños.

Marco local: el origen es el centro del primer peldaño (arranque) y el eje +x
es el sentido de subida del primer tramo. En L y U el giro es a la izquierda
(+y); una escalera a la derecha se guarda con ``mirrored`` igual que un bloque
con simetría, de modo que SIMETRÍA de IngeCAD y la ficha dicen lo mismo.

Una escalera «por su recorrido» guarda en ``path`` su eje en ese mismo marco. Esa
y las de L y U con peldaños compensados (``corner``) se calculan en
``escaleras_trazado``; la de caracol (giro ``turn`` alrededor de un núcleo de radio
``core``), en ``escaleras_caracol``; los pasamanos, en ``escaleras_pasamanos``.
"""
from .indice_orden import entidades as entidades_de_orden
import hashlib
import json
import math
import uuid

from . import escaleras_trazado as T
from .geom.polygon import area, convex_parts, is_convex
from .geom.regiones import ring
from .geom.soldadura import TOLERANCIA
from .incidencias_ejecucion import primero

CAPA = "ARQ-ESCALERAS"
KIND = "stair"
# Presupuesto geométrico del editor, no un límite del CTE. Evita reservar millones de peldaños.
MAX_CONTRAHUELLAS = 10000
TIPOS = {"recta": "Recta", "l": "En L (meseta en esquina)", "u": "En U (meseta de media vuelta)",
         "trazado": "Por su recorrido", "caracol": "De caracol"}
ESQUINAS = {"meseta": "Meseta", "compensada": "Peldaños compensados",
            "diagonal": "Meseta partida en diagonal", "abanico": "Meseta en abanico"}
#: Esquinas de una L cuya meseta cuadrada se parte en peldaños que convergen en la
#: esquina interior: ángulos de sus contrahuellas, en fracciones del giro.
PARTIDAS = {"diagonal": (0.5,), "abanico": (1 / 3, 2 / 3)}
#: En U, la meseta de media vuelta se parte desde el centro del extremo del ojo: en
#: diagonal, con contrahuellas a las dos esquinas exteriores (3 peldaños); en abanico,
#: cada 36° (5 peldaños). Fracciones de la media vuelta; None = la esquina exterior.
PARTIDAS_U = {"diagonal": (None, None), "abanico": (0.2, 0.4, 0.6, 0.8)}
PASAMANOS = {"ninguno": "Ninguno", "pasamanos": "Pasamanos en la pared", "barandilla": "Barandilla"}
HUECOS = {"no": "No abrirlo", "todo": "Todo lo que ocupa la escalera", "altura": "Solo donde faltan 2,20 m de altura libre"}
USOS = {"general": "Uso general", "restringido": "Uso restringido"}
#: Tipo IFC (IfcStairTypeEnum, común a IFC4 e IFC4X3) de cada forma.
TIPO_IFC = {"recta": "STRAIGHT_RUN_STAIR", "l": "QUARTER_TURN_STAIR", "u": "HALF_TURN_STAIR",
            "l_partida": "QUARTER_WINDING_STAIR",
            "caracol": "SPIRAL_STAIR"}

#: Valores por defecto: vivienda de uso general con ascensor no obligatorio.
POR_DEFECTO = {
    "stair_type": "recta",
    "width": 1.00,
    "rise": 2.80,
    "risers": 16,
    "going": 0.28,
    "use": "general",
    "public": False,
    "lift": False,
    "waist": 0.15,
    "gap": 0.10,
    "landing": 1.00,
    "rotation": 0.0,
    "mirrored": False,
    "base": 0.0,
    "name": "Escalera",
    "corner": "meseta",
    "winders": 3.0,
    "path": [],
    "handrail_inner": "ninguno",
    "handrail_outer": "ninguno",
    "handrail_height": 0.95,
    "handrail_extend": 0.30,
    "slab_hole": "no",
    "turn": 300.0,
    "core": 0.10,
}
NUMERICOS = ("width", "rise", "going", "waist", "gap", "landing", "rotation", "base", "winders",
             "handrail_height", "handrail_extend", "turn", "core")
LISTAS = {"stair_type": (TIPOS, "tipo recta, l, u, trazado o caracol"), "use": (USOS, "uso general o restringido"),
          "corner": (ESQUINAS, "esquinas con meseta, compensada, diagonal o abanico"), "handrail_inner": (PASAMANOS, "pasamanos no válido"),
          "handrail_outer": (PASAMANOS, "pasamanos no válido"), "slab_hole": (HUECOS, "hueco del forjado: no, todo o altura")}


def _real(valor, campo):
    if isinstance(valor, bool):
        raise ValueError(f"Escalera: «{campo}» no es un número")
    try:
        numero = float(valor)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"Escalera: «{campo}» no es un número") from None
    if not math.isfinite(numero):
        raise ValueError(f"Escalera: «{campo}» no es finito")
    return numero


def peldanos_recomendados(desnivel, maxima=0.175):
    """Menor número de peldaños cuya contrahuella no supera ``maxima``."""
    desnivel = _real(desnivel, 'rise')
    maxima = _real(maxima, 'contrahuella máxima')
    if desnivel <= 0 or maxima <= 0:
        raise ValueError('Escalera: el desnivel y la contrahuella máxima deben ser positivos')
    if desnivel > maxima * MAX_CONTRAHUELLAS:
        # Se comprueba antes de dividir: un número finito puede desbordar a infinito.
        raise ValueError(f'Escalera: el desnivel exige más de {MAX_CONTRAHUELLAS} contrahuellas')
    return max(3, math.ceil(desnivel / maxima - TOLERANCIA))


def normalizar(valores):
    """Datos completos y válidos; levanta ValueError con un mensaje para el usuario."""
    datos = {**POR_DEFECTO, **(valores or {})}
    for campo in NUMERICOS:
        datos[campo] = _real(datos[campo], campo)
    peldaños = _real(datos['risers'], 'risers')
    if isinstance(datos['risers'], bool) or not peldaños.is_integer():
        raise ValueError('Escalera: el número de peldaños debe ser entero')
    if peldaños > MAX_CONTRAHUELLAS:
        raise ValueError(f'Escalera: máximo {MAX_CONTRAHUELLAS} contrahuellas por elemento')
    datos['risers'] = int(peldaños)
    for campo, (tabla, motivo) in LISTAS.items():
        if datos[campo] not in tabla:
            raise ValueError("Escalera: " + motivo)
    for campo in ("public", "lift", "mirrored"):
        if type(datos[campo]) is not bool:
            raise ValueError(f'Escalera: «{campo}» debe ser lógico')
    for campo in ("width", "rise", "going", "waist", "landing"):
        if datos[campo] <= 0:
            raise ValueError(f"Escalera: «{campo}» debe ser positivo")
    if datos["gap"] < 0:
        raise ValueError("Escalera: el ojo no puede ser negativo")
    if not 0 <= datos["winders"] <= 20:
        raise ValueError("Escalera: entre 0 y 20 peldaños compensados a cada lado de la esquina")
    if not 0.5 <= datos["handrail_height"] <= 1.5 or not 0 <= datos["handrail_extend"] <= 1:
        raise ValueError("Escalera: pasamanos entre 0,50 y 1,50 m de alto, prolongado como mucho 1 m")
    if datos["corner"] in PARTIDAS and datos["stair_type"] not in ("l", "u"):
        raise ValueError("Escalera: la meseta partida en diagonal o en abanico es de las escaleras en L o en U")
    minimo = {"recta": 2, "trazado": 3, "caracol": 3}.get(datos["stair_type"], 4)
    if datos["corner"] in PARTIDAS:
        minimo = 4 + len((PARTIDAS_U if datos["stair_type"] == "u" else PARTIDAS)[datos["corner"]])
    if datos["risers"] < minimo:
        raise ValueError(f"Escalera: al menos {minimo} peldaños para este tipo")
    datos["name"] = str(datos["name"]).strip() or "Escalera"
    if datos["stair_type"] == "trazado":
        datos["path"] = [list(p) for p in T.limpiar(datos["path"])]
        if math.dist(datos["path"][0], (0, 0)) > 1e-6 or abs(datos["path"][1][1]) > 1e-6 or datos["path"][1][0] <= 0:
            raise ValueError("Escalera: el recorrido empieza en el arranque y sube hacia +x")
    else:
        datos["path"] = []
    if por_trazado(datos):
        resuelta = _resolver(datos)            # lo que no se puede construir se dice aquí
        try:
            ring(T.franja(resuelta["trazado"], resuelta["lineas"][0], resuelta["lineas"][-1]))
        except ValueError:
            raise ValueError("Escalera: el recorrido se cruza consigo mismo") from None
        if (datos["stair_type"] == "trazado" and datos["corner"] == "compensada") or datos["stair_type"] == "caracol":
            datos["going"] = resuelta["huella"]
    return datos


# --- Escalera por su recorrido ----------------------------------------------------

def por_trazado(datos):
    """Las de L y U con meseta conservan su cálculo de siempre."""
    return datos["stair_type"] in ("trazado", "caracol") or (
        datos["stair_type"] in ("l", "u") and datos.get("corner") == "compensada")


def recorrido(datos):
    """Eje de la escalera en su marco local. El de una L o una U compensada sale de su huella."""
    if datos["stair_type"] == "trazado":
        return datos["path"]
    a, medio = datos["width"], datos["width"] / 2
    largo = (datos["risers"] - 1) * datos["going"]
    radio = min(medio, T.A_50)
    vueltas, ojo = (1, 0.0) if datos["stair_type"] == "l" else (2, datos["gap"])
    lado = (largo - vueltas * radio * math.pi / 2 - ojo) / 2
    if lado < 0.05:
        raise ValueError("Escalera: faltan peldaños para dar la vuelta con esta anchura")
    if vueltas == 1:
        return [[0.0, 0.0], [lado + medio, 0.0], [lado + medio, lado + medio]]
    return [[0.0, 0.0], [lado + medio, 0.0], [lado + medio, a + ojo], [0.0, a + ojo]]


def _resolver(datos):
    """Trazado, contrahuellas y huella real de una escalera por su recorrido."""
    if datos["stair_type"] == "caracol":
        from .escaleras_caracol import Espiral, contrahuellas

        eje = Espiral(datos["width"], datos["core"], datos["turn"])
        lineas, huella_ = contrahuellas(eje, datos["risers"])
        return {"trazado": eje, "lineas": lineas, "huella": huella_, "cuentas": [datos["risers"]]}
    eje = T.Trazado(recorrido(datos), datos["width"])
    if datos["corner"] == "compensada":
        lineas, huella_ = T.compensada(eje, datos["risers"], datos["winders"])
        cuentas = [datos["risers"]]
    else:
        lineas, huella_, cuentas = T.con_mesetas(eje, datos["risers"], datos["going"])
    return {"trazado": eje, "lineas": lineas, "huella": huella_, "cuentas": cuentas}


def huella(datos):
    """Huella real, medida en la línea de huella."""
    return _resolver(datos)["huella"] if por_trazado(datos) else datos["going"]


def _disposicion_trazado(datos):
    r, c = _resolver(datos), contrahuella(datos)
    eje, lineas = r["trazado"], r["lineas"]
    salida = {"tramos": [], "mesetas": [], "trazado": eje, "lineas": lineas}
    curva = eje.curva(eje.huella_en() if datos["corner"] == "compensada" else eje.ancho / 2)
    previas = 0
    for cuenta in r["cuentas"]:
        propias = lineas[previas:previas + cuenta]
        if previas:
            salida["mesetas"].append({"contorno": T.franja(eje, lineas[previas - 1], propias[0]), "cota": previas * c})
        camino = [propias[0].punto, *(p for s, p in curva.muestras() if propias[0].s + 1e-6 < s < propias[-1].s - 1e-6),
                  propias[-1].punto]
        salida["tramos"].append({
            "peldanos": cuenta,
            "huellas": [{"contorno": T.franja(eje, a, b), "cota": (previas + k) * c}
                        for k, (a, b) in enumerate(zip(propias, propias[1:]), 1)],
            "contrahuellas": [(v.derecha, v.izquierda) for v in propias],
            "eje": camino, "largo": propias[-1].s - propias[0].s,
            "contorno": T.franja(eje, propias[0], propias[-1]) if cuenta > 1 else []})
        previas += cuenta
    salida["camino"] = [p for _s, p in curva.muestras()]
    return salida


def partida(datos):
    """Fracciones del giro de las contrahuellas de una meseta partida, o ()."""
    if datos["stair_type"] == "u":
        return PARTIDAS_U.get(datos.get("corner"), ())
    return PARTIDAS.get(datos.get("corner"), ()) if datos["stair_type"] == "l" else ()


def abanico_u(datos):
    """Meseta partida de una U, en el marco local: (centro, [(ángulo, punto del borde)],
    rectángulo). El centro es el del extremo del ojo; los ángulos se miden desde -y,
    pasando por +x, hasta +y (0 a π), y el primero y el último son los de los tramos.

    La meseta partida tiene el fondo de la anchura: así sus contrahuellas llegan a
    las esquinas exteriores."""
    a, h, medio = datos["width"], datos["going"], datos["width"] / 2
    largo = (tramos(datos)[0] - 1) * h
    gap = datos["gap"]
    centro = (largo, medio + gap / 2)
    alto = a + gap / 2                         # del centro a los lados de arriba y de abajo
    esquina = math.atan2(a, alto)              # ángulo de la esquina exterior inferior

    def borde(t):
        dx, dy = math.sin(t), -math.cos(t)
        tramos_ = [alto / -dy if dy < -TOLERANCIA else math.inf, alto / dy if dy > TOLERANCIA else math.inf,
                   a / dx if dx > TOLERANCIA else math.inf]
        k = min(tramos_)
        return (centro[0] + dx * k, centro[1] + dy * k)

    angulos = [0.0]
    for f in partida(datos):
        angulos.append(math.pi * f if f is not None else (esquina if len(angulos) == 1 else math.pi - esquina))
    angulos.append(math.pi)
    rect = [(largo, -medio), (largo + a, -medio), (largo + a, medio + gap + a), (largo, medio + gap + a)]
    return centro, [(t, (largo, -medio) if t == 0.0 else (largo, medio + gap + a) if t == math.pi else borde(t))
                    for t in angulos], rect, esquina


def eje_y_lineas(datos):
    """(Trazado, contrahuellas) de cualquier escalera: de ahí salen los pasamanos y el ojo."""
    if por_trazado(datos):
        r = _resolver(datos)
        return r["trazado"], r["lineas"]
    a, h, cuentas = datos["width"], datos["going"], tramos(datos)
    uno = (cuentas[0] - 1) * h
    if datos["stair_type"] == "recta":
        eje, desfase = T.Trazado([(0, 0), (uno, 0)], a), 0.0
    elif datos["stair_type"] == "l":
        eje = T.Trazado([(0, 0), (uno + a / 2, 0), (uno + a / 2, a / 2 + max((cuentas[1] - 1) * h, 0.01))], a)
        if partida(datos):
            # Las contrahuellas de la meseta pasan por la esquina interior: son radios del
            # arco que describe el eje alrededor de ella, entre los dos tramos.
            lineas = T.rectas(eje, [(0, 0.0, cuentas[0])], h)
            curva = eje.curva(a / 2)
            _tipo, s0, largo, (_c, _r, g0, g) = primero((t for t in curva.trozos if t[0] == "arco"), "no se encuentra el dato buscado")
            lineas += [T.linea_de_trazado(eje, curva, s0 + largo * f, g0 + g * f) for f in partida(datos)]
            return eje, lineas + T.rectas(eje, [(1, 0.0, cuentas[-1])], h)
        desfase = 0.0
    else:
        fondo, ida = (a if partida(datos) else max(datos["landing"], a)), a + datos["gap"]
        x = uno + fondo - a / 2
        eje = T.Trazado([(0, 0), (x, 0), (x, ida), (min(uno - (cuentas[1] - 1) * h, uno - 0.01), ida)], a)
        desfase = fondo - a
        if partida(datos):
            # Contrahuellas de la meseta: semirrectas desde el centro del extremo del ojo.
            centro, rayos, _rect, _e = abanico_u(datos)
            muestras = eje.curva(a / 2).muestras()
            camino = T.Polilinea([p for _s, p in muestras])
            camino.s = [s for s, _p in muestras]
            medias = []
            for t, _p in rayos[1:-1]:
                d = (math.sin(t), -math.cos(t))
                ui, izquierda = eje.izquierda.cortar(centro, d)
                ud, derecha = eje.derecha.cortar(centro, d)
                s, punto = camino.cortar(centro, d)
                medias.append(T.Linea(s, punto, izquierda, derecha, ui, ud))
            return eje, (T.rectas(eje, [(0, 0.0, cuentas[0])], h) + medias
                         + T.rectas(eje, [(len(eje.largos) - 1, 0.0, sum(cuentas[1:]))], h))
    return eje, T.rectas(eje, [(0, 0.0, cuentas[0]), (len(eje.largos) - 1, desfase, sum(cuentas[1:]))], h)


def contrahuella(datos):
    return datos["rise"] / datos["risers"]


def tramos(datos):
    """Peldaños (contrahuellas) de cada tramo: la meseta parte la subida por la mitad."""
    n = datos["risers"]
    if datos["stair_type"] == "recta":
        return [n]
    if por_trazado(datos):
        return _resolver(datos)["cuentas"]
    # En una meseta partida, sus peldaños suben (len(partida)) de las contrahuellas.
    n -= len(partida(datos))
    primero = (n + 1) // 2
    return [primero, n - primero]


def _rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def disposicion(datos):
    """Tramos y mesetas en el marco local, sin simetría.

    Devuelve ``{"tramos": [...], "mesetas": [...]}``. Cada tramo lleva sus huellas
    (rectángulo y cota superior), las líneas de contrahuella y su eje de huella;
    cada meseta, su rectángulo y su cota. La última contrahuella llega al forjado
    superior: no tiene huella propia.
    """
    a = datos["width"]
    h = datos["going"]
    c = contrahuella(datos)
    medio = a / 2
    if por_trazado(datos):
        return _disposicion_trazado(datos)
    cuentas = tramos(datos)
    salida = {"tramos": [], "mesetas": []}

    def tramo(cuenta, previas, origen, direccion, normal):
        ox, oy = origen
        dx, dy = direccion
        nx, ny = normal

        def punto(s, t):
            return (ox + dx * s + nx * t, oy + dy * s + ny * t)

        huellas = []
        for k in range(1, cuenta):
            esquinas = [punto((k - 1) * h, -medio), punto(k * h, -medio),
                        punto(k * h, medio), punto((k - 1) * h, medio)]
            huellas.append({"contorno": esquinas, "cota": (previas + k) * c})
        lineas = [(punto(k * h, -medio), punto(k * h, medio)) for k in range(cuenta)]
        largo = (cuenta - 1) * h
        return {"peldanos": cuenta, "huellas": huellas, "contrahuellas": lineas,
                "eje": [punto(0, 0), punto(largo, 0)], "largo": largo,
                "contorno": [punto(0, -medio), punto(largo, -medio), punto(largo, medio), punto(0, medio)]}

    primero = tramo(cuentas[0], 0, (0.0, 0.0), (1.0, 0.0), (0.0, 1.0))
    salida["tramos"].append(primero)
    if datos["stair_type"] == "recta":
        return salida
    largo = primero["largo"]
    cota = cuentas[0] * c
    if datos["stair_type"] == "l" and partida(datos):
        # Peldaños de la meseta: sectores desde la esquina interior, que cortan el borde
        # exterior a los ángulos de PARTIDAS (de la dirección del primer tramo a la del segundo).
        interior = (largo, medio)

        def borde(f):
            angulo = math.pi / 2 * f                     # 0: hacia -y; π/2: hacia +x
            dx, dy = math.sin(angulo), -math.cos(angulo)
            if dy < 0 and abs(dx / dy) <= 1.0 + TOLERANCIA:
                return (largo + a * dx / -dy, -medio)    # corta el lado inferior
            return (largo + a, medio - a * -dy / dx)     # corta el lado derecho

        cortes = [(largo, -medio), *(borde(f) for f in partida(datos)), (largo + a, medio)]
        for j, (p, q) in enumerate(zip(cortes, cortes[1:])):
            esquina = [(largo + a, -medio)] if p[1] == -medio and q[0] == largo + a and (
                p[0] < largo + a - TOLERANCIA and q[1] > -medio + TOLERANCIA) else []
            salida["mesetas"].append({"contorno": [interior, p, *esquina, q], "cota": cota + j * c,
                                      "peldano": True})
        previas = cuentas[0] + len(partida(datos))
        segundo = tramo(cuentas[1], previas, (largo + medio, medio), (0.0, 1.0), (-1.0, 0.0))
    elif datos["stair_type"] == "l":
        meseta = _rect(largo, -medio, largo + a, medio)
        salida["mesetas"].append({"contorno": meseta, "cota": cota})
        segundo = tramo(cuentas[1], cuentas[0], (largo + medio, medio), (0.0, 1.0), (-1.0, 0.0))
    elif partida(datos):
        # Media vuelta partida: sectores desde el centro del extremo del ojo.
        centro, rayos, rect, esquina = abanico_u(datos)
        for j, ((ta, pa), (tb, pb)) in enumerate(zip(rayos, rayos[1:])):
            esquinas = [p for t, p in ((esquina, rect[1]), (math.pi - esquina, rect[2]))
                        if ta + TOLERANCIA < t < tb - TOLERANCIA]
            salida["mesetas"].append({"contorno": [centro, pa, *esquinas, pb], "cota": cota + j * c,
                                      "peldano": True})
        separacion = a + datos["gap"]
        segundo = tramo(cuentas[1], cuentas[0] + len(partida(datos)), (largo, separacion), (-1.0, 0.0),
                        (0.0, -1.0))
    else:
        separacion = a + datos["gap"]
        fondo = max(datos["landing"], a)
        meseta = _rect(largo, -medio, largo + fondo, medio + separacion)
        salida["mesetas"].append({"contorno": meseta, "cota": cota})
        segundo = tramo(cuentas[1], cuentas[0], (largo, separacion), (-1.0, 0.0), (0.0, -1.0))
    salida["tramos"].append(segundo)
    return salida


def _simetria(datos, punto):
    return (punto[0], -punto[1]) if datos.get("mirrored") else (punto[0], punto[1])


def a_planta(datos, punto):
    """Del marco local a planta: simetría, giro y posición guardados en la escalera."""
    x, y = _simetria(datos, punto)
    angulo = math.radians(datos["rotation"])
    coseno, seno = math.cos(angulo), math.sin(angulo)
    px, py = datos["position"]
    return (px + x * coseno - y * seno, py + x * seno + y * coseno)


def simbolo(datos):
    """Trazos locales del bloque (sin simetría ni giro): contornos, contrahuellas y
    línea de huella con su flecha de subida. Ordenados para un nombre estable."""
    forma = disposicion(datos)
    trazos = []
    for tramo in forma["tramos"]:
        if tramo["contorno"]:
            trazos.append({"points": tramo["contorno"], "closed": True})
        for linea in tramo["contrahuellas"]:
            trazos.append({"points": list(linea), "closed": False})
    for meseta in forma["mesetas"]:
        trazos.append({"points": meseta["contorno"], "closed": True})
    camino = forma.get("camino") or [p for tramo in forma["tramos"] for p in tramo["eje"]]
    trazos.append({"points": camino, "closed": False})
    (x0, y0), (x1, y1) = camino[-2], camino[-1]
    largo = math.hypot(x1 - x0, y1 - y0)
    if largo > TOLERANCIA:
        ux, uy = (x1 - x0) / largo, (y1 - y0) / largo
        punta = min(0.15, datos["width"] / 4)
        trazos.append({"points": [(x1 - ux * punta - uy * punta / 2, y1 - uy * punta + ux * punta / 2),
                                  (x1, y1),
                                  (x1 - ux * punta + uy * punta / 2, y1 - uy * punta - ux * punta / 2)],
                       "closed": False})
    # Arranque: un pequeño cuadrado en el primer peldaño, como el círculo de los planos.
    lado = min(0.05, datos["width"] / 10)
    trazos.append({"points": _rect(-lado, -lado, lado, lado), "closed": True})
    from .escaleras_pasamanos import planta
    trazos += [{"points": linea, "closed": False} for linea in planta(datos)]
    return [{"points": [[float(v) for v in p] for p in t["points"]], "closed": t["closed"]} for t in trazos]


def nombre_bloque(datos):
    contenido = json.dumps(simbolo(datos), sort_keys=True, separators=(",", ":"),
                           allow_nan=False).encode("utf-8")
    return "ARQ_ESC_" + hashlib.sha256(contenido).hexdigest()


def registro(punto, angulo, valores):
    """Datos para guardar: UUID nuevo, posición y giro del clic."""
    datos = normalizar(valores)
    x, y = (_real(punto[0], "x"), _real(punto[1], "y"))
    datos.update(kind=KIND, schema=1, id=uuid.uuid4().hex, ifc_class="IfcStair",
                 position=[x, y], rotation=_real(angulo, "rotation"))
    return datos


def huella_planta(datos):
    """Polígonos de tramos y mesetas en planta (para seleccionar y para el contrato)."""
    forma = disposicion(datos)
    poligonos = [t["contorno"] for t in forma["tramos"] if t["largo"] > TOLERANCIA]
    poligonos += [m["contorno"] for m in forma["mesetas"]]
    return [[a_planta(datos, p) for p in poligono] for poligono in poligonos]


def celdas(datos):
    """Prismas (perfil en planta, (z0, z1)) del sólido: cada huella con su contrahuella y
    la losa por debajo, y cada meseta con el espesor de la losa."""
    forma = disposicion(datos)
    c = contrahuella(datos)
    base = datos["base"]
    salida = []
    for tramo in forma["tramos"]:
        for huella in tramo["huellas"]:
            perfil = [a_planta(datos, p) for p in huella["contorno"]]
            superior = huella["cota"]
            salida.append((perfil, (base + max(0.0, superior - c - datos["waist"]), base + superior)))
    for meseta in forma["mesetas"]:
        perfil = [a_planta(datos, p) for p in meseta["contorno"]]
        superior = meseta["cota"]
        # Un peldaño de meseta partida baja como una huella, para encadenar con el anterior.
        bajo = superior - (c if meseta.get("peldano") else 0.0) - datos["waist"]
        salida.append((perfil, (base + max(0.0, bajo), base + superior)))
    # Un perfil horario se invierte: el sólido espera contornos antihorarios y convexos.
    salida = [(perfil if _area(perfil) > 0 else perfil[::-1], cotas) for perfil, cotas in salida]
    if not por_trazado(datos):
        return salida
    return [(pieza, cotas) for perfil, cotas in salida
            for pieza in ([perfil] if is_convex(perfil) else convex_parts(perfil))]


def _area(poligono):
    # Relativa al primer vértice: con coordenadas UTM los productos absolutos pierden precisión.
    return area(poligono)


def longitud_recorrido(datos):
    """Longitud de la línea de huella en planta."""
    if por_trazado(datos):
        lineas = _resolver(datos)["lineas"]
        return lineas[-1].s - lineas[0].s
    return math.fsum(t["largo"] for t in disposicion(datos)["tramos"]) + (
        datos["width"] if datos["stair_type"] in ("l", "u") else 0.0)


# --- DB-SUA 1, apartado 4 ------------------------------------------------------

#: Anchura útil mínima del tramo (tabla 4.1), uso general; el proyectista elige la fila.
ANCHURA_GENERAL = 1.00
ANCHURA_RESTRINGIDO = 0.80
MEDIDA_CURVA = 5e-5              # m: precisión con que se mide sobre una curva


def comprobaciones(datos):
    """[(criterio, valor, límite, estado)] de DB-SUA 1, 4.1 (uso restringido) o 4.2 (general).

    ``public``: zona de uso público. ``lift``: hay ascensor como alternativa. El
    estado es CUMPLE, INCUMPLE o REVISAR (lo que depende de datos que el plugin
    no conoce, como la fila de la tabla 4.1 o la evacuación)."""
    c = contrahuella(datos)
    h = huella(datos)
    a = datos["width"]
    curva = datos["stair_type"] == "caracol" or bool(partida(datos)) or (
        por_trazado(datos) and datos["corner"] == "compensada" and bool(_resolver(datos)["trazado"].giros))
    salida = []

    def regla(criterio, valor, limite, cumple, revisar=False):
        salida.append((criterio, valor, limite, "CUMPLE" if cumple else ("REVISAR" if revisar else "INCUMPLE")))

    def m(valor):
        return f"{valor:.3f}".replace(".", ",") + " m"

    if datos["use"] == "restringido":
        regla("Contrahuella", m(c), "≤ 0,200 m", c <= 0.20 + TOLERANCIA)
        regla("Huella", m(h), "≥ 0,220 m", h >= 0.22 - TOLERANCIA)
        regla("Anchura del tramo", m(a), "≥ 0,800 m", a >= ANCHURA_RESTRINGIDO - TOLERANCIA)
        if curva:
            salida += _curvos(datos, restringido=True)
        return salida
    maxima = 0.175 if (datos["public"] or not datos["lift"]) else 0.185
    regla("Huella", m(h), "≥ 0,280 m", h >= 0.28 - TOLERANCIA)
    regla("Contrahuella", m(c), f"0,130 a {maxima:.3f} m".replace(".", ","),
          0.13 - TOLERANCIA <= c <= maxima + TOLERANCIA)
    paso = 2 * c + h
    regla("Relación 2C + H", m(paso), "0,540 a 0,700 m", 0.54 - TOLERANCIA <= paso <= 0.70 + TOLERANCIA)
    cuentas = tramos(datos)
    regla("Peldaños por tramo", " / ".join(map(str, cuentas)), "≥ 3", min(cuentas) >= 3)
    altura_tramo = max(cuentas) * c
    limite_tramo = 2.25 if (datos["public"] or not datos["lift"]) else 3.20
    regla("Altura salvada por tramo", m(altura_tramo), f"≤ {limite_tramo:.2f} m".replace(".", ","),
          altura_tramo <= limite_tramo + TOLERANCIA)
    if curva:
        salida += _curvos(datos, restringido=False)
    # La tabla 4.1 y DB-SI 3 dependen del uso y la ocupación, no solo del ancho.
    # Sin esos datos no se selecciona silenciosamente la fila de «casos restantes».
    regla("Anchura del tramo", m(a), "Según uso y ocupación: tabla 4.1 y DB-SI 3",
          False, revisar=a >= ANCHURA_RESTRINGIDO - TOLERANCIA)
    if datos["stair_type"] in ("l", "u") and not curva:
        fondo = a if datos["stair_type"] == "l" else max(datos["landing"], a)
        regla("Longitud de la meseta", m(fondo), "≥ 1,000 m y ≥ anchura", fondo >= max(1.0, a) - TOLERANCIA)
    elif datos["stair_type"] == "trazado":
        for k, fondo in enumerate(_fondos(datos), 1):
            regla(f"Longitud de la meseta {k}", m(fondo), "≥ 1,000 m y ≥ anchura", fondo >= max(1.0, a) - TOLERANCIA)
    if datos["rise"] > 0.55 + TOLERANCIA:
        salida.append(_pasamanos(datos, m))
    return salida


def _fondos(datos):
    """Longitud de cada meseta: la del giro, medida por su eje, no menor que su lado más corto."""
    r, previas, salida = _resolver(datos), 0, []
    for cuenta in r["cuentas"][:-1]:
        previas += cuenta
        a, b = r["lineas"][previas - 1], r["lineas"][previas]
        ancho = max(b.ui - a.ui, b.ud - a.ud)
        salida.append(min(datos["width"], ancho) if b.s - a.s < datos["width"] else b.s - a.s)
    return salida


def _curvos(datos, restringido):
    """Lo que el DB-SUA 1 añade a los peldaños de los tramos curvos: 4.1 punto 2 o 4.2.1 punto 3."""
    c, a = contrahuella(datos), datos["width"]
    eje, lineas = eje_y_lineas(datos)

    def m(valor):
        return f"{valor:.3f}".replace(".", ",") + " m"

    def fila(criterio, valor, limite, cumple):
        return (criterio, valor, limite, "CUMPLE" if cumple else "INCUMPLE")

    ancho = max(T.huellas_a(eje, lineas, 0.0, "ancho"))
    salida = [fila("Huella en el lado ancho", m(ancho), "≤ 0,440 m", ancho <= 0.44 + TOLERANCIA)]
    if restringido:
        estrecho = min(T.huellas_a(eje, lineas, 0.0, "estrecho"))
        return [*salida, fila("Huella en el lado estrecho", m(estrecho), "≥ 0,050 m", estrecho >= 0.05 - TOLERANCIA)]
    if a < T.A_50:
        return salida
    dentro = T.huellas_a(eje, lineas, T.A_50, "estrecho")
    fuera = T.huellas_a(eje, lineas, T.A_50, "ancho")
    salida.append(fila("Huella a 50 cm del borde interior", m(min(dentro)), "≥ 0,280 m", min(dentro) >= 0.28 - MEDIDA_CURVA))
    pasos = [2 * c + h for h in (*dentro, *fuera)]
    salida.append(fila("2C + H a 50 cm de los dos bordes", f"{m(min(pasos))[:-2]} a {m(max(pasos))}", "0,540 a 0,700 m",
                       min(pasos) >= 0.54 - MEDIDA_CURVA and max(pasos) <= 0.70 + MEDIDA_CURVA))
    # 4.2.2 punto 5: no cuenta como anchura útil la zona con huella menor de 17 cm.
    perdida, paso = 0.0, 0.01
    while perdida < a and min(T.huellas_a(eje, lineas, perdida, "estrecho")) < 0.17 - TOLERANCIA:
        perdida += paso
    salida.append(("Anchura útil en la curva", m(a - perdida), "Según uso y ocupación: tabla 4.1 y DB-SI 3",
                   "REVISAR" if a - perdida >= ANCHURA_RESTRINGIDO - TOLERANCIA else "INCUMPLE"))
    if datos["public"]:
        salida.append(("Tramo curvo en zona pública", "compensado",
                       "No en hospitalización ni en centros infantiles, de primaria o secundaria", "REVISAR"))
    return salida


def _pasamanos(datos, m):
    """DB-SUA 1, 4.2.4, con los pasamanos del modelo. Lo que falta no es un incumplimiento: puede no estar dibujado."""
    ambos = datos["width"] > 1.20 + TOLERANCIA or not datos["lift"]
    puestos = [datos[k] for k in ("handrail_inner", "handrail_outer") if datos[k] != "ninguno"]
    limite = f"continuo en {'ambos lados' if ambos else 'un lado'}, de 0,90 a 1,10 m de alto"
    if not puestos:
        return ("Pasamanos", f"desnivel {m(datos['rise'])}, sin dibujar", limite, "REVISAR")
    valor = f"{len(puestos)} a {m(datos['handrail_height'])}"
    if not 0.90 - TOLERANCIA <= datos["handrail_height"] <= 1.10 + TOLERANCIA:
        return ("Pasamanos", valor, limite, "INCUMPLE")
    if datos["public"] or not datos["lift"]:
        limite += ", prolongado 0,30 m en los extremos"
        if datos["handrail_extend"] < 0.30 - TOLERANCIA:
            return ("Pasamanos", valor + f", prolongado {m(datos['handrail_extend'])}", limite, "REVISAR")
    if len(puestos) < (2 if ambos else 1) or datos["width"] > 4.0:
        return ("Pasamanos", valor, limite + ("; intermedio cada 4 m" if datos["width"] > 4.0 else ""), "REVISAR")
    return ("Pasamanos", valor, limite, "CUMPLE")


def tipo_ifc(datos):
    """IfcStairTypeEnum por el giro total y por cómo se resuelve."""
    if partida(datos):
        return "HALF_WINDING_STAIR" if datos["stair_type"] == "u" else TIPO_IFC["l_partida"]
    if not por_trazado(datos) or datos["stair_type"] == "caracol":
        return TIPO_IFC[datos["stair_type"]]
    eje = _resolver(datos)["trazado"]
    if not eje.giros:
        return "STRAIGHT_RUN_STAIR"
    giro = "WINDING" if datos["corner"] == "compensada" else "TURN"
    cuartos = round(abs(eje.giro_total) / (math.pi / 2))
    if not eje.mismo_sentido() or cuartos not in (1, 2, 3) or abs(abs(eje.giro_total) - cuartos * math.pi / 2) > 0.05:
        return "NOTDEFINED"
    juntos = len(eje.giros) == 1 or max(eje.rectos[1:-1]) < datos["width"] / 2
    return {1: "QUARTER_", 2: "HALF_" if juntos else "TWO_QUARTER_", 3: "THREE_QUARTER_"}[cuartos] + giro + "_STAIR"


def nombre_tipo(datos):
    if datos["stair_type"] in ("l", "u") and datos["corner"] == "compensada":
        return f"En {datos['stair_type'].upper()}, con peldaños compensados"
    if partida(datos):
        peldanos = len(partida(datos)) + 1
        return f"En {datos['stair_type'].upper()}, {ESQUINAS[datos['corner']].lower()} ({peldanos} peldaños)"
    if datos["stair_type"] == "trazado" and datos["corner"] == "compensada" and len(datos["path"]) > 2:
        return TIPOS["trazado"] + ", con peldaños compensados"
    return TIPOS[datos["stair_type"]]

def estado(datos):
    """Estado peor de las comprobaciones (INCUMPLE > REVISAR > CUMPLE)."""
    estados = {e for *_r, e in comprobaciones(datos)}
    for candidato in ("INCUMPLE", "REVISAR"):
        if candidato in estados:
            return candidato
    return "CUMPLE"


# --- Contrato .arqbim ------------------------------------------------------------

def leer(entidad):
    """Datos de una escalera del dibujo, con lo que IngeCAD le haya hecho (DESPLAZA, GIRA...)."""
    from .architectural import metadata
    from .frame import reconcile

    registro = metadata(entidad) or {}
    if registro.get("kind") != KIND:
        raise ValueError("La entidad no es una escalera BIM")
    return normalizar(reconcile(entidad, registro))


def elementos(dibujo, omitir=()):
    """Elementos IfcStair del contrato: sólido escalonado, huella y cantidades."""
    from .architectural import metadata
    from .exchange import caras_a_json as _faces_json, ifc_guid
    from .geom import solids

    salida = []
    for entidad in entidades_de_orden(dibujo):
        if (metadata(entidad) or {}).get("kind") != KIND or entidad.dxf.handle in omitir:
            continue
        datos = leer(entidad)
        prismas = celdas(datos)
        caras = solids.boundary(prismas)
        volumen = math.fsum(abs(_area(perfil)) * (z1 - z0) for perfil, (z0, z1) in prismas)
        if not caras or volumen <= 0:
            raise ValueError("Escalera sin geometría física: " + datos["name"])
        planta = huella_planta(datos)
        c = contrahuella(datos)
        salida.append({
            "id": datos["id"],
            "guid": ifc_guid(datos["id"]),
            "ifc_class": "IfcStair",
            "name": datos["name"],
            "level": datos.get("level", "Planta baja"),
            "material": "Hormigón armado",
            "type_name": nombre_tipo(datos),
            "params": dict(datos),
            "enums": {"PredefinedType": tipo_ifc(datos)},
            "psets": {
                "Pset_StairCommon": {
                    "NumberOfRiser": datos["risers"],
                    "NumberOfTreads": sum(n - 1 for n in tramos(datos)),
                    "RiserHeight": c,
                    "TreadLength": huella(datos),
                    **_psets_curvos(datos),
                },
                "ARQ_Escalera": {
                    "Tipo": nombre_tipo(datos),
                    "Uso": USOS[datos["use"]],
                    "Anchura": datos["width"],
                    "Desnivel": datos["rise"],
                    "EspesorLosa": datos["waist"],
                    "DBSUA": estado(datos),
                },
            },
            "volume": volumen,
            "plan_area": math.fsum(abs(_area(p)) for p in planta),
            "quantities": {"Length": longitud_recorrido(datos), "NetVolume": volumen},
            "faces": _faces_json(caras),
            "footprint": [[[list(p) for p in poligono], []] for poligono in planta],
        })
        from .escaleras_pasamanos import elementos as elementos_pasamanos
        salida.extend(elementos_pasamanos(datos))
    return salida


def _psets_curvos(datos):
    if not (datos["stair_type"] == "caracol" or (por_trazado(datos) and datos["corner"] == "compensada")):
        return {}
    r = _resolver(datos)
    if not r["trazado"].giros:
        return {}
    e = r["trazado"].huella_en()
    return {"WalkingLineOffset": min(e, datos["width"] - e), "TreadLengthAtOffset": r["huella"],
            "TreadLengthAtInnerSide": min(T.huellas_a(r["trazado"], r["lineas"], 0.0, "estrecho"))}
