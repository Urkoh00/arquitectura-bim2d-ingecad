# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el mobiliario físico tiene sólidos y vistas, no solo un alto guardado junto al símbolo.
import math
import pytest
from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo

SPEC = cargar_perfil()
CATALOGO = modulo("muebles_catalogo")


@pytest.mark.parametrize("tipo", CATALOGO.tipos())
def test_cada_tipo_fisico_tiene_volumen_y_alzado_del_mismo_objeto(tipo):
    datos = {**CATALOGO.definicion(tipo), "position": [2, 3], "mirrored": False}
    caras, volumen, piezas = modulo("muebles_modelo").solido(datos)
    if datos["solo_2d"]:
        assert not caras and not piezas and volumen == 0
        return
    assert caras and volumen > 0 and piezas
    assert modulo("geom.solids").face_volume(caras) == pytest.approx(
        volumen, rel=1e-7, abs=1e-9
    )
    assert math.fsum(p["volume"] for p in piezas) == pytest.approx(volumen)
    assert len(caras) <= 300
    puntos = [
        p for exterior, huecos in caras for bucle in [exterior, *huecos] for p in bucle
    ]
    # El plato enrasado de R52 ocupa material bajo el suelo de inserción.
    altura_superior = 0 if tipo == "ducha_accesible" else datos["height"]
    assert max(p[2] for p in puntos) == pytest.approx(altura_superior)
    vista = modulo("geom.vistas")
    elemento = {
        "id": "mueble",
        "ifc_class": "IfcBuildingElementProxy",
        "faces": modulo("exchange")._faces_json(caras),
    }
    camara = vista.Camara((1, 2), (datos["width"] + 3, 2), (2, 4), seccion=False)
    resultado = vista.vista([elemento], camara)
    assert resultado["vistos"]


def test_objeto_3d_entra_en_contrato_y_seccion_con_identidad_del_insert():
    sesion = Sesion(SPEC)
    datos = {
        **CATALOGO.definicion("libreria"),
        "height": 2.1,
        "punto_insercion": "superior_izquierda",
    }
    orden = modulo("muebles").insertar(sesion.ctx, (3, 4), datos)
    modelo = modulo("exchange").build(sesion.document.doc)
    assert len(modelo["elements"]) == 1
    elemento = modelo["elements"][0]
    assert elemento["id"] == sesion.datos(orden.entity)["id"]
    assert elemento["ifc_class"] == elemento["params"]["ifc_class"]
    assert elemento["params"]["ifc_class"] == "IfcFurniture"
    geometria = modulo("geom.vistas")
    camara = geometria.Camara((1, 3.825), (5, 3.825), (3, 5), seccion=True)
    resultado = geometria.vista([elemento], camara)
    assert resultado["cortes"] and resultado["vistos"]


def test_el_modelo_no_cambia_con_el_perfil(monkeypatch):
    sesion = Sesion(SPEC)
    modulo("muebles").insertar(sesion.ctx, (0, 0), CATALOGO.definicion("sofa_l"))
    resultados = []
    for perfil in ("planos", "bim", "termico"):
        monkeypatch.setenv("ARQ_PERFIL", perfil)
        resultados.append(modulo("exchange").build(sesion.document.doc)["elements"])
    assert resultados[0] == resultados[1] == resultados[2]


@pytest.mark.parametrize("orden_vista", ("ALZADOARQ", "SECCIONARQ"))
def test_alzado_nativo_depende_del_mueble_y_deshacer_recupera_su_estado(orden_vista):
    from core import actions, commands

    sesion = Sesion(SPEC)
    entidad = (
        modulo("muebles")
        .insertar(sesion.ctx, (3, 4), CATALOGO.definicion("libreria"))
        .entity
    )
    herramienta = sesion.herramienta(orden_vista)
    y_linea = 3.825 if orden_vista == "SECCIONARQ" else 2
    for punto in ((1, y_linea), (6, y_linea), (3, 6), (20, 0)):
        herramienta.on_point(punto)
    vistas = modulo("vistas_arq").vistas(sesion.document.doc)
    assert len(vistas) == 1
    datos_vista = vistas[0][1]
    assert sesion.datos(entidad)["id"] in datos_vista["dependency_ids"]
    original = modulo("vistas_estado").entrada(sesion.document.doc, datos_vista)[
        "input_fingerprint"
    ]
    for reactor in SPEC.reactors:
        commands.register_reactor(reactor, "r49_vistas")
    try:
        sesion.history.execute(actions.move_entities([entidad], 0.3, 0))
        nuevo = modulo("vistas_estado").entrada(sesion.document.doc, datos_vista)[
            "input_fingerprint"
        ]
        assert nuevo != original
        sesion.history.undo()
        assert (
            modulo("vistas_estado").entrada(sesion.document.doc, datos_vista)[
                "input_fingerprint"
            ]
            == original
        )
        sesion.history.redo()
        assert (
            modulo("vistas_estado").entrada(sesion.document.doc, datos_vista)[
                "input_fingerprint"
            ]
            == nuevo
        )
    finally:
        commands.unregister_reactors("r49_vistas")
