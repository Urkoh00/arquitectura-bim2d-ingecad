# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el banco compara los mismos DXF, conserva identidades y mide sin modificar el modelo.
import hashlib

from scripts.medir_fase6 import ejecutar


def test_banco_reutiliza_el_dxf_y_compara_sus_cuatro_salidas(tmp_path):
    modelos = tmp_path / "modelos"
    primera = ejecutar([1], 1, modelos, tmp_path / "primera")
    ruta = modelos / "modelo_1.dxf"
    huella = hashlib.sha256(ruta.read_bytes()).hexdigest()
    segunda = ejecutar([1], 1, modelos, tmp_path / "segunda")
    assert hashlib.sha256(ruta.read_bytes()).hexdigest() == huella
    assert {fila["flujo"] for fila in primera} == {
        "amueblado",
        "bano",
        "regeneracion_y_deshacer",
        "vista",
    }
    for antes, despues in zip(primera, segunda):
        assert antes["sha256_modelo"] == despues["sha256_modelo"] == huella
        assert antes["sha256_salida"] == despues["sha256_salida"]
        assert antes["operaciones"] == despues["operaciones"]
        assert antes["recintos"] == despues["recintos"] == 2
