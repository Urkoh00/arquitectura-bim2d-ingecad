# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: traseras en caras reales, cuatro anclajes y rechazo sin mutaciones.
from copy import deepcopy
import math

import pytest
from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_usabilidad4_alzado_cara import caso, cara

plugin = integracion.plugin


def preparar(plugin, lado="hi", referencia="eje", giro=0):
    s, muro, spec = caso(plugin, referencia, giro)
    t = s.tool("-BLOQUE")
    t.on_option("modulo_bajo")
    api = modulo(plugin, "muebles_pared")
    guia = api.designar(t.ctx, cara(s, spec, lado))
    return s, t, api, guia, spec


@pytest.mark.parametrize("lado", ["lo", "hi"])
@pytest.mark.parametrize("referencia", ["eje", "izquierda", "derecha"])
@pytest.mark.parametrize("giro", [0, 30])
@pytest.mark.parametrize(
    "anclaje", ["superior_izquierda", "superior_derecha", "inferior_izquierda", "inferior_derecha"]
)
def test_trasera_sobre_cara_fisica_conserva_cuatro_esquinas(
    plugin, lado, referencia, giro, anclaje
):
    s, t, api, guia, spec = preparar(plugin, lado, referencia, giro)
    t.valores["punto_insercion"] = anclaje
    antes = modulo(plugin, "conversion_plan").fingerprint(s.document.doc)
    datos = api.colocar(t.ctx, guia, t.valores, spec.point(3, 10), 0.025)
    huella = modulo(plugin, "muebles").puntos_planta(
        datos, modulo(plugin, "muebles_catalogo").contorno(datos)
    )
    laterales = [spec.local(p)[1] for p in huella]
    signo = 1 if lado == "hi" else -1
    trasera = min(laterales) if signo == 1 else max(laterales)
    assert trasera == pytest.approx(getattr(spec, lado) + signo * 0.025)
    assert max(laterales) - min(laterales) == pytest.approx(datos["depth"])
    assert datos["punto_insercion"] == anclaje
    assert datos["level_id"] == t.valores["level_id"]
    assert modulo(plugin, "conversion_plan").fingerprint(s.document.doc) == antes


def test_preview_insercion_repetir_y_un_deshacer_comparten_transformacion(plugin):
    s, t, api, guia, spec = preparar(plugin)
    t.por_cara = True
    t.guia_pared = guia
    t.repetir = True
    punto = spec.point(3, 2)
    prevista = api.colocar(t.ctx, guia, t.valores, punto)
    lineas = t.preview_segments(punto)
    assert lineas
    profundidad = s.history.depth
    t.on_point(punto)
    (entidad,) = [
        e for e in s.document.doc.modelspace() if (s.meta(e) or {}).get("kind") == "furniture"
    ]
    datos = deepcopy(s.meta(entidad))
    assert datos["position"] == pytest.approx(prevista["position"])
    assert datos["rotation"] == pytest.approx(prevista["rotation"])
    assert s.history.depth == profundidad + 1 and not t.terminada
    assert t.preview_segments(spec.point(4, 2))
    s.history.undo()
    assert not entidad.is_alive or entidad not in s.document.doc.modelspace()
    s.history.redo()
    assert s.meta(entidad) == datos


def test_no_cabe_no_inserta_y_no_clampa_posicion(plugin):
    s, t, api, guia, spec = preparar(plugin)
    t.por_cara = True
    t.guia_pared = guia
    punto = spec.point(0.1, 2)
    antes = modulo(plugin, "conversion_plan").fingerprint(s.document.doc)
    profundidad = s.history.depth
    with pytest.raises(ValueError, match="no cabe"):
        api.colocar(t.ctx, guia, t.valores, punto)
    assert not t.preview_segments(punto)
    t.on_point(punto)
    assert s.history.depth == profundidad
    assert modulo(plugin, "conversion_plan").fingerprint(s.document.doc) == antes


@pytest.mark.parametrize("distancia", [-0.1, math.inf, math.nan])
def test_separacion_invalida_se_rechaza(plugin, distancia):
    _s, t, api, guia, spec = preparar(plugin)
    with pytest.raises(ValueError, match="separación"):
        api.colocar(t.ctx, guia, t.valores, spec.point(3, 2), distancia)


def test_otro_documento_o_revision_no_reutiliza_cara(plugin):
    s, t, api, guia, spec = preparar(plugin)
    otro, t2, *_ = preparar(plugin)
    with pytest.raises(ValueError, match="referencia"):
        api.colocar(t2.ctx, guia, t.valores, (3, 2))
    s.history.execute(
        modulo(plugin, "levels").StoreCatalog(modulo(plugin, "levels").load(s.document.doc))
    )
    with pytest.raises(ValueError, match="referencia"):
        api.colocar(t.ctx, guia, t.valores, spec.point(3, 2))


def test_montaje_y_planta_se_guardan_en_contrato_y_dxf(plugin, tmp_path):
    from core.document import Document

    s, t, api, guia, spec = preparar(plugin)
    t.on_option("planta alta")
    t.on_option("montaje .6")
    datos = api.colocar(t.ctx, guia, t.valores, spec.point(3, 2))
    entidad = modulo(plugin, "muebles").insertar(t.ctx, datos["position"], datos).entity
    registro = s.meta(entidad)
    assert registro["level_id"] == "alta" and registro["base"] == pytest.approx(3.6)
    contrato = modulo(plugin, "exchange").build(s.document.doc)
    ruta = tmp_path / "mueble_cara.dxf"
    s.document.save_as(ruta)
    assert modulo(plugin, "exchange").build(Document.load(ruta).doc) == contrato


def test_texto_cara_libre_no_abre_ficha_y_no_edita_pared(plugin, monkeypatch):
    s, t, _api, _guia, spec = preparar(plugin)
    t.on_option("cara")
    assert t.por_cara
    t.on_point(spec.point(3, spec.hi))
    assert t.guia_pared
    t.on_option("giro 30")
    assert t.valores["rotation"] == 0
    t.on_option("libre")
    assert not t.por_cara and t.guia_pared is None
    t.on_option("giro 30")
    assert t.valores["rotation"] == 30


def test_otra_pared_a_misma_altura_rechaza_intrusion(plugin):
    s, t, api, _guia, spec = preparar(plugin)
    muro = s.tool("MURO")
    muro.on_point((2.8, 0.4))
    muro.on_point((3.2, 0.4))
    muro.on_enter()
    guia = api.designar(t.ctx, cara(s, spec))
    with pytest.raises(ValueError, match="invade"):
        api.colocar(t.ctx, guia, t.valores, spec.point(3.3, 2))


def test_muro_bloqueado_puede_ser_referencia_sin_modificarse(plugin):
    s, t, api, guia, spec = preparar(plugin)
    entidad = guia["entidad"]
    s.document.doc.layers.get(entidad.dxf.layer).lock()
    nueva = api.designar(t.ctx, entidad)
    assert api.colocar(t.ctx, nueva, t.valores, spec.point(3, 2))
    assert s.document.doc.layers.get(entidad.dxf.layer).is_locked()


@pytest.mark.parametrize("lado", ["lo", "hi"])
def test_reflejo_conserva_trasera_sin_perder_el_reflejo(plugin, lado):
    _s, t, api, guia, spec = preparar(plugin, lado)
    t.valores["mirrored"] = True
    datos = api.colocar(t.ctx, guia, t.valores, spec.point(3, 2))
    assert datos["mirrored"]
    huella = modulo(plugin, "muebles").puntos_planta(
        datos, modulo(plugin, "muebles_catalogo").contorno(datos)
    )
    laterales = [spec.local(p)[1] for p in huella]
    assert (min(laterales) if lado == "hi" else max(laterales)) == pytest.approx(
        getattr(spec, lado)
    )


def test_cara_interrumpida_por_puerta_no_se_usa_como_tramo_completo(plugin):
    s, t, api, _guia, spec = preparar(plugin)
    arch = modulo(plugin, "architectural_v10")
    (muro,) = s.walls().values()
    cambio = arch.create_opening(muro, 2, 1, 0, 2.1, kind="door")
    modulo(plugin, "transactions").apply_architectural_change(t.ctx, cambio, kind="opening")
    guia = api.designar(t.ctx, cara(s, spec))
    with pytest.raises(ValueError, match="no cabe"):
        api.colocar(t.ctx, guia, t.valores, spec.point(2.2, 2))


def test_eje_y_testa_no_son_caras_de_apoyo(plugin):
    s, t, api, _guia, spec = preparar(plugin)
    (muro,) = s.walls().values()
    with pytest.raises(ValueError, match="cara"):
        api.designar(t.ctx, muro)
    testa = s.document.doc.modelspace().add_line(spec.point(0, spec.lo), spec.point(0, spec.hi))
    modulo(plugin, "architectural")._xdata(
        s.document.doc.modelspace(),
        testa,
        {"kind": "junction_edge", "wall_ids": [s.meta(muro)["id"]]},
    )
    with pytest.raises(ValueError, match="testa"):
        api.designar(t.ctx, testa)


def test_pared_en_otra_franja_no_impide_mueble(plugin):
    s, t, api, _guia, spec = preparar(plugin)
    muro = s.tool("MURO")
    muro.base = 4
    muro.on_point((2.8, 0.4))
    muro.on_point((3.2, 0.4))
    muro.on_enter()
    guia = api.designar(t.ctx, cara(s, spec))
    assert api.colocar(t.ctx, guia, t.valores, spec.point(3.3, 2))
