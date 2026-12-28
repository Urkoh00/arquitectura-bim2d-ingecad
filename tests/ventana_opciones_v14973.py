# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: compara botones y palabras completas en la línea de órdenes de MainWindow real.
import argparse
from collections import deque
from dataclasses import fields, is_dataclass
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ['INGECAD_SRC'], str(RAIZ)]

import ezdxf
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog

from core.document import Document
from core.i18n.keywords import shown_options
from core.plugins import load_plugin
from tests.escenario_grande import _Identidades
from tests.escenarios_r27 import preparar, modulo
from views.main_window import MainWindow
from views import theme


def estable(valor, profundidad=0):
    """Compara datos de la herramienta, sin direcciones de objetos ni sus contextos Qt."""
    if valor is None or isinstance(valor, (bool, int, float, str)):
        return valor
    if profundidad > 8:
        return type(valor).__name__
    if isinstance(valor, dict):
        return {str(k): estable(v, profundidad + 1) for k, v in valor.items()
                if k not in ('ctx', 'services', 'document', 'doc', 'host')}
    if isinstance(valor, (list, tuple)):
        return [estable(v, profundidad + 1) for v in valor]
    if isinstance(valor, (set, frozenset)):
        return sorted((estable(v, profundidad + 1) for v in valor), key=str)
    if is_dataclass(valor):
        return {f.name: estable(getattr(valor, f.name), profundidad + 1) for f in fields(valor)}
    if callable(valor):
        return getattr(valor, '__qualname__', type(valor).__name__)
    return type(valor).__name__


def palabra(etiqueta):
    numerada = re.match(r'#(\d+)\s', etiqueta)
    if numerada:
        return '#' + numerada[1]
    return etiqueta.split('=', 1)[0].split(' ', 1)[0]


class Recorrido:
    def __init__(self):
        self.carpetas_usuario = [Path(os.environ[k])
                                 for k in ('XDG_CONFIG_HOME', 'XDG_CACHE_HOME', 'APPDATA')]
        self.app = QApplication.instance() or QApplication([])
        theme.apply(self.app)
        self.ventana = MainWindow()
        self.cargado = load_plugin(RAIZ / 'arquitectura_ingecad', bundled=False)
        assert self.cargado.available, self.cargado.reason
        self.spec = self.cargado.spec
        self.ventana.plugins.loaded[self.spec.id] = self.cargado
        assert self.ventana.plugins.activate(self.spec.id)
        semilla = preparar(self.spec).document
        salida = io.StringIO()
        semilla.doc.write(salida)
        self.semilla = salida.getvalue()
        self.arquitectura = modulo(self.spec, 'architectural')
        self.parametros = modulo(self.spec, 'parameters_arq')
        self.dialogos = []
        self.captura_actual = None
        self.temporizador = QTimer()
        self.temporizador.timeout.connect(self.cerrar_dialogo)
        self.temporizador.start(5)
        self.ventana.resize(1280, 900)
        self.ventana.show()
        QTest.qWaitForWindowExposed(self.ventana, 5000)
        # Se ensaya la línea de órdenes; no hace falta repintar OpenGL tras cada respuesta.
        self.ventana.viewport.setUpdatesEnabled(False)

    def cerrar_dialogo(self):
        dialogo = self.app.activeModalWidget()
        if isinstance(dialogo, QDialog):
            self.dialogos.append(dialogo.windowTitle())
            if self.captura_actual is not None:
                dialogo.grab().save(str(self.captura_actual))
            dialogo.reject()

    def escribir(self, texto):
        entrada = self.ventana.command_line.input
        entrada.setText(texto)
        QTest.keyClick(entrada, Qt.Key_Return)
        self.app.processEvents()

    def abrir(self, orden, ruta):
        self.ventana.tools.cancel()
        # Exportar una biblioteca no debe dejar archivos que alteren la siguiente medición.
        for carpeta in self.carpetas_usuario:
            if carpeta.exists():
                shutil.rmtree(carpeta)
            carpeta.mkdir(parents=True)
        documento = Document(ezdxf.read(io.StringIO(self.semilla)))
        self.ventana.document = documento
        self.ventana.tools.attach_document(documento)
        self.ventana.plugins.document_opened(documento)
        self.ventana.tools.selection = set()
        self.dialogos.clear()
        self.escribir(orden)
        for texto in ruta:
            self.escribir(texto)
        return self.ventana.tools.tool

    def aviso(self):
        return self.ventana.command_line._last_prompt

    def estado(self, consumido, mensajes):
        herramienta = self.ventana.tools.tool
        dibujo = self.ventana.document.doc
        return {
            'herramienta': estable(vars(herramienta)) if herramienta else None,
            'aviso': self.aviso() if herramienta else '',
            'dialogos': list(self.dialogos),
            'consumido': consumido,
            'mensajes': mensajes,
            'elementos': [(e.dxftype(), e.dxf.handle, self.arquitectura.metadata(e))
                          for e in dibujo.modelspace()],
            'parametros': self.parametros.load_defaults(self.ventana.document),
            'historial': self.ventana.history.depth,
        }

    def probar(self, orden, ruta, indice, texto, boton):
        with patch('uuid.uuid4', _Identidades()):
            herramienta = self.abrir(orden, ruta)
            assert herramienta is not None, (orden, ruta)
            consumido = []
            mensajes = []
            original = herramienta.on_option
            eco = herramienta.ctx.echo

            def observar(entrada):
                resultado = original(entrada)
                consumido.append(bool(resultado))
                return resultado

            def observar_eco(mensaje):
                mensajes.append(mensaje)
                eco(mensaje)

            herramienta.on_option = observar
            herramienta.ctx.echo = observar_eco
            self.dialogos.clear()
            if boton:
                # El botón real envía su abreviatura a la misma señal que el teclado.
                self.ventana.command_line.option_buttons[indice].click()
                self.app.processEvents()
            else:
                self.escribir(texto)
            # Los observadores pertenecen solo a esta medición, no al estado de la orden.
            herramienta.on_option = original
            herramienta.ctx.echo = eco
            return self.estado(consumido, mensajes)

    def examinar(self, ordenes):
        casos = []
        avisos = []
        sin_opciones = []
        for orden in ordenes:
            cola = deque([()])
            vistos = set()
            while cola:
                ruta = cola.popleft()
                with patch('uuid.uuid4', _Identidades()):
                    herramienta = self.abrir(orden, ruta)
                    # Se avanza por los campos sin opciones usando su valor por defecto.
                    for _ in range(160):
                        if herramienta is None or shown_options(self.aviso())[1]:
                            break
                        anterior = self.aviso()
                        self.escribir('')
                        ruta = (*ruta, '')
                        herramienta = self.ventana.tools.tool
                        if self.aviso() == anterior:
                            break
                    if herramienta is None:
                        if not ruta:
                            sin_opciones.append(orden)
                        continue
                    aviso = self.aviso()
                    opciones = shown_options(aviso)[1]
                    firma = re.sub(r'<[^>]*>|=[^/\]]+', '', aviso)
                    if not opciones or firma in vistos:
                        continue
                    vistos.add(firma)
                    assert len(vistos) < 2048, ('Recorrido sin convergencia', orden)
                    avisos.append({'orden': orden, 'ruta': ruta, 'aviso': aviso})
                for indice, (etiqueta, clave) in enumerate(opciones):
                    texto = palabra(etiqueta)
                    escrito = self.probar(orden, ruta, indice, texto, False)
                    pulsado = self.probar(orden, ruta, indice, texto, True)
                    igual = escrito == pulsado
                    aceptado = bool(escrito['consumido']) and all(escrito['consumido'])
                    casos.append({'orden': orden, 'ruta': ruta, 'aviso': aviso,
                                  'opcion': etiqueta, 'boton': clave, 'texto': texto,
                                  'igual': igual, 'aceptado': aceptado,
                                  'diferencias': [k for k in escrito if escrito[k] != pulsado[k]]})
                    if escrito['mensajes'] != pulsado['mensajes']:
                        casos[-1]['mensajes_escritos'] = escrito['mensajes']
                        casos[-1]['mensajes_boton'] = pulsado['mensajes']
                    if aceptado and escrito['herramienta'] is not None:
                        cola.append((*ruta, texto))
            print(orden, len(vistos), 'avisos', flush=True)
        return {'ordenes': ordenes, 'avisos': avisos, 'casos': casos, 'sin_opciones': sin_opciones,
                'fallos': [c for c in casos if not c['igual'] or not c['aceptado']]}

    def capturar(self, destino):
        from PySide6.QtWidgets import QGridLayout, QToolButton, QVBoxLayout, QLabel

        destino.mkdir(parents=True, exist_ok=True)
        capturas = []
        iconos = sorted((RAIZ / 'arquitectura_ingecad/icons').glob('*.svg'))
        for modo in ('light', 'dark'):
            theme.choose(modo)
            for orden in ('MURO', 'CARPINTERIA', 'ESCALERAARQ', 'CUBIERTAARQ', 'TIPOLOGIAS'):
                self.captura_actual = destino / f'{orden.lower()}_{modo}.png'
                self.abrir(orden, ())
                if not self.captura_actual.exists() and self.ventana.tools.tool is not None:
                    for etiqueta, _clave in shown_options(self.aviso())[1]:
                        if palabra(etiqueta).casefold() in ('ficha', 'f5', 'configurar'):
                            self.escribir(palabra(etiqueta))
                            break
                if self.captura_actual.exists():
                    capturas.append(self.captura_actual.name)
                self.captura_actual = None
            self.abrir('-DATOSCTE', ())
            self.app.processEvents()
            nombre = f'opciones_{modo}.png'
            assert self.ventana.command_line.grab().save(str(destino/nombre))
            capturas.append(nombre)
            galeria = QDialog()
            galeria.setWindowTitle(f'Iconos reales del plugin — {modo}')
            principal = QVBoxLayout(galeria)
            principal.addWidget(QLabel(f'{len(iconos)} iconos; IngeCAD 0.8.2.1, tema {modo}'))
            rejilla = QGridLayout()
            principal.addLayout(rejilla)
            for indice, ruta in enumerate(iconos):
                icono = theme.file_icon(ruta)
                assert not icono.pixmap(32, 32).isNull(), ruta
                boton = QToolButton()
                boton.setIcon(icono)
                boton.setToolTip(ruta.stem)
                rejilla.addWidget(boton, indice//20, indice%20)
            galeria.show()
            self.app.processEvents()
            nombre = f'iconos_{modo}.png'
            assert galeria.grab().save(str(destino/nombre))
            capturas.append(nombre)
            galeria.close()
        return {'capturas': capturas, 'iconos_revisados': len(iconos), 'fallos': []}


def main():
    argumentos = argparse.ArgumentParser()
    argumentos.add_argument('--salida', required=True, type=Path)
    argumentos.add_argument('--orden', action='append')
    argumentos.add_argument('--capturas', type=Path)
    opciones = argumentos.parse_args()
    with tempfile.TemporaryDirectory(prefix='arq_opciones_73_') as carpeta:
        for variable in ('XDG_CONFIG_HOME', 'XDG_CACHE_HOME', 'APPDATA'):
            os.environ[variable] = str(Path(carpeta) / variable)
        recorrido = Recorrido()
        if opciones.capturas:
            informe = recorrido.capturar(opciones.capturas)
        else:
            ordenes = opciones.orden or sorted(set(recorrido.spec.tools) | set(recorrido.spec.commands))
            informe = recorrido.examinar(ordenes)
        opciones.salida.write_text(json.dumps(informe, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps({'casos': len(informe.get('casos', [])), 'avisos': len(informe.get('avisos', [])),
                          'fallos': len(informe['fallos'])}))
        recorrido.ventana.tools.cancel()
        recorrido.ventana.plugins.deactivate(recorrido.spec.id)
        recorrido.ventana.document = None
        recorrido.ventana.close()
    return 1 if informe['fallos'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
