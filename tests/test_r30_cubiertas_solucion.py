# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: contrasta el frente reutilizado y los paños manuales con los ocho oráculos B0.
import math
from copy import deepcopy

import pytest

from arquitectura_ingecad import cubiertas as C
from tests.test_r28b_b0_cubiertas import cargar, comprobador


@pytest.mark.parametrize("numero", [1, 2, 3, 4, 5, 6, 7])
def test_esqueleto_reproduce_cobertura_cotas_y_mediciones_b0(numero):
    caso = cargar(numero)
    modelo = caso["model"]
    modelo["mode"] = "automatic"
    modelo["solution"] = None
    antes = deepcopy(modelo)
    resuelto = C.resolver(modelo)
    obtenido = comprobador.validar(resuelto)
    cantidades = C.medir(resuelto)
    assert modelo == antes
    assert resuelto["solution"]["algorithm"] == C.ALGORITMO
    assert cantidades["area_planta"] == pytest.approx(
        {1: 48.0, 2: 48.0, 3: 20.0, 4: 84.0, 5: 63.0, 6: 48.0, 7: 48.0}[numero], abs=1e-7
    )
    assert cantidades["volumen_bajo_cota_cero_local"] == pytest.approx(
        caso["expected"]["volume_below_local_zero"], abs=1e-7
    )
    for campo in ("area_soporte", "area_planta", "area_faldones", "volumen_bajo_cota_cero_local"):
        assert cantidades[campo] == pytest.approx(obtenido[campo], abs=1e-7)
    for x, y, z in caso["expected"].get("events", []):
        assert any(
            math.dist([*p, C.cota(f["plane"], p)], [x, y, z]) <= 1e-7
            for f in resuelto["solution"]["facets"]
            for p in f["outer"]
        )


def test_ids_de_panos_sobreviven_a_cambiar_pendiente_y_reordenar_lados():
    modelo = cargar(1)["model"]
    modelo["mode"] = "automatic"
    modelo = C.resolver(modelo)
    antes = {frozenset(f["source_edge_ids"]): f["id"] for f in modelo["solution"]["facets"]}
    for lado in modelo["edges"]:
        lado["slope"] = 0.6
    modelo["edges"].reverse()
    assert C.huella_entrada(modelo) != modelo["solution"]["input_fingerprint"]
    with pytest.raises(ValueError, match="desactualizada"):
        C.medir(modelo)
    actualizado = C.resolver(modelo)
    assert {
        frozenset(f["source_edge_ids"]): f["id"] for f in actualizado["solution"]["facets"]
    } == antes
    assert C.medir(actualizado)["volumen_bajo_cota_cero_local"] == pytest.approx(32.4)


@pytest.mark.parametrize("numero,motivo", [(8, "tolerancia")])
def test_rechazos_automaticos_con_motivo_y_sin_cambiar_fuente(numero, motivo):
    modelo = cargar(numero)["model"]
    modelo["mode"] = "automatic"
    antes = deepcopy(modelo)
    with pytest.raises(ValueError, match=motivo):
        C.resolver(modelo)
    assert modelo == antes


def test_colineal_dos_t_conserva_ambos_ids_y_volumen():
    modelo = cargar(8)["model"]
    modelo["outer"]["vertices"][-1]["xy"][1] = 6 - 2 * C.TOLERANCIA
    modelo["mode"] = "automatic"
    resultado = C.resolver(modelo)
    assert C.medir(resultado)["volumen_bajo_cota_cero_local"] == pytest.approx(27.0)
    assert comprobador.validar(resultado)["area_planta"] == pytest.approx(48.0)
    assert {l["id"] for l in modelo["edges"]} == {
        i for f in resultado["solution"]["facets"] for i in f["source_edge_ids"]
    }
    assert any(len(f["source_edge_ids"]) == 2 for f in resultado["solution"]["facets"])


@pytest.mark.parametrize("numero", [1, 3, 4, 6])
def test_panos_manuales_comparten_solucion_y_medicion(numero):
    modelo = cargar(numero)["model"]
    manuales = deepcopy(modelo["solution"]["facets"])
    modelo["solution"] = None
    resuelto = C.resolver(modelo, panos_manuales=manuales)
    assert resuelto["mode"] == "manual"
    assert resuelto["manual_facets"] == manuales
    assert comprobador.validar(resuelto)["volumen_bajo_cota_cero_local"] == pytest.approx(
        cargar(numero)["expected"]["volume_below_local_zero"]
    )
    antes = C.huella_entrada(resuelto)
    resuelto["manual_facets"][0]["plane"]["point"][2] += 0.01
    assert C.huella_entrada(resuelto) != antes
    with pytest.raises(ValueError, match="desactualizada"):
        C.medir(resuelto)


def test_vuelo_que_cierra_patio_se_rechaza_sin_repararlo():
    modelo = cargar(4)["model"]
    for lado in modelo["edges"]:
        lado["overhang"] = 2.1
    with pytest.raises(ValueError, match="colapsa|Patio|Contorno"):
        C.resolver(modelo, panos_manuales=modelo["solution"]["facets"])


def test_espesor_normal_no_es_el_volumen_bajo_los_planos():
    modelo = cargar(2)["model"]
    modelo["mode"] = "automatic"
    modelo["thickness"]["direction"] = "normal"
    resuelto = C.resolver(modelo)
    medicion = C.medir(resuelto)
    assert medicion["volumen_material"] == pytest.approx(0.2 * medicion["area_faldones"])
    assert medicion["volumen_bajo_cota_cero_local"] == pytest.approx(48.0)


@pytest.mark.parametrize("numero", [1, 2, 3, 4, 5, 6, 7])
@pytest.mark.parametrize("criterio", ["vertical", "normal"])
def test_solido_de_la_misma_solucion_cerrado_y_con_volumen_analitico(numero, criterio):
    from arquitectura_ingecad.geom.soldadura import Soldador
    from arquitectura_ingecad.geom.solids import face_volume
    from tests.test_soldadura_lejos_del_origen import _cerrado

    modelo = cargar(numero)["model"]
    modelo["thickness"]["direction"] = criterio
    if numero in (4, 6):
        resuelto = C.resolver(modelo, panos_manuales=modelo["solution"]["facets"])
    else:
        modelo["mode"] = "automatic"
        resuelto = C.resolver(modelo)
    resuelto["origin_xy"] = [700000.0, 4600000.0]
    resuelto = C.resolver(resuelto)
    caras, volumen = C.solido(resuelto, elevacion=3.0)
    caras_json = [{"outer": a, "holes": b} for a, b in caras]
    assert _cerrado(caras_json, Soldador)
    esperado = C.medir(resuelto)["volumen_material"]
    assert volumen == pytest.approx(esperado, abs=1e-7)
    assert face_volume(caras) == pytest.approx(esperado, abs=1e-7)
