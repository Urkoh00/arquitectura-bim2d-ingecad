# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: sección «Arquitectura» en el menú del botón derecho de IngeCAD cuando hay elementos BIM seleccionados.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Menú contextual sobre la selección.

IngeCAD 0.8.0 construye el menú del botón derecho sin ofrecer a los complementos
un sitio en él. Sin sustituir nada suyo, el plugin anota la selección cuando se
pulsa el botón derecho sobre el plano y, cuando IngeCAD muestra su menú, le añade
arriba una sección «Arquitectura» con las órdenes que valen para lo seleccionado:
la ficha única, la cota a los vecinos, copiar a otras plantas, etiquetar…
Cada entrada lanza la orden con la selección, como si se escribiera.

Si IngeCAD ofrece algún día un gancho para el menú, ``entradas`` es lo que se le
daría. Las órdenes que el perfil activo no tiene no se ofrecen.
"""
from __future__ import annotations

import weakref

from . import anfitrion as A
from .architectural import metadata

NOMBRE = "arq_menu_contextual"

#: (texto, orden, clases a las que vale, cuántos: 1 = solo uno, 0 = cualquiera)
ENTRADAS = (
    ("Ficha…", "FICHAARQ", None, 0),
    ("Cota a los muros vecinos", "COTAVECINO", ("wall",), 1),
    ("Mover la carpintería", "MOVERCARP", ("opening",), 1),
    ("Añadir o quitar puntos del recorrido", "PUNTOESCALERA", ("stair",), 1),
    ("Crear otro igual", "CREARSIMILARARQ", ("wall", "column", "opening", "furniture"), 1),
    ("Dividir el muro", "DIVIDEMURO", ("wall",), 1),
    ("Copiar a otras plantas", "COPIARPLANTA", None, 0),
    ("Etiquetar", "ETIQUETAARQ", ("wall", "column", "opening"), 1),
    ("Resistencia al fuego", "FUEGOARQ", ("wall", "opening", "column", "slab", "elevator"), 0),
    ("Fase de reforma", "FASEARQ", None, 0),
)


def entradas(clases, cuantos):
    """[(texto, orden)] que valen para una selección de ``cuantos`` elementos de esas ``clases``."""
    from . import perfiles

    salida = []
    for texto, orden, vale, numero in ENTRADAS:
        if numero == 1 and cuantos != 1:
            continue
        if vale is not None and not (clases and set(clases) <= set(vale)):
            continue
        if perfiles.disponible(orden):
            salida.append((texto, orden))
    return salida


def de_la_seleccion(ctx, seleccion):
    """(clases, cuántos elementos) de la selección, contando cada elemento BIM una vez."""
    from .paleta_arq import fuentes

    elementos = fuentes(ctx, seleccion)
    return {(metadata(e) or {}).get("kind") for e in elementos} - {None}, len(elementos)


def completar(menu, ctx, opciones):
    """Añade la sección «ARQBIM-CTEX» al principio de ``menu``."""
    primera = menu.actions()[0] if menu.actions() else None
    seccion = menu.insertSection(primera, "ARQBIM-CTEX") if primera is not None else menu.addSection("ARQBIM-CTEX")
    seccion.setObjectName(NOMBRE)
    for texto, orden in opciones:
        accion = menu.addAction(texto) if primera is None else None
        if accion is None:
            from PySide6.QtGui import QAction

            accion = QAction(texto, menu)
            menu.insertAction(primera, accion)
        accion.setObjectName("arq_menu_" + orden.lower())
        accion.triggered.connect(lambda _marcado=False, o=orden: ctx.run_command(o))
    if primera is not None:
        menu.insertSeparator(primera)


def _clase_filtro():
    from PySide6.QtCore import QObject

    class Filtro(QObject):
        """El filtro Qt; delega en ``MenuContextual``."""

        def __init__(self, padre, dueno):
            super().__init__(padre)
            self._arq = dueno

        def eventFilter(self, observado, evento):
            # Qt puede entregar un evento pendiente antes de procesar deleteLater.
            if self._arq is None:
                return False
            return self._arq.filtrar(observado, evento)

    return Filtro


class MenuContextual:
    """Vigila el clic derecho del plano y completa el menú que abre IngeCAD."""

    def __init__(self, ctx, viewport):
        self.host = weakref.ref(ctx.host)
        self.tipo_contexto = type(ctx)
        self.viewport = viewport
        self.pendiente = None
        self.filtro = _clase_filtro()(viewport, self)
        self.filtro.setObjectName(NOMBRE)
        A.instalar_filtro(viewport, self.filtro)

    def contexto(self):
        host = self.host()
        return None if host is None else self.tipo_contexto(host=host, echo=host.echo)

    def filtrar(self, observado, evento):
        from PySide6.QtCore import QEvent, Qt, QTimer

        tipo = evento.type()
        if observado is self.viewport and tipo == QEvent.MouseButtonPress and evento.button() == Qt.RightButton:
            self.preparar()
            if self.pendiente is not None:
                A.instalar_filtro_global(self.filtro)
                QTimer.singleShot(0, self.olvidar)
        elif tipo == QEvent.Show and A.es_menu(observado) and self.pendiente is not None:
            ctx, opciones = self.pendiente
            self.olvidar()
            if A.es_menu_contextual(observado, self.host()):
                completar(observado, ctx, opciones)
        return False

    def preparar(self):
        self.pendiente = None
        ctx = self.contexto()
        host = self.host()
        if ctx is None or host is None or ctx.document is None or host.tools.tool is not None:
            return
        try:
            clases, cuantos = de_la_seleccion(ctx, ctx.selection)
        except (ValueError, KeyError):
            return
        opciones = entradas(clases, cuantos) if cuantos else []
        if opciones:
            self.pendiente = (ctx, opciones)

    def olvidar(self):
        self.pendiente = None
        A.retirar_filtro_global(self.filtro)


def instalar(ctx, *args):
    from PySide6.QtCore import QObject, Qt
    from PySide6.QtWidgets import QWidget

    viewport = getattr(getattr(ctx, "host", None), "viewport", None)
    if not isinstance(viewport, QWidget):
        return None
    actual = viewport.findChild(QObject, NOMBRE, Qt.FindDirectChildrenOnly)
    if actual is not None and getattr(actual, "_arq", None) is not None:
        return actual._arq
    return MenuContextual(ctx, viewport)


def retirar():
    """Quita los filtros del menú contextual de todas las ventanas (desactivar el plugin)."""
    from PySide6.QtCore import QObject
    app = A.aplicacion_qt()
    if app is None:
        return 0
    quitados = 0
    for ventana in app.allWidgets():
        for filtro in ventana.findChildren(QObject, NOMBRE):
            dueno = getattr(filtro, "_arq", None)
            if dueno is None:
                continue
            dueno.olvidar()
            # findChildren también lo encuentra desde los antecesores del viewport.
            A.retirar_filtro(dueno.viewport, filtro)
            filtro._arq = None
            filtro.setObjectName("")
            filtro.deleteLater()
            quitados += 1
    return quitados
