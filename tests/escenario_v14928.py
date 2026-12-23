# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: edificio de viviendas con hueco de ascensor, forjados y garaje, para las pruebas de la v1.49.28.
import uuid

from arquitectura_ingecad import architectural as MD
from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import ascensor_tools as AT
from arquitectura_ingecad import levels as L
from arquitectura_ingecad import slabs
from arquitectura_ingecad import unidades_tools as U
from arquitectura_ingecad import wall_tools
from arquitectura_ingecad.exchange import read_model
from arquitectura_ingecad.geom import bands, spaces
from arquitectura_ingecad.transactions import ArchitecturalRegeneration, SafeArchitecturalCommand
from tests.test_v14927_unidades import _colocador

ALTO = 3.0
CONTORNO = ((-0.15, -0.15), (22.15, -0.15), (22.15, 8.15), (-0.15, 8.15))


def niveles(s, plantas, sotano=False):
    base = L.load(s.d.doc)
    filas = [{**base["levels"][0], "elevation": 0.0}]
    filas += [{"id": uuid.uuid4().hex, "name": f"Planta {n}", "elevation": ALTO * n} for n in range(1, plantas)]
    if sotano:
        filas.insert(0, {"id": uuid.uuid4().hex, "name": "Sótano", "elevation": -ALTO})
    s.h.execute(L.StoreCatalog({**base, "levels": filas}))


def nombre_de_planta(z):
    """La planta del catálogo de ``niveles`` a la que pertenece la cota z: cada elemento, en la suya."""
    if z < 0:
        return "Sótano"
    n = next(k for k in range(100) if abs(z - ALTO * k) < 1e-6)
    return "Planta baja" if n == 0 else f"Planta {n}"


def _capas(s):
    """Las que crea cada orden, para dibujar el edificio sin regenerar la planta en cada elemento."""
    from arquitectura_ingecad.openings import SYMBOL_LAYER
    from arquitectura_ingecad.wall_categories import layers_to_create
    for nombre in (MD.WALL_LAYER, MD.OPENING_LAYER, SYMBOL_LAYER, "ARQ-RECINTOS", slabs.LAYER,
                   *layers_to_create(s.d.doc.layers)):
        if nombre not in s.d.doc.layers:
            s.d.doc.layers.new(nombre)


def edificio(s, plantas=2, grados=0.0, origen=(0.0, 0.0), *, forjados=True, sotano=False, hueco_fondo=1.8,
             asignar=True, accesible=False):
    """Por planta: vivienda A (x 0–8), zona común (8–14) con el hueco del ascensor al fondo y vivienda B (14–22)."""
    q = _colocador(grados, origen)
    niveles(s, plantas, sotano)
    _capas(s)

    def poner(orden):
        orden.do(s.d)
        return orden.entity
    recintos, muros, losas, pendientes = {}, {}, {}, []
    cotas = ([-ALTO] if sotano else []) + [ALTO * n for n in range(plantas)]
    for z in cotas:
        def muro(clave, a, b, espesor, categoria="particion", z=z):
            muros[clave, z] = poner(A.create_wall(q(a), q(b), espesor, 2.7, base=z, reference="eje", wall_category=categoria,
                                                  level=nombre_de_planta(z)))
            return muros[clave, z]

        def hueco(m, x, ancho, antepecho, alto, tipo):
            return poner(A.create_opening(m, x, ancho, antepecho, alto, kind=tipo))
        sur = muro("sur", (0, 0), (22, 0), 0.3, "fachada")
        muro("este", (22, 0), (22, 8), 0.3, "fachada")
        muro("norte", (22, 8), (0, 8), 0.3, "fachada")
        muro("oeste", (0, 8), (0, 0), 0.3, "medianera")
        if z < 0:
            pendientes.append(("garaje", "Garaje", (2, 2), z))
        else:
            for letra, x in (("a", 8), ("b", 14)):
                recintos["puerta_" + letra, z] = hueco(muro("comun_" + letra, (x, 0), (x, 8), 0.2), 1, 0.885, 0, 2.1, "door")
            hueco(sur, 2, 2.4, 0.9, 1.2, "window")
            hueco(sur, 17, 2.4, 0.9, 1.2, "window")
            if z == 0:
                hueco(sur, 10.5, 1.0, 0, 2.1, "door")
        # hueco del ascensor: 1,60 m de ancho entre caras, pegado a la fachada norte
        frente = 7.85 - hueco_fondo - 0.05
        muro("asc_i", (10.15, frente), (10.15, 8), 0.1)
        muro("asc_d", (11.85, frente), (11.85, 8), 0.1)
        hueco(muro("asc_f", (10.15, frente), (11.85, frente), 0.1), 0.45, 0.8, 0, 2.1, "gap")
        if z >= 0:
            for clave, nombre, punto in (("a", "Salón-cocina", (2, 2)), ("comun", "Portal" if z == 0 else "Rellano", (9, 1.5)),
                                         ("b", "Salón-cocina", (18, 2))):
                pendientes.append((clave, nombre, punto, z))
        if forjados and z > cotas[0]:
            hueco_asc = [q(p) for p in ((10.2, frente + 0.05), (11.8, frente + 0.05), (11.8, 7.85), (10.2, 7.85))]
            losas[z] = poner(slabs.create([q(p) for p in CONTORNO], [hueco_asc], thickness=0.3, top=z,
                                          level=nombre_de_planta(z)))
    registros, pilares, _h, _a = read_model(s.d.doc)
    red = bands.solve_records(registros, pilares)
    for clave, nombre, punto, z in pendientes:
        sala, motivo = spaces.space_at(spaces.network_at(red, z), q(punto))
        assert sala, (nombre, motivo)
        recintos[clave, z] = poner(wall_tools.create_space(q(punto), sala, name=nombre, number=1, height=2.7, base=z,
                                                           level=nombre_de_planta(z))[0])
    s.h.execute(SafeArchitecturalCommand("ARQ edificio", [ArchitecturalRegeneration()]))
    if asignar:
        for z in cotas:
            if z < 0:
                U.asignar(s.ctx, [recintos["garaje", z]], "comun", "Zonas comunes")
                continue
            for letra in "ab":
                U.asignar(s.ctx, [recintos[letra, z]], "vivienda", f"{z / ALTO:.0f}{letra.upper()}", accesible)
            U.asignar(s.ctx, [recintos["comun", z]], "comun", "Zonas comunes")
    return {"q": q, "recintos": recintos, "muros": muros, "losas": losas, "frente": frente + 0.05, "grados": grados}


def ascensor(s, e, base=0.0, **valores):
    """Ascensor en el hueco del edificio, hasta la planta más alta."""
    alto = max(n["elevation"] for n in L.load(s.d.doc)["levels"])
    valores = {"base": base, "rise": alto - base, "shaft_depth": 7.85 - e["frente"], **valores}
    return AT.insertar(s.ctx, e["q"]((11.0, e["frente"])), 90.0 + e["grados"], valores).entity


def datos(entidad):
    return MD.metadata(entidad)
