# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el envío de capas exige capacidad de clase y un eje recto utilizable.
import pytest

from arquitectura_ingetrazo import arquitectura_bim as extension
from tests.test_extension_entrega_ifc import REGLAS
from tests.test_r24_materiales import crear_muro


def _version_actual():
    from arquitectura_ingecad.version_ingetrazo import analizar
    return analizar('0.6.4.1')


def test_host_capaz_recibe_capas_y_referencia_sin_cambiar_el_contrato(monkeypatch):
    monkeypatch.setattr(extension, '_version_modelador', _version_actual)
    monkeypatch.setattr(extension, '_problemas_capas_muro', lambda _datos: [])
    elemento = crear_muro('derecha', 30)
    etiqueta = {}
    extension._etiqueta_material_muro(etiqueta, elemento)
    extension._etiqueta_eje_muro(etiqueta, elemento, (0, 0, 0))
    entrega = extension._entrega_ifc(elemento, etiqueta, REGLAS)
    assert entrega['layers'] == elemento['material_layers']
    assert entrega['layer']['offset'] == -.3
    assert etiqueta['axis']['start'] == [0, 0, 0]


@pytest.mark.parametrize('eje', [None, {}, {'start': [0, 0, 0], 'end': [0, 0, 0]},
                               {'start': [0, 0, 0], 'end': [float('nan'), 0, 0]}])
def test_sin_eje_recto_no_se_envian_capas_aunque_el_host_admita_la_clase(monkeypatch, eje):
    monkeypatch.setattr(extension, '_version_modelador', _version_actual)
    monkeypatch.setattr(extension, '_problemas_capas_muro', lambda _datos: [])
    elemento = crear_muro('eje', 0)
    etiqueta = {}
    extension._etiqueta_material_muro(etiqueta, elemento)
    if eje is not None:
        etiqueta['axis'] = eje
    entrega = extension._entrega_ifc(elemento, etiqueta, REGLAS)
    assert 'layer' not in entrega and 'layers' not in entrega
    assert 'eje recto' in etiqueta['layer_warning']
    assert etiqueta['material_layers'] == elemento['material_layers']
