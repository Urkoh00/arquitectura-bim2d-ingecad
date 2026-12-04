# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: una pendiente no tabulada repite el campo sin perder los demás valores.
from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo

SPEC = cargar_perfil()


def test_pendiente_corregible_repite_su_campo_y_conserva_los_otros_valores():
    sesion = Sesion(SPEC)
    herramienta = sesion.herramienta("-PLUVIALCUBIERTA")
    campos = modulo("linea_campos")
    aceptados = []
    valores = {
        "preset": "manual",
        "intensity": 123,
        "slope_pct": 1.0,
        "ultimo": "conservado",
    }
    herramienta.preguntar(
        [
            campos.Campo("slope_pct", "Pendiente", "real"),
            campos.Campo("ultimo", "Nombre"),
        ],
        valores,
        lambda v: aceptados.append(v),
        modulo("cubiertas_pluviales_tools").cambiar,
    )
    herramienta.on_option("0,1")
    assert herramienta._campos_texto is not None
    assert herramienta._indice_texto == 0
    assert herramienta._valores_texto == valores
    assert "<fin>" not in sesion.salida
    herramienta.on_option("2")
    herramienta.on_enter()
    assert aceptados == [{**valores, "slope_pct": 2.0}]


