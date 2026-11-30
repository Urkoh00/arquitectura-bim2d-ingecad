# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: reproduce sin corregir la incoherencia previa del INSERT al exportar tras deshacer SIMETRÍA.
import json
import os
import sys

sys.path[:0] = [sys.argv[1], os.environ["INGECAD_SRC"]]
from core import actions, commands

from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo

spec = cargar_perfil()
for reactor in spec.reactors:
    commands.register_reactor(reactor, "diagnostico_r51")
salida = []
for tipo in ("ducha", "mesa_centro"):
    sesion = Sesion(spec)
    entidad = (
        modulo("muebles")
        .insertar(sesion.ctx, (2, 3), modulo("muebles_catalogo").definicion(tipo))
        .entity
    )
    metadatos = dict(sesion.datos(entidad))
    antes = modulo("exchange").build(sesion.document.doc)["elements"][0]
    sesion.history.execute(
        actions.mirror_entities([entidad], (0, 0), (1, 0), keep_source=False)
    )
    sesion.history.undo()
    despues = modulo("exchange").build(sesion.document.doc)["elements"][0]
    salida.append(
        {
            "tipo": tipo,
            "metadatos_restaurados": sesion.datos(entidad) == metadatos,
            "insercion_restaurada": list(entidad.dxf.insert)[:2] == [2, 3],
            "exportacion_restaurada": antes == despues,
            "position_exportada_antes": antes["params"]["position"],
            "position_exportada_despues": despues["params"]["position"],
        }
    )
commands.unregister_reactors("diagnostico_r51")
print(json.dumps({"raiz": sys.argv[1], "casos": salida}, ensure_ascii=False, indent=2))
