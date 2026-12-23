# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: avisos informativos antes de FORMATO y en el cuadro nativo de impresión, sin veto.
import weakref

from .capas_dxf import capa, visible
from .compat import require_document
from .incidencias_ejecucion import ERRORES_ORDEN

_OBSERVADORES = weakref.WeakKeyDictionary()


def recoger(dibujo):
    from .integrity import audit
    from .vistas_estado import estados
    from .proyecciones import conjuntos, estado

    avisos = [p['text'] for p in audit(dibujo)
              if p['code'] in ('nivel', 'catalogo', 'huerfano', 'anfitrion')]
    for _entidad, datos, diagnostico in estados(dibujo):
        if diagnostico['estado'] == 'obsoleta':
            avisos.append(f"Vista {datos.get('nombre', datos['id'])}: obsoleta; use VISTASARQ para actualizar")
    for _entidad, datos in conjuntos(dibujo):
        if estado(dibujo, datos) == 'obsoleta':
            avisos.append(f"Proyecciones del nivel {datos['level_id']}: obsoletas; use PROYECCIONESARQ")
    from . import cotas_pendiente as CP
    for entidad in dibujo.modelspace().query('DIMENSION'):
        from .architectural import metadata
        if (metadata(entidad) or {}).get('kind') == CP.KIND and CP.estado(dibujo, entidad) == 'obsoleta':
            avisos.append('Cota de pendiente obsoleta: use COTAPENDIENTE Actualizar')
    usadas = {e.dxf.layer for e in dibujo.modelspace() if not e.dxf.get('invisible', 0)}
    for nombre in sorted(usadas):
        datos_capa = capa(dibujo, nombre)
        if datos_capa is not None and visible(dibujo, nombre) and not datos_capa.dxf.get('plot', 1):
            avisos.append(f'Capa visible no imprimible: {nombre}; sus ayudas no saldrán en el papel')
    return list(dict.fromkeys(avisos))


def avisar(ctx):
    """Una reserva del diagnóstico se informa; nunca se devuelve un motivo de veto."""
    for aviso in mensajes(ctx):
        ctx.echo('Antes de imprimir: ' + aviso)
    return None


def mensajes(ctx):
    try:
        return recoger(require_document(ctx).doc)
    except ERRORES_ORDEN as error:
        return ['No se pudo completar la revisión previa: ' + str(error)
                + '. La impresión sigue disponible.']


def instalar(ctx):
    """El anfitrión 0.8.0 no tiene un evento antes de imprimir: se observa su QDialog público."""
    from PySide6.QtCore import QEvent, QObject
    from PySide6.QtWidgets import QApplication, QLabel
    from views.print_dialog import PrintDialog

    anfitrion = getattr(ctx, 'host', None)
    app = QApplication.instance()
    if not isinstance(anfitrion, QObject) or app is None:
        return
    if anfitrion in _OBSERVADORES:
        return
    referencia_host = weakref.ref(anfitrion)

    class Observador(QObject):
        def eventFilter(self, observado, evento):
            host = referencia_host()
            if (evento.type() == QEvent.Show and isinstance(observado, PrintDialog)
                    and host is not None and observado.parentWidget() is host):
                from core.plugins import PluginContext
                contexto = PluginContext(host, lambda _texto: None)
                avisos = mensajes(contexto)
                etiqueta = observado.findChild(QLabel, 'arq_aviso_impresion')
                if etiqueta is None:
                    etiqueta = QLabel(observado)
                    etiqueta.setObjectName('arq_aviso_impresion')
                    etiqueta.setWordWrap(True)
                    observado.layout().insertRow(0, etiqueta)
                etiqueta.setText('Revisión de Arquitectura (informativa):\n' + '\n'.join(avisos))
                etiqueta.setVisible(bool(avisos))
                # El cuadro ya calculó su tamaño antes de Show: el aviso necesita su propio espacio.
                observado.layout().activate()
                observado.adjustSize()
            return False

    observador = Observador(anfitrion)
    app.installEventFilter(observador)
    _OBSERVADORES[anfitrion] = observador


def retirar():
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    for observador in list(_OBSERVADORES.values()):
        try:
            if app is not None:
                app.removeEventFilter(observador)
            observador.deleteLater()
        except RuntimeError:
            # Qt puede haber destruido ya la ventana que era dueña del filtro.
            continue
    _OBSERVADORES.clear()
