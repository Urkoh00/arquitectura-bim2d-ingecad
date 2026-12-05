# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: una memoria incoherente identifica la carpintería y no guarda marcas ni planos parciales.
from copy import deepcopy
import math

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_r28_marcas_dibujo import modelo
from tests.test_r28a_plano import generar

plugin = integracion.plugin


def caso(plugin, tipo, operacion):
    aberturas = modulo(plugin, "openings")
    muro = modulo(plugin, "geom.junctions").Wall("muro", (0, 0), (8, 0), 0.2, "eje")
    registro = aberturas.normalise({
        "id": "carpinteria-sintetica", "type": tipo, "operation": operacion,
        "offset": 1, "width": 1.2, "height": 2.1 if tipo == "door" else 1.2,
        "sill": 0 if tipo in ("door", "gap") else 0.9, "leaf": 1.14,
    })
    return muro, registro


def alterar(medidas, fallo):
    medidas = deepcopy(medidas)
    piezas = medidas["plantillas"]
    if fallo == "sin_manillas":
        medidas["plantillas"] = [p for p in piezas if p["role"] != "handle"]
    else:
        manilla = next(p for p in piezas if p["role"] == "handle")
        caja = list(manilla["box"])
        if fallo == "caja_corta":
            caja = caja[:5]
        elif fallo == "no_finita":
            caja[4] = float("nan")
        else:
            caja[5] = caja[4]
        manilla["box"] = caja
    return medidas


@pytest.mark.parametrize("tipo,operacion", [
    ("door", "SWINGING"), ("window", "SIDEHUNG"), ("window", "SLIDING"),
])
@pytest.mark.parametrize("fallo", ["sin_manillas", "caja_corta", "no_finita", "sin_altura"])
def test_manilla_incoherente_rechaza_con_identidad(plugin, monkeypatch, tipo, operacion, fallo):
    memoria = modulo(plugin, "memoria_carpinteria")
    muro, registro = caso(plugin, tipo, operacion)
    medidas = alterar(memoria.medir(muro, registro), fallo)
    monkeypatch.setattr(memoria, "medir", lambda *_: medidas)
    with pytest.raises(ValueError) as error:
        memoria.definir(muro, registro)
    assert registro["id"] in str(error.value)
    assert "manilla" in str(error.value).lower()


@pytest.mark.parametrize("tipo,operacion", [("gap", ""), ("window", "FIXED")])
def test_huecos_y_fijas_no_exigen_una_manilla_inexistente(plugin, tipo, operacion):
    muro, registro = caso(plugin, tipo, operacion)
    definicion = modulo(plugin, "memoria_carpinteria").definir(muro, registro)
    assert "handle_height" not in definicion
    assert "handle" not in definicion["materiales"]


@pytest.mark.parametrize("tipo,operacion", [("door", "SWINGING"), ("window", "SIDEHUNG")])
def test_caracteristicas_validas_de_las_manillas_se_conservan(plugin, tipo, operacion):
    muro, registro = caso(plugin, tipo, operacion)
    if tipo == "window":
        registro["handles"] = 2
    definicion = modulo(plugin, "memoria_carpinteria").definir(muro, registro)
    alturas = modulo(plugin, "openings").alturas_manillas(registro, 0)
    assert math.isfinite(definicion["handle_height"])
    assert definicion["handle_height"] == pytest.approx((min(alturas) + max(alturas)) / 2)
    assert definicion["handles"] == (2 if tipo == "window" else 1)


@pytest.mark.parametrize("actualizar", [False, True])
def test_error_no_crea_ni_altera_marcas_catalogo_o_plano(plugin, monkeypatch, actualizar):
    sesion, memoria_modelo, _ = modelo(plugin)
    if actualizar:
        generar(sesion, plugin)
    objetivo = [e for e in sesion.document.doc.modelspace()
                if (sesion.meta(e) or {}).get("kind") == "opening"][-1]
    identificador = sesion.meta(objetivo)["id"]
    memoria = modulo(plugin, "memoria_carpinteria")
    medir = memoria.medir

    def incompleta(muro, registro):
        medidas = medir(muro, registro)
        return alterar(medidas, "sin_manillas") if registro["id"] == identificador else medidas

    antes = modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc)
    catalogo = deepcopy(memoria_modelo.catalogo(sesion.document.doc)[1])
    profundidad = sesion.history.depth
    monkeypatch.setattr(memoria, "medir", incompleta)
    with pytest.raises(ValueError, match=identificador):
        if actualizar:
            modulo(plugin, "memoria_plano").actualizar(sesion.tool("MURO").ctx)
        else:
            memoria_modelo.preparar(sesion.document.doc)
    assert modulo(plugin, "conversion_plan").fingerprint(sesion.document.doc) == antes
    assert sesion.history.depth == profundidad
    assert memoria_modelo.catalogo(sesion.document.doc)[1] == catalogo
