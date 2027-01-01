# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cotas temporales pulsables sobre la selección mediante controles Qt públicos.
"""No crea entidades DXF ni sustituye métodos del anfitrión.

La selección y la ejecución usan PluginContext. La superposición es hija del
viewport Qt de IngeCAD 0.8; el temporizador solo vuelve a medir si cambia el
modelo, la selección o el estado de las capas. Zoom y encuadre solo reproyectan.
"""
import math
import weakref

from PySide6.QtCore import QEvent, QObject, QPointF, QRect, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QApplication, QLineEdit, QToolButton, QWidget

from . import cotas_seleccion_modelo as modelo
from . import temp_dims as TD
from .identidad_plugin import IDENTIFICADOR
from .incidencias_ejecucion import ERRORES_ORDEN, registrar

NOMBRE = 'arq_cotas_seleccion'
TITULOS = {'inicio': 'Libre inicio', 'fin': 'Libre fin',
           'hueco': 'Hueco', 'hoja': 'Hoja principal',
           'longitud': 'Longitud de referencia', 'espesor': 'Espesor',
           'vecino_a': 'Vecino A', 'vecino_b': 'Vecino B'}
VECINOS = ('vecino_a', 'vecino_b')


def _pixel(ctx):
    """Unidades de dibujo por píxel. Sin la función del anfitrión, la de las cotas temporales."""
    funcion = getattr(getattr(getattr(ctx, "host", None), "tools", None), "px_to_space", None)
    try:
        valor = float(funcion(1)) if callable(funcion) else 0.0
    except (TypeError, ValueError, ArithmeticError):
        valor = 0.0
    return valor if valor > 0 and math.isfinite(valor) else TD.world_per_px(ctx)


class Lienzo(QWidget):
    def __init__(self, padre):
        super().__init__(padre)
        self.segmentos = []
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.setFocusPolicy(Qt.NoFocus)

    def paintEvent(self, evento):
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing)
        # El halo permite leer las líneas tanto en fondo claro como oscuro.
        for tinta, grosor in ((QColor(255, 255, 255, 220), 3),
                              (QColor('#334d60'), 1)):
            pintor.setPen(QPen(tinta, grosor))
            for a, b in self.segmentos:
                pintor.drawLine(QPointF(*a), QPointF(*b))


class CotasSeleccion(QObject):
    def __init__(self, ctx, viewport):
        super().__init__(viewport)
        self.setObjectName(NOMBRE)
        self.host = weakref.ref(ctx.host)
        self.tipo_contexto = type(ctx)
        self.viewport = viewport
        self.datos = None
        self.clave = None
        self.encuadre = None
        self.rol = None
        self.aplicando = False
        self.cerrado = False
        self.lienzo = Lienzo(viewport)
        self.botones = {}
        for rol, titulo in TITULOS.items():
            boton = QToolButton(viewport)
            boton.setObjectName('arq_cota_' + rol)
            boton.setAccessibleName(titulo)
            boton.setStyleSheet(
                'QToolButton {background:rgba(255,255,255,220);color:#0f141b;'
                'font-size:10pt;font-weight:bold;border:1px solid transparent;padding:3px;}'
                'QToolButton:hover,QToolButton:focus {background:#ffdc82;'
                'border:1px solid #a56a11;}')
            boton.clicked.connect(lambda comprobado=False, r=rol: self.editar(r))
            boton.hide()
            self.botones[rol] = boton
        # Candado de las cotas a los muros vecinos: el muro sigue a su vecino.
        self.candados = {}
        for rol in VECINOS:
            boton = QToolButton(viewport)
            boton.setObjectName('arq_candado_' + rol)
            boton.setAccessibleName('Candado de la cota a vecino')
            boton.setStyleSheet(
                'QToolButton {background:rgba(255,255,255,220);color:#0f141b;font-size:10pt;'
                'border:1px solid transparent;padding:3px;}'
                'QToolButton:hover,QToolButton:focus {background:#ffdc82;border:1px solid #a56a11;}')
            boton.clicked.connect(lambda comprobado=False, r=rol: self.alternar(r))
            boton.hide()
            self.candados[rol] = boton
        self.editor = QLineEdit(viewport)
        self.editor.setObjectName('arq_cota_editor')
        self.editor.setAccessibleName('Editar cota en metros; admite cm')
        self.editor.setStyleSheet('background:#fff8e8;color:#18212b;border:2px solid #ffa43a;')
        self.editor.installEventFilter(self)
        self.editor.hide()
        self.temporizador = QTimer(self)
        self.temporizador.timeout.connect(self.refrescar)
        self.temporizador.start(150)
        self.ocultar()

    def contexto(self):
        host = self.host()
        if host is None:
            return None
        return self.tipo_contexto(host=host, echo=host.echo)

    def ocultar(self):
        self.rol = None
        self.editor.hide()
        self.lienzo.hide()
        for boton in (*self.botones.values(), *self.candados.values()):
            boton.hide()
        self.datos = None
        self.encuadre = None

    def cancelar(self):
        self.rol = None
        self.editor.hide()

    def cerrar(self):
        if self.cerrado:
            return
        self.cerrado = True
        self.setObjectName('')
        self.datos = None
        self.temporizador.stop()
        for widget in (self.lienzo, self.editor, *self.botones.values(), *self.candados.values()):
            widget.hide()
            widget.deleteLater()
        self.deleteLater()

    def eventFilter(self, observado, evento):
        if observado is self.editor:
            if evento.type() == QEvent.ShortcutOverride and evento.key() in (
                    Qt.Key_Escape, Qt.Key_Return, Qt.Key_Enter):
                evento.accept()
                return True
            if evento.type() == QEvent.KeyPress and evento.key() == Qt.Key_Escape:
                self.cancelar()
                self.viewport.setFocus()
                return True
            if evento.type() == QEvent.KeyPress and evento.key() in (
                    Qt.Key_Return, Qt.Key_Enter):
                # Consumir Enter evita repetir la última orden del CAD al ocultar el editor.
                self.confirmar()
                return True
            if evento.type() == QEvent.FocusOut:
                self.cancelar()
        return super().eventFilter(observado, evento)

    def refrescar(self, *args):
        if self.cerrado or self.aplicando:
            return
        ctx = self.contexto()
        host = self.host()
        if ctx is None or host is None:
            self.cerrar()
            return
        herramientas = host.tools
        disponible = (any(s.id == IDENTIFICADOR for s in host.plugins.active_specs())
                      and ctx.document is not None and ctx.active_layout == 'Model'
                      and herramientas.tool is None and not herramientas.grip_hot()
                      and QApplication.activeModalWidget() is None)
        if not disponible:
            self.clave = None
            self.ocultar()
            return
        documento = ctx.document
        seleccion = ctx.selection
        # Las capas solo importan con algo seleccionado (apagar la suya oculta sus cotas):
        # en reposo, el pulso no recorre un dibujo con miles de capas.
        capas = tuple((c.dxf.name, c.dxf.color, c.dxf.flags)
                      for c in documento.doc.layers) if seleccion else ()
        clave = (id(documento), documento.revision,
                 tuple(e.dxf.handle for e in seleccion), capas)
        if clave != self.clave:
            self.clave = clave
            self.ocultar()
            try:
                self.datos = modelo.seleccion(ctx, seleccion)
            except ERRORES_ORDEN as error:
                registrar('Cotas de selección', error)
                ctx.echo('Cotas de selección: ' + str(error))
        if self.datos is None:
            return
        vista = self.viewport.view
        encuadre = (self.viewport.width(), self.viewport.height(),
                    *vista.world_to_screen(0, 0), *vista.world_to_screen(1, 1))
        if encuadre != self.encuadre:
            self.encuadre = encuadre
            try:
                self.colocar(ctx)
            except ERRORES_ORDEN as error:
                # Esta revisión no se vuelve a intentar en cada pulso del temporizador.
                self.ocultar()
                registrar('Cotas de selección', error)
                ctx.echo('Cotas de selección: ' + str(error))

    def colocar(self, ctx):
        pixel = _pixel(ctx)
        cotas = modelo.dimensiones(self.datos, pixel, ctx.document)
        vista = self.viewport.view
        segmentos = []
        ocupadas = []
        self.lienzo.setGeometry(self.viewport.rect())
        for rol, valor in self.datos['valores'].items():
            boton = self.botones[rol]
            editable = rol in self.datos['editables']
            boton.setText(f'{TITULOS[rol]}: {TD.fmt(valor, ctx.document)} m'
                          + (' ✎' if editable else ''))
            ayuda = ('Pulse para editar. Enter aplica; Esc cancela. '
                     'Los anchos conservan la jamba inicial.' if editable
                     else 'Medida real del hueco con cerco. Edite Hoja principal.')
            if rol == 'longitud':
                ayuda = ('Distancia entre los extremos de la línea de referencia. '
                         'Se conserva el inicio; cambian el final y sus esquinas conectadas.')
            if rol == 'espesor':
                ayuda = self.datos.get('motivos', {}).get(rol,
                    'Espesor entre caras del muro. Se conserva su referencia de dibujo.')
            if rol in VECINOS:
                ayuda = self.datos.get('motivos', {}).get(rol,
                    'Distancia libre hasta el muro paralelo. Escriba otra para mover el muro: '
                    'sus esquinas y los muros que acometen a él le siguen.')
            boton.setToolTip(ayuda)
            boton.setFocusPolicy(Qt.StrongFocus if editable else Qt.NoFocus)
            # Un botón informativo no roba el clic al plano.
            boton.setAttribute(Qt.WA_TransparentForMouseEvents, not editable)
            dim = cotas['hueco'] if rol == 'hoja' else cotas.get(rol)
            if dim is None:
                boton.hide()
                continue
            if rol != 'hoja':
                segmentos.extend((vista.world_to_screen(*a), vista.world_to_screen(*b))
                                 for a, b in dim.segments(pixel))
            punto, _angulo, _alto = dim.text_place(pixel)
            x, y = vista.world_to_screen(*punto)
            tamano = boton.sizeHint()
            rect = QRect(int(x - tamano.width() / 2), int(y - tamano.height() / 2),
                         tamano.width(), tamano.height())
            # El texto sigue horizontal. Separarlo no cambia los testigos de la medida.
            while any(rect.adjusted(-3, -3, 3, 3).intersects(r) for r in ocupadas):
                rect.translate(0, rect.height() + 5)
            if not self.viewport.rect().contains(rect):
                boton.hide()
                continue
            ocupadas.append(rect)
            boton.setGeometry(rect)
            boton.show()
            boton.raise_()
            if rol in VECINOS:
                candado = self.candados[rol]
                puesto = self.datos.get('candados', {}).get(rol, False)
                candado.setText('🔒' if puesto else '🔓')
                candado.setToolTip('Quitar el candado: la distancia deja de mantenerse' if puesto else
                                   'Poner candado: el muro mantendrá esta distancia si el vecino se mueve')
                lado = candado.sizeHint()
                sitio = QRect(rect.right() + 3, rect.top(), lado.width(), rect.height())
                ocupadas.append(sitio)
                candado.setGeometry(sitio)
                candado.show()
                candado.raise_()
        self.lienzo.segmentos = segmentos
        self.lienzo.show()
        self.lienzo.lower()
        self.lienzo.update()
        if self.rol:
            self.editor.setGeometry(self.botones[self.rol].geometry())
            self.editor.raise_()

    def alternar(self, rol):
        """Pone o quita el candado de la cota a un vecino."""
        self.refrescar()
        ctx = self.contexto()
        if ctx is None or self.datos is None or rol not in self.datos.get('vecinos', {}):
            return
        self.aplicando = True
        try:
            fuente = self.datos['entidad']
            from .cotas_muro_modelo import alternar_candado
            puesto = alternar_candado(ctx, self.datos, rol)
        except (ValueError, KeyError) as error:
            ctx.echo('Candado no cambiado: ' + str(error))
            return
        finally:
            self.aplicando = False
        ctx.echo('Cota a vecino: ' + ('con candado; el muro seguirá a su vecino' if puesto else 'sin candado'))
        ctx.select(modelo.representantes(ctx, fuente))
        self.clave = None
        self.refrescar()

    def editar(self, rol):
        self.refrescar()
        if self.datos is None or rol not in self.datos['editables']:
            return
        self.rol = rol
        # repr conserva 0,885 aunque la etiqueta del plano se presente con dos decimales.
        self.editor.setText(repr(self.datos['valores'][rol]).replace('.', ','))
        self.editor.setToolTip(TITULOS[rol] + '; metros o cm. Enter aplica; Esc cancela.')
        self.editor.setGeometry(self.botones[rol].geometry())
        self.editor.show()
        self.editor.raise_()
        self.editor.setFocus()
        self.editor.selectAll()

    def confirmar(self):
        self.refrescar()
        if self.rol is None or self.datos is None:
            return
        ctx = self.contexto()
        if ctx is None:
            return
        # La selección puede cambiar antes de que llegue el siguiente tick Qt.
        if self.clave is None or tuple(e.dxf.handle for e in ctx.selection) != self.clave[2]:
            self.clave = None
            self.ocultar()
            ctx.echo('Cotas de selección: cambió la selección; vuelva a designar la cota')
            return
        self.aplicando = True
        try:
            fuente = self.datos['entidad']
            cambiado = modelo.aplicar(ctx, self.datos, self.rol, self.editor.text())
        except (ValueError, KeyError) as error:
            self.editor.setToolTip(str(error))
            ctx.echo('Cota rechazada: ' + str(error))
            self.editor.selectAll()
            return
        finally:
            self.aplicando = False
        self.cancelar()
        if cambiado:
            # La regeneración sustituye los trazos, pero conserva la fuente y su identidad.
            ctx.select(modelo.representantes(ctx, fuente))
        self.clave = None
        self.refrescar()
        self.viewport.setFocus()


def instalar(ctx, *args):
    viewport = getattr(getattr(ctx, 'host', None), 'viewport', None)
    if not isinstance(viewport, QWidget):
        return None
    controlador = viewport.findChild(QObject, NOMBRE, Qt.FindDirectChildrenOnly)
    if controlador is not None and not isinstance(controlador, CotasSeleccion):
        controlador.cerrar()
        controlador = None
    if controlador is None:
        controlador = CotasSeleccion(ctx, viewport)
    controlador.refrescar()
    return controlador


def antes(ctx, evento):
    viewport = getattr(getattr(ctx, 'host', None), 'viewport', None)
    if isinstance(viewport, QWidget):
        controlador = viewport.findChild(QObject, NOMBRE, Qt.FindDirectChildrenOnly)
        if controlador is not None:
            controlador.cancelar()


def retirar():
    """Cierra los controladores de cotas de todas las ventanas (desactivar el plugin)."""
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        return 0
    controladores = {c for ventana in app.allWidgets()
                     for c in ventana.findChildren(QObject, NOMBRE) if isinstance(c, CotasSeleccion)}
    for controlador in controladores:
        controlador.cerrar()
    return len(controladores)
