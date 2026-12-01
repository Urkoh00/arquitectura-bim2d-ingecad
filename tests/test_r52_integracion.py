# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cantidades físicas, edición de equipos, reversión completa y ayudas ligadas al mismo INSERT.
import pytest
from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo
from tests.test_fichas import qt  # noqa: F401
from tests.test_r46_edicion import reactores  # noqa: F401
from tests.test_r52_distribucion import recinto

SPEC = cargar_perfil()


@pytest.mark.parametrize(
    "tipo", ("barra_fija", "lavabo_accesible", "espejo_inclinable", "aro_aereo")
)
def test_las_cantidades_miden_material_no_la_altura_de_montaje(tipo):
    sesion = Sesion(SPEC)
    datos = modulo("muebles_catalogo").definicion(tipo)
    modulo("muebles").insertar(sesion.ctx, (8, 3), {**datos, "rotation": 30})
    elemento = modulo("exchange").build(sesion.document.doc)["elements"][0]
    caras, volumen, _ = modulo("muebles_modelo").solido({**datos, "position": (0, 0)})
    puntos = [p for cara, _ in caras for p in cara]
    for i, clave in enumerate(("Width", "Length", "Height")):
        assert elemento["quantities"][clave] == pytest.approx(
            max(p[i] for p in puntos) - min(p[i] for p in puntos)
        )
    assert elemento["quantities"]["NetVolume"] == pytest.approx(volumen)
    assert elemento["params"]["height"] == datos["height"]


def test_la_ficha_del_equipo_escalado_conserva_modulos_y_detalles(qt):
    sesion = Sesion(SPEC)
    catalogo = modulo("muebles_catalogo")
    datos = catalogo.definicion("rack_bobinas")
    datos.update({c: datos[c] * 1.6 for c in ("width", "depth", "height")})
    datos.update(modules=4, detalle_escala=[1.6] * 3)
    dialogo, leer = modulo("muebles_ficha").formulario(sesion.ctx, datos)
    assert dialogo._arq["modulos"].maximum() == 4
    leidos = leer()
    assert leidos["modules"] == datos["modules"]
    assert leidos["detalle_escala"] == datos["detalle_escala"]
    modelo = modulo("muebles_modelo")
    originales, volumen, _ = modelo.solido({**datos, "position": (0, 0)})
    actuales, nuevo_volumen, _ = modelo.solido({**leidos, "position": (0, 0)})
    assert nuevo_volumen == pytest.approx(volumen, rel=1e-10)
    assert len(originales) == len(actuales)
    for (a, huecos_a), (b, huecos_b) in zip(originales, actuales):
        assert len(a) == len(b) and len(huecos_a) == len(huecos_b)
        for primero, segundo in zip(a, b):
            assert primero == pytest.approx(segundo, abs=1e-10)
    dialogo.reject()


def test_la_linea_no_admite_parametros_sin_efecto_sobre_el_equipo():
    sesion = Sesion(SPEC)
    herramienta = sesion.herramienta("-BLOQUE")
    herramienta.on_option("tipo mesa_ordenadores")
    originales = dict(herramienta.valores)
    herramienta.on_option("diametro .04")
    assert herramienta.valores == originales


def test_un_fallo_en_el_aseo_completo_no_deja_muebles_bloques_ni_historial(monkeypatch):
    from ezdxf.layouts import BlockLayout

    sesion = Sesion(SPEC)
    recinto(sesion)
    dibujo = sesion.document.doc
    entidades = set(dibujo.entitydb)
    bloques = {b.name for b in dibujo.blocks}
    profundidad = sesion.history.depth
    original = BlockLayout.add_lwpolyline
    llamadas = []

    def fallar(layout, *args, **kwargs):
        entidad = original(layout, *args, **kwargs)
        llamadas.append(entidad)
        if len(llamadas) == 10:
            raise RuntimeError("Fallo sintético durante el aseo")
        return entidad

    monkeypatch.setattr(BlockLayout, "add_lwpolyline", fallar)
    with pytest.raises(RuntimeError):
        modulo("muebles_auto").amueblar(sesion.ctx, (11.5, 21.5))
    assert sesion.history.depth == profundidad
    assert not sesion.entidades("furniture")
    assert {b.name for b in dibujo.blocks} == bloques
    assert set(dibujo.entitydb) == entidades


def test_la_reserva_se_mueve_con_el_insert_y_se_restaura_al_deshacer(reactores):
    from core import actions

    sesion = Sesion(SPEC)
    datos = modulo("muebles_catalogo").definicion("inodoro_accesible")
    entidad = modulo("muebles").insertar(sesion.ctx, (0, 0), datos).entity
    originales = [
        (
            e.dxftype(),
            tuple(e.dxf.location)
            if e.dxftype() == "POINT"
            else tuple(tuple(p) for p in e.get_points()),
        )
        for e in entidad.virtual_entities()
    ]
    identidad = sesion.datos(entidad)["id"]
    sesion.history.execute(actions.move_entities([entidad], 4, 2))
    assert sesion.datos(entidad)["id"] == identidad
    assert tuple(entidad.dxf.insert)[:2] == (4, 2)
    assert len(list(entidad.virtual_entities())) == len(originales)
    sesion.history.undo()
    restauradas = [
        (
            e.dxftype(),
            tuple(e.dxf.location)
            if e.dxftype() == "POINT"
            else tuple(tuple(p) for p in e.get_points()),
        )
        for e in entidad.virtual_entities()
    ]
    assert restauradas == originales
