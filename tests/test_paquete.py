# SPDX-License-Identifier: GPL-3.0-or-later
"""El ZIP de cada versión lleva la guía del código con su versión y el código
compartido con IngeTrazo recién copiado de su fuente (v1.29)."""
import hashlib
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parents[1]


def test_zip_lleva_la_guia_con_su_version_y_el_codigo_compartido(tmp_path):
    out = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "scripts" / "empaquetar.py")],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip().splitlines()[-1]
    version = re.search(r'_VERSION\s*=\s*"([^"]+)"',
                        (ROOT / "arquitectura_ingecad" / "__init__.py").read_text(encoding="utf-8")).group(1)
    with zipfile.ZipFile(out) as z:
        names = set(z.namelist())
        assert f"MANUAL_v{version}.md" in names       # el manual, con la versión en el nombre
        for name in (f"GUIA_DEL_CODIGO_v{version}.md", "docs/GUIA_DEL_CODIGO.md"):
            assert f"Versión de referencia: **{version}**" in z.read(name).decode("utf-8")
        manifest = json.loads(z.read("arquitectura_ingetrazo/arq_shared/MANIFEST.json"))
        assert "defensas.py" in manifest and "particiones_virtuales.py" in manifest
        for name, sha in manifest.items():
            data = z.read(f"arquitectura_ingetrazo/arq_shared/{name}")
            assert data == (ROOT / "arquitectura_ingecad" / name).read_bytes()
            assert hashlib.sha256(data).hexdigest() == sha
        assert "MANUAL.md" in names


def test_los_nombres_del_paquete_llevan_barra_tambien_en_windows():
    sys.path.insert(0, str(ROOT / "scripts"))
    from bundle_roundtrip import nombre_en_paquete

    base = PureWindowsPath(r"C:\obra\arquitectura_ingecad")
    assert nombre_en_paquete(base / "geom" / "__init__.py", base) == "geom/__init__.py"


def test_empaquetar_emite_dosier_de_fuentes_del_nucleo():
    """Cada empaquetado deja junto al ZIP un AUDITORIA_FUENTES_v<versión>.md con
    SOLO el código a auditar (arquitectura_ingecad/ e arquitectura_ingetrazo/), nunca las pruebas,
    para entregarlo a las IAs auditoras sin ZIP (v1.48.66)."""
    subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "scripts" / "empaquetar.py")],
                   capture_output=True, text=True, encoding="utf-8", check=True)
    version = re.search(r'_VERSION\s*=\s*"([^"]+)"',
                        (ROOT / "arquitectura_ingecad" / "__init__.py").read_text(encoding="utf-8")).group(1)
    dosier = ROOT / "dist" / f"AUDITORIA_FUENTES_v{version}.md"
    assert dosier.is_file(), "falta el dosier de fuentes"
    texto = dosier.read_text(encoding="utf-8")
    assert f"v{version}" in texto.splitlines()[0]
    assert "## `arquitectura_ingecad/wall_tools.py`" in texto       # núcleo incluido
    assert "## `arquitectura_ingetrazo/" in texto                    # extensión incluida
    assert "## `tests/" not in texto                        # nunca las pruebas
    assert "```python" in texto


def test_empaquetar_emite_zip_de_fuentes():
    """Cada empaquetado deja junto al dev un ARQBIM-CTEX_IngeCAD_fuentes_v<ver>.zip
    con el árbol de fuentes del repositorio (código, pruebas, scripts, docs), sin
    la extensión duplicada del dev, sin dist/ ni cachés. Es lo que se entrega a
    Codex para trabajar (v1.48.66)."""
    subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "scripts" / "empaquetar.py")],
                   capture_output=True, text=True, encoding="utf-8", check=True)
    version = re.search(r'_VERSION\s*=\s*"([^"]+)"',
                        (ROOT / "arquitectura_ingecad" / "__init__.py").read_text(encoding="utf-8")).group(1)
    fuentes = ROOT / "dist" / f"ARQBIM-CTEX_IngeCAD_fuentes_v{version}.zip"
    assert fuentes.is_file(), "falta el zip de fuentes"
    with zipfile.ZipFile(fuentes) as z:
        names = set(z.namelist())
    assert "arquitectura_ingecad/wall_tools.py" in names          # núcleo
    assert "arquitectura_ingetrazo/__init__.py" in names           # extensión (fuente única)
    assert "tests/test_paquete.py" in names               # pruebas
    assert "scripts/empaquetar.py" in names               # tooling
    assert not any(n.startswith("arquitectura_ingetrazo/arq_shared/") for n in names)   # sin la copia generada
    assert not any(n.startswith("dist/") for n in names)                     # sin artefactos
    assert not any("__pycache__" in n or n.endswith(".pyc") for n in names)  # sin cachés


def test_fuentes_no_incluyen_cache_de_ruff(tmp_path):
    """Una caché creada por el analizador no debe viajar en las fuentes entregadas."""
    import shutil

    aislado = tmp_path / 'fuentes'
    shutil.copytree(ROOT, aislado, ignore=shutil.ignore_patterns(
        '.git', 'dist', '__pycache__', '.pytest_cache', '.ruff_cache', 'arq_shared'))
    cache = aislado / '.ruff_cache' / 'prueba'
    cache.mkdir(parents=True)
    (cache / 'marcador').write_text('caché local, no es código', encoding='utf-8')
    subprocess.run([sys.executable, "-X", "utf8", str(aislado / 'scripts' / 'empaquetar.py')],
                   capture_output=True, text=True, encoding="utf-8", check=True)
    archivo, = (aislado / 'dist').glob('ARQBIM-CTEX_IngeCAD_fuentes_v*.zip')
    with zipfile.ZipFile(archivo) as paquete:
        assert not any('.ruff_cache' in Path(nombre).parts for nombre in paquete.namelist())
        assert 'scripts/empaquetar.py' in paquete.namelist()
