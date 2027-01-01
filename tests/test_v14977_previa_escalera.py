# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la vista previa del agarre no viaja al archivo ni queda tras cancelar.
from types import SimpleNamespace

import ezdxf
import pytest

from tests.test_ingecad_integration import plugin
from tests.test_v14939_agarres_escalera import AGARRE, EA, E, _escalera
from tests.escenario_auditoria4 import Sesion


def test_guardar_restaura_la_escalera_y_retira_el_bloque_temporal(plugin, tmp_path):
    with Sesion() as sesion:
        escalera = _escalera(sesion)
        originales = E.leer(escalera)
        nombre = escalera.dxf.name
        AGARRE.move(escalera, 0, EA.PUNTO, (-0.5, 0.4))
        assert EA.PREVIA in sesion.d.doc.blocks
        assert plugin.on_before(sesion.ctx, 'save') is None
        destino = tmp_path / 'escalera.dxf'
        sesion.d.save_as(destino)
        recuperado = ezdxf.readfile(destino)
        assert EA.PREVIA not in recuperado.blocks
        assert EA.PREVIA not in sesion.d.doc.blocks
        assert escalera.dxf.name == nombre
        assert E.leer(escalera) == originales


def test_cancelar_y_regenerar_retira_el_bloque_sin_tocar_el_modelo(plugin):
    from core.actions import SnapshotCommand

    with Sesion() as sesion:
        escalera = _escalera(sesion)
        antes = sesion.foto()
        foto = SnapshotCommand([escalera])
        AGARRE.move(escalera, 0, EA.PUNTO, (-0.5, 0.4))
        foto.undo(sesion.d)
        plugin.on_regen_done(sesion.ctx)
        assert EA.PREVIA not in sesion.d.doc.blocks
        assert sesion.foto() == antes
