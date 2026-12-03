# SPDX-License-Identifier: GPL-3.0-or-later
"""Crea dist/Arquitectura_Ingecad_<version>.zip listo para instalar en IngeCAD.

Uso:  python scripts/empaquetar.py
"""
import re
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
version = re.search(r'_VERSION\s*=\s*"([^"]+)"', (ROOT / "arquitectura" / "__init__.py").read_text(encoding="utf-8")).group(1)
out = ROOT / "dist" / f"Arquitectura_Ingecad_v{version}.zip"
out.parent.mkdir(exist_ok=True)
sys.path.insert(0, str(ROOT / "scripts"))
from bundle_roundtrip import bundle  # noqa: E402

GUIDE = ROOT / "docs" / "GUIA_DEL_CODIGO.md"


def guide_text():
    """La guía del código con la versión de este paquete."""
    text = GUIDE.read_text(encoding="utf-8")
    text, n = re.subn(r"Versión de referencia: \*\*[^*]+\*\*", f"Versión de referencia: **{version}**", text, count=1)
    if not n:
        raise SystemExit("La guía del código no tiene la línea «Versión de referencia»")
    return text


with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z, tempfile.TemporaryDirectory() as tmp:
    # the plugin, the IngeTrazo extension and, so whoever installs from the
    # ZIP can reproduce the checks, the tests, this script and the docs
    for base in ("arquitectura", "ingetrazo_ext", "tests", "scripts", "docs"):
        for f in sorted((ROOT / base).rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts and "arq_shared" not in f.parts \
                    and f != GUIDE:
                z.write(f, f.relative_to(ROOT))
    # el código compartido con la extensión, copiado ahora de su fuente
    shared = Path(tmp) / "arq_shared"
    bundle(shared)
    for f in sorted(shared.rglob("*")):
        if f.is_file():
            z.write(f, Path("ingetrazo_ext") / "arq_shared" / f.relative_to(shared))
    # carpeta lista para instalar en IngeTrazo: UNA sola carpeta-paquete
    # (`arquitectura_ingetrazo/`) con los módulos de la extensión y `arq_shared/`
    # anidado dentro. El usuario la copia tal cual en la carpeta de plugins de
    # IngeTrazo, igual que copia `arquitectura/` en IngeCAD. Es una copia de la
    # misma fuente generada en esta misma ejecución, sin posibilidad de deriva.
    INSTALABLE = Path("arquitectura_ingetrazo")
    for f in sorted((ROOT / "ingetrazo_ext").glob("*")):
        if f.is_file() and f.suffix == ".py":          # módulos sueltos de la extensión
            z.write(f, INSTALABLE / f.name)
    for f in sorted(shared.rglob("*")):
        if f.is_file():
            z.write(f, INSTALABLE / "arq_shared" / f.relative_to(shared))
    # la guía del código, con la versión de este paquete, en docs/ y en la raíz
    z.writestr("docs/GUIA_DEL_CODIGO.md", guide_text())
    z.writestr(f"GUIA_DEL_CODIGO_v{version}.md", guide_text())
    for f in ("LICENSE", "README.md", "CHANGELOG.md", "pytest.ini", "requirements-dev.txt",
              ".coveragerc", ".github/workflows/pruebas.yml"):
        if (ROOT / f).is_file():
            z.write(ROOT / f, f)
    z.write(ROOT / "docs" / "MANUAL.md", "MANUAL.md")        # the user manual of this version
    z.write(ROOT / "docs" / "MANUAL.md", f"MANUAL_v{version}.md")   # y con la versión en el nombre


def dosier_fuentes():
    """Un solo .md con SOLO el código a auditar (arquitectura/ e ingetrazo_ext/),
    sin las pruebas y sin la extensión duplicada del ZIP, para entregarlo a las
    IAs auditoras que no aceptan ZIP, sin pasar por conversores externos."""
    ficheros = []
    for carpeta in ("arquitectura", "ingetrazo_ext"):
        ficheros += sorted((ROOT / carpeta).rglob("*.py"), key=lambda p: str(p))
    lineas = [
        f"# Arquitectura_Ingecad v{version} — Fuentes del núcleo para auditoría\n",
        "Contiene **solo el código a auditar**: `arquitectura/` (núcleo) e "
        "`ingetrazo_ext/` (extensión de IngeTrazo). No es el ZIP instalable (que "
        "duplica la extensión ya ensamblada) ni incluye las pruebas. Cada fichero "
        "va con su ruta como cabecera y su contenido en un bloque de código.\n",
        f"**{len(ficheros)} ficheros .py.** Índice:\n",
    ]
    for p in ficheros:
        lineas.append(f"- `{p.relative_to(ROOT).as_posix()}`")
    lineas.append("\n---\n")
    for p in ficheros:
        lineas.append(f"\n## `{p.relative_to(ROOT).as_posix()}`\n")
        lineas.append("```python")
        lineas.append(p.read_text(encoding="utf-8").rstrip("\n"))
        lineas.append("```")
    destino = ROOT / "dist" / f"AUDITORIA_FUENTES_v{version}.md"
    destino.write_text("\n".join(lineas), encoding="utf-8")
    return destino


def fuentes_zip():
    """El árbol de fuentes del repositorio (código, pruebas, scripts, docs) en un
    ZIP, sin la extensión ya ensamblada del dev, sin dist/ ni cachés. Es lo que se
    entrega a Codex para trabajar: la misma disposición que el repositorio, con la
    extensión de IngeTrazo en su única copia (`ingetrazo_ext/`)."""
    destino = ROOT / "dist" / f"Arquitectura_Ingecad_fuentes_v{version}.zip"
    excluir = {".git", "dist", "__pycache__", ".pytest_cache", ".mypy_cache"}
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(ROOT.rglob("*")):
            rel = f.relative_to(ROOT)
            if any(parte in excluir for parte in rel.parts):
                continue
            if f.is_file() and f.suffix not in (".pyc",) and not rel.name.endswith(".egg-info"):
                z.write(f, rel.as_posix())
    return destino


dosier_fuentes()
fuentes_zip()
print(out)
