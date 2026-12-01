# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cada equipo juvenil conserva material cerrado, vistas, anclaje y medidas analíticas.
import math

import pytest
from tests.aceptacion_planos2d import cargar_perfil, modulo
from tests.test_r52_piezas import comprobar_cierre

cargar_perfil()
CATALOGO = modulo("muebles_catalogo")
TIPOS = sorted(modulo("muebles_juveniles").TIPOS)


@pytest.mark.parametrize("tipo", TIPOS)
def test_cada_equipo_es_fisico_ligero_y_parametrico(tipo):
    datos = {**CATALOGO.definicion(tipo), "position": (0, 0)}
    assert datos["base"] == 0
    assert datos["punto_insercion"] == "superior_izquierda"
    assert not datos["solo_2d"]
    geometria = CATALOGO.geometria(datos)
    assert sum(len(t["points"]) for t in geometria["planta"]) <= 80
    caras, volumen, partes = modulo("muebles_modelo").solido(datos)
    assert 0 < len(caras) <= 300 and volumen > 0
    comprobar_cierre(caras)
    assert modulo("geom.solids").face_volume(caras) == pytest.approx(volumen, rel=1e-8)
    assert math.fsum(p["volume"] for p in partes) == pytest.approx(volumen)
    puntos = [p for exterior, _ in caras for p in exterior]
    assert min(p[0] for p in puntos) == pytest.approx(0, abs=1e-8)
    assert max(p[1] for p in puntos) == pytest.approx(0, abs=1e-8)
    for vista in ("Planta", "Alzado", "Lateral", "Sección", "Axonométrica"):
        assert modulo("muebles_vistas").proyectar(datos, vista)
    factor = 1.3
    escalados = {
        **datos,
        **{c: datos[c] * factor for c in ("width", "depth", "height")},
        "detalle_escala": [factor] * 3,
        "rotation": 30,
        "mirrored": True,
    }
    nuevas, nuevo_volumen, _ = modulo("muebles_modelo").solido(escalados)
    comprobar_cierre(nuevas)
    assert nuevo_volumen == pytest.approx(volumen * factor**3, rel=1e-8)
    assert modulo("geom.solids").face_volume(nuevas) == pytest.approx(
        nuevo_volumen, rel=1e-8
    )


@pytest.mark.parametrize("tipo", ("mesa_ordenadores", "rack_bobinas"))
@pytest.mark.parametrize("cantidad", (1, 2, 3, 4))
def test_modulos_tienen_limite_expreso_y_geometria_real(tipo, cantidad):
    datos = {**CATALOGO.definicion(tipo), "modules": cantidad, "position": (0, 0)}
    caras, volumen, _ = modulo("muebles_modelo").solido(datos)
    assert volumen > 0
    comprobar_cierre(caras)
    with pytest.raises(ValueError, match="módulos"):
        CATALOGO.validar({**datos, "modules": 5})


@pytest.mark.parametrize("tipo,coeficiente", (("bank", 0.5), ("piramide_skate", 1 / 3)))
def test_volumen_analitico_de_las_rampas(tipo, coeficiente):
    datos = {**CATALOGO.definicion(tipo), "position": (0, 0)}
    _, volumen, _ = modulo("muebles_modelo").solido(datos)
    assert volumen == pytest.approx(
        coeficiente * datos["width"] * datos["depth"] * datos["height"]
    )


def test_la_rampa_doble_tiene_espesor_en_el_centro_y_perfil_simple():
    from shapely.geometry import Polygon

    datos = CATALOGO.definicion("mini_rampa")
    piezas = CATALOGO.geometria(datos)["piezas"]
    cara = next(
        c for c, _ in piezas[0]["caras_locales"] if all(abs(p[0]) < 1e-9 for p in c)
    )
    perfil = Polygon([(y, z) for x, y, z in cara])
    assert perfil.is_valid
    from shapely.geometry import Point

    assert perfil.contains(Point(-datos["depth"] / 2, 0.015 * datos["height"]))


def test_futbolin_tiene_veintidos_jugadores_y_las_impresoras_son_distintas():
    datos = CATALOGO.definicion("futbolin")
    assert (
        sum(p["nombre"] == "Jugador" for p in CATALOGO.geometria(datos)["piezas"]) == 22
    )
    abierta = CATALOGO.geometria(CATALOGO.definicion("impresora_3d"))
    cerrada = CATALOGO.geometria(CATALOGO.definicion("impresora_3d_cerrada"))
    assert len(cerrada["piezas"]) > len(abierta["piezas"])


def test_intencion_ifc_corresponde_a_enumeraciones_oficiales_y_no_la_cambia_el_usuario():
    import ifcopenshell.ifcopenshell_wrapper as wrapper

    esquema = wrapper.schema_by_name("IFC4")
    for tipo in TIPOS:
        datos = CATALOGO.definicion(tipo)
        enumeracion = datos["ifc_class"] + "TypeEnum"
        assert (
            datos["ifc_predefined_type"]
            in esquema.declaration_by_name(enumeracion).enumeration_items()
        )
        leidos = CATALOGO.validar({**datos, "ifc_predefined_type": "INVENTADO"})
        assert leidos["ifc_predefined_type"] == datos["ifc_predefined_type"]
