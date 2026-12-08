# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el aviso depende de una versión comprobada, sin ejecutar fuentes del modelador.
from types import SimpleNamespace

import pytest

from tests import test_ingecad_integration as anfitrion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = anfitrion.plugin


@pytest.mark.parametrize(
    "texto,moderna",
    [
        ("0.6.3.3", False),
        ("0.6.4", False),
        ("0.6.4.0", False),
        ("0.6.4.1", True),
        ("0.6.10", True),
        ("v0.6.4.1+build.9", True),
        ("0.6.4.1-rc.1", False),
        ("0.6.4.1.dev1", False),
        ("0.7.0-rc1", True),
    ],
)
def test_versiones_numericas_y_prepublicaciones(texto, moderna):
    from arquitectura_ingecad.version_ingetrazo import admite_cadena_actual, analizar

    version = analizar(texto)
    assert version is not None
    assert admite_cadena_actual(version) is moderna


@pytest.mark.parametrize("texto", [None, "", "desconocida", "0.6.4.1 basura", "0.6.4.1.2", 0.641])
def test_versiones_ambiguas_no_se_inventan(texto):
    from arquitectura_ingecad.version_ingetrazo import analizar

    assert analizar(texto) is None


def test_detectar_es_lectura_no_ejecucion_y_no_importa_ingecad(monkeypatch, tmp_path):
    from arquitectura_ingecad.version_ingetrazo import detectar

    origen = tmp_path / "modelador"
    (origen / "core").mkdir(parents=True)
    senal = tmp_path / "no_ejecutar"
    (origen / "core" / "version.py").write_text(
        f"from pathlib import Path\nPath({str(senal)!r}).touch()\n__version__ = '0.6.4.1'\n"
    )
    monkeypatch.setenv("INGETRAZO_SRC", str(origen))
    assert detectar().texto == "0.6.4.1"
    assert not senal.exists()
    monkeypatch.delenv("INGETRAZO_SRC")
    assert detectar() is None


@pytest.mark.parametrize(
    "contenido", ["__version__ = obtener()", "# sin versión", "esto no es Python !"]
)
def test_fuente_invalida_da_version_desconocida(monkeypatch, tmp_path, contenido):
    from arquitectura_ingecad.version_ingetrazo import detectar

    (tmp_path / "core").mkdir()
    (tmp_path / "core" / "version.py").write_text(contenido)
    monkeypatch.setenv("INGETRAZO_SRC", str(tmp_path))
    assert detectar() is None


@pytest.mark.parametrize(
    "version,esperado,ausente",
    [
        ("0.6.3.3", "una sola planta", "versión de IngeTrazo no determinada"),
        ("0.6.4.1", "por eje", "escribe una sola planta"),
        ("0.6.4.2", "por eje", "pendientes en 0.6.4.1"),
        (None, "versión de IngeTrazo no determinada", "escribe una sola planta"),
    ],
)
def test_exportar_usa_el_aviso_correcto_sin_cambiar_el_contrato(
    plugin, tmp_path, monkeypatch, version, esperado, ausente
):
    if version is None:
        monkeypatch.delenv("INGETRAZO_SRC", raising=False)
    else:
        origen = tmp_path / "fuentes"
        (origen / "core").mkdir(parents=True)
        (origen / "core" / "version.py").write_text(f"__version__ = {version!r}\n")
        monkeypatch.setenv("INGETRAZO_SRC", str(origen))
    sesion = Session(plugin)
    api = modulo(plugin, "architectural_v10")
    sesion.history.execute(api.create_wall((0, 0), (4, 0)))
    ctx = SimpleNamespace(
        document=sesion.document, echo=sesion.out.append, host=None, services=None
    )
    esperado_contrato = modulo(plugin, "exchange").build(sesion.document.doc)
    resultado = modulo(plugin, "bim_export").exportar_bim(ctx, str(tmp_path / "modelo.arqbim"))
    assert resultado is not None
    assert resultado["elements"] == esperado_contrato["elements"]
    salida = "\n".join(sesion.out)
    assert esperado in salida and ausente not in salida
    if version in ("0.6.4.1", "0.6.4.2"):
        assert "fronteras de espacio" in salida and "huecos" in salida
        assert "validador de capas" in salida and "IfcWall" in salida
