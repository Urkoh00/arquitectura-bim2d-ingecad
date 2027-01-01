# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: compara botones y palabras completas en la línea de órdenes de MainWindow real.
import argparse
import io
import json
import os
import re
import shutil
import sys
import tempfile
from collections import deque
from contextlib import contextmanager
from dataclasses import fields, is_dataclass
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ['INGECAD_SRC'], str(RAIZ)]

import ezdxf
from core.document import Document
from core.i18n.keywords import shown_options
from core.plugins import load_plugin
from core.version import __version__ as version_anfitrion
from PySide6.QtCore import QEvent, QObject, QPointF, Qt, QTimer
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox
from shiboken6 import isValid
from views import theme
from views.main_window import MainWindow

from tests.escenario_grande import _Identidades
from tests.escenarios_r27 import RESPUESTAS, modulo, preparar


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
    return re.sub(r'\s*\([A-Za-z]{1,3}\)\s*$', '', etiqueta.split('=', 1)[0]).strip()


def diferencias_de_campos(primero, segundo, ruta='', limite=12):
    """Detalla un fallo real sin volcar miles de entidades o cambiar la igualdad."""
    if primero == segundo:
        return []
    diferencias = []
    if isinstance(primero, dict) and isinstance(segundo, dict):
        for clave in sorted(primero.keys() | segundo.keys()):
            if clave not in primero or clave not in segundo:
                diferencias.append({
                    'campo': ruta + '/' + str(clave),
                    'escrito': repr(primero[clave])[:300] if clave in primero else '<ausente>',
                    'boton': repr(segundo[clave])[:300] if clave in segundo else '<ausente>',
                })
            else:
                diferencias.extend(diferencias_de_campos(
                    primero[clave], segundo[clave], ruta + '/' + str(clave),
                    limite - len(diferencias)))
            if len(diferencias) >= limite:
                break
    elif isinstance(primero, list) and isinstance(segundo, list) and len(primero) == len(segundo):
        for indice, (a, b) in enumerate(zip(primero, segundo, strict=True)):
            diferencias.extend(diferencias_de_campos(
                a, b, ruta + '/' + str(indice), limite - len(diferencias)))
            if len(diferencias) >= limite:
                break
    else:
        diferencias.append({'campo': ruta, 'escrito': repr(primero)[:300],
                            'boton': repr(segundo)[:300]})
    return diferencias


def procesar_eventos(aplicacion):
    aplicacion.processEvents()
    # processEvents sin un exec exterior no despacha las bajas diferidas de Qt.
    aplicacion.sendPostedEvents(None, QEvent.DeferredDelete)


class CursorControlado(QObject):
    """Aísla el ratón del recorrido de opciones, sin filtrar su estado comparado."""
    eventos_raton = frozenset((QEvent.MouseMove, QEvent.Enter, QEvent.Leave,
                              QEvent.HoverMove, QEvent.HoverEnter, QEvent.HoverLeave,
                              QEvent.WindowActivate))

    def __init__(self, vista):
        super().__init__(vista)
        self.setObjectName('cursor_controlado_opciones_arq')
        self.vista = vista
        self.enviando = False
        vista.installEventFilter(self)

    def eventFilter(self, objeto, evento):
        # Qt puede sintetizar Enter tras cerrar una ficha, incluso sin mover
        # físicamente el ratón. Solo se ensayan aquí teclado y botones: los
        # movimientos del visor los fija el recorrido, no otras ventanas.
        return (objeto is self.vista and evento.type() in self.eventos_raton
                and not self.enviando)

    def posicionar(self):
        punto = QPointF(320, 200)
        evento = QMouseEvent(QEvent.MouseMove, punto, QPointF(self.vista.mapToGlobal(punto.toPoint())),
                             Qt.NoButton, Qt.NoButton, Qt.NoModifier)
        antes = self.enviando
        self.enviando = True
        try:
            QApplication.sendEvent(self.vista, evento)
        finally:
            self.enviando = antes


def controlar_cursor(vista):
    return (vista.findChild(CursorControlado, 'cursor_controlado_opciones_arq')
            or CursorControlado(vista))


def posicionar_cursor(vista):
    """Entrega siempre el movimiento, sin desplazar el puntero global compartido."""
    controlar_cursor(vista).posicionar()


def retirar_fichas_iniciales(aplicacion, fichas):
    abiertas = []
    for ficha in fichas:
        if not isValid(ficha):
            continue
        if ficha.isVisible():
            abiertas.append(ficha)
        else:
            ficha.deleteLater()
    procesar_eventos(aplicacion)
    return abiertas


class Recorrido:
    def __init__(self, exigir_opengl=False):
        self.carpetas_usuario = [Path(os.environ[k])
                                 for k in ('XDG_CONFIG_HOME', 'XDG_CACHE_HOME', 'APPDATA')]
        trabajo = self.carpetas_usuario[0].parent / 'dibujo'
        self.carpetas_usuario.append(trabajo)
        trabajo.mkdir(parents=True, exist_ok=True)
        os.chdir(trabajo)
        # El selector del sistema en Windows bloquea los QTimer que cierran
        # diálogos durante el recorrido; el selector Qt sigue siendo un diálogo real.
        QApplication.setAttribute(Qt.AA_DontUseNativeDialogs)
        self.app = QApplication.instance() or QApplication([])
        if exigir_opengl:
            assert self.app.platformName() not in ('offscreen', 'minimal'), (
                'La plataforma del recorrido no admite QOpenGLWidget', self.app.platformName())
        theme.apply(self.app)
        self.ventana = MainWindow()
        self.cursor = controlar_cursor(self.ventana.viewport)
        self.cargado = load_plugin(RAIZ / 'arquitectura_ingecad', bundled=False)
        assert self.cargado.available, self.cargado.reason
        self.spec = self.cargado.spec
        self.ventana.plugins.loaded[self.spec.id] = self.cargado
        assert self.ventana.plugins.activate(self.spec.id)
        semilla = preparar(self.spec).document
        salida = io.StringIO()
        semilla.doc.write(salida)
        self.semilla = salida.getvalue()
        self.semillas = {}
        self.designar = False
        self.guiados = False
        self.arquitectura = modulo(self.spec, 'architectural')
        self.parametros = modulo(self.spec, 'parameters_arq')
        self.preferencias_cazoleta = dict(modulo(self.spec, 'cubiertas_formacion_tools').CazoletaTool._valores)
        self.dialogos = []
        self.fichas_iniciales = []
        self.aceptar_inicio = False
        self.aceptacion_programada = None
        self.captura_actual = None
        self.temporizador = QTimer()
        self.temporizador.timeout.connect(self.cerrar_dialogo)
        self.temporizador.start(5)
        self.ventana.resize(1280, 900)
        self.ventana.show()
        QTest.qWaitForWindowExposed(self.ventana, 5000)
        posicionar_cursor(self.ventana.viewport)
        # La plataforma offscreen no admite QOpenGLWidget. Cuando se ensaya
        # con un servidor de ventanas, se exige un contexto real antes de seguir.
        if exigir_opengl:
            assert self.ventana.viewport.isValid(), (
                'El recorrido necesita un contexto OpenGL válido', self.app.platformName())
        # Se ensaya la línea de órdenes; no hace falta repintar OpenGL tras cada respuesta.
        self.ventana.viewport.setUpdatesEnabled(False)

    def cerrar_dialogo(self):
        dialogo = self.app.activeModalWidget()
        if isinstance(dialogo, QDialog):
            if dialogo is self.aceptacion_programada:
                # Otro tick no debe rechazar el padre mientras espera su clic diferido.
                return
            self.dialogos.append(dialogo.windowTitle())
            if self.captura_actual is not None:
                dialogo.grab().save(str(self.captura_actual))
            if self.aceptar_inicio:
                self.aceptar_inicio = False
                for caja in dialogo.findChildren(QDialogButtonBox):
                    for boton in caja.buttons():
                        if caja.buttonRole(boton) == QDialogButtonBox.AcceptRole and boton.isEnabled():
                            if hasattr(dialogo, '_arq'):
                                self.fichas_iniciales.append(dialogo)
                            # Se acepta por su botón y su validación, sin saltarse la ficha inicial.
                            self.aceptacion_programada = dialogo

                            def aceptar_ficha():
                                if self.aceptacion_programada is not dialogo:
                                    return
                                self.aceptacion_programada = None
                                if isValid(dialogo) and isValid(boton) and self.app.activeModalWidget() is dialogo:
                                    boton.click()

                            QTimer.singleShot(0, aceptar_ficha)
                            return
            dialogo.reject()

    def escribir(self, texto, procesar=True):
        entrada = self.ventana.command_line.input
        entrada.setText(texto)
        QTest.keyClick(entrada, Qt.Key_Return)
        if procesar:
            procesar_eventos(self.app)

    def abrir(self, orden, ruta):
        self.ventana.tools.cancel()
        # Cada medición parte de otro dibujo; la ficha inicial anterior ya se ha leído.
        self.fichas_iniciales = retirar_fichas_iniciales(self.app, self.fichas_iniciales)
        self.ventana.command_line.history.clear()
        # Windows no permite borrar el directorio de trabajo del propio proceso.
        os.chdir(RAIZ)
        # Exportar una biblioteca no debe dejar archivos que alteren la siguiente medición.
        for carpeta in self.carpetas_usuario:
            if carpeta.exists():
                shutil.rmtree(carpeta)
            carpeta.mkdir(parents=True)
        os.chdir(self.carpetas_usuario[-1])
        semilla = self.semilla
        nombre = orden.lstrip('-')
        cubiertas = {'CUBEDIT', 'CUBCSV', 'ESTRUCTURACUBIERTA', 'ESTRUCTURAVERIFICAR',
                     'PLUVIALCUBIERTA', 'OBSTACULOARQ'}
        recintos = {'UNIDADUSO', 'CLASESSUA', 'ILUMINACIONARQ'}
        if self.designar and nombre in cubiertas:
            if 'cubierta' not in self.semillas:
                from tests.test_r30_cubiertas_cad import crear_caso

                sesion, _entidad = crear_caso(self.spec, numero=1)
                salida = io.StringIO()
                sesion.document.doc.write(salida)
                self.semillas['cubierta'] = salida.getvalue()
            semilla = self.semillas['cubierta']
        if nombre == 'SUPERFICIES' or self.designar and nombre in recintos | {'PUNTOESCALERA'}:
            if 'recintos' not in self.semillas:
                sesion = preparar(self.spec)
                espacio = sesion.tool('RECINTO')
                espacio.on_point((5.0, 4.0))
                espacio.on_enter()
                escalera = sesion.tool('ESCALERAARQ')
                escalera.on_point((70.0, 0.0))
                escalera.on_point((70.0, 8.0))
                cuadro = sesion.tool('SUPERFICIES')
                cuadro.on_point((75.0, 10.0))
                salida = io.StringIO()
                sesion.document.doc.write(salida)
                self.semillas['recintos'] = salida.getvalue()
            semilla = self.semillas['recintos']
        documento = Document(ezdxf.read(io.StringIO(semilla)))
        self.ventana.document = documento
        self.ventana.tools.attach_document(documento)
        self.ventana.plugins.document_opened(documento)
        self.ventana.tools.selection = set()
        if self.designar:
            clase = self.spec.tools.get(orden)
            if clase is not None and clase.wants_selection:
                clase_fuente = ('roof' if nombre in cubiertas else 'space' if nombre in recintos
                                else 'stair' if nombre == 'PUNTOESCALERA' else 'wall')
                if nombre in {'CUBIERTAARQ', 'VERTPOLY', 'VERTICES'}:
                    entidad = documento.doc.modelspace().add_lwpolyline(
                        [(30, 30), (40, 30), (40, 38), (30, 38)], close=True)
                else:
                    entidad = next(e for e in documento.doc.modelspace()
                                   if (self.arquitectura.metadata(e) or {}).get('kind') == clase_fuente)
                self.ventana.tools.selection = {entidad.dxf.handle}
        self.dialogos.clear()
        # Estas preferencias son de clase: restaurarlas evita comparar dos estados distintos.
        modulo(self.spec, 'cubiertas_formacion_tools').CazoletaTool._valores = dict(self.preferencias_cazoleta)
        self.aceptar_inicio = not orden.startswith('-') and self.captura_actual is None
        self.escribir(orden, procesar=False)
        self.aceptar_inicio = False
        if self.guiados and orden.startswith('-'):
            # El censo completo ya recorre la ficha textual. Aquí se parte de sus
            # valores válidos para que las coordenadas lleguen al dibujo, no a un campo.
            herramienta = self.ventana.tools.tool
            if herramienta is not None and hasattr(herramienta, 'orden_original'):
                for _ in range(160):
                    if getattr(herramienta, '_campos_texto', None) is None:
                        break
                    self.escribir('', procesar=False)
                    herramienta = self.ventana.tools.tool
                    if herramienta is None:
                        break
        for texto in ruta:
            self.escribir(texto, procesar=False)
        # La vista previa también lee el cursor: el sistema de ventanas puede
        # entregar un movimiento espontáneo al abrir/cerrar las fichas. Ambas
        # entradas parten del mismo movimiento real, no de repintados casuales.
        procesar_eventos(self.app)
        posicionar_cursor(self.ventana.viewport)
        if orden.startswith('-'):
            assert not self.dialogos, (orden, ruta, 'La variante con guion abrió un diálogo', self.dialogos)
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
                procesar_eventos(self.app)
            else:
                self.escribir(texto)
            if orden.startswith('-'):
                assert not self.dialogos, (orden, ruta, texto, self.dialogos)
            # Los observadores pertenecen solo a esta medición, no al estado de la orden.
            herramienta.on_option = original
            herramienta.ctx.echo = eco
            return self.estado(consumido, mensajes)

    def examinar(self, ordenes):
        casos = []
        avisos = []
        sin_opciones = []
        for orden in ordenes:
            print('INICIO', orden, flush=True)
            iniciales = [] if self.guiados else [()]
            if self.guiados:
                guia = RESPUESTAS.get(orden, RESPUESTAS.get(orden.lstrip('-'), []))
                iniciales += [tuple(guia[:i]) for i in range(1, len(guia) + 1)]
            cola = deque(iniciales)
            vistos = set()
            while cola:
                ruta = cola.popleft()
                if getattr(self, 'ruta_progreso', None):
                    self.ruta_progreso.write_text(json.dumps({
                        'orden': orden, 'ruta': ruta, 'casos': len(casos), 'avisos': len(avisos),
                    }, ensure_ascii=False), encoding='utf-8')
                with patch('uuid.uuid4', _Identidades()):
                    herramienta = self.abrir(orden, ruta)
                    # Se avanza por los campos sin opciones usando su valor por defecto.
                    for _ in range(160):
                        if herramienta is None or shown_options(self.aviso())[1]:
                            break
                        anterior = self.aviso()
                        self.escribir('', procesar=False)
                        ruta = (*ruta, '')
                        herramienta = self.ventana.tools.tool
                        if self.aviso() == anterior:
                            break
                    procesar_eventos(self.app)
                    if herramienta is None:
                        if not ruta:
                            sin_opciones.append(orden)
                        continue
                    aviso = self.aviso()
                    opciones = shown_options(aviso)[1]
                    # El resumen de medidas no convierte la misma pregunta en otro menú.
                    pregunta = aviso.split(':', 1)[-1]
                    pregunta = re.sub(r'<[^>]*>|=[^/\]]+', '', pregunta)
                    pregunta = re.sub(r'\([^)]*\)', '', pregunta)
                    campos = getattr(herramienta, '_campos_texto', None)
                    clave_campo = None
                    if campos is not None:
                        clave_campo = campos[herramienta._indice_texto].clave
                        valores = herramienta._valores_texto
                    else:
                        valores = getattr(herramienta, 'v', {})
                    familia = valores.get('type') if isinstance(valores, dict) else None
                    firma = (pregunta, clave_campo, familia)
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
                    if escrito['herramienta'] != pulsado['herramienta']:
                        casos[-1]['detalle_herramienta'] = diferencias_de_campos(
                            escrito['herramienta'], pulsado['herramienta'])
                    if escrito['mensajes'] != pulsado['mensajes']:
                        casos[-1]['mensajes_escritos'] = escrito['mensajes']
                        casos[-1]['mensajes_boton'] = pulsado['mensajes']
                    if aceptado and escrito['herramienta'] is not None:
                        cola.append((*ruta, texto))
            print(orden, len(vistos), 'avisos', flush=True)
        return {'ordenes': ordenes, 'avisos': avisos, 'casos': casos, 'sin_opciones': sin_opciones,
                'fallos': [c for c in casos if not c['igual'] or not c['aceptado']]}

    def capturar(self, destino):
        from PySide6.QtWidgets import QGridLayout, QLabel, QToolButton, QVBoxLayout

        destino.mkdir(parents=True, exist_ok=True)
        capturas = []
        iconos = sorted((RAIZ / 'arquitectura_ingecad/icons').glob('*.svg'))
        for modo in ('light', 'dark'):
            theme.choose(modo)
            for orden in ('MURO', 'CARPINTERIA', 'ESCALERAARQ', 'CUBIERTAARQ', 'TIPOLOGIAS'):
                self.captura_actual = destino / f'{orden.lower()}_{modo}.png'
                anterior = self.designar
                self.designar = orden == 'CUBIERTAARQ'
                self.abrir(orden, ())
                self.designar = anterior
                if not self.captura_actual.exists() and self.ventana.tools.tool is not None:
                    for etiqueta, _clave in shown_options(self.aviso())[1]:
                        if palabra(etiqueta).casefold() in ('ficha', 'f5', 'configurar'):
                            self.escribir(palabra(etiqueta))
                            break
                if self.captura_actual.exists():
                    capturas.append(self.captura_actual.name)
                self.captura_actual = None
            self.abrir('-DATOSCTE', ())
            procesar_eventos(self.app)
            nombre = f'opciones_{modo}.png'
            assert self.ventana.command_line.grab().save(str(destino/nombre))
            capturas.append(nombre)
            galeria = QDialog()
            galeria.setWindowTitle(f'Iconos reales del plugin — {modo}')
            principal = QVBoxLayout(galeria)
            principal.addWidget(QLabel(f'{len(iconos)} iconos; IngeCAD {version_anfitrion}, tema {modo}'))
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
            procesar_eventos(self.app)
            nombre = f'iconos_{modo}.png'
            assert galeria.grab().save(str(destino/nombre))
            capturas.append(nombre)
            galeria.close()
        return {'capturas': capturas, 'iconos_revisados': len(iconos), 'fallos': []}


@contextmanager
def carpeta_temporal():
    anterior = Path.cwd()
    with tempfile.TemporaryDirectory(prefix='arq_opciones_73_') as carpeta:
        try:
            yield carpeta
        finally:
            os.chdir(anterior)


def main():
    argumentos = argparse.ArgumentParser()
    argumentos.add_argument('--salida', required=True, type=Path)
    argumentos.add_argument('--orden', action='append')
    argumentos.add_argument('--capturas', type=Path)
    argumentos.add_argument('--grupo', type=int, default=0)
    argumentos.add_argument('--grupos', type=int, default=1)
    argumentos.add_argument('--designar', action='store_true')
    argumentos.add_argument('--guiados', action='store_true')
    argumentos.add_argument('--exigir-opengl', action='store_true')
    opciones = argumentos.parse_args()
    with carpeta_temporal() as carpeta:
        for variable in ('XDG_CONFIG_HOME', 'XDG_CACHE_HOME', 'APPDATA'):
            os.environ[variable] = str(Path(carpeta) / variable)
        recorrido = Recorrido(exigir_opengl=opciones.exigir_opengl)
        recorrido.designar = opciones.designar
        recorrido.guiados = opciones.guiados
        recorrido.ruta_progreso = opciones.salida.with_suffix('.progreso.json')
        if opciones.capturas:
            informe = recorrido.capturar(opciones.capturas)
        else:
            ordenes = opciones.orden or sorted(set(recorrido.spec.tools) | set(recorrido.spec.commands))
            if opciones.designar and opciones.orden is None:
                ordenes = [n for n in ordenes if n in recorrido.spec.tools and recorrido.spec.tools[n].wants_selection]
            if opciones.guiados and opciones.orden is None:
                ordenes = [n for n in ordenes if n in RESPUESTAS or n.lstrip('-') in RESPUESTAS]
            ordenes = ordenes[opciones.grupo::opciones.grupos]
            informe = recorrido.examinar(ordenes)
        informe['pantalla'] = {
            'plataforma': recorrido.app.platformName(),
            'contexto_gl_valido': recorrido.ventana.viewport.isValid(),
        }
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
