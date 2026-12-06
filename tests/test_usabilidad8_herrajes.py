# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: manillas según estado de apertura y tiradores propios para armarios y altillos.
import math

import pytest
from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_usabilidad3_manillas import modelo

plugin = integracion.plugin


def herrajes(plugin, tipo="window", **datos):
    api, muro, registro = modelo(plugin, tipo)
    registro.update(datos)
    piezas = [p for p in api.carpentry_parts(muro, registro, 0) if p["role"] == "handle"]
    return api, muro, registro, piezas


@pytest.mark.parametrize("mano", [0, 1])
@pytest.mark.parametrize("lado", [-1, 1])
@pytest.mark.parametrize("angulo", [0, 30, 90])
def test_ventana_cerrada_vertical_abierta_perpendicular_al_canto(plugin, mano, lado, angulo):
    _api, _muro, _registro, piezas = herrajes(plugin, angle=angulo, hinge=mano, side=lado)
    assert piezas
    for p in piezas:
        a, b, c = p["axis3"]
        assert math.dist(a, b) == pytest.approx(0.12)
        assert math.dist(b, c) == pytest.approx(0.05)
        assert sum((b[i] - a[i]) * (c[i] - b[i]) for i in range(3)) == pytest.approx(0)
        if angulo == 0:
            assert a[:2] == b[:2] and abs(b[2] - a[2]) == pytest.approx(0.12)
        else:
            assert a[2] == b[2] and abs(b[0] - a[0]) == pytest.approx(0.12)
            assert (b[0] - a[0]) * (1 if mano == 0 else -1) > 0


@pytest.mark.parametrize("lado", [-1, 1])
@pytest.mark.parametrize("mano", [0, 1])
def test_puerta_dos_caras_mismo_eje_longitudinal_y_normales_opuestas(plugin, lado, mano):
    _api, _muro, _registro, piezas = herrajes(plugin, "door", hinge=mano, side=lado)
    assert len(piezas) == 2
    a, b = [p["axis3"] for p in piezas]
    assert [p[0] for p in a] == pytest.approx([p[0] for p in b])
    assert (a[-1][1] - a[-2][1]) * (b[-1][1] - b[-2][1]) < 0
    assert all(p[2] == pytest.approx(1.05) for eje in (a, b) for p in eje)


def test_ventana_nueva_cerrada_y_cero_no_se_convierte_en_noventa(plugin):
    api = modulo(plugin, "openings")
    registro = api.normalise(dict(type="window", width=1.2, height=1.2, sill=0.9, offset=1))
    assert registro["angle"] == 0
    muro = modulo(plugin, "geom.junctions").Wall("m", (0, 0), (6, 0), 0.2)
    simbolo = api.plan_symbol(muro, registro)
    assert not any(g[0] == "arc" for g in simbolo)
    proyectados = [g[1] for g in simbolo if g[0] == "poly" and not g[2]]
    assert proyectados and all(len(p) == 2 for p in proyectados)
    for p in proyectados:
        assert p[0][0] == pytest.approx(p[1][0])
        assert math.dist(*p) == pytest.approx(0.05)


def test_ventana_abierta_manilla_gira_con_la_hoja(plugin):
    api, muro, registro, _ = herrajes(plugin, angle=90, leaves=1)
    proyectados = [
        g[1]
        for g in api.plan_symbol(muro, registro)
        if g[0] == "poly" and not g[2] and len(g[1]) == 3
    ]
    assert len(proyectados) == 1
    a, b, c = proyectados[0]
    assert a[0] == pytest.approx(b[0])
    assert math.dist(a, b) == pytest.approx(0.12)
    assert math.dist(b, c) == pytest.approx(0.05)


@pytest.mark.parametrize("angulo", [0, 90])
def test_cajas_herraje_sin_solapes_y_volumen_cerrado_igual_contrato(plugin, angulo):
    api, muro, registro, piezas = herrajes(plugin, angle=angulo)
    elemento = modulo(plugin, "exchange")._filling(registro, muro, {"base": 0}, "PB", "v", "m")
    for p, (indice, medida) in zip(
        piezas, [(i, p) for i, p in enumerate(elemento["parts"]) if p["role"] == "handle"]
    ):
        cajas = p["boxes"]
        for primera, segunda in zip(cajas, cajas[1:]):
            solape = math.prod(
                max(0, min(primera[i + 1], segunda[i + 1]) - max(primera[i], segunda[i]))
                for i in (0, 2, 4)
            )
            assert solape == pytest.approx(0)
        volumen = sum(math.prod(c[i + 1] - c[i] for i in (0, 2, 4)) for c in cajas)
        caras = [(f["outer"], f.get("holes", [])) for f in elemento["faces"] if f["part"] == indice]
        assert medida["volume"] == pytest.approx(volumen)
        assert abs(modulo(plugin, "geom.solids").face_volume(caras)) == pytest.approx(volumen)


def test_dos_manillas_verticales_no_caben_en_hoja_baja(plugin):
    api, _muro, registro, _ = herrajes(plugin, angle=0)
    registro.update(handles=2, height=0.22, frame_width=0.03)
    with pytest.raises(ValueError, match="No caben dos"):
        api.alturas_manillas(registro)


@pytest.mark.parametrize("angulo", [-1, 181, math.nan, math.inf])
def test_angulo_invalido_se_informa_sin_fabricar_herraje(plugin, angulo):
    api = modulo(plugin, "openings")
    registro = api.normalise(dict(type="window", angle=angulo, width=1.2, height=1.2, sill=0.9))
    assert any("Ángulo" in p for p in api.dimension_problems(registro))


def test_frente_y_maletero_tienen_barras_no_manillas_L(plugin):
    api, muro, registro, _ = herrajes(
        plugin,
        "door",
        _cabinet_front=True,
        maletero=True,
        altura_division=1.5,
        height=2.3,
        angle=90,
    )
    piezas = [p for p in api.carpentry_parts(muro, registro, 0) if p["role"] == "handle"]
    assert len(piezas) == 2
    assert all("Tirador" in p["name"] and "Manilla" not in p["name"] for p in piezas)
    assert all(p["hardware_kind"] == "tirador" and len(p["boxes"]) == 3 for p in piezas)
    bajo, alto = [p["axis3"] for p in piezas]
    assert bajo[1][0] == bajo[2][0] and abs(bajo[2][2] - bajo[1][2]) == pytest.approx(0.12)
    assert alto[1][2] == alto[2][2] and abs(alto[2][0] - alto[1][0]) == pytest.approx(0.12)


def test_manilla_vertical_curva_conserva_volumen_y_secciones_reales(plugin):
    api, _, registro, _ = herrajes(
        plugin, angle=0, operation="SLIDING", curve_mode="curva", width_reference="eje"
    )
    muro = modulo(plugin, "geom.junctions").Wall(
        "m", (4, 0), (0, 4), 0.2, bulge=math.tan(math.pi / 8)
    )
    (p,) = [p for p in api.carpentry_parts(muro, registro, 0) if p["role"] == "handle"]
    assert math.dist(p["axis3"][0], p["axis3"][1]) == pytest.approx(0.12)
    assert len(p["sections"]) == 2
    assert abs(modulo(plugin, "geom.solids").face_volume(p["faces"])) == pytest.approx(p["volume"])


def test_memoria_detecta_cambio_de_estado_y_actualiza_version(plugin):
    api, muro, registro, _ = herrajes(plugin, angle=0)
    memoria = modulo(plugin, "memoria_carpinteria")
    cerrado = memoria.definir(muro, registro)
    abierto = memoria.definir(muro, dict(registro, angle=90))
    assert cerrado != abierto
    assert modulo(plugin, "memoria_plano").VERSION == 6
