# SPDX-License-Identifier: GPL-3.0-or-later
"""Crea dist/ARQBIM-CTEX_IngeCAD_<version>.zip listo para instalar en IngeCAD.

Uso:  python scripts/empaquetar.py
"""
import contextlib
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
version = re.search(r'_VERSION\s*=\s*"([^"]+)"', (ROOT / "arquitectura_ingecad" / "__init__.py").read_text(encoding="utf-8")).group(1)
out = ROOT / "dist" / f"ARQBIM-CTEX_IngeCAD_v{version}.zip"
out.parent.mkdir(exist_ok=True)
sys.path.insert(0, str(ROOT / "scripts"))
from bundle_roundtrip import bundle  # noqa: E402

GUIDE = ROOT / "docs" / "GUIA_DEL_CODIGO.md"


@contextlib.contextmanager
def publicar(destino):
    """Escribe en un temporal propio del proceso y lo sustituye de una vez:
    dos empaquetados simultáneos (pruebas en paralelo) nunca dejan a medias
    un fichero que otro esté leyendo."""
    temporal = destino.with_name(f"{destino.name}.{os.getpid()}.tmp")
    try:
        yield temporal
        os.replace(temporal, destino)
    finally:
        temporal.unlink(missing_ok=True)


def guide_text():
    """La guía del código con la versión de este paquete."""
    text = GUIDE.read_text(encoding="utf-8")
    text, n = re.subn(r"Versión de referencia: \*\*[^*]+\*\*", f"Versión de referencia: **{version}**", text, count=1)
    if not n:
        raise SystemExit("La guía del código no tiene la línea «Versión de referencia»")
    return text


with publicar(out) as temporal, zipfile.ZipFile(temporal, "w", zipfile.ZIP_DEFLATED) as z, \
        tempfile.TemporaryDirectory() as tmp:
    # El instalable tiene UNA carpeta por anfitrión, con el mismo nombre que en
    # las fuentes (v1.49.08): el cargador de IngeCAD exige id == carpeta, y el
    # id del PluginSpec ya es «arquitectura_ingecad». Se copian tal cual.
    for carpeta in ("arquitectura_ingecad", "arquitectura_ingetrazo", "docs"):
        for f in sorted((ROOT / carpeta).rglob("*")):
            if (f.is_file() and "__pycache__" not in f.parts
                    and "arq_shared" not in f.parts and f != GUIDE
                    and not (carpeta == "docs" and f.match("MANUAL_v*.*"))):  # manuales antiguos
                z.write(f, Path(carpeta) / f.relative_to(ROOT / carpeta))
    shared = Path(tmp) / "arq_shared"
    bundle(shared)
    for f in sorted(shared.rglob("*")):
        if f.is_file():
            z.write(f, Path("arquitectura_ingetrazo/arq_shared") / f.relative_to(shared))
    z.writestr("INSTALAR.md", f"""# Arquitectura {version} — instalación

- IngeCAD: copie solo `arquitectura_ingecad/` en su carpeta de complementos.
- IngeTrazo: copie solo `arquitectura_ingetrazo/` en su carpeta de extensiones.
- Cierre los programas antes de sustituir la versión. Retire las copias anteriores
  del mismo plugin (`arquitectura_ingecad/` y `arquitectura_ingetrazo/`, o las muy
  antiguas `arquitectura/` e `ingetrazo_ext/`), para evitar cargarlo dos veces.
  No borre dibujos ni bibliotecas personales.
- El identificador instalable es `arquitectura_ingecad`, como exige el cargador.
- El ZIP de fuentes usa las mismas carpetas (más pruebas y scripts) para
  desarrollar; no es otra instalación necesaria.
""")
    # la guía del código, con la versión de este paquete, en docs/ y en la raíz
    z.writestr("docs/GUIA_DEL_CODIGO.md", guide_text())
    z.writestr(f"GUIA_DEL_CODIGO_v{version}.md", guide_text())
    for f in ("LICENSE", "README.md", "CHANGELOG.md", "pytest.ini", "requirements-dev.txt",
              ".coveragerc", ".github/workflows/pruebas.yml"):
        if (ROOT / f).is_file():
            z.write(ROOT / f, f)
    z.write(ROOT / "docs" / "MANUAL.md", "MANUAL.md")        # the user manual of this version
    z.write(ROOT / "docs" / "MANUAL.md", f"MANUAL_v{version}.md")   # y con la versión en el nombre
    z.write(ROOT / "docs" / "GUIA_RAPIDA.md", "GUIA_RAPIDA.md")


def documentos_citados(ficheros):
    """Los docs/*.md que nombra el código y existen en el repositorio, sin repetir."""
    nombres = set()
    for p in ficheros:
        nombres.update(re.findall(r"docs/([A-Za-z0-9_.-]+\.md)", p.read_text(encoding="utf-8")))
    return sorted(ROOT / "docs" / n for n in nombres if (ROOT / "docs" / n).is_file())


def dosier_fuentes():
    """Un solo .md con SOLO el código a auditar (arquitectura_ingecad/ e arquitectura_ingetrazo/),
    sin las pruebas y sin la extensión duplicada del ZIP, para entregarlo a las
    IAs auditoras que no aceptan ZIP, sin pasar por conversores externos."""
    ficheros = []
    for carpeta in ("arquitectura_ingecad", "arquitectura_ingetrazo"):
        ficheros += sorted((p for p in (ROOT / carpeta).rglob("*.py") if "arq_shared" not in p.parts),
                           key=lambda p: str(p))
    documentos = documentos_citados(ficheros)
    lineas = [
        f"# ARQBIM-CTEX_IngeCAD v{version} — Fuentes del núcleo para auditoría\n",
        "Contiene **solo el código a auditar**: `arquitectura_ingecad/` (núcleo) e "
        "`arquitectura_ingetrazo/` (extensión de IngeTrazo). No es el ZIP instalable "
        "ni incluye las pruebas. "
        "Cada fichero "
        "va con su ruta como cabecera y su contenido en un bloque de código.\n",
        "`arquitectura_ingetrazo/arq_shared/` no se incluye: es una copia de módulos del "
        "núcleo que escribe `scripts/bundle_roundtrip.py` al empaquetar, con su "
        "`MANIFEST.json` de huellas.\n",
        f"**{len(ficheros)} ficheros .py**, más un anejo con los **{len(documentos)} documentos "
        "`docs/*.md` que cita el código**. Índice:\n",
    ]
    for p in ficheros:
        lineas.append(f"- `{p.relative_to(ROOT).as_posix()}`")
    for p in documentos:
        lineas.append(f"- `{p.relative_to(ROOT).as_posix()}` (anejo)")
    lineas.append("\n---\n")
    for p in ficheros:
        lineas.append(f"\n## `{p.relative_to(ROOT).as_posix()}`\n")
        lineas.append("```python")
        lineas.append(p.read_text(encoding="utf-8").rstrip("\n"))
        lineas.append("```")
    lineas.append("\n---\n\n# Anejo — documentos citados por el código\n")
    for p in documentos:
        lineas.append(f"\n## `{p.relative_to(ROOT).as_posix()}`\n")
        lineas.append("````markdown")
        lineas.append(p.read_text(encoding="utf-8").rstrip("\n"))
        lineas.append("````")
    destino = ROOT / "dist" / f"AUDITORIA_FUENTES_v{version}.md"
    with publicar(destino) as temporal:
        temporal.write_text("\n".join(lineas), encoding="utf-8")
    return destino


def fuentes_zip():
    """El árbol de fuentes del repositorio (código, pruebas, scripts, docs) en un
    ZIP, sin la copia generada arq_shared/, sin dist/ ni cachés. Es lo que se
    entrega a Codex para trabajar: la misma disposición que el repositorio, con la
    extensión de IngeTrazo en su única copia (`arquitectura_ingetrazo/`)."""
    destino = ROOT / "dist" / f"ARQBIM-CTEX_IngeCAD_fuentes_v{version}.zip"
    excluir = {".git", "dist", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
    with publicar(destino) as temporal, zipfile.ZipFile(temporal, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(ROOT.rglob("*")):
            rel = f.relative_to(ROOT)
            if any(parte in excluir for parte in rel.parts) or rel.parts[:2] == ("arquitectura_ingetrazo", "arq_shared"):
                continue
            if f.is_file() and f.suffix not in (".pyc",) and not rel.name.endswith(".egg-info"):
                z.write(f, rel.as_posix())
    return destino


dosier_fuentes()
fuentes_zip()
print(out)
