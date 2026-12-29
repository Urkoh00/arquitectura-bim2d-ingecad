# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la retirada del menú elimina el filtro de su viewport y tolera eventos ya encolados.
from types import SimpleNamespace

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QWidget

from arquitectura_ingecad import anfitrion, menu_contextual
from tests import test_fichas

qt = test_fichas.qt


def test_filtro_desactivado_no_delega_en_un_dueno_retirado(qt):
    observado = QWidget()
    filtro = menu_contextual._clase_filtro()(observado, None)
    assert filtro.eventFilter(observado, QEvent(QEvent.User)) is False
    observado.deleteLater()


def test_retirada_usa_el_widget_donde_se_instalo(qt, monkeypatch):
    padre = QWidget()
    viewport = QWidget(padre)

    class Host:
        pass

    host = Host()
    host.viewport = viewport
    dueno = menu_contextual.MenuContextual(SimpleNamespace(host=host), viewport)
    # Qt no garantiza el orden: el caso que fallaba visita primero al antecesor.
    monkeypatch.setattr(qt, 'allWidgets', lambda: [padre, viewport])
    objetivos = []
    original = anfitrion.retirar_filtro

    def observar(widget, filtro):
        if filtro is dueno.filtro and isinstance(widget, QWidget):
            objetivos.append(widget)
        return original(widget, filtro)

    monkeypatch.setattr(anfitrion, 'retirar_filtro', observar)
    menu_contextual.retirar()
    assert objetivos == [viewport]
    assert dueno.filtro._arq is None
    padre.deleteLater()
