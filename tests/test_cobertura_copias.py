# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la cobertura incorpora el código que el cargador real importa desde sus copias.
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


def test_la_copia_del_plugin_cuenta_como_su_fuente(tmp_path):
    pytest.importorskip("coverage")
    raiz = Path(__file__).resolve().parents[1]
    copia = tmp_path / "plugin" / "arquitectura_ingecad" / "geom" / "soldadura.py"
    copia.parent.mkdir(parents=True)
    shutil.copyfile(raiz / "arquitectura_ingecad" / "geom" / "soldadura.py", copia)
    shutil.copyfile(raiz / "arquitectura_ingecad/geom/tolerancias.py", copia.with_name("tolerancias.py"))
    programa = """
import coverage
import importlib
import types
import sys
from pathlib import Path

carpeta, ruta, configuracion = map(Path, sys.argv[1:])
medicion = coverage.Coverage(config_file=str(configuracion),
                            data_file=str(carpeta / '.coverage'), data_suffix=True)
medicion.start()
paquete = types.ModuleType('geometria_de_ensayo')
paquete.__path__ = [str(ruta.parent)]
sys.modules['geometria_de_ensayo'] = paquete
modulo = importlib.import_module('geometria_de_ensayo.soldadura')
soldador = modulo.Soldador(1e-7)
assert soldador.indice((0, 0, 0)) == soldador.indice((1e-9, 0, 0))
medicion.stop()
medicion.save()
union = coverage.Coverage(config_file=str(configuracion), data_file=str(carpeta / '.coverage'))
union.combine(data_paths=[str(carpeta)])
union.save()
union.json_report(outfile=str(carpeta / 'resultado.json'))
"""
    proceso = subprocess.run(
        [sys.executable, "-X", "utf8", "-c", programa, str(tmp_path), str(copia), str(raiz / ".coveragerc")],
        cwd=raiz, capture_output=True, text=True, encoding="utf-8",
    )
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
    datos = json.loads((tmp_path / "resultado.json").read_text())
    # coverage informa con el separador del sistema; se compara el fichero, no la barra
    assert {Path(f).as_posix() for f in datos["files"]} == {"arquitectura_ingecad/geom/soldadura.py",
                                                              "arquitectura_ingecad/geom/tolerancias.py"}
    assert datos["totals"]["covered_lines"] > 0
