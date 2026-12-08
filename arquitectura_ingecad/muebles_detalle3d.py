# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: siete detalles ligeros de R51, con planta y cuerpos desde los mismos perfiles físicos.
import math

from .muebles_tipos import ANCLAJES

TIPOS = frozenset(
    (
        "ducha",
        "panel_ducha",
        "mampara",
        "split",
        "cuadro_electrico",
        "contadores",
        "electrodomestico",
    )
)


class Diseno:
    """Las proporciones ocupan la huella elegida, sin desplazar su anclaje."""

    def __init__(self, datos):
        self.datos = datos
        self.piezas = []

    def perfil(self, nombre, puntos, inferior, superior, material, cotas=None):
        ancho = self.datos["width"]
        fondo = self.datos["depth"]
        alto = self.datos["height"]
        ancla_x, ancla_y = ANCLAJES[self.datos["punto_insercion"]]
        pieza = {
            "nombre": nombre,
            "perfil": [
                ((x - ancla_x) * ancho, (y - ancla_y) * fondo) for x, y in puntos
            ],
            "huecos": [],
            "z0": inferior * alto,
            "z1": superior * alto,
            "material": material,
        }
        if cotas is not None:
            # Alturas por vértice, no un escalonado que simule la pendiente.
            pieza["cotas_superiores"] = [cota * alto for cota in cotas]
        self.piezas.append(pieza)

    def caja(self, nombre, x0, y0, x1, y1, z0, z1, material="Metal"):
        self.perfil(nombre, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, material)


def ducha(diseno):
    diseno.caja("Borde frontal", 0, 0, 1, 0.05, 0, 1, "Cerámica")
    diseno.caja("Borde posterior", 0, 0.95, 1, 1, 0, 1, "Cerámica")
    diseno.caja("Borde izquierdo", 0, 0.05, 0.05, 0.95, 0, 1, "Cerámica")
    diseno.caja("Borde derecho", 0.95, 0.05, 1, 0.95, 0, 1, "Cerámica")
    exterior = [(0.05, 0.05), (0.95, 0.05), (0.95, 0.95), (0.05, 0.95)]
    interior = [(0.44, 0.44), (0.56, 0.44), (0.56, 0.56), (0.44, 0.56)]
    for indice in range(4):
        siguiente = (indice + 1) % 4
        diseno.perfil(
            "Pendiente al sumidero",
            [
                exterior[indice],
                exterior[siguiente],
                interior[siguiente],
                interior[indice],
            ],
            0,
            0.9,
            "Cerámica",
            [0.9, 0.9, 0.6, 0.6],
        )
    diseno.caja("Fondo del sumidero", 0.44, 0.44, 0.56, 0.56, 0, 0.55, "Cerámica")
    datos = diseno.datos
    junta = min(0.0005, min(datos["width"], datos["depth"], datos["height"]) / 100)
    for indice in range(3):
        y = 0.45 + indice * 0.035
        diseno.caja(
            "Rejilla del sumidero",
            0.44,
            y,
            0.56,
            y + 0.018,
            0.55 + junta / datos["height"],
            0.6,
        )


def panel_ducha(diseno):
    diseno.caja("Columna", 0, 0.82, 1, 1, 0, 1)
    diseno.caja("Rociador superior", 0.05, 0, 0.95, 0.82, 0.94, 1)
    diseno.caja("Mando de ducha", 0.35, 0.45, 0.65, 0.82, 0.42, 0.50)
    diseno.caja("Palanca de ducha", 0.43, 0.28, 0.57, 0.45, 0.46, 0.49)


def mampara(diseno):
    datos = diseno.datos
    marco_x = min(0.018 / datos["width"], 0.12)
    marco_z = min(0.018 / datos["height"], 0.12)
    junta = min(0.0005, min(datos["width"], datos["depth"], datos["height"]) / 100)
    diseno.caja("Montante izquierdo", 0, 0, marco_x, 1, 0, 1)
    diseno.caja("Montante derecho", 1 - marco_x, 0, 1, 1, 0, 1)
    diseno.caja("Travesaño inferior", marco_x, 0, 1 - marco_x, 1, 0, marco_z)
    diseno.caja("Travesaño superior", marco_x, 0, 1 - marco_x, 1, 1 - marco_z, 1)
    # El paño tiene espesor y queda separado del marco para no duplicar caras.
    diseno.caja(
        "Vidrio de mampara",
        marco_x + junta / datos["width"],
        0.35,
        1 - marco_x - junta / datos["width"],
        0.65,
        marco_z + junta / datos["height"],
        1 - marco_z - junta / datos["height"],
        "Vidrio",
    )


def split(diseno):
    diseno.perfil(
        "Carcasa achaflanada",
        [(0.06, 0), (0.94, 0), (1, 0.12), (1, 1), (0, 1), (0, 0.12)],
        0.28,
        1,
        "Metal",
    )
    diseno.caja("Respaldo de impulsión", 0, 0.3, 1, 1, 0, 0.28)
    for cota in (0.04, 0.12, 0.20):
        diseno.caja("Lama de impulsión", 0.08, 0.03, 0.92, 0.3, cota, cota + 0.035)


def envolvente_registro(diseno):
    diseno.caja("Fondo del registro", 0, 0.3, 1, 1, 0, 1)
    diseno.caja("Marco izquierdo", 0, 0, 0.06, 0.3, 0, 1)
    diseno.caja("Marco derecho", 0.94, 0, 1, 0.3, 0, 1)
    diseno.caja("Marco inferior", 0.06, 0, 0.94, 0.3, 0, 0.06)
    diseno.caja("Marco superior", 0.06, 0, 0.94, 0.3, 0.94, 1)


def cuadro_electrico(diseno):
    envolvente_registro(diseno)
    diseno.caja("Puerta rehundida", 0.07, 0.16, 0.93, 0.3, 0.07, 0.93)
    diseno.caja("Tirador del registro", 0.80, 0.05, 0.85, 0.16, 0.45, 0.58)
    diseno.caja("Bisagra del registro", 0.10, 0.10, 0.12, 0.16, 0.72, 0.82)


def contadores(diseno):
    envolvente_registro(diseno)
    diseno.caja("Puerta del contador", 0.07, 0.16, 0.93, 0.3, 0.34, 0.93)
    diseno.caja("Zócalo de puerta", 0.07, 0.16, 0.93, 0.3, 0.07, 0.12)
    diseno.caja("Jamba de ventilación izquierda", 0.07, 0.16, 0.18, 0.3, 0.12, 0.34)
    diseno.caja("Jamba de ventilación derecha", 0.82, 0.16, 0.93, 0.3, 0.12, 0.34)
    for cota in (0.14, 0.21, 0.28):
        diseno.caja("Lama de ventilación", 0.18, 0.16, 0.82, 0.3, cota, cota + 0.025)
    diseno.caja("Tirador del registro", 0.80, 0.05, 0.85, 0.16, 0.52, 0.65)


def electrodomestico(diseno):
    # Puerta neutra sin ojo circular ni mandos que sugieran una función concreta.
    diseno.caja("Cuerpo genérico", 0, 0.08, 1, 1, 0, 1)
    diseno.caja("Puerta genérica", 0.03, 0.03, 0.97, 0.08, 0.03, 0.97)
    diseno.caja("Tirador genérico", 0.58, 0, 0.82, 0.03, 0.79, 0.81)


def geometria(datos):
    diseno = Diseno(datos)
    constructores = {
        "ducha": ducha,
        "panel_ducha": panel_ducha,
        "mampara": mampara,
        "split": split,
        "cuadro_electrico": cuadro_electrico,
        "contadores": contadores,
        "electrodomestico": electrodomestico,
    }
    constructores[datos["furniture_type"]](diseno)
    planta = [{"points": list(p["perfil"]), "closed": True} for p in diseno.piezas]
    if sum(len(t["points"]) for t in planta) > 80:
        raise ValueError("El símbolo supera el presupuesto de 80 vértices")
    return {"planta": planta, "piezas": diseno.piezas}


def solido_detallado(datos, piezas):
    """Reutiliza la frontera afín existente, en local y sin solapes entre celdas."""
    from . import muebles
    from .geom import dominio_cubierta, solido_afin

    celdas = []
    partes = []
    for pieza in piezas:
        perfil = pieza["perfil"]
        cotas = pieza.get("cotas_superiores", [pieza["z1"]] * len(perfil))
        a, b, c = perfil[:3]
        ab = (b[0] - a[0], b[1] - a[1])
        ac = (c[0] - a[0], c[1] - a[1])
        determinante = ab[0] * ac[1] - ab[1] * ac[0]
        diferencia_b = cotas[1] - cotas[0]
        diferencia_c = cotas[2] - cotas[0]
        techo = {
            "point": [*a, cotas[0]],
            "gradient": [
                (diferencia_b * ac[1] - diferencia_c * ab[1]) / determinante,
                (ab[0] * diferencia_c - ac[0] * diferencia_b) / determinante,
            ],
        }
        celdas.append((perfil, solido_afin.horizontal(pieza["z0"]), techo))
        centro = dominio_cubierta.centroide(perfil)
        volumen = abs(dominio_cubierta.area(perfil)) * (
            solido_afin.altura(techo, centro) - pieza["z0"]
        )
        partes.append(
            {
                "name": pieza["nombre"],
                "role": "furniture",
                "material": pieza["material"],
                "volume": volumen,
            }
        )
    caras, volumen = solido_afin.frontera(celdas)
    transformadas = []
    for exterior, huecos in caras:
        lazos = []
        for lazo in [exterior, *huecos]:
            planta = muebles.puntos_planta(datos, [(p[0], p[1]) for p in lazo])
            puntos = [(x, y, datos["base"] + p[2]) for (x, y), p in zip(planta, lazo)]
            if datos.get("mirrored"):
                puntos.reverse()
            lazos.append(puntos)
        transformadas.append((lazos[0], lazos[1:]))
    if not math.isclose(volumen, math.fsum(p["volume"] for p in partes), rel_tol=1e-10):
        raise ValueError("El detalle no conserva el volumen de sus piezas")
    return transformadas, volumen, partes
