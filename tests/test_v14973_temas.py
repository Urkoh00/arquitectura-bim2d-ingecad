# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba el contraste del texto real de la ficha al alternar claro y oscuro.
import os
from pathlib import Path

import pytest
from PySide6.QtCore import QSettings
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QListWidget
from views import theme

from tests import test_fichas, test_ingecad_integration
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

qt = test_fichas.qt
plugin = test_ingecad_integration.plugin


def luminancia(color):
    canales = [color.redF(), color.greenF(), color.blueF()]
    lineales = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in canales]
    return sum(v * peso for v, peso in zip(lineales, (0.2126, 0.7152, 0.0722)))


@pytest.mark.parametrize('modo', ['light', 'dark'])
def test_icono_perspectiva_legible_en_la_barra(qt, tmp_path, monkeypatch, modo):
    anterior = theme.choice()
    monkeypatch.setattr(theme, 'QSettings', lambda: QSettings(str(tmp_path/'tema.ini'), QSettings.IniFormat))
    theme.choose(modo)
    try:
        ruta = Path(__file__).resolve().parents[1]/'arquitectura_ingecad/icons/perspectivaarq.svg'
        imagen = theme.file_icon(ruta).pixmap(32, 32).toImage()
        fondo = luminancia(qt.palette().color(QPalette.Window))
        contrastes = []
        for y in range(imagen.height()):
            for x in range(imagen.width()):
                color = imagen.pixelColor(x, y)
                if color.alphaF() >= 0.95:
                    tinta = luminancia(color)
                    contrastes.append((max(tinta, fondo) + 0.05)/(min(tinta, fondo) + 0.05))
        assert len(contrastes) > 10
        assert sorted(contrastes)[len(contrastes)//2] >= 3
    finally:
        theme.choose(anterior)


@pytest.mark.parametrize('inicial', ['light', 'dark'])
def test_textos_de_parcela_legibles_al_cambiar_tema(plugin, qt, tmp_path, monkeypatch, inicial):
    anterior = theme.choice()
    monkeypatch.setattr(theme, 'QSettings', lambda: QSettings(str(tmp_path/'tema.ini'), QSettings.IniFormat))
    theme.apply(qt)
    theme.choose(inicial)
    sesion = Session(plugin)
    anillo = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
    entidad = sesion.document.doc.modelspace().add_lwpolyline(anillo, close=True)
    ficha = modulo(plugin, 'parcelario_ficha')
    dialogo, _leer = ficha.formulario(sesion.tool('MURO').ctx, [(entidad, anillo)])
    dialogo._arq['oficial'].setValue(95)
    dialogo.show()
    lista = dialogo.findChild(QListWidget)
    try:
        for modo in (inicial, 'dark' if inicial == 'light' else 'light'):
            theme.choose(modo)
            qt.processEvents()
            fondo = luminancia(lista.palette().color(QPalette.Base))
            assert lista.count() >= 2
            for i in range(lista.count()):
                texto = luminancia(lista.item(i).foreground().color())
                contraste = (max(texto, fondo) + 0.05) / (min(texto, fondo) + 0.05)
                assert contraste >= 4.5, (modo, lista.item(i).text(), contraste)
            if os.environ.get('ARQ_CAPTURAS_V14973'):
                destino = Path(os.environ['ARQ_CAPTURAS_V14973'])
                destino.mkdir(parents=True, exist_ok=True)
                assert dialogo.grab().save(str(destino/f'parcela_{modo}.png'))
    finally:
        dialogo.close()
        theme.choose(anterior)
