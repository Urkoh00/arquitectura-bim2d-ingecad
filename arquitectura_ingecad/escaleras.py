# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: escalera BIM (recta, en L, en U): datos, trazado en planta, sólido y DB-SUA 1, 4.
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
"""
import hashlib
import json
import math
import uuid

from .geom.polygon import area
from .geom.soldadura import TOLERANCIA

CAPA = "ARQ-ESCALERAS"
KIND = "stair"
# Presupuesto geométrico del editor, no un límite del CTE. Evita reservar millones de peldaños.
MAX_CONTRAHUELLAS = 10000
TIPOS = {"recta": "Recta", "l": "En L (meseta en esquina)", "u": "En U (meseta de media vuelta)"}
USOS = {"general": "Uso general", "restringido": "Uso restringido"}
#: Tipo IFC (IfcStairTypeEnum, común a IFC4 e IFC4X3) de cada forma.
TIPO_IFC = {"recta": "STRAIGHT_RUN_STAIR", "l": "QUARTER_TURN_STAIR", "u": "HALF_TURN_STAIR"}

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
}
NUMERICOS = ("width", "rise", "going", "waist", "gap", "landing", "rotation", "base")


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
    if datos["stair_type"] not in TIPOS:
        raise ValueError("Escalera: tipo recta, l o u")
    if datos["use"] not in USOS:
        raise ValueError("Escalera: uso general o restringido")
    for campo in ("public", "lift", "mirrored"):
        if type(datos[campo]) is not bool:
            raise ValueError(f'Escalera: «{campo}» debe ser lógico')
    for campo in ("width", "rise", "going", "waist", "landing"):
        if datos[campo] <= 0:
            raise ValueError(f"Escalera: «{campo}» debe ser positivo")
    if datos["gap"] < 0:
        raise ValueError("Escalera: el ojo no puede ser negativo")
    minimo = 2 if datos["stair_type"] == "recta" else 4
    if datos["risers"] < minimo:
        raise ValueError(f"Escalera: al menos {minimo} peldaños para este tipo")
    datos["name"] = str(datos["name"]).strip() or "Escalera"
    return datos


def contrahuella(datos):
    return datos["rise"] / datos["risers"]


def tramos(datos):
    """Peldaños (contrahuellas) de cada tramo: la meseta parte la subida por la mitad."""
    n = datos["risers"]
    if datos["stair_type"] == "recta":
        return [n]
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
    if datos["stair_type"] == "l":
        meseta = _rect(largo, -medio, largo + a, medio)
        salida["mesetas"].append({"contorno": meseta, "cota": cota})
        segundo = tramo(cuentas[1], cuentas[0], (largo + medio, medio), (0.0, 1.0), (-1.0, 0.0))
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
        trazos.append({"points": tramo["contorno"], "closed": True})
        for linea in tramo["contrahuellas"]:
            trazos.append({"points": list(linea), "closed": False})
    for meseta in forma["mesetas"]:
        trazos.append({"points": meseta["contorno"], "closed": True})
    camino = [p for tramo in forma["tramos"] for p in tramo["eje"]]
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
        salida.append((perfil, (base + max(0.0, superior - datos["waist"]), base + superior)))
    # Un perfil horario se invierte: el sólido espera contornos antihorarios.
    return [(perfil if _area(perfil) > 0 else perfil[::-1], cotas) for perfil, cotas in salida]


def _area(poligono):
    # Relativa al primer vértice: con coordenadas UTM los productos absolutos pierden precisión.
    return area(poligono)


def longitud_recorrido(datos):
    """Longitud de la línea de huella en planta."""
    return math.fsum(t["largo"] for t in disposicion(datos)["tramos"]) + (
        datos["width"] if datos["stair_type"] in ("l", "u") else 0.0)


# --- DB-SUA 1, apartado 4 ------------------------------------------------------

#: Anchura útil mínima del tramo (tabla 4.1), uso general; el proyectista elige la fila.
ANCHURA_GENERAL = 1.00
ANCHURA_RESTRINGIDO = 0.80


def comprobaciones(datos):
    """[(criterio, valor, límite, estado)] de DB-SUA 1, 4.1 (uso restringido) o 4.2 (general).

    ``public``: zona de uso público. ``lift``: hay ascensor como alternativa. El
    estado es CUMPLE, INCUMPLE o REVISAR (lo que depende de datos que el plugin
    no conoce, como la fila de la tabla 4.1 o la evacuación)."""
    c = contrahuella(datos)
    h = datos["going"]
    a = datos["width"]
    salida = []

    def regla(criterio, valor, limite, cumple, revisar=False):
        salida.append((criterio, valor, limite, "CUMPLE" if cumple else ("REVISAR" if revisar else "INCUMPLE")))

    def m(valor):
        return f"{valor:.3f}".replace(".", ",") + " m"

    if datos["use"] == "restringido":
        regla("Contrahuella", m(c), "≤ 0,200 m", c <= 0.20 + TOLERANCIA)
        regla("Huella", m(h), "≥ 0,220 m", h >= 0.22 - TOLERANCIA)
        regla("Anchura del tramo", m(a), "≥ 0,800 m", a >= ANCHURA_RESTRINGIDO - TOLERANCIA)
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
    # La tabla 4.1 y DB-SI 3 dependen del uso y la ocupación, no solo del ancho.
    # Sin esos datos no se selecciona silenciosamente la fila de «casos restantes».
    regla("Anchura del tramo", m(a), "Según uso y ocupación: tabla 4.1 y DB-SI 3",
          False, revisar=a >= ANCHURA_RESTRINGIDO - TOLERANCIA)
    if datos["stair_type"] in ("l", "u"):
        fondo = a if datos["stair_type"] == "l" else max(datos["landing"], a)
        regla("Longitud de la meseta", m(fondo), "≥ 1,000 m y ≥ anchura", fondo >= max(1.0, a) - TOLERANCIA)
    if datos["rise"] > 0.55 + TOLERANCIA:
        lados = "ambos lados" if a > 1.20 + TOLERANCIA or not datos["lift"] else "un lado"
        salida.append(("Pasamanos", f"desnivel {m(datos['rise'])}", f"continuo en {lados}", "REVISAR"))
    return salida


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
    from .exchange import _faces_json, ifc_guid
    from .geom import solids

    salida = []
    for entidad in dibujo.modelspace():
        if (metadata(entidad) or {}).get("kind") != KIND or entidad.dxf.handle in omitir:
            continue
        datos = leer(entidad)
        prismas = celdas(datos)
        caras = solids.boundary(prismas)
        volumen = math.fsum(abs(_area(perfil)) * (z1 - z0) for perfil, (z0, z1) in prismas)
        if not caras or volumen <= 0:
            raise ValueError("Escalera sin geometría física: " + datos["name"])
        huella = huella_planta(datos)
        c = contrahuella(datos)
        salida.append({
            "id": datos["id"],
            "guid": ifc_guid(datos["id"]),
            "ifc_class": "IfcStair",
            "name": datos["name"],
            "level": datos.get("level", "Planta baja"),
            "material": "Hormigón armado",
            "type_name": TIPOS[datos["stair_type"]],
            "params": dict(datos),
            "enums": {"PredefinedType": TIPO_IFC[datos["stair_type"]]},
            "psets": {
                "Pset_StairCommon": {
                    "NumberOfRiser": datos["risers"],
                    "NumberOfTreads": sum(n - 1 for n in tramos(datos)),
                    "RiserHeight": c,
                    "TreadLength": datos["going"],
                },
                "ARQ_Escalera": {
                    "Tipo": TIPOS[datos["stair_type"]],
                    "Uso": USOS[datos["use"]],
                    "Anchura": datos["width"],
                    "Desnivel": datos["rise"],
                    "EspesorLosa": datos["waist"],
                    "DBSUA": estado(datos),
                },
            },
            "volume": volumen,
            "plan_area": math.fsum(abs(_area(p)) for p in huella),
            "quantities": {"Length": longitud_recorrido(datos), "NetVolume": volumen},
            "faces": _faces_json(caras),
            "footprint": [[[list(p) for p in poligono], []] for poligono in huella],
        })
    return salida
