# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el contraste de capas indexa una sola vez sin ocultar equivalencias ambiguas.
from copy import deepcopy

from arquitectura_ingecad import catalogo_constructivo as catalogo
from tests.test_catalogo_constructivo import _termica


def test_indice_se_construye_una_vez_por_contraste(monkeypatch):
    termica = _termica({'Material de prueba': .4, 'Testigo exclusivo de índice': .8})
    solucion = {'familia': 'PT', 'capas': [
        {'material': 'Material de prueba', 'espesor': .1, 'propiedades': {}} for _ in range(25)]}
    llamadas = []
    original = catalogo._forma

    def forma(nombre):
        if nombre == 'Testigo exclusivo de índice':
            llamadas.append(nombre)
        return original(nombre)

    monkeypatch.setattr(catalogo, '_forma', forma)
    antes = deepcopy(termica)
    salida = catalogo.contrastar(solucion, termica)
    assert len(llamadas) == 1
    assert len(salida['capas']) == 25
    assert all(fila['ministerio'] == 'Material de prueba' for fila in salida['capas'])
    assert termica == antes
    assert salida['u_ministerio'] is not None


def test_no_se_reutiliza_un_indice_de_otra_biblioteca():
    una = _termica({'Fábrica de prueba': .4})
    ambigua = _termica({'Fábrica de prueba': .4, 'FABRICA DE PRUEBA': .8})
    solucion = {'familia': 'PT', 'capas': [
        {'material': 'Fábrica de prueba', 'espesor': .1, 'propiedades': {}}]}
    assert catalogo.contrastar(solucion, una)['capas'][0]['ministerio'] == 'Fábrica de prueba'
    fila = catalogo.contrastar(solucion, ambigua)['capas'][0]
    assert fila['ministerio'] is None
    assert fila['motivo'].startswith('varios')
