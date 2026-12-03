# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la orden de CI selecciona el instalable aunque también exista el ZIP de fuentes.
import glob
import shlex
from pathlib import Path


def test_ci_pasa_un_solo_paquete_al_comprobador(tmp_path):
    raiz = Path(__file__).resolve().parents[1]
    flujo = (raiz / ".github/workflows/pruebas.yml").read_text()
    linea = next(
        l.strip()
        for l in flujo.splitlines()
        if "python scripts/comprobar_paquete.py " in l
    )
    patron = shlex.split(linea)[2]
    dist = tmp_path / "dist"
    dist.mkdir()
    instalable = dist / "Arquitectura_Ingecad_vprueba.zip"
    instalable.touch()
    (dist / "Arquitectura_Ingecad_fuentes_vprueba.zip").touch()
    argumentos = glob.glob(str(tmp_path / patron))
    assert argumentos == [str(instalable)], (
        "argparse exige un paquete, no ambos ZIP de dist"
    )
