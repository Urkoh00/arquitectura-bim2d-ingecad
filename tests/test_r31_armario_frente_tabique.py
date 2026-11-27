# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: modo «Frente en tabique» de ARMARIOBIM (R31-B). Reparto de hojas:
#   el tamaño de hoja es un objetivo que fija el número; luego se reparten
#   iguales en el ancho libre, sin resto. Casos de B.3 del encargo.
import pytest

from arquitectura import cabinets as C


def test_llenado_del_tabique_sin_par():
    # frontal de 2,40 con hoja objetivo 0,40 -> 6 hojas de 0,40
    n, ancho = C.hojas_en_tabique(2.40, 0.40)
    assert n == 6 and ancho == pytest.approx(0.40)


def test_forzar_par_baja_al_par_inferior():
    # 2,00 / 0,40 = 5 (impar) -> 4 hojas; se reparten iguales -> 0,50
    n, ancho = C.hojas_en_tabique(2.00, 0.40, par=True)
    assert n == 4 and ancho == pytest.approx(0.50)


def test_sin_par_una_sola_hoja_vale():
    n, ancho = C.hojas_en_tabique(0.70, 0.40)
    assert n == 1 and ancho == pytest.approx(0.70)


def test_no_cabe_ni_una_hoja():
    assert C.hojas_en_tabique(0.30, 0.40) == (0, 0.0)


def test_par_necesita_al_menos_dos_hojas():
    # 0,70 / 0,40 = 1 -> par -> 0: no se dibuja
    assert C.hojas_en_tabique(0.70, 0.40, par=True) == (0, 0.0)


def test_entradas_invalidas():
    assert C.hojas_en_tabique(0.0, 0.40) == (0, 0.0)
    assert C.hojas_en_tabique(2.0, 0.0) == (0, 0.0)
