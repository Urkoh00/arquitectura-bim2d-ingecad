# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la normalización real retira datos exclusivos cuando deja de ser un armario.
from copy import deepcopy

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo

plugin = integracion.plugin


def test_normalizar_puerta_retira_datos_exclusivos_del_armario(plugin):
    datos = {
        "type": "door",
        "width": 0.9,
        "height": 2.1,
        "sill": 0,
        "cabinet": False,
        "cabinet_mode": "tabique",
        "maletero": True,
        "altura_puertas": 2.1,
        "altura_division": 2.1,
        "tamano_hoja": 0.4,
        "forzar_par": True,
    }
    antes = deepcopy(datos)
    resultado = modulo(plugin, "openings").normalise(datos)
    assert datos == antes
    assert (
        not {
            "cabinet_mode",
            "maletero",
            "altura_puertas",
            "altura_division",
            "tamano_hoja",
            "forzar_par",
        }
        & resultado.keys()
    )
    assert resultado["type"] == "door" and resultado["width"] == 0.9


def test_frente_interno_conserva_maletero_sin_reactivar_el_armario(plugin):
    datos = {
        "type": "door",
        "width": 0.9,
        "height": 3.0,
        "sill": 0,
        "cabinet": False,
        "_cabinet_front": True,
        "maletero": True,
        "altura_division": 2.1,
        "cabinet_mode": "tabique",
    }
    resultado = modulo(plugin, "openings").normalise(datos)
    assert resultado["maletero"] and resultado["altura_division"] == 2.1
    assert resultado["cabinet"] is False and resultado["_cabinet_front"] is True
