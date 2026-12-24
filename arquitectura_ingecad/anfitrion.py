# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: concentra las adaptaciones no públicas del anfitrión y su degradación segura.
"""Ensayo actual con IngeCAD 0.8.1; antecedentes de uso en 0.8.0.

No se vuelve a ensayar una versión anterior. Los accesos opcionales se comprueban
en cada uso: un cambio del anfitrión no debe bloquear el teclado ni la impresión.
Las necesidades de API pública se describen en PROPUESTA_IngeCAD_puntos_de_extension.md.
"""


def acortar_cursor(contexto, abreviar):
    """El rótulo no tiene API propia: adapta current_prompt del dueño de prompt (0.8.1)."""
    controlador = getattr(getattr(contexto, 'prompt', None), '__self__', None)
    actual = getattr(controlador, 'current_prompt', None)
    if not isinstance(actual, str) or not actual:
        return False
    try:
        controlador.current_prompt = abreviar(actual)
    except (AttributeError, RuntimeError, TypeError):
        return False
    return True


def adaptar_prompt(clase, abreviar):
    """Añade el rótulo breve sin cambiar el mensaje de la línea de órdenes (0.8.1)."""
    original = getattr(clase, 'prompt', None)
    if not callable(original) or getattr(original, '_arq_corto', False):
        return clase

    def prompt(self, *argumentos, **opciones):
        original(self, *argumentos, **opciones)
        acortar_cursor(getattr(self, 'ctx', None), abreviar)

    prompt._arq_corto = True
    clase.prompt = prompt
    return clase


def texto_tecleado(control):
    """Lee solo lo escrito, sin la sugerencia de _typed_text; recurre a text (0.8.1)."""
    leer = getattr(control, '_typed_text', None)
    if not callable(leer):
        leer = getattr(control, 'text', None)
    if not callable(leer):
        return ''
    try:
        return leer()
    except (AttributeError, RuntimeError, TypeError, ValueError):
        return ''


def historial_del_contexto(contexto):
    """Obtiene History sin exigir ventana a las sesiones con execute enlazado (0.8.1)."""
    ventana = getattr(getattr(contexto, 'services', None), 'window', None)
    historial = getattr(ventana, 'history', None)
    if historial is not None:
        return historial
    try:
        from core.commands import History
    except ImportError:
        return None
    propietario = getattr(getattr(contexto, 'execute', None), '__self__', None)
    return propietario if isinstance(propietario, History) else None


def aplicacion_qt():
    """La observación global requiere una QApplication viva, nunca la crea (0.8.1)."""
    try:
        from PySide6.QtWidgets import QApplication
        return QApplication.instance()
    except (ImportError, RuntimeError):
        return None


def instalar_filtro(objeto, filtro):
    """Qt puede destruir el dueño antes de instalar el observador opcional (0.8.1)."""
    instalar = getattr(objeto, 'installEventFilter', None)
    if not callable(instalar):
        return False
    try:
        instalar(filtro)
    except (RuntimeError, TypeError):
        return False
    return True


def retirar_filtro(objeto, filtro):
    """Retira el observador si su dueño sigue vivo; la desactivación es idempotente (0.8.1)."""
    retirar = getattr(objeto, 'removeEventFilter', None)
    if not callable(retirar):
        return False
    try:
        retirar(filtro)
    except (RuntimeError, TypeError):
        return False
    return True


def filtro_global(clave):
    """Recupera el observador propio de una recarga, sin registrar otros plugins (0.8.1)."""
    return getattr(aplicacion_qt(), clave, None)


def instalar_filtro_global(filtro, clave=None):
    """Suple los eventos ausentes de teclado, menú e impresión mediante Qt (0.8.1)."""
    app = aplicacion_qt()
    if not instalar_filtro(app, filtro):
        return False
    if clave is not None:
        setattr(app, clave, filtro)
    return True


def retirar_filtro_global(filtro, clave=None):
    """Desconecta el filtro global y su referencia propia cuando existe aplicación (0.8.1)."""
    app = aplicacion_qt()
    retirado = retirar_filtro(app, filtro)
    if app is not None and clave is not None and getattr(app, clave, None) is filtro:
        setattr(app, clave, None)
    return retirado


def es_menu(objeto):
    """Reconoce un QMenu sin depender de su nombre privado (0.8.1)."""
    try:
        from PySide6.QtWidgets import QMenu
        return isinstance(objeto, QMenu)
    except ImportError:
        return False


def es_menu_contextual(objeto, ventana):
    """La ventana construye el menú sin evento público: comprueba dueño y submenú (0.8.1)."""
    if ventana is None or not es_menu(objeto):
        return False
    try:
        from PySide6.QtWidgets import QMenu
        return objeto.parent() is ventana and objeto.findChild(QMenu) is not None
    except (RuntimeError, TypeError):
        return False


def es_dialogo_impresion(objeto, ventana):
    """Identifica PrintDialog hasta disponer de before_print; su ausencia no veta imprimir (0.8.1)."""
    if ventana is None:
        return False
    try:
        from views.print_dialog import PrintDialog
        return isinstance(objeto, PrintDialog) and objeto.parentWidget() is ventana
    except (ImportError, AttributeError, RuntimeError, TypeError):
        return False


def ofrece_tabulador():
    """Evita duplicar Tab si Tool ya ofrece on_tab como extensión pública (0.8.1)."""
    try:
        from tools.base import Tool
    except ImportError:
        return False
    return callable(getattr(Tool, 'on_tab', None))


def refrescar_previsualizacion(servicios):
    """Actualiza las cotas al consumir Tab hasta disponer de refresco público (0.8.1)."""
    refrescar = getattr(servicios, '_preview_now', None)
    if not callable(refrescar):
        return False
    try:
        refrescar()
    except (AttributeError, RuntimeError, TypeError, ValueError):
        return False
    return True
