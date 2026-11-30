# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cada símbolo tiene dibujo propio, medidas reales y definición independiente.
import math

import pytest

from tests.aceptacion_planos2d import cargar_perfil, modulo

cargar_perfil()

TIPOS = (
    'cama_individual', 'cama_doble', 'mesita', 'armario_exento', 'sofa_2', 'sofa_3',
    'sillon', 'mesa_centro', 'mesa_comedor', 'mueble_tv', 'encimera_recta',
    'encimera_l', 'fregadero', 'placa', 'horno', 'frigorifico', 'lavavajillas',
    'inodoro', 'lavabo', 'bide', 'ducha', 'banera', 'coche', 'escritorio',
    'estanteria', 'electrodomestico', 'silla',
)


@pytest.mark.parametrize('tipo', TIPOS)
def test_cada_tipo_tiene_geometria_caracteristica_y_dimensiones_editables(tipo):
    biblioteca = modulo('muebles_catalogo')
    definicion = biblioteca.definicion(tipo)
    assert definicion['width'] > 0 and definicion['depth'] > 0 and (definicion['height'] > 0 or definicion['solo_2d'])
    assert definicion['ifc_class'].startswith('Ifc')
    assert type(definicion['is_wet_fixture']) is bool
    original = biblioteca.simbolo(definicion)
    assert len(original) >= 3
    assert sum(len(trazo['points']) for trazo in original) >= 12
    assert all(len(trazo['points']) >= 2 for trazo in original)
    for ancho, fondo in ((definicion['width'], definicion['depth']), (2.35, 1.73)):
        datos = biblioteca.validar({**definicion, 'width': ancho, 'depth': fondo})
        trazos = biblioteca.simbolo(datos)
        puntos = [p for trazo in trazos for p in trazo['points']]
        assert min(p[0] for p in puntos) == pytest.approx(0)
        assert max(p[0] for p in puntos) == pytest.approx(ancho)
        assert min(p[1] for p in puntos) == pytest.approx(-fondo)
        assert max(p[1] for p in puntos) == pytest.approx(0)
        assert all(math.isfinite(c) for p in puntos for c in p)
    assert biblioteca.simbolo(definicion) == original


def test_catalogo_y_geometria_no_comparten_estado_mutable():
    biblioteca = modulo('muebles_catalogo')
    assert set(TIPOS).issubset(biblioteca.tipos())
    datos = biblioteca.definicion('inodoro')
    datos['width'] = 5
    assert biblioteca.definicion('inodoro')['width'] == 0.4
    assert biblioteca.definicion('inodoro')['ifc_class'] == 'IfcSanitaryTerminal'
    assert biblioteca.definicion('armario_exento')['ifc_class'] == 'IfcFurniture'
    assert biblioteca.definicion('encimera_recta')['ifc_class'] == 'IfcSystemFurnitureElement'


@pytest.mark.parametrize('campo,valor', [
    ('width', 0), ('width', float('nan')), ('depth', -1), ('height', float('inf')),
    ('width', True), ('rotation', float('nan')), ('base', float('inf')),
    ('furniture_type', 'desconocido'),
])
def test_parametros_imposibles_se_rechazan_antes_de_dibujar(campo, valor):
    biblioteca = modulo('muebles_catalogo')
    with pytest.raises(ValueError):
        biblioteca.validar({**biblioteca.definicion('sofa_2'), campo: valor})


def test_la_mesa_varia_las_sillas_con_el_largo_y_la_l_tiene_huella_en_l():
    biblioteca = modulo('muebles_catalogo')
    corta = biblioteca.definicion('mesa_comedor')
    larga = {**corta, 'width': 3.2}
    assert biblioteca.sillas_mesa(larga) > biblioteca.sillas_mesa(corta)
    assert len(biblioteca.simbolo(larga)) > len(biblioteca.simbolo(corta))
    datos = biblioteca.definicion('encimera_l')
    contorno = biblioteca.simbolo(datos)[0]
    assert contorno['closed'] and len(contorno['points']) == 6


def test_simbolos_ligeros_con_presupuesto_explicito_de_vertices():
    biblioteca = modulo('muebles_catalogo')
    por_tipo = {tipo: sum(len(trazo['points']) for trazo in biblioteca.simbolo(
        biblioteca.definicion(tipo))) for tipo in TIPOS}
    assert max(por_tipo.values()) <= 80, por_tipo
    assert sum(por_tipo.values()) <= 1000, por_tipo
