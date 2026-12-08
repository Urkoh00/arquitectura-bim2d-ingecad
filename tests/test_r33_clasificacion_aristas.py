# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: R33 clasifica las aristas de la cubierta (cumbrera/limatesa/limahoya/alero/
# piñón) y expone la base local (s,d) de cada faldón; cimiento de estructura, pluviales
# y remates. Las pruebas fallan sin clasificar_aristas, base_local ni medir()["longitudes"].
import math
from collections import Counter

import pytest

import arquitectura_ingecad.cubiertas as C


def _marcar_pinones_horizontales(modelo):
    """Convierte en piñón los lados horizontales (extremos cortos) del rectángulo."""
    verts = {v["id"]: v["xy"] for v in modelo["outer"]["vertices"]}
    for lado in modelo["edges"]:
        a, b = verts[lado["start_vertex_id"]], verts[lado["end_vertex_id"]]
        if abs(a[1] - b[1]) <= C.TOLERANCIA:
            lado["role"] = "gable"
            lado["slope"] = None
    return modelo


def _roles(solucion):
    return Counter(a["rol"] for a in C.clasificar_aristas(solucion))


def test_cuatro_aguas_cumbrera_limatesas_y_aleros():
    """01: rectángulo 8x6 a cuatro aguas → 1 cumbrera (2 m), 4 limatesas, 4 aleros."""
    fuente = C.crear_fuente(
        [(0, 0), (8, 0), (8, 6), (0, 6)], nivel_id="N", pendiente=0.5, vuelo=0.0, modo="automatic"
    )
    solucion = C.resolver(fuente)
    assert _roles(solucion) == Counter({"alero": 4, "limatesa": 4, "cumbrera": 1})
    longitudes = C.medir(solucion)["longitudes"]
    assert longitudes["cumbrera"] == pytest.approx(2.0, abs=1e-7)
    assert longitudes["alero"] == pytest.approx(28.0, abs=1e-7)
    # Limatesa real 3D: 4 x sqrt(3^2 + 3^2 + 1.5^2) = 4 x 4.5 = 18 m, no su proyección.
    assert longitudes["limatesa"] == pytest.approx(18.0, abs=1e-7)


def test_planta_l_detecta_limahoya_en_el_entrante():
    """03: planta en L → aparece una limahoya en la esquina entrante, además de limatesas."""
    fuente = C.crear_fuente(
        [(0, 0), (6, 0), (6, 2), (2, 2), (2, 6), (0, 6)],
        nivel_id="N",
        pendiente=0.5,
        vuelo=0.0,
        modo="automatic",
    )
    solucion = C.resolver(fuente)
    roles = _roles(solucion)
    assert roles["limahoya"] == 1
    assert roles["limatesa"] >= 1
    assert roles["piñon"] == 0
    longitudes = C.medir(solucion)["longitudes"]
    assert longitudes["alero"] == pytest.approx(24.0, abs=1e-7)
    assert longitudes["limahoya"] == pytest.approx(1.5, abs=1e-7)


def test_pinones_no_generan_limas():
    """07: dos faldones con dos piñones → 1 cumbrera, piñones en los extremos, sin limas."""
    fuente = _marcar_pinones_horizontales(
        C.crear_fuente(
            [(0, 0), (6, 0), (6, 8), (0, 8)],
            nivel_id="N",
            pendiente=0.5,
            vuelo=0.0,
            modo="automatic",
        )
    )
    solucion = C.resolver(fuente)
    roles = _roles(solucion)
    assert roles["cumbrera"] == 1
    assert roles["limatesa"] == 0 and roles["limahoya"] == 0
    assert roles["piñon"] >= 2
    longitudes = C.medir(solucion)["longitudes"]
    assert longitudes["alero"] == pytest.approx(16.0, abs=1e-7)


def test_base_local_ejes_unitarios_y_maxima_pendiente():
    """La base (s,d) de un faldón: eje_d unitario en la gradiente, eje_s perpendicular."""
    fuente = C.crear_fuente(
        [(0, 0), (8, 0), (8, 6), (0, 6)], nivel_id="N", pendiente=0.5, vuelo=0.0, modo="automatic"
    )
    solucion = C.resolver(fuente)
    faceta = solucion["solution"]["facets"][0]
    base = C.base_local(faceta)
    gx, gy = faceta["plane"]["gradient"]
    d = base["eje_d"]
    s = base["eje_s"]
    assert math.hypot(*d) == pytest.approx(1.0, abs=1e-9)
    assert math.hypot(*s) == pytest.approx(1.0, abs=1e-9)
    assert s[0] * d[0] + s[1] * d[1] == pytest.approx(0.0, abs=1e-9)
    # eje_d apunta en la dirección de la gradiente (máxima pendiente, hacia arriba).
    assert d[0] * gy - d[1] * gx == pytest.approx(0.0, abs=1e-9)
    assert d[0] * gx + d[1] * gy > 0.0
    assert base["origen"][2] == pytest.approx(C.cota(faceta["plane"], base["origen"][:2]), abs=1e-9)


def test_pendientes_distintas_desplazan_la_cumbrera():
    """02: faldones de 0,5 y 1,0 con piñones → cumbrera horizontal desplazada a x=4."""
    fuente = C.crear_fuente(
        [(0, 0), (6, 0), (6, 8), (0, 8)], nivel_id="N", pendiente=0.5, vuelo=0.0, modo="automatic"
    )
    verts = {v["id"]: v["xy"] for v in fuente["outer"]["vertices"]}
    for lado in fuente["edges"]:
        a, b = verts[lado["start_vertex_id"]], verts[lado["end_vertex_id"]]
        if abs(a[1] - b[1]) <= C.TOLERANCIA:
            lado["role"], lado["slope"] = "gable", None
        elif abs(a[0] - 6.0) <= C.TOLERANCIA and abs(b[0] - 6.0) <= C.TOLERANCIA:
            lado["slope"] = 1.0
    solucion = C.resolver(fuente)
    cumbreras = [a for a in C.clasificar_aristas(solucion) if a["rol"] == "cumbrera"]
    assert cumbreras, "debe haber una cumbrera horizontal"
    xs = {round(p[0], 6) for a in cumbreras for p in (a["a"], a["b"])}
    assert xs == {4.0}


def test_clasificacion_en_modo_manual():
    """Los paños manuales se clasifican igual que su equivalente automático."""
    fuente = C.crear_fuente(
        [(0, 0), (8, 0), (8, 6), (0, 6)], nivel_id="N", pendiente=0.5, vuelo=0.0, modo="automatic"
    )
    automatica = C.resolver(fuente)
    fuente["mode"] = "manual"
    manual = C.resolver(fuente, panos_manuales=automatica["solution"]["facets"])
    assert manual["mode"] == "manual"
    assert _roles(manual) == _roles(automatica) == Counter(
        {"alero": 4, "limatesa": 4, "cumbrera": 1}
    )


def test_medir_longitudes_suma_las_aristas_clasificadas():
    """medir()[longitudes] coincide con la suma por rol de clasificar_aristas."""
    fuente = C.crear_fuente(
        [(0, 0), (8, 0), (8, 6), (0, 6)], nivel_id="N", pendiente=0.5, vuelo=0.0, modo="automatic"
    )
    solucion = C.resolver(fuente)
    esperado = {}
    for arista in C.clasificar_aristas(solucion):
        esperado[arista["rol"]] = esperado.get(arista["rol"], 0.0) + arista["longitud"]
    obtenido = C.medir(solucion)["longitudes"]
    assert obtenido.keys() == esperado.keys()
    for rol, valor in esperado.items():
        assert obtenido[rol] == pytest.approx(valor, abs=1e-9)
