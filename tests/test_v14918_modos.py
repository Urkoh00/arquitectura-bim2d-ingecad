# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: los tres modos se ofrecen, persisten y no cambian la sesión ni el modelo al guardarse.
import pytest

from arquitectura_ingecad import perfiles


@pytest.fixture
def ajustes(tmp_path, monkeypatch):
    from PySide6.QtCore import QSettings
    archivo = tmp_path / 'modos.ini'
    monkeypatch.setattr(perfiles, '_ajustes', lambda: QSettings(str(archivo), QSettings.IniFormat))
    monkeypatch.setattr(perfiles, '_PERFIL_SESION', None)
    monkeypatch.delenv('ARQ_PERFIL', raising=False)
    return archivo


def test_preferencia_persistente_se_aplica_al_cargar_otra_sesion(ajustes, monkeypatch):
    assert perfiles.perfil_activo() == perfiles.PLANOS
    perfiles.guardar_preferencia(perfiles.TERMICO)
    assert perfiles.preferencia() == perfiles.TERMICO
    assert perfiles.perfil_activo() == perfiles.PLANOS
    monkeypatch.setattr(perfiles, '_PERFIL_SESION', None)
    assert perfiles.perfil_activo() == perfiles.TERMICO
    assert perfiles.NOMBRES[perfiles.TERMICO] == '2D+BIM+Normativa'
    with pytest.raises(ValueError):
        perfiles.guardar_preferencia('inventado')
    assert perfiles.preferencia() == perfiles.TERMICO


def test_tres_modos_publicados_y_capacidades_acumulativas(ajustes):
    assert perfiles.PUBLICADOS == perfiles.ORDEN
    assert [perfiles.NOMBRES[p] for p in perfiles.ORDEN] == ['2D', '2D+BIM', '2D+BIM+Normativa']
    assert not perfiles.disponible('EXPORTARBIM', perfiles.PLANOS)
    assert perfiles.disponible('EXPORTARBIM', perfiles.BIM)
    assert not perfiles.disponible('CUMPLIMIENTOCTE', perfiles.BIM)
    assert perfiles.disponible('CUMPLIMIENTOCTE', perfiles.TERMICO)


def test_ficha_ofrece_tres_modos_y_cancelar_no_guarda(ajustes):
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication, QComboBox

    from arquitectura_ingecad import bim_dialogs, parameters_arq
    app = QApplication.instance() or QApplication([])

    def cancelar():
        ficha = app.activeModalWidget()
        selector = ficha.findChild(QComboBox, 'arq_modo_funcionamiento')
        assert selector.count() == 3
        selector.setCurrentIndex(2)
        ficha.reject()

    QTimer.singleShot(0, cancelar)
    resultado = bim_dialogs.architectural_defaults_dialog(None, parameters_arq.DEFAULTS)
    assert resultado is None
    assert perfiles.preferencia() == perfiles.PLANOS


def test_cambiar_solo_modo_no_escribe_dxf_ni_historial(ajustes, monkeypatch):
    from copy import deepcopy
    from types import SimpleNamespace

    from core.commands import History
    from core.document import Document

    from arquitectura_ingecad import bim_dialogs, parameters_arq
    documento = Document.new()
    historial = History(documento)
    contexto = SimpleNamespace(document=documento, execute=historial.execute, echo=lambda *_: None)
    actual = parameters_arq.load_defaults(documento)
    elegido = {**deepcopy(actual), '_modo_funcionamiento': perfiles.BIM}
    monkeypatch.setattr(bim_dialogs, 'available', lambda *_: True)
    monkeypatch.setattr(bim_dialogs, 'architectural_defaults_dialog', lambda *_: elegido)
    parameters_arq.parametros_arq(contexto)
    assert perfiles.preferencia() == perfiles.BIM
    assert historial.depth == 0
    assert parameters_arq._raw(documento.doc) is None
    assert parameters_arq.load_defaults(documento) == actual
