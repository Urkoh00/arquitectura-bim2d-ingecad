# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: un error a mitad de escritura no destruye el fichero anterior.
import pytest

from arquitectura_ingecad.escritura import abrir_atomico


def test_error_conserva_el_fichero_anterior(tmp_path):
    ruta = tmp_path / "medicion.csv"
    ruta.write_text("contenido;anterior\n", encoding="utf-8-sig")

    with pytest.raises(ValueError):
        with abrir_atomico(ruta) as f:
            f.write("a medias")
            raise ValueError("fallo de medición")

    # El CSV anterior sobrevive intacto y no queda ningún temporal.
    assert ruta.read_text(encoding="utf-8-sig") == "contenido;anterior\n"
    assert not (tmp_path / "medicion.csv.tmp").exists()


def test_exito_sustituye_el_destino(tmp_path):
    ruta = tmp_path / "medicion.csv"
    ruta.write_text("viejo\n", encoding="utf-8-sig")

    with abrir_atomico(ruta) as f:
        f.write("nuevo;ok\n")

    assert ruta.read_text(encoding="utf-8-sig") == "nuevo;ok\n"
    assert not (tmp_path / "medicion.csv.tmp").exists()
