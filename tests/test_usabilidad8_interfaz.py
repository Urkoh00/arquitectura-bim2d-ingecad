# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la ficha ofrece el ajuste sin guardarlo como restricción del mobiliario.
import pytest
from tests import test_ingecad_integration as integracion
from tests import test_fichas_tipos_usos as fichas
from tests.escenarios_r27 import modulo
from tests.test_usabilidad8_muebles_pared import preparar

plugin = integracion.plugin
qapp = fichas.qapp


def test_ficha_separa_colocacion_de_definicion_y_edicion(plugin, qapp):
    s, t, *_ = preparar(plugin)
    api = modulo(plugin, "muebles_ficha")
    dialogo, leer = api.formulario(t.ctx, t.valores)
    c = dialogo._arq
    assert not dialogo.property("arq_por_cara")
    c["modo_pared"].setCurrentIndex(1)
    c["separacion_pared"].setValue(0.02)
    assert dialogo.property("arq_por_cara")
    assert dialogo.property("arq_separacion") == 0.02
    assert "arq_por_cara" not in leer() and "arq_separacion" not in leer()
    c["auto_recinto"].setChecked(True)
    assert not dialogo.property("arq_por_cara")
    dialogo.reject()
    editar, _ = api.formulario(t.ctx, t.valores, editar=True)
    assert editar._arq["modo_pared"].isHidden()
    assert editar._arq["separacion_pared"].isHidden()
    editar.reject()
    assert not any(
        (s.meta(e) or {}).get("kind") == "furniture" for e in s.document.doc.modelspace()
    )


def test_ficha_y_linea_comparten_angulo_de_ventana_y_validacion(plugin, qapp):
    _s, t, *_ = preparar(plugin)
    api = modulo(plugin, "openings")
    registro = api.normalise(dict(type="window", width=1.2, height=1.2, sill=0.9))
    dialogo, leer = modulo(plugin, "bim_dialogs").carpentry_form(t.ctx, registro)
    assert dialogo._arq["angle"].value() == 0
    dialogo._arq["angle"].setValue(45)
    assert leer()["angle"] == 45
    (campo,) = [
        c
        for c in modulo(plugin, "linea_fichas").campos_carpinteria(t.ctx, dict(registro))[0]
        if c.clave == "angle"
    ]
    assert campo.leer("45°") == 45
    with pytest.raises(ValueError):
        campo.leer("181")
    dialogo.reject()


def test_previsualizar_no_reconstruye_catalogo_en_cada_movimiento(plugin, monkeypatch):
    _s, t, _api, guia, spec = preparar(plugin)
    t.por_cara = True
    t.guia_pared = guia
    catalogo = modulo(plugin, "muebles_catalogo")
    original = catalogo.simbolo
    llamadas = []

    def contar(datos):
        llamadas.append(datos["width"])
        return original(datos)

    monkeypatch.setattr(catalogo, "simbolo", contar)
    assert t.preview_segments(spec.point(3, 2))
    assert t.preview_segments(spec.point(4, 2))
    assert len(llamadas) == 1
    t.on_option("ancho 1.2")
    assert t.preview_segments(spec.point(4, 2))
    assert len(llamadas) == 2
