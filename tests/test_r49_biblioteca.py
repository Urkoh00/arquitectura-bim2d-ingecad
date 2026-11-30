# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: catálogo ampliado, ligereza, clasificación y persistencia de cada pieza.
import math
import pytest
from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo
from tests.test_r46_edicion import reactores  # noqa: F401

SPEC = cargar_perfil()
NUEVOS = (
    "modulo_bajo",
    "modulo_alto",
    "columna_cocina",
    "isla_cocina",
    "barra_taburetes",
    "fregadero_doble",
    "campana",
    "microondas",
    "congelador",
    "placa_gas",
    "placa_vitro",
    "mueble_lavabo",
    "doble_lavabo",
    "inodoro_suspendido",
    "panel_ducha",
    "toallero",
    "lavadero",
    "banera_hidromasaje",
    "mampara",
    "lavadora",
    "secadora",
    "termo",
    "vinoteca",
    "televisor",
    "ordenador",
    "radiador",
    "caldera",
    "split",
    "cuadro_electrico",
    "contadores",
    "cama_juvenil",
    "litera",
    "cuna",
    "comoda",
    "tocador",
    "canape",
    "mesita_doble",
    "sofa_l",
    "aparador",
    "vitrina",
    "libreria",
    "puf",
    "mesa_redonda",
    "mesa_ovalada",
    "consola",
    "coche_compacto",
    "moto",
    "bicicleta",
    "plaza_aparcamiento",
    "plaza_pmr",
    "aparcabicis",
    "arbol",
    "arbusto",
    "cesped",
    "piscina",
    "giro_150",
    "giro_120",
    "inodoro_accesible",
    "simbolo_pmr",
    "barra_apoyo",
    "asiento_ducha",
    "banco_jardin",
    "mesa_jardin",
    "macetero",
)


@pytest.mark.parametrize("tipo", NUEVOS)
def test_cada_pieza_nueva_tiene_dibujo_ligero_clase_y_capa(tipo):
    catalogo = modulo("muebles_catalogo")
    datos = catalogo.definicion(tipo)
    assert datos["solo_2d"] is (datos["height"] == 0)
    for factor in (0.55, 1, 3):
        editada = {
            **datos,
            "width": datos["width"] * factor,
            "depth": datos["depth"] * factor,
        }
        trazos = catalogo.simbolo(editada)
        puntos = [p for t in trazos if not t.get("auxiliar") for p in t["points"]]
        assert 2 <= len(puntos) <= 80
        assert all(math.isfinite(c) for p in puntos for c in p)
        assert all(
            -1e-8 <= x <= editada["width"] + 1e-8
            and -editada["depth"] - 1e-8 <= y <= 1e-8
            for x, y in puntos
        )
    sesion = Sesion(SPEC)
    orden = modulo("muebles").insertar(sesion.ctx, (2, 3), datos)
    assert orden.entity.dxf.layer == "ARQ-MOBILIARIO"
    registro = sesion.datos(orden.entity)
    assert registro["ifc_class"] == datos["ifc_class"]
    assert registro["solo_2d"] == datos["solo_2d"]
    assert len(list(sesion.document.doc.modelspace())) == 1


def test_tambien_se_rehacen_las_piezas_previas_y_no_se_duplican():
    catalogo = modulo("muebles_catalogo")
    tipos = catalogo.tipos()
    assert len(tipos) == len(set(tipos)) and len(tipos) >= 90
    assert tipos.count("lavavajillas") == tipos.count("horno") == 1
    for tipo in tipos:
        datos = catalogo.definicion(tipo)
        assert datos["version_simbolo"] == 2
        assert "punto_insercion" in datos and "solo_2d" in datos
        assert sum(len(t["points"]) for t in catalogo.simbolo(datos)) <= 80


def test_punto_insercion_posterior_no_deforma_el_componente():
    catalogo = modulo("muebles_catalogo")
    datos = {**catalogo.definicion("sofa_l"), "punto_insercion": "superior_derecha"}
    puntos = [p for t in catalogo.simbolo(datos) for p in t["points"]]
    assert min(p[0] for p in puntos) == pytest.approx(-datos["width"])
    assert max(p[1] for p in puntos) == pytest.approx(0)
    assert sum(len(t["points"]) for t in catalogo.simbolo(datos)) <= 80


def test_solo_2d_no_permite_fingir_un_solido_y_clase_electrica_es_ifc4():
    catalogo = modulo("muebles_catalogo")
    with pytest.raises(ValueError):
        catalogo.validar({**catalogo.definicion("giro_150"), "height": 1})
    assert (
        catalogo.definicion("cuadro_electrico")["ifc_class"]
        == "IfcElectricDistributionBoard"
    )


def test_nuevos_parametros_y_geometria_se_conservan_con_edicion_nativa(reactores):
    from core import actions

    sesion = Sesion(SPEC)
    datos = {
        **modulo("muebles_catalogo").definicion("libreria"),
        "punto_insercion": "superior_derecha",
        "width": 2.4,
        "height": 2.1,
    }
    entidad = modulo("muebles").insertar(sesion.ctx, (3, 4), datos).entity
    identidad = sesion.datos(entidad)["id"]
    sesion.history.execute(actions.scale_entities([entidad], (0, 0), 1.5))
    actual = sesion.datos(entidad)
    assert actual["id"] == identidad and actual["height"] == pytest.approx(3.15)
    reales = [list(e.get_points("xy")) for e in entidad.virtual_entities()]
    esperados = [
        modulo("muebles").puntos_planta(actual, t["points"])
        for t in modulo("muebles_catalogo").simbolo(actual)
    ]
    for real, esperado in zip(reales, esperados):
        assert all(math.dist(a, b) < 1e-7 for a, b in zip(real, esperado))
    sesion.history.undo()
    assert sesion.datos(entidad)["height"] == 2.1
    sesion.history.redo()
    assert sesion.datos(entidad)["id"] == identidad
