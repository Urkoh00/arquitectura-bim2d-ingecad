# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: se retiran los vehículos y se conserva el aparcabicicletas con su identidad.
import pytest

from tests.aceptacion_planos2d import cargar_perfil, modulo


@pytest.mark.parametrize("tipo", ["coche", "coche_compacto", "moto", "bicicleta"])
def test_vehiculo_retirado_no_esta_en_catalogo_ni_en_solo_dos_dimensiones(tipo):
    cargar_perfil()
    catalogo = modulo("muebles_catalogo")
    assert tipo not in {fila[0] for fila in catalogo.CATALOGO}
    assert tipo not in modulo("muebles_tipos").SOLO_2D
    with pytest.raises(ValueError):
        catalogo.definicion(tipo)


def test_aparcabicicletas_conserva_su_tipo_y_su_dibujo():
    cargar_perfil()
    catalogo = modulo("muebles_catalogo")
    datos = catalogo.definicion("aparcabicis")
    assert datos["name"] == "Aparcabicicletas"
    assert catalogo.simbolo(datos)
    assert all(fila[0] in catalogo.tipos() for fila in catalogo.CATALOGO)
