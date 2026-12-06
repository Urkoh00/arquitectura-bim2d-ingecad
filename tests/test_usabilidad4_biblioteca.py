# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: biblioteca accesible sin alterar el modelo al filtrar ni al cancelar.
from copy import deepcopy

import pytest
from PySide6.QtCore import QSettings
from tests import test_ingecad_integration as integracion
from tests import test_fichas_tipos_usos as fichas
from tests.escenarios_r27 import modulo
from tests.test_usabilidad2_muebles import caso
from tests.test_wall_tools import Session

plugin = integracion.plugin
qapp = fichas.qapp


class AjustesMemoria:
    def __init__(self):
        self.datos = {}
        self.error = False

    def value(self, clave, defecto=None):
        return self.datos.get(clave, defecto)

    def setValue(self, clave, valor):
        self.datos[clave] = valor

    def sync(self):
        pass

    def status(self):
        return QSettings.Status.AccessError if self.error else QSettings.Status.NoError


def preferencias(plugin, monkeypatch):
    api = modulo(plugin, 'muebles_preferencias')
    ajustes = AjustesMemoria()
    monkeypatch.setattr(api, '_ajustes', lambda: ajustes)
    return api, ajustes


def test_favoritos_y_recientes_solo_guardan_identificadores_del_catalogo(plugin, monkeypatch):
    api, ajustes = preferencias(plugin, monkeypatch)
    assert api.leer() == {'favoritos': [], 'recientes': []}
    assert api.favorito('silla', True)
    assert api.registrar('mesa_comedor')
    assert api.registrar('silla')
    assert api.registrar('mesa_comedor')
    assert api.leer() == {'favoritos': ['silla'], 'recientes': ['mesa_comedor', 'silla']}
    assert all('level_id' not in valor and 'position' not in valor
               for valor in ajustes.datos.values())
    assert api.favorito('silla', False)
    assert not api.leer()['favoritos']


def test_preferencias_danadas_no_se_convierten_en_datos_del_modelo(plugin, monkeypatch):
    api, ajustes = preferencias(plugin, monkeypatch)
    ajustes.datos[api.CLAVE] = '{'
    assert api.leer() == {'favoritos': [], 'recientes': []}
    ajustes.datos[api.CLAVE] = '{"favoritos":["silla","ausente","silla"],"recientes":null}'
    assert api.leer() == {'favoritos': ['silla'], 'recientes': []}
    with pytest.raises(ValueError):
        api.registrar('ausente')


def test_recientes_acotados_y_escritura_rechazada_no_finge_exito(plugin, monkeypatch):
    api, ajustes = preferencias(plugin, monkeypatch)
    tipos = modulo(plugin, 'muebles_catalogo').tipos()
    for tipo in tipos[:16]:
        api.registrar(tipo)
    assert api.leer()['recientes'] == list(reversed(tipos[4:16]))
    ajustes.error = True
    assert api.registrar(tipos[0]) is False


def test_insercion_continua_cada_pieza_tiene_su_identidad_y_deshacer(plugin, monkeypatch):
    api, _ = preferencias(plugin, monkeypatch)
    sesion = Session(plugin)
    herramienta = sesion.tool('-BLOQUE')
    herramienta.on_option('modulo_bajo')
    herramienta.on_option('ancho 1.2')
    assert herramienta.on_option('repetir')
    profundidad = sesion.history.depth
    herramienta.on_point((2, 2))
    assert not herramienta.terminada
    herramienta.on_point((4, 2))
    piezas = [e for e in sesion.document.doc.modelspace()
              if (sesion.meta(e) or {}).get('kind') == 'furniture']
    assert len(piezas) == 2 and sesion.history.depth == profundidad + 2
    assert len({sesion.meta(e)['id'] for e in piezas}) == 2
    assert len({e.dxf.name for e in piezas}) == 1
    assert all(sesion.meta(e)['width'] == 1.2 for e in piezas)
    herramienta.on_cancel()
    sesion.history.undo()
    assert sum(e.dxf.owner is not None for e in piezas) == 1
    sesion.history.redo()
    assert sum(e.dxf.owner is not None for e in piezas) == 2
    assert api.leer()['recientes'][0] == 'modulo_bajo'


def test_ultimo_tipo_respeta_la_planta_actual_y_no_inserta_al_elegir(plugin, monkeypatch):
    api, _ = preferencias(plugin, monkeypatch)
    api.registrar('silla')
    sesion, _, _ = caso(plugin)
    niveles = modulo(plugin, 'levels')
    catalogo = niveles.load(sesion.document)
    catalogo['active'] = 'alta'
    sesion.history.execute(niveles.StoreCatalog(catalogo))
    antes = modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc)
    herramienta = sesion.tool('-BLOQUE')
    assert herramienta.on_option('ultimo')
    assert herramienta.valores['furniture_type'] == 'silla'
    assert herramienta.valores['level_id'] == 'alta' and herramienta.valores['base'] == 3
    assert modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc) == antes


def test_guardar_preferencia_fallida_no_revierte_una_insercion_valida(plugin, monkeypatch):
    api, ajustes = preferencias(plugin, monkeypatch)
    ajustes.error = True
    sesion = Session(plugin)
    herramienta = sesion.tool('-BLOQUE')
    herramienta.on_option('silla')
    profundidad = sesion.history.depth
    herramienta.on_point((1, 1))
    assert herramienta.terminada and sesion.history.depth == profundidad + 1
    assert len([e for e in sesion.document.doc.modelspace()
                if (sesion.meta(e) or {}).get('kind') == 'furniture']) == 1
    assert any('preferencias' in texto for texto in sesion.out)


def test_galeria_filtra_favoritos_y_recientes_sin_modificar_el_dibujo(plugin, qapp, monkeypatch):
    from PySide6.QtCore import Qt

    api, _ = preferencias(plugin, monkeypatch)
    api.favorito('silla', True)
    api.registrar('mesa_comedor')
    api.registrar('silla')
    sesion, contexto, entidad = caso(plugin)
    antes = modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc)
    cuadro, leer = modulo(plugin, 'muebles_ficha').formulario(contexto, sesion.meta(entidad))
    galeria = cuadro._arq['galeria']
    filtro = cuadro._arq['coleccion']
    filtro.setCurrentIndex(filtro.findData('favoritos'))
    assert [galeria.item(i).data(Qt.UserRole) for i in range(galeria.count())
            if not galeria.item(i).isHidden()] == ['silla']
    filtro.setCurrentIndex(filtro.findData('recientes'))
    assert [galeria.item(i).data(Qt.UserRole) for i in range(galeria.count())
            if not galeria.item(i).isHidden()] == ['silla', 'mesa_comedor']
    cuadro._arq['colocacion_continua'].setChecked(True)
    assert cuadro.property('arq_colocacion_continua') is True
    assert 'colocacion_continua' not in leer()
    cuadro.reject()
    assert modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc) == antes


def test_ficha_de_edicion_sigue_breve_y_no_ofrece_continuar(plugin, qapp, monkeypatch):
    preferencias(plugin, monkeypatch)
    sesion, contexto, entidad = caso(plugin)
    original = deepcopy(sesion.meta(entidad))
    cuadro, leer = modulo(plugin, 'muebles_ficha').formulario(contexto, original, editar=True)
    assert cuadro._arq['coleccion'].isHidden()
    assert cuadro._arq['favorito'].isHidden()
    assert cuadro._arq['colocacion_continua'].isHidden()
    cuadro.reject()
    assert sesion.meta(entidad) == original


def test_cancelar_o_rechazar_no_registra_tipos_recientes(plugin, monkeypatch):
    api, _ = preferencias(plugin, monkeypatch)
    sesion = Session(plugin)
    herramienta = sesion.tool('-BLOQUE')
    herramienta.on_option('silla')
    herramienta.on_option('repetir')
    antes = modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc)
    herramienta.on_point((float('inf'), 2))
    assert not api.leer()['recientes'] and not herramienta.terminada
    assert modulo(plugin, 'conversion_plan').fingerprint(sesion.document.doc) == antes
    herramienta.on_cancel()
    assert not api.leer()['recientes']


def test_filtro_conserva_la_pieza_visible_y_no_regenera_miniaturas(plugin, qapp, monkeypatch):
    api, _ = preferencias(plugin, monkeypatch)
    api.favorito('silla', True)
    sesion, contexto, entidad = caso(plugin, 'silla')
    cuadro, _ = modulo(plugin, 'muebles_ficha').formulario(contexto, sesion.meta(entidad))
    monkeypatch.setattr(modulo(plugin, 'muebles_miniaturas'), 'icono_cacheado',
                        lambda *_: pytest.fail('Filtrar no vuelve a dibujar miniaturas'))
    cuadro._arq['coleccion'].setCurrentIndex(cuadro._arq['coleccion'].findData('favoritos'))
    from PySide6.QtCore import Qt
    assert cuadro._arq['galeria'].currentItem().data(Qt.UserRole) == 'silla'
    assert cuadro._arq['tipo'].currentData() == 'silla'
    cuadro.reject()
