# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: contrasta los huecos con las tablas oficiales, sin aprobar datos ausentes.
import math

import pytest

from arquitectura_ingecad import higrotermia


def motor():
    from arquitectura_ingecad import he_huecos

    return he_huecos


def hueco(**cambios):
    return dict(
        type="window",
        width=1.2,
        height=1.2,
        he_envolvente="si",
        he_uh=2.0,
        he_clase_aire=3,
        he_g_vidrio=0.6,
        he_obstaculo="sin_obstaculos",
        **cambios,
    )


def proyecto(**cambios):
    return dict(zona_cte="C", severidad_verano=4, g_objetivo=0.4, **cambios)


@pytest.mark.parametrize(
    "zona,limite,clase",
    [
        ("alfa", 3.2, 2),
        ("A", 2.7, 2),
        ("B", 2.3, 2),
        ("C", 2.1, 3),
        ("D", 1.8, 3),
        ("E", 1.8, 3),
    ],
)
def test_tablas_oficiales_y_limites_inclusivos(zona, limite, clase):
    he = motor()
    assert higrotermia.u_lim("hueco", zona) == limite
    datos = hueco()
    datos.update(he_uh=limite, he_clase_aire=clase)
    general = proyecto()
    general["zona_cte"] = zona
    resultado = he.comprobar(datos, general)
    assert resultado["transmitancia"]["estado"] == "CUMPLE"
    assert resultado["aire"]["estado"] == "CUMPLE"
    datos.update(he_uh=math.nextafter(limite, math.inf), he_clase_aire=clase - 1)
    resultado = he.comprobar(datos, general)
    assert resultado["transmitancia"]["estado"] == "INCUMPLE"
    assert resultado["aire"]["estado"] == "INCUMPLE"


@pytest.mark.parametrize("zona", ["", "Z", "C4", None])
def test_zona_ausente_o_invalida_no_inventa_c(zona):
    general = proyecto()
    general["zona_cte"] = zona
    resultado = motor().comprobar(hueco(), general)
    assert resultado["transmitancia"]["estado"] == "PENDIENTE"
    assert resultado["aire"]["estado"] == "PENDIENTE"


@pytest.mark.parametrize("elemento,zona", [("hueco", "Z"), ("hueco", ""), ("inventado", "C")])
def test_tabla_no_disfraza_errores_como_fachada_c(elemento, zona):
    with pytest.raises(ValueError):
        higrotermia.u_lim(elemento, zona)


def test_comprobar_opaco_tampoco_disfraza_una_zona_invalida():
    with pytest.raises(ValueError):
        higrotermia.comprobar({"materiales": {}}, [], zona="Z")


def test_puerta_opaca_tiene_su_fila_y_no_se_infiere_del_material():
    datos = hueco()
    datos.update(type="door", he_uh=5.7, he_fraccion_vidrio=0.5)
    assert motor().comprobar(datos, proyecto())["transmitancia"]["estado"] == "CUMPLE"
    datos["he_fraccion_vidrio"] = 0.51
    assert motor().comprobar(datos, proyecto())["transmitancia"]["estado"] == "INCUMPLE"
    datos["he_fraccion_vidrio"] = None
    assert motor().comprobar(datos, proyecto())["transmitancia"]["estado"] == "PENDIENTE"


def test_retranqueo_real_cambia_el_objetivo_sin_certificar_qsol():
    datos = hueco()
    datos["he_obstaculo"] = "retranqueo"
    he = motor()
    sin = he.comprobar(datos, proyecto(), geometria={"orientacion": "S", "retranqueo": 0.0})
    con = he.comprobar(datos, proyecto(), geometria={"orientacion": "S", "retranqueo": 0.3})
    assert sin["solar"]["estado"] == "INCUMPLE OBJETIVO"
    assert con["solar"]["estado"] == "CUMPLE OBJETIVO"
    assert con["solar"]["valor"] == pytest.approx(0.6 * 0.39)
    assert "qsol,jul" in con["alcance"]
    assert he.factor_retranqueo("N", 0.3, 1.2, 1.2) == 1.0
    assert he.factor_retranqueo("S", 0.06, 1.2, 1.2) == 1.0


def test_voladizo_tabla_16_y_proteccion_movil_declarada():
    he = motor()
    assert he.factor_voladizo("S", 0.6, 0.12, 1.2) == 0.82
    datos = hueco()
    datos.update(he_proteccion="lamas", he_g_protegido=None)
    assert he.comprobar(datos, proyecto())["solar"]["estado"] == "PENDIENTE"
    datos.update(he_g_protegido=0.25, he_referencia="Ensayo sintético")
    assert he.comprobar(datos, proyecto())["solar"]["valor"] == 0.25


def test_sin_verano_u_objetivo_no_se_inventa_limite_solar():
    he = motor()
    for campo, valor in (("severidad_verano", None), ("g_objetivo", None)):
        general = proyecto()
        general[campo] = valor
        assert he.comprobar(hueco(), general)["solar"]["estado"] == "PENDIENTE"
    datos = hueco()
    datos["he_envolvente"] = "no"
    assert all(
        he.comprobar(datos, proyecto())[k]["estado"] == "NO APLICA"
        for k in ("transmitancia", "aire", "solar")
    )


@pytest.mark.parametrize(
    "clave,valor",
    [
        ("he_uh", float("nan")),
        ("he_uh", 0),
        ("he_uh", True),
        ("he_g_vidrio", 1.1),
        ("he_clase_aire", 2.5),
        ("he_clase_aire", 5),
        ("he_fsh", -0.1),
        ("he_fraccion_vidrio", float("inf")),
    ],
)
def test_datos_no_finitos_o_imposibles_se_rechazan(clave, valor):
    with pytest.raises(ValueError):
        motor().validar({clave: valor})
