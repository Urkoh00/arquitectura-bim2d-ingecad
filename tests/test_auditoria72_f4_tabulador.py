# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Tab conserva la entrada y no anuncia cambios cuando la herramienta no lo atiende.
from types import SimpleNamespace

import pytest

from tests.aceptacion_planos2d import cargar_perfil, modulo

SPEC = cargar_perfil()


@pytest.mark.parametrize("tecla", ["tab", "backtab"])
@pytest.mark.parametrize("respuesta", [False, True, "error"])
def test_filtro_respetar_respuesta_y_texto(tecla, respuesta, monkeypatch):
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent
    from PySide6.QtWidgets import QApplication, QLineEdit

    app = QApplication.instance() or QApplication([])
    tabulador = modulo("tabulador")
    # El filtro propio es el camino de IngeCAD 0.8.0; con 0.8.1 el anfitrión da Tab a la
    # herramienta (Tool.on_tab) y no se instala. Aquí se prueba el filtro en ambos.
    monkeypatch.setattr(tabulador, "host_offers_tab", lambda: False)
    entrada = QLineEdit()
    entrada.setText("12,5")
    llamados = []
    mensajes = []
    cambios = []
    previas = []

    def atender(texto, backwards=False):
        llamados.append((texto, backwards))
        if respuesta == "error":
            raise ValueError("Entrada rechazada")
        return respuesta

    servicio = SimpleNamespace(
        tool=SimpleNamespace(on_tab=atender, tab_ready=lambda: True),
        window=SimpleNamespace(
            command_line=SimpleNamespace(input=entrada, echo=mensajes.append)
        ),
        changed=SimpleNamespace(emit=lambda: cambios.append(True)),
        _preview_now=lambda: previas.append(True),
    )
    anterior = tabulador._FILTER
    tabulador._FILTER = None
    try:
        assert tabulador.install(SimpleNamespace(services=servicio))
        codigo = Qt.Key_Tab if tecla == "tab" else Qt.Key_Backtab
        evento = QKeyEvent(QEvent.KeyPress, codigo, Qt.NoModifier)
        consumido = tabulador._FILTER.eventFilter(entrada, evento)
        assert llamados == [("12,5", tecla == "backtab")]
        if respuesta is True:
            assert consumido and entrada.text() == "" and cambios == previas == [True]
        else:
            assert entrada.text() == "12,5" and cambios == previas == []
            assert consumido == (respuesta == "error")
            assert len(mensajes) == int(respuesta == "error")
    finally:
        app.removeEventFilter(tabulador._FILTER)
        tabulador._FILTER = anterior
        entrada.close()
