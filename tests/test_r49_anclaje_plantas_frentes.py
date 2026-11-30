# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: los muebles se insertan por esquinas del suelo, pertenecen a una planta y tienen frentes reales.
import pytest
from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo
from tests.test_r46_edicion import reactores  # noqa: F401
from tests.test_fichas import qt  # noqa: F401

SPEC = cargar_perfil()


def plantas(sesion):
    niveles = modulo("levels")
    catalogo = niveles.load(sesion.document)
    catalogo["levels"].append(
        {"id": "primera_r49", "name": "Planta primera", "elevation": 3.0}
    )
    niveles.apply(sesion.ctx, catalogo)
    return catalogo


def test_solo_hay_esquinas_y_se_prefiere_la_posterior():
    catalogo = modulo("muebles_catalogo")
    assert set(modulo("muebles_tipos").ANCLAJES) == {
        "superior_izquierda",
        "superior_derecha",
        "inferior_izquierda",
        "inferior_derecha",
    }
    for tipo in catalogo.tipos():
        assert catalogo.definicion(tipo)["punto_insercion"] == "superior_izquierda"


def test_equipo_elevado_se_inserta_por_el_suelo_de_su_planta_y_no_por_el_equipo():
    sesion = Sesion(SPEC)
    plantas(sesion)
    datos = {
        **modulo("muebles_catalogo").definicion("modulo_alto"),
        "level_id": "primera_r49",
        "base": 4.5,
    }
    orden = modulo("muebles").insertar(sesion.ctx, (3, 4), datos)
    assert orden.entity.dxf.insert.z == 3.0
    registro = sesion.datos(orden.entity)
    assert registro["level_id"] == "primera_r49" and registro["level_offset"] == 1.5
    modelo = modulo("exchange").build(sesion.document.doc)["elements"][0]
    assert min(p[2] for f in modelo["faces"] for p in f["outer"]) == pytest.approx(4.5)


def test_ficha_y_texto_permiten_elegir_planta_y_montaje(qt):
    sesion = Sesion(SPEC)
    plantas(sesion)
    dialogo, leer = modulo("muebles_ficha").formulario(
        sesion.ctx, modulo("muebles_catalogo").definicion("modulo_alto")
    )
    dialogo._arq["planta"].setCurrentIndex(
        dialogo._arq["planta"].findData("primera_r49")
    )
    dialogo._arq["base"].setValue(1.5)
    assert leer()["base"] == 4.5 and leer()["level_id"] == "primera_r49"
    dialogo.reject()
    herramienta = sesion.herramienta("-BLOQUE")
    for entrada in ("tipo modulo_alto", "planta Planta primera", "montaje 1.5"):
        assert herramienta.on_option(entrada)
    herramienta.on_point((3, 4))
    entidad = sesion.entidades("furniture")[0]
    assert entidad.dxf.insert.z == 3.0
    assert sesion.datos(entidad)["base"] == 4.5


def test_escala_y_cambio_de_planta_conservan_el_anclaje_en_suelo_y_su_deshacer(
    reactores,
):
    from core import actions

    sesion = Sesion(SPEC)
    plantas(sesion)
    datos = {
        **modulo("muebles_catalogo").definicion("modulo_alto"),
        "level_id": "primera_r49",
        "base": 4.5,
    }
    entidad = modulo("muebles").insertar(sesion.ctx, (3, 4), datos).entity
    identidad = sesion.datos(entidad)["id"]
    sesion.history.execute(actions.scale_entities([entidad], (3, 4), 2))
    assert entidad.dxf.insert.z == 3
    assert sesion.datos(entidad)["base"] == 6
    sesion.history.undo()
    assert entidad.dxf.insert.z == 3 and sesion.datos(entidad)["base"] == 4.5
    sesion.history.redo()
    assert entidad.dxf.insert.z == 3 and sesion.datos(entidad)["id"] == identidad


@pytest.mark.parametrize(
    "tipo", ("modulo_bajo", "modulo_alto", "columna_cocina", "isla_cocina")
)
def test_los_muebles_de_cocina_tienen_puertas_y_tiradores_en_el_frontal(tipo):
    catalogo = modulo("muebles_catalogo")
    datos = catalogo.definicion(tipo)
    piezas = catalogo.geometria(datos)["piezas"]
    puertas = [p for p in piezas if p["nombre"].startswith("Puerta de módulo")]
    tiradores = [p for p in piezas if p["nombre"].startswith("Tirador")]
    assert puertas and tiradores
    assert len(puertas) == len(tiradores)
    for puerta, tirador in zip(puertas, tiradores):
        assert max(p[1] for p in tirador["perfil"]) <= min(
            p[1] for p in puerta["perfil"]
        )
        assert puerta["z0"] <= tirador["z0"] < tirador["z1"] <= puerta["z1"]


def test_asignar_otra_planta_conserva_el_montaje_y_deshacer():
    sesion = Sesion(SPEC)
    plantas(sesion)
    datos = {**modulo("muebles_catalogo").definicion("modulo_alto"), "base": 1.5}
    entidad = modulo("muebles").insertar(sesion.ctx, (3, 4), datos).entity
    identidad = sesion.datos(entidad)["id"]
    modulo("levels").assign(sesion.ctx, [entidad], "primera_r49", keep_absolute=False)
    assert entidad.dxf.insert.z == 3
    assert sesion.datos(entidad)["base"] == 4.5
    assert sesion.datos(entidad)["level_offset"] == 1.5
    sesion.history.undo()
    assert entidad.dxf.insert.z == 0 and sesion.datos(entidad)["base"] == 1.5
    sesion.history.redo()
    assert sesion.datos(entidad)["id"] == identidad
    catalogo = modulo("levels").load(sesion.document)
    catalogo["levels"][1]["elevation"] = 3.5
    modulo("levels").apply(sesion.ctx, catalogo)
    assert entidad.dxf.insert.z == 3.5 and sesion.datos(entidad)["base"] == 5
    sesion.history.undo()
    assert entidad.dxf.insert.z == 3 and sesion.datos(entidad)["base"] == 4.5


def test_escalar_el_objeto_tambien_escala_sus_tiradores_y_el_volumen(reactores):
    from core import actions

    sesion = Sesion(SPEC)
    plantas(sesion)
    datos = {
        **modulo("muebles_catalogo").definicion("modulo_alto"),
        "level_id": "primera_r49",
        "base": 4.5,
    }
    entidad = modulo("muebles").insertar(sesion.ctx, (3, 4), datos).entity
    antes = modulo("exchange").build(sesion.document.doc)["elements"][0]
    sesion.history.execute(actions.scale_entities([entidad], (3, 4), 2))
    despues = modulo("exchange").build(sesion.document.doc)["elements"][0]
    assert despues["volume"] == pytest.approx(antes["volume"] * 8, rel=1e-7)
    assert entidad.dxf.insert.z == 3


def test_la_miniatura_del_modulo_alto_muestra_el_tirador_frontal():
    datos = modulo("muebles_catalogo").definicion("modulo_alto")
    pieza = next(
        p
        for p in modulo("muebles_catalogo").geometria(datos)["piezas"]
        if p["nombre"].startswith("Tirador")
    )
    puntos = [
        ((x + y) * 0.7071067811865476, z * 0.85 - (x - y) * 0.35)
        for x, y in pieza["perfil"]
        for z in (pieza["z0"], pieza["z1"])
    ]
    caja = (
        min(p[0] for p in puntos),
        min(p[1] for p in puntos),
        max(p[0] for p in puntos),
        max(p[1] for p in puntos),
    )
    trazos = modulo("muebles_vistas").proyectar(datos, "Axonométrica")
    visibles = [t for t in trazos if not t["closed"]]
    assert any(
        all(
            caja[0] - 1e-6 <= x <= caja[2] + 1e-6
            and caja[1] - 1e-6 <= z <= caja[3] + 1e-6
            for x, z in t["points"]
        )
        for t in visibles
    ), "El panel del módulo no debe tapar el tirador que tiene delante"


@pytest.mark.parametrize("tipo", ("sofa_l", "encimera_l"))
def test_las_piezas_fisicas_respetan_el_entrante_de_su_huella(tipo):
    catalogo = modulo("muebles_catalogo")
    poligonos = modulo("geom.polygon")
    datos = catalogo.definicion(tipo)
    huella = catalogo.contorno(datos)
    for pieza in catalogo.geometria(datos)["piezas"]:
        fuera = poligonos.subtract(poligonos.convex_parts(pieza["perfil"]), huella)
        assert sum(abs(poligonos.area(p)) for p in fuera) < 1e-8, pieza["nombre"]
