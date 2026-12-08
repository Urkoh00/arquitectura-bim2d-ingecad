# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: dos listas más de una revisión externa (24-11): carpintería huérfana
#   en MEMORIACARP, deshacer de un plano que falló pronto y escala uniforme
#   con tolerancia relativa. Fallan sin la corrección.
from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_wall_tools import Session, draw
from tests.test_wall_tools_2 import _door


def test_memoria_ignora_una_carpinteria_sin_muro(plugin):  # noqa: F811
    from arquitectura_ingecad import memoria_modelo as MM
    s = Session(plugin)
    t = s.tool('MURO')
    draw(t, (0, 0), (4, 0))
    _door(s, list(s.walls().values())[0], 1.0)
    muro = list(s.walls().values())[0]
    s.document.doc.modelspace().unlink_entity(muro)       # muro borrado sin regenerar
    MM.leer(s.document.doc)                                # antes: KeyError


def test_deshacer_un_plano_que_no_llego_a_hacerse():
    from arquitectura_ingecad.memoria_plano import PlanoMemoria
    orden = PlanoMemoria({"escala": 50}, (0, 0))
    assert orden.capas_creadas == [] and orden.crea_discontinua is False and orden.anteriores == []


def test_escala_pequena_y_desigual_no_es_uniforme():
    from arquitectura_ingecad.frame import Affine
    a = Affine(((0, 0, 0), (1e-6, 0, 0), (0, 2e-6, 0), (0, 0, 1)))
    assert not a.uniform
    b = Affine(((0, 0, 0), (1e-6, 0, 0), (0, 1e-6, 0), (0, 0, 1)))
    assert b.uniform


def test_cuadro_de_superficies_sigue_con_un_recinto_danado(plugin, monkeypatch):  # noqa: F811
    from arquitectura_ingecad import space_envelope as SE
    from arquitectura_ingecad import superficies as SU
    from tests.test_wall_tools import _room
    s = Session(plugin)
    _room(s)
    s.tool('RECINTO').on_point((2, 2))

    def roto(*_a, **_k):
        raise ValueError('El recinto por polilínea necesita un contorno cerrado')
    monkeypatch.setattr(SE, 'outline', roto)
    filas = SU.table(s.document.doc)[0]
    assert filas and 'contorno cerrado' in filas[0]['error']
