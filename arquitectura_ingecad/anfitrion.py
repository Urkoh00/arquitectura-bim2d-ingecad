# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: concentra las adaptaciones no públicas del anfitrión y su degradación segura.
"""Ensayo actual con IngeCAD 0.8.3 e IngeTrazo 0.6.6.

IngeCAD 0.8.2.1 queda como versión anterior admitida, sin volver a ensayarla.

No se vuelve a ensayar una versión anterior. Los accesos opcionales se comprueban
en cada uso: un cambio del anfitrión no debe bloquear el teclado ni la impresión.
Las necesidades de API pública se describen en PROPUESTA_IngeCAD_puntos_de_extension.md.
"""
import re
import unicodedata
from collections import Counter


def _plegar_opcion(texto):
    normalizado = str(texto).strip().replace('∕', '/')
    normalizado = re.sub(r'\(\s+([A-Za-z]{1,3})\s+\)', r'(\1)', normalizado)
    descompuesto = unicodedata.normalize('NFD', normalizado)
    return ''.join(letra for letra in descompuesto if not unicodedata.combining(letra)).upper()


def _letras_opcion(numero):
    salida = ''
    while numero:
        numero, resto = divmod(numero - 1, 26)
        salida = chr(65 + resto) + salida
    return salida


def preparar_opciones(aviso):
    """Prepara botones inequívocos sin cambiar nombres, valores ni validaciones del modelo.

    IngeCAD 0.8.3 interpreta las mayúsculas del aviso, incluidos los estados y
    números. La pista explícita (XX) permite separar ese transporte del dato.
    Las respuestas completas y #n siguen llegando al mismo handler existente.
    """
    encontrado = re.search(r'\[([^\]]+)\]', aviso)
    if encontrado is None:
        return aviso, {}
    from core import osnap
    from core.i18n.keywords import shown_options

    interior = encontrado[1]
    numeradas = re.match(r'\s*#\d+\s', interior) is not None
    partes = re.split(r'/\s*(?=#\d+\s)', interior) if numeradas else interior.split('/')
    partes = [parte.strip() for parte in partes if parte.strip()]
    # En una lista numerada, (RHS), (EPS) o (m) forman parte del nombre.
    etiquetas = [parte if numeradas else re.sub(r'\(([A-Za-z]{1,3})\)', '', parte).strip()
                 for parte in partes]
    respuestas = []
    iniciales = []
    for etiqueta in etiquetas:
        numero = re.match(r'#(\d+)\s', etiqueta)
        cuerpo = etiqueta.split('=', 1)[0]
        respuesta = '#' + numero[1] if numero else cuerpo.split(' ', 1)[0]
        if numero is None and re.search(r'(?:^|\s)[+-]?\d+(?:[.,]\d+)?(?:$|\s)', cuerpo):
            respuesta = cuerpo
        respuestas.append(respuesta)
        # La abreviatura puede estar en otra palabra: «punto de Inserción» es I.
        cuerpo = re.sub(r'\(F\d+\)', '', cuerpo).strip()
        botones = shown_options('[' + cuerpo + ']')[1]
        iniciales.append('' if numero or not botones else botones[0][1])
        if numero is None and len(cuerpo.split()) > 1:
            primera = cuerpo.split()[0]
            botones_primera = shown_options('[' + primera + ']')[1]
            clave_primera = botones_primera[0][1] if botones_primera else None
            if (clave_primera is not None and iniciales[-1] != clave_primera
                    and not any(c.isdigit() for c in cuerpo)):
                # La mayúscula interior ya expresa la respuesta del handler existente.
                respuestas[-1] = iniciales[-1]
    cuenta = Counter(iniciales)
    nombres = {}
    for indice, etiqueta in enumerate(etiquetas):
        nombre = re.sub(r'^#\d+\s+', '', etiqueta).split('=', 1)[0].strip()
        nombres.setdefault(_plegar_opcion(nombre), set()).add(indice)
        nombres.setdefault(_plegar_opcion(respuestas[indice]), set()).add(indice)

    def disponible(clave, indice):
        if not clave or osnap.override_from_text(clave) is not None:
            return False
        if osnap.modifier_from_text(clave) is not None:
            return False
        return nombres.get(clave, {indice}) == {indice}

    asignadas = {}
    for indice, clave in enumerate(iniciales):
        if cuenta[clave] != 1 or not disponible(clave, indice):
            continue
        visible = shown_options('[' + partes[indice] + ']')[1]
        if clave.isalpha() and len(clave) <= 3 or visible and visible[0][1] == clave:
            asignadas[indice] = clave
    ocupadas = set(asignadas.values()) | set(iniciales)
    numero_alternativo = 1
    for indice, respuesta in enumerate(respuestas):
        if indice in asignadas:
            continue
        letras = ''.join(letra for letra in _plegar_opcion(respuesta) if 'A' <= letra <= 'Z')
        candidatas = [letras[:longitud] for longitud in range(1, min(3, len(letras)) + 1)]
        clave = next((c for c in candidatas if c not in ocupadas and disponible(c, indice)), None)
        while clave is None:
            candidata = _letras_opcion(numero_alternativo)
            numero_alternativo += 1
            if candidata not in ocupadas and disponible(candidata, indice):
                clave = candidata
        asignadas[indice] = clave
        ocupadas.add(clave)
    mostradas = []
    equivalencias = {}
    for indice, etiqueta in enumerate(etiquetas):
        clave = asignadas[indice]
        visible = etiqueta.replace('/', '∕')
        if numeradas:
            visible = re.sub(r'\(([A-Za-z]{1,3})\)', r'( \1 )', visible)
        if clave.isalpha() and len(clave) <= 3:
            visible += f' ({clave})'
        mostradas.append(visible)
        equivalencias[clave] = respuestas[indice]
    for clave, cantidad in cuenta.items():
        if clave and cantidad > 1 and clave not in nombres:
            equivalencias[clave] = None
    # Un nombre completo nunca se interpreta como la abreviatura de otra opción.
    for nombre, indices in nombres.items():
        if len(indices) == 1:
            equivalencias[nombre] = respuestas[min(indices)]
    preparado = aviso[:encontrado.start(1)] + '/'.join(mostradas) + aviso[encontrado.end(1):]
    return preparado, equivalencias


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
    """Adapta el cursor y las opciones de la clase al transporte de IngeCAD 0.8.3."""
    original = getattr(clase, 'prompt', None)
    if not callable(original):
        return clase

    if not getattr(original, '_arq_corto', False):
        def prompt(self, *argumentos, **opciones):
            if getattr(self, '_arq_dentro_prompt', False):
                return original(self, *argumentos, **opciones)
            if argumentos and isinstance(argumentos[0], str):
                aviso = argumentos[0]
                if aviso == getattr(self, '_arq_aviso_preparado', None):
                    aviso = self._arq_aviso_original
                self._arq_aviso_original = aviso
                preparado, equivalencias = preparar_opciones(aviso)
                self._arq_aviso_preparado = preparado
                self._arq_opciones = equivalencias
                argumentos = (preparado, *argumentos[1:])
            else:
                self._arq_opciones = {}
            self._arq_dentro_prompt = True
            try:
                original(self, *argumentos, **opciones)
            finally:
                self._arq_dentro_prompt = False
            acortar_cursor(getattr(self, 'ctx', None), abreviar)

        prompt._arq_corto = True
        clase.prompt = prompt
    responder = getattr(clase, 'on_option', None)
    if callable(responder) and not getattr(responder, '_arq_opciones', False):
        def on_option(self, texto):
            equivalencias = getattr(self, '_arq_opciones', {})
            clave = _plegar_opcion(texto)
            if clave in equivalencias and equivalencias[clave] is None:
                self.ctx.echo(f'La abreviatura {texto} es ambigua: escriba el nombre completo o pulse su botón.')
                return True
            respuesta = equivalencias.get(clave, texto)
            return responder(self, respuesta)

        on_option._arq_opciones = True
        clase.on_option = on_option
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
