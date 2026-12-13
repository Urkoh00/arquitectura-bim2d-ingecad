# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: un elemento con un nivel que no está en el catálogo no aborta la creación con StopIteration.
"""Con las capas gestionadas por nivel, ``level_layers.suffix`` buscaba el código del
nivel con ``next()`` sin valor por defecto. Un elemento nuevo cuyo ``level_id`` y
``level`` no pertenecen al catálogo (por ejemplo, traído de otro dibujo) hacía que
``apply_architectural_change`` lanzara ``StopIteration`` sin mensaje, que ningún
``except ValueError`` captura. Hasta la 1.49.06 el sufijo no consultaba el catálogo.
"""
from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo

SPEC = cargar_perfil()


def sesion_con_niveles_gestionados():
    sesion = Sesion(SPEC)
    niveles = modulo("levels")
    documento = sesion.document
    sesion.ctx.execute(niveles.StoreCatalog({**niveles.load(documento.doc), "layer_managed": True}))
    assert niveles.load(documento.doc)["layer_managed"] is True
    return sesion


def test_un_nivel_conocido_sigue_dando_su_codigo():
    sesion = sesion_con_niveles_gestionados()
    niveles, capas = modulo("levels"), modulo("level_layers")
    catalogo = niveles.load(sesion.document.doc)
    nivel = catalogo["levels"][0]
    assert capas.suffix(catalogo, nivel["id"]) == "@" + nivel["codigo"]


def test_un_nivel_ajeno_usa_el_sufijo_anterior_en_vez_de_abortar():
    sesion = sesion_con_niveles_gestionados()
    niveles, capas = modulo("levels"), modulo("level_layers")
    catalogo = niveles.load(sesion.document.doc)
    assert capas.suffix(catalogo, "ajeno-123") == capas.sufijo_anterior("ajeno-123")


def test_crear_un_muro_con_nivel_ajeno_no_lanza_stopiteration():
    sesion = sesion_con_niveles_gestionados()
    creacion = modulo("architectural_v10")
    transacciones = modulo("transactions")
    niveles = modulo("levels")
    catalogo = niveles.load(sesion.document.doc)
    antes = len(sesion.entidades("wall"))
    cambio = creacion.create_wall((0, 0), (6, 0), level="Planta Fantasma", level_id="ajeno-123")
    transacciones.apply_architectural_change(sesion.ctx, cambio, kind="wall")
    assert len(sesion.entidades("wall")) == antes + 1
    muro = sesion.entidades("wall")[-1]
    identidad = sesion.datos(muro)["id"]
    assert sesion.datos(muro)["level_id"] == "ajeno-123"
    assert niveles.load(sesion.document.doc) == catalogo
    sesion.history.undo()
    assert len(sesion.entidades("wall")) == antes
    sesion.history.redo()
    muro = sesion.entidades("wall")[-1]
    assert sesion.datos(muro)["id"] == identidad
    assert sesion.datos(muro)["level_id"] == "ajeno-123"
    assert niveles.load(sesion.document.doc) == catalogo
