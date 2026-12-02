# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: regenerar o desactivar las anotaciones sustituye sus entidades y respeta el historial.
from tests import test_r30_cubiertas_cad as casos
from tests.escenarios_r27 import modulo

plugin = casos.plugin


def test_representacion_se_sustituye_sin_duplicados_y_un_deshacer_la_restaura(plugin):
    sesion, fuente = casos.crear_caso(plugin, 1)
    cad = modulo(plugin, "cubiertas_cad")
    representacion = modulo(plugin, "cubiertas_representacion_cad")
    transacciones = modulo(plugin, "transactions")

    def entidades():
        return {
            e.dxf.handle
            for e in sesion.document.doc.modelspace()
            if (sesion.meta(e) or {}).get("kind") in representacion.DERIVADOS
        }

    def editar(modelo):
        transacciones.apply_architectural_change(
            sesion.tool("MURO").ctx, cad.editar(fuente, modelo), kind="roof"
        )

    modelo = cad.leer(fuente)
    identidad = modelo["id"]
    modelo["representation"] = {**representacion.opciones_por_defecto(), "enabled": True}
    editar(modelo)
    primeras = entidades()
    assert primeras
    modelo = cad.leer(fuente)
    modelo["representation"]["equidistancia"] = 0.4
    editar(modelo)
    segundas = entidades()
    assert segundas and not primeras.intersection(segundas)
    assert cad.leer(fuente)["id"] == identidad
    sesion.history.undo()
    assert entidades() == primeras
    sesion.history.redo()
    assert entidades() == segundas
    modelo = cad.leer(fuente)
    modelo["representation"]["enabled"] = False
    editar(modelo)
    assert not entidades()
    sesion.history.undo()
    assert entidades() == segundas
