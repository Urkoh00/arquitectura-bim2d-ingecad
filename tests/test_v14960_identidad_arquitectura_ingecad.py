# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la clave de datos en IngeTrazo y las carpetas del usuario llevan la identidad del plugin (1.49.60).
import ast
from pathlib import Path

from arquitectura_ingecad import carpetas_usuario as C
from arquitectura_ingecad.identidad_plugin import IDENTIFICADOR

RAIZ = Path(__file__).resolve().parents[1]


def _literales(carpeta):
    for fichero in sorted(carpeta.glob("*.py")):
        for nodo in ast.walk(ast.parse(fichero.read_text(encoding="utf-8"))):
            if isinstance(nodo, ast.Constant) and nodo.value == "arquitectura":
                yield f"{fichero.name}:{nodo.lineno}"


def test_la_extension_de_ingetrazo_guarda_sus_datos_con_la_identidad_del_plugin():
    texto = (RAIZ / "arquitectura_ingetrazo" / "arquitectura_bim.py").read_text(encoding="utf-8")
    assert f'DATA_KEY = "{IDENTIFICADOR}"' in texto
    assert list(_literales(RAIZ / "arquitectura_ingetrazo")) == []
    assert list(_literales(RAIZ / "scripts")) == []          # los verificadores leen la misma clave
    # En el núcleo solo quedan el nombre propuesto del fichero exportado y el de la carpeta antigua.
    assert {s.split(":")[0] for s in _literales(RAIZ / "arquitectura_ingecad")} == {"bim_export.py", "carpetas_usuario.py"}


def test_las_carpetas_del_usuario_se_trasladan_una_vez(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.delenv("APPDATA", raising=False)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    vieja = tmp_path / "config" / "IngeCAD" / "arquitectura"
    vieja.mkdir(parents=True)
    (vieja / "biblioteca_termica.json").write_text("{}", encoding="utf-8")
    nueva = C.configuracion()
    assert nueva == tmp_path / "config" / "IngeCAD" / "arquitectura_ingecad"
    assert (nueva / "biblioteca_termica.json").read_text(encoding="utf-8") == "{}" and not vieja.exists()
    # Si ya existe la nueva, la antigua no se toca.
    vieja.mkdir()
    assert C.configuracion() == nueva and vieja.exists()
    assert C.cache() == tmp_path / ".cache" / "arquitectura_ingecad"


def test_bibliotecas_y_catalogos_usan_la_carpeta_nueva(tmp_path, monkeypatch):
    from arquitectura_ingecad import biblioteca_termica, catalogo_constructivo, muebles_miniaturas, tipologias

    for variable in ("ARQ_BIBLIOTECA_TERMICA", "ARQ_CATALOGO_CONSTRUCTIVO", "ARQ_BIBLIOTECA_TIPOLOGIAS", "APPDATA"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.delenv("ARQ_MINIATURAS_CACHE", raising=False)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    carpeta = tmp_path / "IngeCAD" / IDENTIFICADOR
    assert biblioteca_termica.ruta_usuario() == carpeta / "biblioteca_termica.json"
    assert catalogo_constructivo.ruta_usuario() == carpeta / "catalogo_constructivo.json"
    assert tipologias.ruta_biblioteca() == carpeta / "tipologias.json"
    assert muebles_miniaturas._directorio_cache() == tmp_path / ".cache" / IDENTIFICADOR / "miniaturas"
