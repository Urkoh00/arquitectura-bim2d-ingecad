# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ARQDIAG informa del dibujo sin cambiar entidades, parámetros ni historial.
from copy import deepcopy
from types import SimpleNamespace
import uuid

import pytest

from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_wall_tools import Session
from tests.escenarios_r27 import modulo
from tests.verificacion_r27 import estado


def estado_lectura(plugin, documento):
    # También se vigilan capas y registros: leer no debe activar ni reescribir el dibujo.
    resultado = estado(plugin, documento)
    resultado['capas'] = [dict(capa.dxf.all_existing_dxf_attribs()) for capa in documento.doc.layers]
    resultado['registros_dibujo'] = [
        (nombre, list(entidad.tags)) for nombre, entidad in documento.doc.rootdict.items()
        if entidad.dxftype() == 'XRECORD'
    ]
    return deepcopy(resultado)


def modelo(plugin):
    sesion = Session(plugin)
    niveles = modulo(plugin, 'levels')
    catalogo = niveles.load(sesion.document)
    baja = catalogo['levels'][0]
    alta = {'id': uuid.uuid4().hex, 'name': 'Primera', 'elevation': 3.0}
    catalogo['levels'].append(alta)
    sesion.history.execute(niveles.StoreCatalog(catalogo))
    muro = modulo(plugin, 'architectural_v10').create_wall(
        (0, 0), (4, 0), 0.3, level_id=baja['id'], level=baja['name'])
    contexto = sesion.tool('MURO').ctx
    modulo(plugin, 'transactions').apply_architectural_change(contexto, muro)
    parametros = modulo(plugin, 'parameters_arq')
    valores = parametros.load_defaults(sesion.document)
    pilar = modulo(plugin, 'columns').column_command((1, 1), {
        **valores['column'], 'base': 3, 'cover': 0,
        'level_id': alta['id'], 'level': alta['name'],
    })
    modulo(plugin, 'transactions').apply_architectural_change(contexto, pilar, kind='column')
    valores['general'].update(escala=25, precision_medidas='mm', cota_minima=0.035,
                              norte=25.5, armarios_superficie_util='descuentan')
    sesion.history.execute(parametros.SetArchitecturalDefaults(valores))
    sesion.document.doc.header['$INSUNITS'] = 6
    sesion.out.clear()
    return sesion


def contexto(sesion):
    return SimpleNamespace(document=sesion.document, host=None, echo=sesion.out.append)


def test_arqdiag_describe_versiones_niveles_y_parametros_sin_modificar(plugin):
    sesion = modelo(plugin)
    antes = deepcopy(estado_lectura(plugin, sesion.document))
    profundidad = sesion.history.depth
    informe = plugin.commands['ARQDIAG'](contexto(sesion))
    texto = '\n'.join(sesion.out)
    for etiqueta in ('Python:', 'IngeCAD:', 'ezdxf:', 'Qt:', 'Primera', 'ARQVALIDAR'):
        assert etiqueta in texto
    assert 'Prueba: MURO' not in texto
    assert informe['elementos']['por_tipo'] == {'Muros': 1, 'Pilares': 1}
    plantas = {planta['nombre']: planta['por_tipo'] for planta in informe['elementos']['por_nivel']}
    assert plantas['Planta baja'] == {'Muros': 1}
    assert plantas['Primera'] == {'Pilares': 1}
    assert informe['parametros']['general']['precision_medidas'] == 'mm'
    assert '0,035' in texto and '25,5' in texto and 'descuentan' in texto
    assert estado_lectura(plugin, sesion.document) == antes
    assert sesion.history.depth == profundidad


def test_arqdiag_con_guion_emite_el_mismo_informe_sin_cuadros(plugin):
    sesion = modelo(plugin)
    informe = plugin.commands['ARQDIAG'](contexto(sesion))
    texto = sesion.out[:]
    sesion.out.clear()
    variante = plugin.commands['-ARQDIAG'](contexto(sesion))
    assert variante == informe
    assert sesion.out == texto


def extension_de_ensayo(tmp_path, monkeypatch, contenido=None):
    carpeta = tmp_path / 'datos' / 'ingetrazo' / 'plugins'
    carpeta.mkdir(parents=True)
    # carpeta_extension() mira APPDATA en Windows y XDG_DATA_HOME en los demás sistemas
    for variable in ('XDG_DATA_HOME', 'APPDATA'):
        monkeypatch.setenv(variable, str(tmp_path / 'datos'))
    if contenido is not None:
        (carpeta / 'arquitectura_bim.py').write_text(contenido, encoding='utf-8')
    return carpeta


def test_extension_se_lee_sin_ejecutarla_y_muestra_su_contrato(plugin, tmp_path, monkeypatch):
    carpeta = extension_de_ensayo(tmp_path, monkeypatch, '''
SUFFIX = '.arqbim'
DATA_KEY = 'arquitectura_ingecad'
SUPPORTED = (3,)
raise RuntimeError('Esta extensión no se debe activar desde el diagnóstico')
''')
    sesion = modelo(plugin)
    informe = plugin.commands['ARQDIAG'](contexto(sesion))
    assert informe['extension']['estado'] == 'localizada'
    assert informe['extension']['copias'] == [{'ruta': str(carpeta / 'arquitectura_bim.py'),
                                             'contratos': [3]}]
    assert 'contratos: 3' in '\n'.join(sesion.out)


def test_extension_no_localizada_no_se_declara_ausente(plugin, tmp_path, monkeypatch):
    extension_de_ensayo(tmp_path, monkeypatch)
    sesion = modelo(plugin)
    informe = plugin.commands['ARQDIAG'](contexto(sesion))
    assert informe['extension']['estado'] == 'no_localizada'
    assert 'puede estar instalada en otra ruta' in '\n'.join(sesion.out)


def test_extension_con_metadatos_ilegibles_no_se_activa(plugin, tmp_path, monkeypatch):
    extension_de_ensayo(tmp_path, monkeypatch, 'SUPPORTED = (\n')
    sesion = modelo(plugin)
    informe = plugin.commands['ARQDIAG'](contexto(sesion))
    assert informe['extension']['estado'] == 'no_legible'
    assert 'SyntaxError' in informe['extension']['avisos'][0]
    assert 'No se pudieron leer sus metadatos' in '\n'.join(sesion.out)


def test_planos_no_ofrece_informacion_termica_ni_consulta_la_extension(plugin, monkeypatch):
    sesion = modelo(plugin)
    diagnostico = modulo(plugin, 'diagnostico')
    antes = estado_lectura(plugin, sesion.document)
    monkeypatch.setenv('ARQ_PERFIL', 'planos')

    def consulta_innecesaria():
        raise AssertionError('Planos 2D no necesita consultar la extensión BIM')

    monkeypatch.setattr(diagnostico, 'extension_instalada', consulta_innecesaria)
    informe = plugin.commands['ARQDIAG'](contexto(sesion))
    assert informe['perfil'] == '2D'
    assert informe['extension'] is None
    assert informe['parametros']['usos'] is None
    texto = '\n'.join(sesion.out)
    assert 'Uso DB-HE:' not in texto and 'Uso DB-SI:' not in texto
    assert 'Extensión de IngeTrazo' not in texto
    assert estado_lectura(plugin, sesion.document) == antes


def test_memorias_individuales_reutilizan_la_revision_de_arqvalidar(plugin):
    from tests.test_r28_marcas_dibujo import modelo as modelo_carpinterias
    from tests.test_r28a_plano import generar

    sesion, _memoria, _arquitectura = modelo_carpinterias(plugin)
    plano = generar(sesion, plugin)
    generar(sesion, plugin)
    entidad, datos = plano.planos(sesion.document.doc)[0]
    anteriores = deepcopy(datos)
    anteriores['source_hash'] = '0' * 64
    modulo(plugin, 'architectural')._xdata(sesion.document.doc.modelspace(), entidad, anteriores)
    antes = estado_lectura(plugin, sesion.document)
    informe = plugin.commands['ARQDIAG'](contexto(sesion))
    assert len(informe['memorias']) == 2
    estados = {memoria['id']: memoria['actualizado'] for memoria in informe['memorias']}
    assert estados[anteriores['id']] is False
    assert list(estados.values()).count(True) == 1
    auditoria = modulo(plugin, 'quality').audit_architecture(sesion.document)
    assert informe['revision']['incidencias'] == auditoria['incidencias']
    assert informe['revision']['por_tipo']['Memorias'] == 1
    assert sum(informe['revision']['por_tipo'].values()) == len(auditoria['incidencias'])
    assert estado_lectura(plugin, sesion.document) == antes


def test_sin_dibujo_se_informa_del_entorno_sin_inventar_un_modelo(plugin):
    salida = []
    ctx = SimpleNamespace(document=None, host=None, echo=salida.append)
    informe = plugin.commands['-ARQDIAG'](ctx)
    assert not informe['dibujo_activo']
    assert 'elementos' not in informe
    assert 'No hay un dibujo activo.' in '\n'.join(salida)
    from core.version import __version__
    assert informe['versiones']['IngeCAD'] == __version__      # la del IngeCAD de la batería


def test_un_catalogo_de_niveles_invalido_no_impide_el_diagnostico(plugin):
    sesion = modelo(plugin)
    niveles = modulo(plugin, 'levels')
    catalogo = sesion.document.doc.rootdict[niveles.KEY]
    catalogo.reset([(1, '{}')])
    antes = list(catalogo.tags)
    informe = plugin.commands['ARQDIAG'](contexto(sesion))
    assert 'elementos' in informe['errores']
    assert informe['versiones']['Python']
    assert informe['parametros']['general']['escala'] == 25
    assert 'No se pudo revisar elementos:' in '\n'.join(sesion.out)
    assert list(catalogo.tags) == antes


def test_carpeta_habitual_se_obtiene_sin_importar_el_otro_anfitrion(plugin, tmp_path, monkeypatch):
    diagnostico = modulo(plugin, 'diagnostico')
    monkeypatch.setattr(diagnostico, 'sys', SimpleNamespace(platform='win32'))
    monkeypatch.setenv('APPDATA', str(tmp_path / 'roaming'))
    assert diagnostico.carpeta_extension() == tmp_path / 'roaming' / 'ingetrazo' / 'plugins'
    monkeypatch.setattr(diagnostico, 'sys', SimpleNamespace(platform='linux'))
    monkeypatch.setenv('XDG_DATA_HOME', str(tmp_path / 'datos'))
    assert diagnostico.carpeta_extension() == tmp_path / 'datos' / 'ingetrazo' / 'plugins'


def test_ficha_y_variante_copian_el_mismo_informe_sin_dialogos_en_la_variante(plugin, monkeypatch):
    from PySide6.QtWidgets import QApplication, QDialog, QPlainTextEdit, QPushButton, QWidget

    aplicacion = QApplication.instance() or QApplication([])
    ventana = QWidget()
    sesion = modelo(plugin)
    ctx = contexto(sesion)
    ctx.host = ventana
    antes = estado_lectura(plugin, sesion.document)
    copia = {}

    def abrir(cuadro):
        contenido = cuadro.findChild(QPlainTextEdit, 'informe_arq')
        assert contenido.isReadOnly()
        copia['texto'] = contenido.toPlainText()
        cuadro.findChild(QPushButton, 'copiar_informe').click()
        return QDialog.Rejected

    monkeypatch.setattr(QDialog, 'exec', abrir)
    informe = plugin.commands['ARQDIAG'](ctx)
    assert aplicacion.clipboard().text() == copia['texto']

    def cuadro_no_permitido(_cuadro):
        raise AssertionError('Una variante con guion no abre cuadros')

    monkeypatch.setattr(QDialog, 'exec', cuadro_no_permitido)
    variante = plugin.commands['-ARQDIAG'](ctx, 'copiar')
    assert variante == informe
    assert aplicacion.clipboard().text() == copia['texto']
    assert estado_lectura(plugin, sesion.document) == antes
    ventana.deleteLater()


def test_los_niveles_no_registrados_no_se_atribuyen_a_otra_planta(plugin):
    sesion = modelo(plugin)
    arquitectura = modulo(plugin, 'architectural')
    fuentes = [(entidad, sesion.meta(entidad)) for entidad in sesion.document.doc.modelspace()
               if (sesion.meta(entidad) or {}).get('kind') in ('wall', 'column')]
    for (entidad, datos), nombre in zip(fuentes, ('Planta baja', 'Sin asignar'), strict=True):
        datos['level_id'] = uuid.uuid4().hex
        datos['level'] = nombre
        arquitectura._xdata(sesion.document.doc.modelspace(), entidad, datos)
    informe = plugin.commands['ARQDIAG'](contexto(sesion))
    plantas = informe['elementos']['por_nivel']
    baja = next(planta for planta in plantas if planta['nombre'] == 'Planta baja')
    assert baja['por_tipo'] == {}
    sin_catalogo = [planta for planta in plantas if planta['nombre'].startswith('Nivel no registrado')]
    assert len(sin_catalogo) == 2
    assert sum(sum(planta['por_tipo'].values()) for planta in sin_catalogo) == 2


@pytest.mark.parametrize('sill,tipo,nivel', [(0, 'door', 'Planta baja'), (3.2, 'window', 'Primera')])
def test_carpinteria_usa_su_cota_en_el_muro_que_cruza_dos_niveles(plugin, sill, tipo, nivel):
    sesion = modelo(plugin)
    muro = next(iter(sesion.walls().values()))
    datos = sesion.meta(muro)
    datos['height'] = 6
    modulo(plugin, 'architectural')._xdata(sesion.document.doc.modelspace(), muro, datos)
    cambio = modulo(plugin, 'architectural_v10').create_opening(
        muro, 1, 0.9, sill, 2.1 if tipo == 'door' else 1.2, kind=tipo)
    modulo(plugin, 'transactions').apply_architectural_change(
        sesion.tool('CARPINTERIA').ctx, cambio, kind='opening')
    antes = estado_lectura(plugin, sesion.document)
    informe = plugin.commands['ARQDIAG'](contexto(sesion))
    plantas = {planta['nombre']: planta['por_tipo'] for planta in informe['elementos']['por_nivel']}
    etiqueta = 'Puertas' if tipo == 'door' else 'Ventanas'
    assert plantas[nivel][etiqueta] == 1
    assert 'Sin nivel' not in plantas
    assert estado_lectura(plugin, sesion.document) == antes
