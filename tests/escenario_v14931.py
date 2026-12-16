# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: torre de una vivienda por planta con cocina y baño amueblados, para las pruebas de la v1.49.31.
import math

from arquitectura_ingecad import architectural as MD
from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import bajante_tools as BT
from arquitectura_ingecad import cumplimiento, datos_cte, muebles, muebles_catalogo, wall_tools
from arquitectura_ingecad import levels as L
from arquitectura_ingecad import parameters_arq as P
from arquitectura_ingecad import unidades_tools as U
from arquitectura_ingecad.exchange import read_model
from arquitectura_ingecad.geom import bands, spaces
from arquitectura_ingecad.transactions import ArchitecturalRegeneration, SafeArchitecturalCommand
from tests.escenario_v14928 import ALTO, _capas, niveles
from tests.test_v14927_unidades import _colocador

#: (mueble, centro) de cada planta: la cocina va de x 0 a 5 y el baño, de 5 a 8, con fondo 4
APARATOS = (("fregadero", (3.5, 3.5)), ("lavavajillas", (2.7, 3.5)),
            ("inodoro", (5.7, 3.4)), ("lavabo", (6.6, 3.5)), ("ducha", (7.3, 1.0)))
COMPLETOS = {"descarga": "cisterna", "sifones": "individual", "evacuacion": "separativo", "colocacion": "enterrado",
             "pendiente": 2.0, "colector": "125", "bajo_acometida": "no"}


def datos(entidad):
    return MD.metadata(entidad)


def mueble(s, tipo, centro, z=0.0, rotation=0.0, **valores):
    """Mueble con su centro en ``centro`` y en la planta de cota ``z``."""
    definicion = muebles_catalogo.definicion(tipo)
    dx, dy = -definicion["width"] / 2, -definicion["depth"] / 2
    a = math.radians(rotation)
    esquina = (centro[0] + dx * math.cos(a) - dy * math.sin(a), centro[1] + dx * math.sin(a) + dy * math.cos(a))
    nivel = next(n for n in L.load(s.d.doc)["levels"] if abs(n["elevation"] - z) < 1e-9)
    return muebles.insertar(s.ctx, esquina, {**definicion, "furniture_type": tipo, "punto_insercion": "inferior_izquierda",
                                             "base": z, "level_id": nivel["id"], "rotation": rotation, **valores}).entity


def torre(s, plantas=1, grados=0.0, origen=(0.0, 0.0), aparatos=APARATOS, tipo="vivienda"):
    q = _colocador(grados, origen)
    niveles(s, plantas)
    _capas(s)

    def poner(orden):
        orden.do(s.d)
        return orden.entity
    cotas = [ALTO * n for n in range(plantas)]
    for z in cotas:
        for a, b, espesor, clase in (((0, 0), (8, 0), 0.3, "fachada"), ((8, 0), (8, 4), 0.3, "fachada"),
                                     ((8, 4), (0, 4), 0.3, "fachada"), ((0, 4), (0, 0), 0.3, "fachada"),
                                     ((5, 0), (5, 4), 0.1, "particion")):
            poner(A.create_wall(q(a), q(b), espesor, 2.7, base=z, reference="eje", wall_category=clase))
    registros, pilares, _h, _a = read_model(s.d.doc)
    red = bands.solve_records(registros, pilares)
    recintos = {}
    for z in cotas:
        for nombre, punto in (("Cocina", (1, 1)), ("Baño", (6, 1))):
            sala, motivo = spaces.space_at(spaces.network_at(red, z), q(punto))
            assert sala, motivo
            recintos[nombre, z] = poner(wall_tools.create_space(q(punto), sala, name=nombre, number=1, height=2.7, base=z)[0])
    s.h.execute(SafeArchitecturalCommand("ARQ torre", [ArchitecturalRegeneration()]))
    for z in cotas:
        U.asignar(s.ctx, [recintos["Cocina", z], recintos["Baño", z]], tipo, f"{z / ALTO:.0f}A")
        for clase, punto in aparatos:
            mueble(s, clase, q(punto), z, rotation=grados)
    return {"q": q, "recintos": recintos, "grados": grados}


def bajante(s, punto, **valores):
    alto = max(n["elevation"] for n in L.load(s.d.doc)["levels"]) + 2.7
    return BT.insertar(s.ctx, punto, {"base": 0.0, "rise": alto, **valores}).entity


def declarar(s, **valores):
    P.guardar_parametros(s.ctx, datos_cte.aplicar(P.load_defaults(s.d), "saneamiento", valores))


def filas(s):
    salida = cumplimiento.bloque_recintos(s.d.doc, P.load_defaults(s.d), {})
    return {f["clave"].removeprefix("hs5_residuales_"): f for f in salida if f["clave"].startswith("hs5_residuales")}
