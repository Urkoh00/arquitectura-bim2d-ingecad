# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: propiedades por texto remite al editor de cubierta sin asumir carpintería.
import pytest

from tests import test_r30_cubiertas_cad as modelos
from tests.escenarios_r27 import modulo

plugin = modelos.plugin


@pytest.mark.parametrize("derivada", [False, True])
def test_propiedades_cubierta_por_texto_no_abre_dialogos_ni_modifica_modelo(
    plugin, monkeypatch, derivada
):
    from PySide6.QtWidgets import QDialog, QFileDialog

    def no_abrir(*_args, **_kwargs):
        pytest.fail("La variante por texto no puede abrir diálogos")

    monkeypatch.setattr(QDialog, "exec", no_abrir)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", no_abrir)
    sesion, cubierta = modelos.crear_caso(plugin, numero=1)
    designada = cubierta
    if derivada:
        designada = next(
            e
            for e in sesion.document.doc.modelspace()
            if (sesion.meta(e) or {}).get("kind") == "roof_edge"
        )
    sesion.services.pick_entity = lambda _punto: designada
    herramienta = sesion.tool("-PROPIEDADESARQ")
    profundidad = sesion.history.depth
    huella = modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc)
    herramienta.on_point((0, 0))
    assert any("-CUBEDIT" in str(texto) for texto in sesion.out)
    assert "<fin>" in sesion.out
    assert sesion.history.depth == profundidad
    assert modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc) == huella
