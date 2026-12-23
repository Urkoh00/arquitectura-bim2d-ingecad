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
    from PySide6.QtWidgets import QApplication
    from views.print_dialog import PrintDialog

    anfitrion = getattr(ctx, 'host', None)
    app = QApplication.instance()
    if not isinstance(anfitrion, QObject) or app is None:
        return
    if anfitrion in _OBSERVADORES:
        return
    anterior = anfitrion.findChild(QObject, 'arq_observador_impresion')
    if anterior is not None:
        # Una recarga sustituye su propio observador, también en el anfitrión sin on_deactivate.
        app.removeEventFilter(anterior)
        anterior.deleteLater()
    referencia_host = weakref.ref(anfitrion)

    class Observador(QObject):
        def eventFilter(self, observado, evento):
            host = referencia_host()
            if (evento.type() == QEvent.Show and isinstance(observado, PrintDialog)
                    and host is not None and observado.parentWidget() is host):
                gestor = getattr(host, 'plugins', None)
                activos = gestor.active_specs() if hasattr(gestor, 'active_specs') else ()
                if not any(spec.id == 'arquitectura_ingecad' for spec in activos):
                    # En 0.8.0 la desactivación no notifica al plugin: consultar el gestor público
                    # evita seguir interviniendo en la impresión después de desactivarlo.
                    app.removeEventFilter(self)
                    _OBSERVADORES.pop(host, None)
                    self.deleteLater()
                    return False
                from core.plugins import PluginContext
                contexto = PluginContext(host, lambda _texto: None)
                avisos = mensajes(contexto)
                poner_aviso(observado, avisos)
            return False

    observador = Observador(anfitrion)
    observador.setObjectName('arq_observador_impresion')
    app.installEventFilter(observador)
    _OBSERVADORES[anfitrion] = observador


def poner_aviso(dialogo, avisos):
    """Pone los avisos en el cuadro de impresión; False si su disposición no lo admite.

    El cuadro es del anfitrión: si cambia su disposición, el aviso no se pone y la
    impresión sigue igual (nunca se lanza una excepción dentro del filtro de Qt)."""
    from PySide6.QtWidgets import QLabel

    disposicion = dialogo.layout()
    if disposicion is None or not hasattr(disposicion, 'insertRow'):
        return False
    try:
        etiqueta = dialogo.findChild(QLabel, 'arq_aviso_impresion')
        if etiqueta is None:
            etiqueta = QLabel(dialogo)
            etiqueta.setObjectName('arq_aviso_impresion')
            etiqueta.setWordWrap(True)
            disposicion.insertRow(0, etiqueta)
        etiqueta.setText('Revisión de Arquitectura (informativa):\n' + '\n'.join(avisos))
        etiqueta.setVisible(bool(avisos))
        # El cuadro ya calculó su tamaño antes de Show: el aviso necesita su propio espacio.
        disposicion.activate()
        dialogo.adjustSize()
    except (RuntimeError, TypeError):
        return False                    # el anfitrión destruyó o cambió el cuadro mientras se mostraba
    return True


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
