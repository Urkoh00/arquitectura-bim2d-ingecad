# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: verifica dos ventanas con código compartido y datos e historiales separados.
import importlib.machinery
import json
import os
import sys
import traceback
from collections import Counter
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

raiz = Path(os.environ.get('ARQ_FUENTES', Path(__file__).resolve().parents[1]))
sys.path[:0] = [os.environ['INGETRAZO_SRC'], str(raiz / 'arquitectura_ingetrazo')]
import arquitectura_bim as api
from core.scene import Scene
from formats.igz import load_into, save_scene
from PySide6.QtGui import QSurfaceFormat, QVector3D
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from views.extension_api import ExtensionApp
from views.main_window import MainWindow

entrada, salida = Path(sys.argv[1]), Path(sys.argv[2])
salida.mkdir(exist_ok=True, parents=True)
visible = os.environ.get('ARQ_RECORRIDO_VISIBLE') == '1'
if visible:
    formato = QSurfaceFormat()
    formato.setVersion(3, 3)
    formato.setProfile(QSurfaceFormat.CoreProfile)
    formato.setDepthBufferSize(24)
    QSurfaceFormat.setDefaultFormat(formato)
aplicacion = QApplication([])
errores = []


def registrar(tipo, error, traza):
    errores.append(''.join(traceback.format_exception(tipo, error, traza)))
    sys.stderr.write(errores[-1])


sys.excepthook = registrar
ventanas = []
extensiones = []
ejecuciones = Counter()
ejecutar = importlib.machinery.SourceFileLoader.exec_module


def contar(cargador, modulo):
    ruta = Path(cargador.path)
    if ruta.parent == raiz / 'arquitectura_ingetrazo' and ruta.stem.startswith('_arq'):
        ejecuciones[ruta.stem] += 1
    return ejecutar(cargador, modulo)


def datos(extension):
    return deepcopy(extension.scene.plugin_data)


def grupos(extension):
    return [(g.uid, id(g.mesh), deepcopy(g.ext), deepcopy(g.ifc))
            for g in api._grupos(extension.scene.groups)]


with patch.object(importlib.machinery.SourceFileLoader, 'exec_module', contar):
    for _ in range(2):
        ventana = MainWindow(defer_extensions=True)
        extension = ExtensionApp(ventana, 'arquitectura')
        api.setup(extension)
        assert ventana.open_path(entrada)
        ventanas.append(ventana)
        extensiones.append(extension)
    primera, segunda = extensiones
    antes_otra = datos(segunda), grupos(segunda), len(segunda.viewport.history.undo_stack)
    codigo = api.__import_edit()
    antes = datos(primera)
    clave = next(iter(primera.document_data({})['models']))
    registro = next(r for r in primera.document_data({})['models'][clave]['editing']
                    ['current']['records'].values() if r['kind'] == 'wall')
    pasos = len(primera.viewport.history.undo_stack)
    codigo.edit(primera, clave, registro['id'], {'height': registro['height'] + .2}, api)
    assert len(primera.viewport.history.undo_stack) == pasos + 1
    despues = datos(primera)
    assert despues != antes
    primera.viewport.history.undo()
    assert datos(primera) == antes
    primera.viewport.history.redo()
    assert datos(primera) == despues
    assert (datos(segunda), grupos(segunda), len(segunda.viewport.history.undo_stack)) == antes_otra
    frio = dict(ejecuciones)
    for _ in range(20):
        assert api.__import_edit() is codigo
        api._auxiliar_revision('_arq_virtuales')
        api._auxiliar_revision('_arqbim_sync')
    recargas = {n: ejecuciones[n] - frio.get(n, 0) for n in ejecuciones}
    for indice, extension in enumerate(extensiones):
        destino = salida / f'ventana_{indice + 1}.igz'
        save_scene(extension.scene, destino)
        recuperada = Scene()
        load_into(recuperada, destino)
        assert recuperada.plugin_data == extension.scene.plugin_data
        esperados = [g.ext.get('arquitectura_ingecad', {}).get('source_id')
                     for g in api._grupos(extension.scene.groups)]
        assert [g.ext.get('arquitectura_ingecad', {}).get('source_id')
                for g in api._grupos(recuperada.groups)] == esperados
        if visible:
            ventana = ventanas[indice]
            ventana.resize(1600, 1000)
            ventana.show()
            ventana.raise_()
            assert QTest.qWaitForWindowExposed(ventana, 10000)
            extension.viewport.camera.fit_to(QVector3D(-1, -2, -.1), QVector3D(7, 2, 4))
            extension.viewport.update()
            QTest.qWait(900)
            assert extension.viewport.gl_info.get('supported'), extension.viewport.gl_info
            assert ventana.screen().grabWindow(ventana.winId()).save(
                str(salida / f'0{indice + 1}_ventana.png'))
    # Cerrar una ventana no debe invalidar el código ni los datos de la otra.
    for ventana in ventanas:
        ventana.active_document().saved_content = ventana.viewport.scene.content_version
    ventanas[0].close()
    assert api.__import_edit() is codigo
    assert (datos(segunda), grupos(segunda), len(segunda.viewport.history.undo_stack)) == antes_otra
    ventanas[1].close()
    aplicacion.processEvents()
resultado = {'perfil': os.environ['ARQ_PERFIL'], 'qt': aplicacion.platformName(),
             'ventanas': 2, 'ejecuciones': dict(ejecuciones), 'recargas_calientes': recargas,
             'escenas_independientes': True, 'un_deshacer_rehacer': True,
             'igz_reabiertos': 2, 'identidades_conservadas': True,
             'cierre_independiente': True, 'errores_qt': errores}
(salida / 'RESULTADO.json').write_text(json.dumps(resultado, indent=2) + '\n')
assert not errores, errores
assert all(n == 1 for n in ejecuciones.values()), ejecuciones
assert all(n == 0 for n in recargas.values()), recargas
print(json.dumps(resultado))
