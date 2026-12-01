# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ensambla prismas y tubos existentes del plugin, con vistas y cantidades de sus piezas físicas.
import math

from .geom import pluviales, polygon, solids
from .geom.soldadura import TOLERANCIA
from .muebles_tipos import ANCLAJES


def envolvente(puntos):
    """Huella convexa de una pieza para su símbolo, sin redondear coordenadas."""
    ordenados = sorted(set((float(p[0]), float(p[1])) for p in puntos))

    def giro(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    cadenas = []
    for secuencia in (ordenados, list(reversed(ordenados))):
        cadena = []
        for punto in secuencia:
            while len(cadena) >= 2 and giro(cadena[-2], cadena[-1], punto) <= 0:
                cadena.pop()
            cadena.append(punto)
        cadenas.extend(cadena[:-1])
    return cadenas


class Diseno:
    """Una definición física; la planta elige perfiles visibles de esas mismas piezas.

    Las juntas de ensamblaje evitan caras duplicadas. Las piezas independientes
    de un diseño no deben solapar material; los cuerpos unidos se resuelven con
    el motor de celdas del plugin antes de incorporarlos aquí.
    """

    def __init__(self, datos):
        self.datos = datos
        self.piezas = []
        self.lineas_planta = []

    def agregar(self, nombre, caras, volumen, material="Metal", ver=True):
        if not caras or volumen <= 0:
            raise ValueError("Pieza física vacía: " + nombre)
        ax, ay = ANCLAJES[self.datos["punto_insercion"]]
        dx, dy = ax * self.datos["width"], ay * self.datos["depth"]
        locales = [
            (
                [(x - dx, y - dy, z) for x, y, z in exterior],
                [[(x - dx, y - dy, z) for x, y, z in hueco] for hueco in huecos],
            )
            for exterior, huecos in caras
        ]
        puntos = [p for exterior, _ in locales for p in exterior]
        self.piezas.append(
            {
                "nombre": nombre,
                "perfil": envolvente(puntos),
                "huecos": [],
                "z0": min(p[2] for p in puntos),
                "z1": max(p[2] for p in puntos),
                "material": material,
                "caras_locales": locales,
                "volumen_local": volumen,
                "ver_en_planta": ver,
            }
        )

    def caja(self, nombre, x0, y0, x1, y1, z0, z1, material="Metal", ver=True):
        ancho, fondo, alto = (self.datos[c] for c in ("width", "depth", "height"))
        perfil = [
            (x0 * ancho, y0 * fondo),
            (x1 * ancho, y0 * fondo),
            (x1 * ancho, y1 * fondo),
            (x0 * ancho, y1 * fondo),
        ]
        caras, volumen = solids.prism_solid(perfil, z0 * alto, (z1 - z0) * alto)
        self.agregar(nombre, caras, volumen, material, ver)

    def tubo(
        self, nombre, inicio, final, diametro, material="Metal", ver=True, lados=8
    ):
        perfil = [
            (
                diametro / 2 * math.cos(i * math.tau / lados),
                diametro / 2 * math.sin(i * math.tau / lados),
            )
            for i in range(lados)
        ]
        if math.hypot(final[0] - inicio[0], final[1] - inicio[1]) <= TOLERANCIA:
            # El marco de barras de cubierta excluye ejes verticales. En ese
            # caso se reutiliza el prisma vertical, sin perturbar el eje real.
            planta = [(inicio[0] + x, inicio[1] + y) for x, y in perfil]
            caras, volumen = solids.prism_solid(
                planta, min(inicio[2], final[2]), abs(final[2] - inicio[2])
            )
        else:
            caras, volumen = pluviales.extruir(inicio, final, perfil)
        self.agregar(nombre, caras, volumen, material, ver)

    def perfil_lateral(self, nombre, puntos, material="Genérico"):
        ancho, fondo, alto = (self.datos[c] for c in ("width", "depth", "height"))
        perfil = [(y * fondo, z * alto) for y, z in puntos]
        caras, volumen = pluviales.extruir((0, 0, 0), (ancho, 0, 0), perfil)
        self.agregar(nombre, caras, volumen, material)
        ax, ay = ANCLAJES[self.datos["punto_insercion"]]
        # Las aristas de cambio de pendiente se proyectan desde el perfil real.
        for y, _z in puntos[2:]:
            if 0 < y < 1:
                self.lineas_planta.append(
                    {
                        "points": [
                            (-ax * ancho, (y - ay) * fondo),
                            ((1 - ax) * ancho, (y - ay) * fondo),
                        ],
                        "closed": False,
                    }
                )

    def anillo(self, nombre, centro, radio, hueco, espesor, material="Metal", ver=True):
        """Anillo vertical cerrado; la perforación conserva su material ausente."""
        exterior = [
            (radio * math.cos(i * math.tau / 8), radio * math.sin(i * math.tau / 8))
            for i in range(8)
        ]
        interior = [
            (hueco * math.cos(i * math.tau / 8), hueco * math.sin(i * math.tau / 8))
            for i in range(8)
        ]
        perfiles = polygon.subtract(polygon.convex_parts(exterior), interior)
        caras = solids.boundary([(perfil, (0, espesor)) for perfil in perfiles])
        # Intercambiar Y/Z cambia la orientación; se revierte cada lazo.
        verticales = [
            (
                [
                    (centro[0] + x, centro[1] + z, centro[2] + y)
                    for x, y, z in reversed(lazo)
                ],
                [
                    [
                        (centro[0] + x, centro[1] + z, centro[2] + y)
                        for x, y, z in reversed(h)
                    ]
                    for h in huecos
                ],
            )
            for lazo, huecos in caras
        ]
        volumen = (abs(polygon.area(exterior)) - abs(polygon.area(interior))) * espesor
        self.agregar(nombre, verticales, volumen, material, ver)

    def terminar(self):
        planta = [
            {"points": list(p["perfil"]), "closed": True}
            for p in self.piezas
            if p["ver_en_planta"]
        ]
        planta.extend(self.lineas_planta)
        if not planta or sum(len(t["points"]) for t in planta) > 80:
            raise ValueError("El diseño debe tener un símbolo de hasta 80 vértices")
        return {"planta": planta, "piezas": self.piezas}


def solido(datos, piezas):
    from .muebles import puntos_planta

    caras = []
    partes = []
    for pieza in piezas:
        for exterior, huecos in pieza["caras_locales"]:
            anillos = []
            for anillo in [exterior, *huecos]:
                planta = puntos_planta(datos, [(p[0], p[1]) for p in anillo])
                puntos = [
                    (x, y, datos["base"] + p[2]) for (x, y), p in zip(planta, anillo)
                ]
                if datos.get("mirrored"):
                    puntos.reverse()
                anillos.append(puntos)
            caras.append((anillos[0], anillos[1:]))
        partes.append(
            {
                "name": pieza["nombre"],
                "role": "furniture",
                "material": pieza["material"],
                "volume": pieza["volumen_local"],
            }
        )
    return caras, math.fsum(p["volume"] for p in partes), partes
