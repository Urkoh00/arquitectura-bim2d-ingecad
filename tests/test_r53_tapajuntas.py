# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el cerco y los tapajuntas usan el espesor y las caras efectivas del muro.
import pytest

from tests.aceptacion_planos2d import cargar_perfil, modulo


def caso(espesor, lado=1, cara="interior", retranqueo=0):
    cargar_perfil()
    muro = modulo("geom.junctions").Wall("muro", (4, 8), (9, 8), espesor)
    registro = modulo("openings").normalise(
        {
            "type": "door",
            "offset": 1,
            "width": 0.915,
            "height": 2.1,
            "sill": 0,
            "frame_width": 0.045,
            "frame_depth": 0.1,
            "face": cara,
            "side": lado,
            "tapajuntas_ancho": 0.07,
            "tapajuntas_espesor": 0.018,
            "tapajuntas_caras": "ambas",
            "setback": retranqueo,
        }
    )
    return muro, registro


@pytest.mark.parametrize("espesor", [0.15, 0.20])
@pytest.mark.parametrize("lado", [-1, 1])
def test_particion_hasta_veinte_cerco_completo_y_dos_caras(espesor, lado):
    muro, registro = caso(espesor, lado)
    aberturas = modulo("openings")
    assert aberturas.frame_band(muro, registro) == pytest.approx((muro.lo, muro.hi))
    piezas = aberturas.carpentry_parts(muro, registro, 0)
    assert len([p for p in piezas if p["role"] == "trim"]) == 6
    assert modulo("memoria_carpinteria").medir(muro, registro)["fondo_cerco"] == pytest.approx(
        espesor
    )
    assert modulo("memoria_carpinteria").definir(muro, registro)["tapajuntas_caras"] == "ambas"


@pytest.mark.parametrize("cara", ["interior", "exterior", "centrada"])
@pytest.mark.parametrize("lado", [-1, 1])
def test_muro_grueso_solo_tapajuntas_en_la_cara_enrasada(cara, lado):
    muro, registro = caso(0.30, lado, cara)
    aberturas = modulo("openings")
    fondo = aberturas.frame_band(muro, registro)
    assert min(abs(fondo[0] - muro.lo), abs(fondo[1] - muro.hi)) < 1e-9
    piezas = aberturas.carpentry_parts(muro, registro, 0)
    molduras = [p for p in piezas if p["role"] == "trim"]
    assert len(molduras) == 3
    for pieza in molduras:
        bajo, alto = pieza["box"][2:4]
        distancia = min(abs(bajo - fondo[1]), abs(alto - fondo[0]))
        assert distancia == pytest.approx(aberturas.PART_GAP)
    memoria = modulo("memoria_carpinteria").medir(muro, registro)
    assert memoria["plantillas"] == piezas
    cara_real = "interior" if cara == "centrada" else cara
    assert modulo("memoria_carpinteria").definir(muro, registro)["tapajuntas_caras"] == cara_real


def test_retranqueo_no_produce_un_tapajuntas_flotante():
    muro, registro = caso(0.30, cara="distancia", retranqueo=0.03)
    with pytest.raises(ValueError, match="enrasado"):
        modulo("openings").carpentry_parts(muro, registro, 0)
