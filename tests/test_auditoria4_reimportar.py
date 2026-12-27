# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: reimportar en IngeTrazo real tras cambiar colores, agrupar, mover o proponer cambios.
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from core.actions import TransformCommand

from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import exchange, wall_tools
from arquitectura_ingecad import particiones_virtuales as PV
from arquitectura_ingecad.geom import bands, spaces
from tests.escenario_auditoria4 import Sesion, giro_utm

CAPAS = [[.115, "Ladrillo"], [.06, "Aislante"], [.125, "Bloque"]]


def contrato(utm):
    """Vivienda con fachada por capas, puerta y ventana, y un salón partido por un límite virtual."""
    with Sesion() as s:
        muros = [s.muro(a, b, wall_category="fachada", layers=CAPAS, orden_capas="exterior-interior",
                        cara_exterior="auto")
                 for a, b in (((0, 0), (8, 0)), ((8, 0), (8, 5)), ((8, 5), (0, 5)), ((0, 5), (0, 0)))]
        s.aplicar(A.create_opening(muros[0], 1, 1, 0, 2.1, kind="door"), kind="opening")
        s.aplicar(A.create_opening(muros[1], 1, 1.2, 1, 1.2, kind="window"), kind="opening")
        s.aplicar(PV.create([(4, 0), (4, 5)]), kind=PV.KIND)
        for nombre, punto in (("Salón", (2, 2.5)), ("Comedor", (6, 2.5))):
            registros, pilares, _h, _a = exchange.read_model(s.d.doc)
            limites = PV.read(s.d.doc)
            sala, _ = spaces.space_at(bands.solve_records(registros, pilares, limites), punto,
                                      partitions=PV.segments_at(limites, 0.0))
            s.aplicar(wall_tools.create_space(punto, sala, name=nombre, number=1, height=2.5)[0], kind="space")
        if utm:
            s.h.execute(TransformCommand("T", s.entidades(), giro_utm(27.3)))
        return s.contrato()


@pytest.mark.parametrize("utm", [False, True], ids=["local", "utm"])
@pytest.mark.parametrize("modo", ["color", "agrupar", "mover", "igz_anterior", "propuesta", "virtual", "consultar"])
def test_entre_dos_importaciones(tmp_path, modo, utm):
    modelo = contrato(utm)
    assert modelo["virtual_partitions"]
    ruta = tmp_path / "origen.arqbim"
    ruta.write_text(json.dumps(modelo))
    entorno = dict(os.environ, XDG_CONFIG_HOME=str(tmp_path / "config"), XDG_CACHE_HOME=str(tmp_path / "cache"),
                   XDG_DATA_HOME=str(tmp_path / "datos"), INGETRAZO_AI_REGISTRY=str(tmp_path / "registro.json"),
                   QT_QPA_PLATFORM="offscreen")
    guion = Path(__file__).with_name("escenario_auditoria4_reimportar.py")
    proceso = subprocess.run([sys.executable, "-X", "utf8", "-I", str(guion), str(ruta), modo, str(tmp_path)], env=entorno,
                             check=False, capture_output=True, text=True, encoding="utf-8", timeout=180)
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
    assert "correcto " + modo in proceso.stdout
