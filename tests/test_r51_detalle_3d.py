# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: detalle físico, estanqueidad y vistas comunes de las siete piezas revisadas.
import math
from collections import Counter
from itertools import pairwise

import pytest

from tests.aceptacion_planos2d import cargar_perfil, modulo

cargar_perfil()
CATALOGO = modulo("muebles_catalogo")


def comprobar_pieza(tipo, nombres):
    datos = CATALOGO.definicion(tipo)
    geometria = CATALOGO.geometria(datos)
    assert nombres <= {p["nombre"] for p in geometria["piezas"]}
    assert geometria["planta"] == CATALOGO.simbolo(datos)
    assert sum(len(t["points"]) for t in geometria["planta"]) <= 80
    assert datos["punto_insercion"] == "superior_izquierda" and datos["base"] == 0
    caras, volumen, partes = modulo("muebles_modelo").solido(
        {**datos, "position": (0, 0), "mirrored": False}
    )
    assert 6 < len(caras) <= 300 and volumen > 0
    assert math.fsum(p["volume"] for p in partes) == pytest.approx(volumen)
    assert modulo("geom.solids").face_volume(caras) == pytest.approx(volumen, rel=1e-8)
    soldador = modulo("geom.soldadura").Soldador()
    aristas = Counter()
    for exterior, huecos in caras:
        for lazo in [exterior, *huecos]:
            indices = [soldador.indice(p) for p in lazo]
            for a, b in zip(indices, indices[1:] + indices[:1]):
                assert a != b
                aristas[tuple(sorted((a, b)))] += 1
    assert set(aristas.values()) == {2}, aristas
    puntos = soldador.representantes
    assert min(p[0] for p in puntos) == pytest.approx(0, abs=1e-9)
    assert max(p[1] for p in puntos) == pytest.approx(0, abs=1e-9)
    assert min(p[2] for p in puntos) == pytest.approx(0, abs=1e-9)
    assert max(p[2] for p in puntos) == pytest.approx(datos["height"])
    vistas = modulo("muebles_vistas")
    for vista in ("Planta", "Alzado", "Lateral", "Sección", "Axonométrica"):
        assert vistas.proyectar(datos, vista), vista
    return datos, geometria, caras, volumen


def test_ducha_tiene_pendiente_real_al_sumidero_y_rejilla():
    datos, geometria, caras, volumen = comprobar_pieza(
        "ducha", {"Pendiente al sumidero", "Rejilla del sumidero"}
    )
    pendientes = [p for p in geometria["piezas"] if "cotas_superiores" in p]
    assert len(pendientes) == 4
    assert all(
        max(p["cotas_superiores"]) > min(p["cotas_superiores"]) for p in pendientes
    )
    assert any(
        len({p[2] for p in cara}) > 1
        and len({p[0] for p in cara}) > 1
        and len({p[1] for p in cara}) > 1
        for cara, _ in caras
    )
    ancho, fondo, alto = datos["width"], datos["depth"], datos["height"]
    area_exterior = ancho * fondo * 0.9**2
    area_centro = ancho * fondo * 0.12**2
    vaciado = (
        alto
        * 0.3
        / 3
        * (area_exterior + math.sqrt(area_exterior * area_centro) + area_centro)
    )
    borde = (ancho * fondo - area_exterior) * alto
    plato = area_exterior * alto * 0.9 - vaciado - area_centro * alto * 0.05
    junta = min(0.0005, min(ancho, fondo, alto) / 100)
    rejillas = 3 * ancho * 0.12 * fondo * 0.018 * (alto * 0.05 - junta)
    assert volumen == pytest.approx(borde + plato + rejillas, rel=1e-8)


def test_panel_ducha_tiene_columna_rociador_y_mando_saliente():
    _datos, geometria, _caras, _volumen = comprobar_pieza(
        "panel_ducha", {"Columna", "Rociador superior", "Mando de ducha"}
    )
    columna = next(p for p in geometria["piezas"] if p["nombre"] == "Columna")
    for nombre in ("Rociador superior", "Mando de ducha"):
        pieza = next(p for p in geometria["piezas"] if p["nombre"] == nombre)
        assert min(y for x, y in pieza["perfil"]) < min(y for x, y in columna["perfil"])


def test_mampara_tiene_marco_perimetral_y_vidrio_con_espesor():
    datos, geometria, _caras, _volumen = comprobar_pieza(
        "mampara",
        {
            "Montante izquierdo",
            "Montante derecho",
            "Travesaño inferior",
            "Travesaño superior",
            "Vidrio de mampara",
        },
    )
    vidrio = next(p for p in geometria["piezas"] if p["nombre"] == "Vidrio de mampara")
    grosor = max(y for x, y in vidrio["perfil"]) - min(y for x, y in vidrio["perfil"])
    assert 0 < grosor < datos["depth"]
    assert vidrio["material"] == "Vidrio"
    assert 0 < vidrio["z0"] < vidrio["z1"] < datos["height"]


def test_split_tiene_frente_achaflanado_lamas_y_trasera_plana():
    datos, geometria, _caras, _volumen = comprobar_pieza(
        "split", {"Carcasa achaflanada", "Lama de impulsión"}
    )
    carcasa = next(
        p for p in geometria["piezas"] if p["nombre"] == "Carcasa achaflanada"
    )
    assert len(carcasa["perfil"]) == 6
    assert sum(abs(y) < 1e-9 for x, y in carcasa["perfil"]) == 2
    lamas = [p for p in geometria["piezas"] if p["nombre"] == "Lama de impulsión"]
    assert len(lamas) == 3
    assert all(p["z1"] < datos["height"] * 0.3 for p in lamas)


def test_cuadro_electrico_tiene_puerta_rehundida_y_tirador():
    _datos, geometria, _caras, _volumen = comprobar_pieza(
        "cuadro_electrico",
        {"Puerta rehundida", "Tirador del registro", "Bisagra del registro"},
    )
    puerta = next(p for p in geometria["piezas"] if p["nombre"] == "Puerta rehundida")
    marco = next(p for p in geometria["piezas"] if p["nombre"] == "Marco izquierdo")
    tirador = next(
        p for p in geometria["piezas"] if p["nombre"] == "Tirador del registro"
    )
    assert min(y for x, y in puerta["perfil"]) > min(y for x, y in marco["perfil"])
    assert min(y for x, y in tirador["perfil"]) < min(y for x, y in puerta["perfil"])


def test_contadores_tiene_registro_y_rejilla_con_huecos_reales():
    _datos, geometria, _caras, _volumen = comprobar_pieza(
        "contadores",
        {"Puerta del contador", "Lama de ventilación", "Tirador del registro"},
    )
    lamas = sorted(
        (p for p in geometria["piezas"] if p["nombre"] == "Lama de ventilación"),
        key=lambda p: p["z0"],
    )
    assert len(lamas) == 3
    assert all(a["z1"] < b["z0"] for a, b in pairwise(lamas))


def test_electrodomestico_generico_tiene_puerta_y_tirador_sin_marca_ni_tipo_concreto():
    _datos, geometria, _caras, _volumen = comprobar_pieza(
        "electrodomestico", {"Cuerpo genérico", "Puerta genérica", "Tirador genérico"}
    )
    assert len(geometria["piezas"]) == 3
    assert all(len(p["perfil"]) == 4 for p in geometria["piezas"])
