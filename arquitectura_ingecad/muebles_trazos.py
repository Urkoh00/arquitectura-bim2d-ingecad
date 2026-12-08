# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: lenguaje gráfico ligero y común para todas las piezas, incluidas las de R46.
import math

from .muebles_tipos import ANCLAJES


class Trazador:
    """Coordenadas relativas: el diseño comparte proporciones y no añade adornos densos."""

    def __init__(self):
        self.trazos = []

    def linea(self, puntos, cerrado=False):
        self.trazos.append({"points": puntos, "closed": cerrado})

    def caja(self, x, y, ancho, fondo):
        self.linea(
            [(x, y), (x + ancho, y), (x + ancho, y + fondo), (x, y + fondo)], True
        )

    def silla(self, datos, x, y, ancho, fondo, direccion, guia=False):
        """Los vértices van de frente a respaldo en un marco físico ortogonal.

        Se dibuja en metros antes de normalizar: una mesa ovalada no debe
        deformar cada silla como si fuera parte de la elipse.
        """
        magnitud = math.hypot(*direccion)
        atras = tuple(v / magnitud for v in direccion)
        derecha = (atras[1], -atras[0])
        centro = (x * datos['width'], y * datos['depth'])
        puntos = [
            tuple(
                (centro[i] + a * ancho * derecha[i] + b * fondo * atras[i])
                / datos[('width', 'depth')[i]]
                for i in range(2)
            )
            for a, b in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))
        ]
        self.linea(puntos, True)
        if guia:
            self.linea([
                tuple((puntos[0][i] + puntos[3][i]) / 2 for i in range(2)),
                tuple((puntos[1][i] + puntos[2][i]) / 2 for i in range(2)),
            ])

    def ovalo(self, x, y, ancho, fondo, lados=12):
        self.linea(
            [
                (
                    x + ancho * (1 + math.cos(i * math.tau / lados)) / 2,
                    y + fondo * (1 + math.sin(i * math.tau / lados)) / 2,
                )
                for i in range(lados)
            ],
            True,
        )

    def contenedor(self, divisiones=2):
        self.caja(0, 0, 1, 1)
        self.caja(0.04, 0.04, 0.92, 0.92)
        for i in range(1, divisiones):
            self.linea([(i / divisiones, 0.04), (i / divisiones, 0.96)])
        self.linea([(0.15, 0.12), (0.3, 0.12)])
        self.linea([(0.7, 0.12), (0.85, 0.12)])


def _colcha(t, derecha=0.96):
    """Colcha cerrada con la esquina de los pies doblada (convención de planta)."""
    pliegue = min(0.26, (derecha - 0.04) * 0.3)
    t.linea([(0.04, 0.04), (derecha - pliegue, 0.04), (derecha, 0.04 + pliegue),
             (derecha, 0.7), (0.04, 0.7)], True)
    t.linea([(derecha - pliegue, 0.04), (derecha - pliegue, 0.04 + pliegue),
             (derecha, 0.04 + pliegue)])


def camas(t, tipo):
    """Orden fijo de trazos (las piezas 3D los reutilizan): contorno, cabecero
    y almohadas; después, colcha y detalles de cada tipo."""
    t.caja(0, 0, 1, 1)
    t.caja(0.02, 0.92, 0.96, 0.08)
    if tipo == "cuna":
        # Sin almohada: piecero y barrotes en los dos lados largos.
        t.caja(0.02, 0, 0.96, 0.08)
        t.caja(0.06, 0.1, 0.88, 0.8)
        for y in (0.22, 0.36, 0.5, 0.64, 0.78):
            for x in (0, 0.94):
                t.linea([(x, y), (x + 0.06, y)])
        return
    cantidad = 2 if tipo in ("cama_doble", "canape") else 1
    for i in range(cantidad):
        t.caja((i + 0.12) / cantidad, 0.76, 0.76 / cantidad, 0.13)
    if tipo == "litera":
        # Escalera a los pies, dentro de la huella: largueros y peldaños.
        _colcha(t, 0.8)
        t.linea([(0.84, 0.02), (0.84, 0.46)])
        t.linea([(0.96, 0.02), (0.96, 0.46)])
        for y in (0.1, 0.2, 0.3, 0.4):
            t.linea([(0.84, y), (0.96, y)])
        return
    _colcha(t)
    if tipo == "canape":
        # El arcón asoma bajo el colchón: segundo contorno a todo el perímetro.
        t.linea([(0.015, 0.015), (0.985, 0.015), (0.985, 0.9), (0.015, 0.9)], True)


def asientos(t, tipo):
    if tipo == "puf":
        t.caja(0, 0, 1, 1)
        t.caja(0.06, 0.06, 0.88, 0.88)
        t.caja(0.46, 0.46, 0.08, 0.08)          # botón central del capitoné
        return
    if tipo in ("silla", "asiento_ducha"):
        # Asiento y respaldo, sin brazos (los brazos son del sillón y el sofá).
        t.caja(0, 0, 1, 1)
        t.caja(0.04, 0.8, 0.92, 0.16)
        t.caja(0.08, 0.06, 0.84, 0.7)            # asiento
        return

    if tipo == "sofa_l":
        t.linea([(0, 0), (0.4, 0), (0.4, 0.5), (1, 0.5), (1, 1), (0, 1)], True)
        t.linea([(0.06, 0.05), (0.06, 0.9), (0.96, 0.9)])
        t.caja(0.1, 0.05, 0.25, 0.75)
        t.caja(0.43, 0.55, 0.24, 0.25)
        t.caja(0.7, 0.55, 0.25, 0.25)
        return
    t.caja(0, 0, 1, 1)
    t.caja(0.04, 0.8, 0.92, 0.16)
    # Cojines repartidos por igual entre los brazos (simétricos, como sus piezas 3D).
    plazas = {"sofa_2": 2, "sofa_3": 3}.get(tipo, 1)
    paso = 0.82 / plazas
    for i in range(plazas):
        t.caja(0.09 + i * paso + 0.005, 0.08, paso - 0.01, 0.7)
    t.linea([(0.08, 0.03), (0.08, 0.8)])
    t.linea([(0.92, 0.03), (0.92, 0.8)])


def mesas(t, tipo, datos):
    if tipo in ("mesa_redonda", "mesa_ovalada"):
        t.ovalo(0.18, 0.18, 0.64, 0.64, 16)
        cantidad = datos.get("chairs", max(4, min(10, math.floor(datos["width"] * 3))))
        for i in range(cantidad):
            angulo = i * math.tau / cantidad
            x, y = 0.5 + 0.43 * math.cos(angulo), 0.5 + 0.43 * math.sin(angulo)
            lado = 0.12 * min(datos['width'], datos['depth'])
            radial = (datos['width'] * math.cos(angulo), datos['depth'] * math.sin(angulo))
            t.silla(datos, x, y, lado, lado, radial)
        return
    if tipo == "mesa_comedor":
        t.caja(0.16, 0.24, 0.68, 0.52)
        cantidad = (datos["chairs"] - 2) // 2
        for i in range(cantidad):
            centro = 0.16 + (i + 0.5) * 0.68 / cantidad
            ancho = min(0.24, 0.54 / cantidad)
            for y in (0, 0.8):
                t.silla(
                    datos, centro, y + 0.1, ancho * datos['width'], 0.2 * datos['depth'],
                    (0, -1 if y == 0 else 1), guia=True,
                )
        for x in (0, 0.87):
            t.silla(
                datos, x + 0.065, 0.5, 0.3 * datos['depth'], 0.13 * datos['width'],
                (-1 if x == 0 else 1, 0), guia=True,
            )
        return
    # Tablero sobre patas: sin tiradores ni divisiones de mueble contenedor.
    t.caja(0, 0, 1, 1)
    if tipo == "mesa_jardin":
        for y in (0.25, 0.5, 0.75):
            t.linea([(0, y), (1, y)])
    else:
        t.caja(0.04, 0.04, 0.92, 0.92)
        for x, y in ((0.07, 0.07), (0.87, 0.07), (0.87, 0.87), (0.07, 0.87)):
            t.caja(x, y, 0.06, 0.06)                            # patas bajo el tablero


def cocina(t, tipo, datos):
    if tipo == "encimera_l":
        t.linea([(0, 0), (1, 0), (1, 0.3), (0.25, 0.3), (0.25, 1), (0, 1)], True)
        t.linea([(0.02, 0.02), (0.98, 0.02)])
        t.linea([(0.02, 0.02), (0.02, 0.98)])
        t.linea([(0.25, 0.3), (0, 0)])
    elif tipo == "barra_taburetes":
        t.caja(0, 0.35, 1, 0.65)
        for x in (0.15, 0.45, 0.75):
            t.caja(x, 0, 0.18, 0.22)
        t.linea([(0.05, 0.4), (0.95, 0.4)])
    else:
        modulos = datos.get("modules", max(1, min(8, math.ceil(datos["width"] / 0.6))))
        t.contenedor(modulos)
        if tipo == "isla_cocina":
            t.linea([(0.04, 0.55), (0.96, 0.55)])
        if tipo == "columna_cocina":
            t.caja(0.15, 0.2, 0.7, 0.55)


def sanitarios(t, tipo):
    if tipo in ("inodoro", "inodoro_suspendido"):
        t.caja(0, 0.74, 1, 0.26)
        t.ovalo(0.08, 0, 0.84, 0.81, 16)
        t.ovalo(0.22, 0.12, 0.56, 0.57, 16)
        t.ovalo(0.45, 0.82, 0.1, 0.06, 8)
        return
    t.caja(0, 0, 1, 1)
    if tipo in ("doble_lavabo", "fregadero_doble"):
        for x in (0.06, 0.54):
            t.ovalo(x, 0.12, 0.4, 0.66)
            t.linea([(x + 0.2, 0.9), (x + 0.2, 0.75)])
    elif tipo == "ducha":
        t.caja(0.05, 0.05, 0.9, 0.9)
        t.ovalo(0.44, 0.44, 0.12, 0.12, 8)
        for punto in ((0.05, 0.05), (0.95, 0.05), (0.95, 0.95), (0.05, 0.95)):
            t.linea([punto, (0.5, 0.5)])
    else:
        t.ovalo(0.08, 0.08, 0.84, 0.76, 16)
        t.ovalo(0.46, 0.25, 0.08, 0.06, 8)
        t.linea([(0.5, 0.96), (0.5, 0.8), (0.62, 0.8)])
        if tipo == "banera_hidromasaje":
            for x in (0.15, 0.85):
                for y in (0.3, 0.65):
                    t.caja(x, y, 0.025, 0.025)
        if tipo in ("mueble_lavabo", "lavadero"):
            t.linea([(0.05, 0.04), (0.95, 0.04)])


def aparatos(t, tipo):
    if tipo == "termo":
        t.ovalo(0, 0, 1, 1, 16)
        t.ovalo(0.4, 0.4, 0.2, 0.2, 8)
        t.linea([(0.4, 0), (0.4, 0.12)])
        t.linea([(0.6, 0), (0.6, 0.12)])
        return

    t.caja(0, 0, 1, 1)
    if tipo in ("placa", "placa_gas", "placa_vitro"):
        for x in (0.12, 0.58):
            for y in (0.12, 0.57):
                t.ovalo(x, y, 0.28, 0.28)
                if tipo == "placa_gas":
                    t.linea([(x, y + 0.14), (x + 0.28, y + 0.14)])
                    t.linea([(x + 0.14, y), (x + 0.14, y + 0.28)])
        t.linea([(0.3, 0.04), (0.7, 0.04)])
    elif tipo in ("lavadora", "secadora", "electrodomestico"):
        t.caja(0.06, 0.05, 0.88, 0.9)
        t.ovalo(0.24, 0.24, 0.52, 0.52, 16)
        t.linea([(0.3, 0.85), (0.7, 0.85)])
    elif tipo == "campana":
        t.caja(0.12, 0.12, 0.76, 0.76)
        t.caja(0.35, 0.35, 0.3, 0.3)
        for a, b in (((0, 0), (0.35, 0.35)), ((1, 1), (0.65, 0.65))):
            t.linea([a, b])
    elif tipo == "radiador":
        for i in range(1, 9):
            t.linea([(i / 10, 0.12), (i / 10, 0.88)])
        t.linea([(0.1, 0.5), (0.9, 0.5)])
    elif tipo in ("televisor", "ordenador"):
        t.caja(0.06, 0.6, 0.88, 0.25)
        t.caja(0.35, 0.35, 0.3, 0.1)
        if tipo == "ordenador":
            t.caja(0.12, 0.05, 0.76, 0.2)
            t.linea([(0.2, 0.15), (0.8, 0.15)])
    elif tipo in ("cuadro_electrico", "contadores"):
        t.caja(0.08, 0.08, 0.84, 0.84)
        for x in (0.22, 0.45, 0.68):
            t.caja(x, 0.35, 0.12, 0.3)
    else:
        t.caja(0.06, 0.05, 0.88, 0.9)
        t.linea([(0.2, 0.1), (0.8, 0.1)])
        if tipo in ("frigorifico", "congelador", "vinoteca", "columna_cocina"):
            t.linea([(0.06, 0.75), (0.94, 0.75)])
        elif tipo in ("horno", "microondas"):
            t.caja(0.15, 0.2, 0.7, 0.55)
        elif tipo == "lavavajillas":
            t.linea([(0.15, 0.75), (0.85, 0.75)])
            for x in (0.25, 0.5, 0.75):
                t.linea([(x, 0.3), (x, 0.65)])
        elif tipo == "split":
            for y in (0.3, 0.45, 0.6):
                t.linea([(0.12, y), (0.88, y)])
        else:
            t.linea([(0.15, 0.3), (0.85, 0.7)])


def exterior(t, tipo):
    if tipo in ("arbol", "arbusto", "macetero"):
        t.ovalo(0, 0, 1, 1, 16)
        t.ovalo(0.3, 0.3, 0.4, 0.4, 8)
        for a, b in (((0.5, 0.1), (0.5, 0.9)), ((0.1, 0.5), (0.9, 0.5))):
            t.linea([a, b])
    else:
        t.caja(0, 0, 1, 1)
        if tipo in ("cesped", "plaza_aparcamiento"):
            for x in (0.2, 0.4, 0.6, 0.8):
                t.linea([(x, 0.15), (x + 0.08, 0.3)])
        elif tipo == "piscina":
            t.caja(0.04, 0.04, 0.92, 0.92)
            t.linea([(0.35, 0.2), (0.45, 0.24), (0.55, 0.2), (0.65, 0.24)])
        elif tipo == "plaza_pmr":
            t.linea([(0.3, 0), (0.3, 1)])
            t.ovalo(0.45, 0.35, 0.4, 0.3)
            t.linea([(0.6, 0.7), (0.6, 0.5), (0.8, 0.5), (0.9, 0.3)])
        else:
            for x in (0.15, 0.35, 0.55, 0.75):
                t.caja(x, 0.15, 0.08, 0.7)


def auxiliares(t, tipo):
    if tipo in ("giro_150", "giro_120"):
        t.ovalo(0, 0, 1, 1, 24)
        t.linea([(0, 0.5), (1, 0.5)])
        t.linea([(0.5, 0), (0.5, 1)])
    elif tipo == "simbolo_pmr":
        t.ovalo(0.12, 0, 0.7, 0.7, 16)
        t.ovalo(0.38, 0.8, 0.2, 0.2, 8)
        t.linea([(0.46, 0.8), (0.46, 0.42), (0.8, 0.42), (1, 0.05)])
        t.linea([(0.46, 0.6), (0.72, 0.6)])
    elif tipo == "inodoro_accesible":
        t.caja(0, 0, 1, 1)
        t.ovalo(0.38, 0.2, 0.24, 0.5, 12)
        for x in (0.3, 0.7):
            t.linea([(x, 0.2), (x, 0.75)])
    else:
        t.contenedor()


def accesorios(t, tipo):
    """Los accesorios conservan su fondo físico fino; no se dibujan como armarios."""
    t.caja(0, 0, 1, 1)
    if tipo == "mampara":
        t.linea([(0, 0.5), (1, 0.5)])
        t.linea([(0.05, 0), (0.05, 1)])
        t.linea([(0.95, 0), (0.95, 1)])
    elif tipo in ("barra_apoyo", "toallero"):
        t.linea([(0.08, 0.8), (0.08, 0.3), (0.92, 0.3), (0.92, 0.8)])
        t.caja(0, 0.75, 0.16, 0.25)
        t.caja(0.84, 0.75, 0.16, 0.25)
    else:
        t.caja(0.35, 0.1, 0.3, 0.7)
        t.ovalo(0.25, 0.7, 0.5, 0.3, 12)
        t.linea([(0.5, 0.2), (0.5, 0.6)])


def geometria(datos):
    from . import muebles_detalle3d, muebles_accesibles, muebles_juveniles

    tipo = datos["furniture_type"]
    if tipo in muebles_juveniles.TIPOS:
        return muebles_juveniles.geometria(datos)
    if tipo in muebles_accesibles.TIPOS:
        return muebles_accesibles.geometria(datos)
    if tipo in muebles_detalle3d.TIPOS:
        return muebles_detalle3d.geometria(datos)
    trazador = Trazador()
    if tipo.startswith("cama_") or tipo in ("litera", "cuna", "canape"):
        camas(trazador, tipo)
    elif tipo in (
        "sofa_2",
        "sofa_3",
        "sofa_l",
        "sillon",
        "silla",
        "puf",
        "asiento_ducha",
    ):
        asientos(trazador, tipo)
    elif tipo.startswith("mesa_"):
        mesas(trazador, tipo, datos)
    elif tipo in (
        "encimera_l",
        "encimera_recta",
        "modulo_bajo",
        "modulo_alto",
        "columna_cocina",
        "isla_cocina",
        "barra_taburetes",
    ):
        cocina(trazador, tipo, datos)
    elif tipo in (
        "inodoro",
        "inodoro_suspendido",
        "lavabo",
        "bide",
        "banera",
        "banera_hidromasaje",
        "ducha",
        "doble_lavabo",
        "fregadero",
        "fregadero_doble",
        "mueble_lavabo",
        "lavadero",
    ):
        sanitarios(trazador, tipo)
    elif tipo in ("panel_ducha", "toallero", "barra_apoyo", "mampara"):
        accesorios(trazador, tipo)
    elif datos["ifc_class"] in (
        "IfcElectricAppliance",
        "IfcSpaceHeater",
        "IfcBoiler",
        "IfcUnitaryEquipment",
        "IfcElectricDistributionBoard",
    ):
        aparatos(trazador, tipo)
    elif tipo in (
        "arbol",
        "arbusto",
        "cesped",
        "piscina",
        "plaza_aparcamiento",
        "plaza_pmr",
        "aparcabicis",
        "macetero",
    ):
        exterior(trazador, tipo)
    elif tipo in ("giro_150", "giro_120", "inodoro_accesible", "simbolo_pmr"):
        auxiliares(trazador, tipo)
    else:
        if tipo in ("consola", "banco_jardin"):
            trazador.caja(0, 0, 1, 1)
            if tipo == "banco_jardin":
                trazador.caja(0.02, 0.85, 0.96, 0.15)           # respaldo
                for y in (0.3, 0.55):
                    trazador.linea([(0, y), (1, y)])            # tablas del asiento
            else:
                trazador.caja(0.04, 0.04, 0.92, 0.92)
        elif tipo in ("escritorio", "tocador"):
            # Tablero sobre patas (así es su pieza 3D): sin módulos ni tiradores.
            trazador.caja(0, 0, 1, 1)
            if tipo == "tocador":
                trazador.caja(0.15, 0.88, 0.7, 0.07)            # espejo contra la pared
                trazador.caja(0.3, 0.06, 0.4, 0.3)              # cajón central
            else:
                trazador.caja(0.7, 0.04, 0.26, 0.88)            # cajonera
                for y in (0.33, 0.62):
                    trazador.linea([(0.7, y), (0.96, y)])       # cajones
        else:
            divisiones = datos.get(
                "modules", max(2, min(8, math.ceil(datos["width"] / 0.6)))
            )
            trazador.contenedor(divisiones)
    ancla_x, ancla_y = ANCLAJES[datos["punto_insercion"]]
    for trazo in trazador.trazos:
        trazo["points"] = [
            ((x - ancla_x) * datos["width"], (y - ancla_y) * datos["depth"])
            for x, y in trazo["points"]
        ]
    from .muebles_frentes import piezas as frentes

    vistos_en_planta = set()
    for pieza in frentes(datos):
        if pieza["nombre"].startswith("Tirador"):
            perfil = pieza["perfil"]
            medio = [(perfil[0][i] + perfil[3][i]) / 2 for i in range(2)]
            opuesto = [(perfil[1][i] + perfil[2][i]) / 2 for i in range(2)]
            firma = (tuple(medio), tuple(opuesto))
            if firma not in vistos_en_planta:
                vistos_en_planta.add(firma)
                trazador.trazos.append({"points": [medio, opuesto], "closed": False})
    if sum(len(t["points"]) for t in trazador.trazos) > 80:
        raise ValueError("El símbolo supera el presupuesto de 80 vértices")
    from .muebles_piezas import construir

    return {"planta": trazador.trazos, "piezas": construir(datos, trazador.trazos)}


def simbolo(datos):
    return geometria(datos)["planta"]
