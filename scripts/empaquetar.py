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
    # El instalable tiene UNA carpeta por anfitrión. Las rutas de desarrollo
    # solo viajan en el ZIP de fuentes; no se instala dos veces la extensión.
    destinos = {"arquitectura": "arquitectura_ingecad",
                "ingetrazo_ext": "arquitectura_ingetrazo", "docs": "docs"}
    # El cargador exige id == nombre de carpeta. El adaptador solo cambia ese
    # registro; la implementación original se conserva literalmente en _plugin.py.
    entrada = """# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: entrada instalable de Arquitectura para IngeCAD.
from core.plugins import PluginSpec
from ._plugin import _spec_kwargs, _VERSION

PLUGIN = PluginSpec(id="arquitectura_ingecad", name="Arquitectura", **_spec_kwargs())

def plugin_spec():
    return PLUGIN
"""
    z.writestr("arquitectura_ingecad/__init__.py", entrada)
    for origen, destino in destinos.items():
        for f in sorted((ROOT / origen).rglob("*")):
            if (f.is_file() and "__pycache__" not in f.parts
                    and "arq_shared" not in f.parts and f != GUIDE):
                relativa = f.relative_to(ROOT / origen)
                if origen == "arquitectura" and relativa.as_posix() == "__init__.py":
                    relativa = Path("_plugin.py")
                z.write(f, Path(destino) / relativa)
    shared = Path(tmp) / "arq_shared"
    bundle(shared)
    for f in sorted(shared.rglob("*")):
        if f.is_file():
            z.write(f, Path("arquitectura_ingetrazo/arq_shared") / f.relative_to(shared))
    z.writestr("INSTALAR.md", f"""# Arquitectura {version} — instalación

- IngeCAD: copie solo `arquitectura_ingecad/` en su carpeta de complementos.
- IngeTrazo: copie solo `arquitectura_ingetrazo/` en su carpeta de extensiones.
- Cierre los programas antes de sustituir la versión. Retire las copias anteriores
  del mismo plugin (`arquitectura/`, `ingetrazo_ext/` o el paquete ya instalado),
  para evitar cargarlo dos veces. No borre dibujos ni bibliotecas personales.
- El identificador instalable es `arquitectura_ingecad`, como exige el cargador.
- El ZIP de fuentes conserva `arquitectura/` e `ingetrazo_ext/` para desarrollar
  y reproducir las pruebas; sus carpetas no son otra instalación necesaria.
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
        "usa los nombres arquitectura_ingecad y arquitectura_ingetrazo) ni incluye las pruebas. "
        "Cada fichero "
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
