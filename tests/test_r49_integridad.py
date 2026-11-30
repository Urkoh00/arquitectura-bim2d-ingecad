# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: barridos reales, rollback y clasificación verificable sin ofrecer un IFC inexistente.

import pytest

from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo
from tests.test_r49_ficha_y_amueblado import crear_recinto

SPEC = cargar_perfil()


def test_puerta_real_reserva_su_barrido_al_amueblar():
    sesion = Sesion(SPEC)
    pared = sesion.muro((0, 0), (5, 0))
    sesion.hueco(pared, 2)
    crear_recinto(
        sesion,
        "Cocina",
        puntos=[(0.15, 0.15), (4.85, 0.15), (4.85, 4.85), (0.15, 4.85)],
    )
    auto = modulo("muebles_auto")
    reservas = auto.barridos(sesion.document.doc, 0)
    assert reservas
    informe = auto.amueblar(sesion.ctx, (3, 3))
    assert len(informe["colocadas"]) == 4
    poligonos = modulo("geom.polygon")
    for punto, datos in informe["colocadas"]:
        huella = modulo("muebles").puntos_planta(
            {**datos, "position": punto}, modulo("muebles_catalogo").contorno(datos)
        )
        for reserva in reservas:
            assert (
                poligonos.overlap_area(
                    poligonos.convex_parts(huella), poligonos.convex_parts(reserva)
                )
                < 1e-7
            )


def test_fallo_en_un_bloque_de_la_propuesta_no_deja_inserciones_parciales(monkeypatch):
    from ezdxf.layouts import BlockLayout

    sesion = Sesion(SPEC)
    crear_recinto(sesion, "Cocina")
    dibujo = sesion.document.doc
    bloques = {b.name for b in dibujo.blocks}
    entidades = set(dibujo.entitydb)
    profundidad = sesion.history.depth
    original = BlockLayout.add_lwpolyline
    llamadas = []

    def fallar(layout, *args, **kwargs):
        entidad = original(layout, *args, **kwargs)
        llamadas.append(entidad)
        if len(llamadas) == 10:
            raise RuntimeError("Fallo sintético durante la segunda pieza")
        return entidad

    monkeypatch.setattr(BlockLayout, "add_lwpolyline", fallar)
    with pytest.raises(RuntimeError):
        modulo("muebles_auto").amueblar(sesion.ctx, (2, 2))
    assert sesion.history.depth == profundidad
    assert not sesion.entidades("furniture")
    assert {b.name for b in dibujo.blocks} == bloques
    assert set(dibujo.entitydb) == entidades


def test_ayudas_2d_no_aparecen_como_solidos_en_el_contrato():
    sesion = Sesion(SPEC)
    for tipo in ("giro_150", "plaza_pmr", "arbol", "piscina"):
        modulo("muebles").insertar(
            sesion.ctx, (0, 0), modulo("muebles_catalogo").definicion(tipo)
        )
    modelo = modulo("exchange").build(sesion.document.doc)
    assert not modelo["elements"]


def test_todas_las_clases_declaradas_existen_en_ifc4():
    ifcopenshell = pytest.importorskip("ifcopenshell")
    esquema = ifcopenshell.ifcopenshell_wrapper.schema_by_name("IFC4")
    catalogo = modulo("muebles_catalogo")
    for tipo in catalogo.tipos():
        datos = catalogo.definicion(tipo)
        assert esquema.declaration_by_name(datos["ifc_class"]) is not None


def test_dxf_conserva_los_parametros_nuevos_de_todo_el_catalogo(tmp_path):
    import ezdxf

    sesion = Sesion(SPEC)
    catalogo = modulo("muebles_catalogo")
    esperados = {}
    for indice, tipo in enumerate(catalogo.tipos()):
        datos = {
            **catalogo.definicion(tipo),
            "punto_insercion": "superior_izquierda",
            "rotation": 17,
        }
        orden = modulo("muebles").insertar(sesion.ctx, (indice * 5, 0), datos)
        registro = sesion.datos(orden.entity)
        esperados[registro["id"]] = registro
    destino = tmp_path / "catalogo_r49.dxf"
    sesion.document.doc.saveas(destino)
    dibujo = ezdxf.readfile(destino)
    leidos = [modulo("architectural").metadata(e) for e in dibujo.modelspace()]
    assert len(leidos) == len(catalogo.tipos())
    assert {d["id"]: d for d in leidos} == esperados
    assert not dibujo.audit().has_errors
