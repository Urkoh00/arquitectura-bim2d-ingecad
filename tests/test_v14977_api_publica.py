# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: exige API compartida pública y mantiene justificadas solo las tres llamadas reservadas.
import importlib

import pytest

from tests import guardas_arquitectura as G


# El alias conserva el mismo algoritmo y su firma; no introduce otro cálculo.
API = {
    'cumplimiento': {'_num': 'numero_comprobado', '_cuantos': 'cantidad_comprobada'},
    'parameters_arq': {'_normaliza_zona': 'normalizar_zona', '_raw': 'texto_guardado'},
    'openings': {'_jambs': 'jambas_en_planta'},
    'convert_tools': {
        '_pieces': 'piezas_de_entidad', '_segments': 'segmentos_de_entidad',
        '_flatten': 'aplanar_arco', '_on_a_wall': 'sobre_cara_de_muro',
    },
    'vendor.walldetect': {
        '_add': 'sumar', '_sub': 'restar', '_mul': 'escalar',
        '_dot': 'producto_escalar', '_perp': 'perpendicular',
        '_unit_v': 'vector_unitario', '_len': 'longitud', '_pairs': 'parejas',
        '_gap_kind': 'tipo_de_hueco', '_contiguous': 'contiguos',
        '_cross_pt': 'interseccion_rectas',
    },
    'geom.spaces': {'_inside': 'punto_interior', '_perimeter': 'perimetro'},
    'cotas': {'_StyleCommand': 'EstablecerEstiloCotas'},
    'cubiertas_huecos_cad': {'_en_dibujo': 'posicion_pieza_en_dibujo'},
    'planta_recintos': {'_ascensores': 'ascensores_del_dibujo'},
    'bim_dialogs': {'_dialog': 'crear_dialogo', '_spin': 'campo_longitud'},
    'geom.solids': {
        '_origen_local': 'origen_local', '_a_absolutas': 'a_absolutas',
        '_desplazar': 'desplazar_punto', '_spec_local': 'especificacion_local',
        '_snap': 'soldar_celdas', '_fix_tjunctions': 'resolver_uniones_en_t',
    },
    'escaleras_trazado': {'_linea': 'linea_de_trazado'},
    'superficies': {'_acumular': 'acumular_subtotal', '_subtotales_vacios': 'subtotales_vacios'},
    'geom.drafting': {
        '_add': 'sumar', '_sub': 'restar', '_mul': 'escalar',
        '_dot': 'producto_escalar', '_cross': 'producto_vectorial',
    },
    'geom.polygon': {'_interior_probe': 'punto_de_sondeo_interior'},
    'grids': {'_xdata': 'guardar_datos_bim'},
    'guias': {'_llano': 'normalizar_texto'},
    'he_global_modelo': {
        '_atravesar': 'atravesar_solidos', '_cortar': 'cortar_tramo',
        '_dentro': 'punto_en_sala', '_huella_solidos': 'huellas_de_solidos',
        '_solapan': 'solapamiento_vertical', '_solidos': 'solidos_de_planta',
        '_tramos': 'tramos_de_envolvente',
    },
    'mediciones': {'_elemento': 'medir_elemento'},
    'iluminacion_datos': {'_corto': 'mostrar_numero'},
    'alzados_edificio': {'_puntos': 'puntos_del_modelo'},
    'biblioteca_termica': {'_plano': 'normalizar_texto'},
    'catalogo_constructivo': {'_crear_tipo': 'crear_tipo_constructivo'},
    'rampas_trazado': {'_en_arco': 'punto_en_arco', '_rect_orientado': 'rectangulo_orientado'},
    'escaleras_pasamanos': {'_sin_alineados': 'sin_puntos_alineados', '_tubo': 'caras_de_tubo'},
    'exchange': {
        '_filling': 'crear_relleno', '_proteccion': 'crear_proteccion',
        '_sombras_fijas': 'crear_sombras_fijas',
    },
    'geom.regiones': {'_crosses': 'segmentos_se_cruzan'},
    'superficies_calculo': {'_hull': 'envolvente_convexa'},
    'geom.vistas': {'_recortar': 'recortar_anillo'},
    'muros_edicion': {'_EPS': 'EDICION_TRAMOS_MURO'},
}


# El encargo prohíbe editar estos consumidores/proveedores en C. Se mantiene la
# llamada exacta, no una dispensa para todo un fichero ni para todo un módulo.
RESERVADAS_C = {
    ('arquitectura_ingecad/ruido_hr.py', 'arquitectura_ingecad.cumplimiento', '_num'):
        'ruido_hr.py solo puede editarse para el bloque D; esta llamada es de C.',
    ('arquitectura_ingecad/cubiertas_huecos_modelo.py', 'arquitectura_ingecad.cubiertas_huecos', '_cm'):
        'El proveedor cubiertas_huecos.py está reservado; no se publica su símbolo desde C.',
    ('arquitectura_ingecad/cubiertas_huecos_tools.py', 'arquitectura_ingecad.cubiertas_huecos', '_cm'):
        'El mismo proveedor reservado; la excepción se limita a este consumidor y símbolo.',
}


@pytest.mark.parametrize('modulo, privado, publico', [
    (modulo, privado, publico)
    for modulo, simbolos in API.items()
    for privado, publico in simbolos.items()
])
def test_la_api_publica_conserva_el_algoritmo_existente(modulo, privado, publico):
    proveedor = importlib.import_module('arquitectura_ingecad.' + modulo)
    assert getattr(proveedor, publico) is getattr(proveedor, privado)


def test_la_version_publica_se_consulta_sin_copiar_una_constante(monkeypatch):
    import arquitectura_ingecad as plugin

    monkeypatch.setattr(plugin, '_VERSION', 'version_de_prueba')
    assert plugin.version_actual() == 'version_de_prueba'


def test_c_solo_conserva_las_tres_dependencias_reservadas():
    actual = G.inventario()
    assert actual['privados'] == set(RESERVADAS_C)
    assert all(RESERVADAS_C.values())
    assert not actual['capas']
