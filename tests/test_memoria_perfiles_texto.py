# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la ficha dibujada de MEMORIACARP reserva la transmitancia al perfil térmico.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as anfitrion
from tests.test_r28_marcas_dibujo import modelo
from tests.test_r28a_plano import generar

plugin = anfitrion.plugin


@pytest.mark.parametrize('perfil', ['planos', 'bim', 'termico'])
def test_la_transmitancia_solo_se_ofrece_en_el_perfil_termico(plugin, monkeypatch, perfil):
    sesion, _, _ = modelo(plugin)
    monkeypatch.setenv('ARQ_PERFIL', perfil)
    originales = deepcopy([sesion.meta(e) for e in sesion.document.doc.modelspace()
                          if (sesion.meta(e) or {}).get('kind') in ('wall', 'opening')])
    generar(sesion, plugin)
    textos = [e.plain_text() for e in sesion.document.doc.modelspace() if e.dxftype() == 'MTEXT']
    assert any('Hueco:' in texto for texto in textos)
    assert any('U:' in texto for texto in textos) == (perfil == 'termico')
    actuales = [sesion.meta(e) for e in sesion.document.doc.modelspace()
                if (sesion.meta(e) or {}).get('kind') in ('wall', 'opening')]
    # Generar puede asignar marcas; no debe borrar ninguna propiedad constructiva o térmica.
    for anterior, actual in zip(originales, actuales):
        assert {k: v for k, v in anterior.items() if k not in ('mark', 'mark_manual')} == {
            k: v for k, v in actual.items() if k not in ('mark', 'mark_manual')}
