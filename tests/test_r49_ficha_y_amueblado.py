# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: miniaturas, anclaje, autoamueblado y paridad con la variante sin ventanas.
import pytest
from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo
from tests.test_fichas import qt  # noqa: F401

SPEC = cargar_perfil()


def crear_recinto(sesion, uso, puntos=None, islas=None):
    puntos = puntos or [(0, 0), (5, 0), (5, 5), (0, 5)]
    room = {"outer": puntos, "holes": islas or [], "area": 25, "perimeter": 20}
    orden, datos = modulo("wall_tools").create_space(
        (2, 2),
        room,
        name="Estancia sintética",
        number="1",
        height=2.7,
        use=uso,
        boundary_mode="polyline",
    )
    modulo("transactions").apply_architectural_change(sesion.ctx, orden, kind="space")
    return datos


def test_galeria_familias_y_parametros_se_reflejan_en_el_mismo_dato(qt):
    from PySide6.QtCore import Qt

    sesion = Sesion(SPEC)
    catalogo = modulo("muebles_catalogo")
    dialogo, leer = modulo("muebles_ficha").formulario(
        sesion.ctx, catalogo.definicion("sofa_2")
    )
    c = dialogo._arq
    assert c["galeria"].count() == len(catalogo.tipos()) >= 90
    c["familia"].setCurrentIndex(c["familia"].findData("Cocina"))
    visibles = [
        c["galeria"].item(i)
        for i in range(c["galeria"].count())
        if not c["galeria"].item(i).isHidden()
    ]
    assert visibles and all(item.data(Qt.UserRole + 1) == "Cocina" for item in visibles)
    item = next(item for item in visibles if item.data(Qt.UserRole) == "isla_cocina")
    c["galeria"].setCurrentItem(item)
    c["width"].setValue(2.2)
    c["height"].setValue(0.95)
    c["anclaje"].setCurrentIndex(c["anclaje"].findData("superior_izquierda"))
    assert leer()["furniture_type"] == "isla_cocina"
    assert leer()["width"] == 2.2 and leer()["height"] == 0.95
    assert leer()["punto_insercion"] == "superior_izquierda"
    assert any(i.data(0) == "punto_insercion" for i in c["escena"].items())
    dialogo.reject()


def test_cada_miniatura_tiene_aspa_roja_pero_no_hay_rojo_en_el_bloque(qt):
    catalogo = modulo("muebles_catalogo")
    for tipo in catalogo.tipos():
        imagen = (
            modulo("muebles_miniaturas")
            .icono(catalogo.definicion(tipo), 72)
            .pixmap(72, 72)
            .toImage()
        )
        assert any(
            imagen.pixelColor(x, y).red() > 200 and imagen.pixelColor(x, y).green() < 80
            for x in range(72)
            for y in range(72)
        )
    sesion = Sesion(SPEC)
    orden = modulo("muebles").insertar(
        sesion.ctx, (0, 0), catalogo.definicion("sofa_l")
    )
    assert all(
        e.dxf.color == 0 for e in sesion.document.doc.blocks[orden.entity.dxf.name]
    )


@pytest.mark.parametrize(
    "uso,esperados",
    [
        ("Cocina", {"modulo_bajo", "fregadero_doble", "placa_vitro", "frigorifico"}),
        ("Baño", {"inodoro", "mueble_lavabo", "ducha"}),
        ("Lavandería", {"lavadora", "termo"}),
    ],
)
def test_autoamueblado_usa_piezas_nuevas_y_se_deshace_en_un_paso(uso, esperados):
    sesion = Sesion(SPEC)
    crear_recinto(sesion, uso)
    antes = sesion.history.depth
    informe = modulo("muebles_auto").amueblar(sesion.ctx, (2, 2))
    assert len(informe["colocadas"]) == len(esperados), informe
    piezas = [
        sesion.datos(e)
        for e in sesion.document.doc.modelspace()
        if (sesion.datos(e) or {}).get("kind") == "furniture"
    ]
    assert {p["furniture_type"] for p in piezas} == esperados
    ids = {p["id"] for p in piezas}
    assert sesion.history.depth == antes + 1
    sesion.history.undo()
    assert not [
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.datos(e) or {}).get("kind") == "furniture"
    ]
    sesion.history.redo()
    assert {
        sesion.datos(e)["id"]
        for e in sesion.document.doc.modelspace()
        if (sesion.datos(e) or {}).get("kind") == "furniture"
    } == ids
    assert not modulo("muebles_auto").amueblar(sesion.ctx, (2, 2))["colocadas"]
    assert sesion.history.depth == antes + 1


def test_autoamueblado_no_ocupa_islas_ni_barridos(monkeypatch):
    from arquitectura_ingecad.geom import polygon

    sesion = Sesion(SPEC)
    crear_recinto(sesion, "Cocina", islas=[[(0, 0), (2, 0), (2, 1), (0, 1)]])
    reserva = [(2.1, 0), (4, 0), (4, 1.8), (2.1, 1.8)]
    auto = modulo("muebles_auto")
    monkeypatch.setattr(auto, "barridos", lambda *_, **_opciones: [reserva])
    informe = auto.amueblar(sesion.ctx, (3, 3))
    assert informe["colocadas"]
    for punto, datos in informe["colocadas"]:
        huella = modulo("muebles").puntos_planta(
            {**datos, "position": punto}, modulo("muebles_catalogo").contorno(datos)
        )
        assert (
            polygon.overlap_area(
                polygon.convex_parts(huella), polygon.convex_parts(reserva)
            )
            < 1e-7
        )


def test_variante_textual_ofrece_anclaje_alto_y_amueblado_sin_dialogos(monkeypatch):
    def prohibido(*_):
        pytest.fail("La variante textual abrió una ficha")

    monkeypatch.setattr(modulo("muebles_ficha"), "formulario", prohibido)
    sesion = Sesion(SPEC)
    herramienta = sesion.herramienta("-BLOQUE")
    for entrada in (
        "tipo libreria",
        "ancho 2.4",
        "alto 2.2",
        "punto posterior izquierda",
        "modulos 4",
    ):
        assert herramienta.on_option(entrada)
    herramienta.on_point((2, 3))
    pieza = next(e for e in sesion.document.doc.modelspace() if e.dxftype() == "INSERT")
    datos = sesion.datos(pieza)
    assert datos["height"] == 2.2 and datos["punto_insercion"] == "superior_izquierda"
    assert datos["modules"] == 4
    cocina = Sesion(SPEC)
    crear_recinto(cocina, "Cocina")
    orden = cocina.herramienta("-BLOQUE")
    assert orden.on_option("recinto")
    orden.on_point((2, 2))
    assert (
        len(
            [
                e
                for e in cocina.document.doc.modelspace()
                if (cocina.datos(e) or {}).get("kind") == "furniture"
            ]
        )
        == 4
    )


def test_ficha_ofrece_las_cinco_vistas_del_objeto_fisico(qt):
    sesion = Sesion(SPEC)
    dialogo, _leer = modulo("muebles_ficha").formulario(
        sesion.ctx, modulo("muebles_catalogo").definicion("libreria")
    )
    for nombre in ("Planta", "Axonométrica", "Alzado", "Lateral", "Sección"):
        dialogo._arq["proyeccion"].setCurrentText(nombre)
        assert dialogo._arq["escena"].items(), nombre
    assert not list(sesion.document.doc.modelspace())
    dialogo.reject()


def test_los_equipos_elevados_conservan_recinto_y_cota_real():
    for uso, tipo, elevacion in (
        ("Cocina", "placa_vitro", 0.9),
        ("Lavandería", "termo", 1.2),
    ):
        sesion = Sesion(SPEC)
        recinto = crear_recinto(sesion, uso)
        modulo("muebles_auto").amueblar(sesion.ctx, (2, 2))
        datos = next(
            sesion.datos(e)
            for e in sesion.entidades("furniture")
            if sesion.datos(e)["furniture_type"] == tipo
        )
        assert datos["space_id"] == recinto["id"]
        assert datos["base"] == elevacion
        assert not modulo("muebles_auto").amueblar(sesion.ctx, (2, 2))["colocadas"]
