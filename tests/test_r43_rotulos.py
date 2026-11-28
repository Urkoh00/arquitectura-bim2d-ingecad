# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: impide presentar la comprobación previa o el IFC como una garantía completa.
import csv

from PySide6.QtWidgets import QLabel

from tests import test_r37_ordenes as casos
from tests.escenarios_r27 import modulo

plugin = casos.plugin
qapp = casos.qapp

ALCANCE = (
    "comprobación previa (flexión y flecha); no es verificación DB-SE completa "
    "(sin cortante, pandeo ni vuelco lateral)"
)


def test_alcance_comun_en_consola_ficha_cuadro_y_csv(plugin, qapp, tmp_path):
    sesion, techo = casos.preparado(plugin)
    cad = modulo(plugin, "cubiertas_cad")
    modelo = cad.leer(techo)
    calculo = modulo(plugin, "estructura_calculo")
    assert calculo.ALCANCE == ALCANCE
    herramienta = sesion.tool("-ESTRUCTURAVERIFICAR")
    herramienta.on_selection([techo])
    casos.fichas.responder(herramienta)
    assert ALCANCE in sesion.out
    cuadro, _leer = modulo(plugin, "estructura_tools").formulario(
        sesion.tool("MURO").ctx, modelo, None
    )
    assert any(ALCANCE in etiqueta.text() for etiqueta in cuadro.findChildren(QLabel))
    cuadro.close()
    cuadro.deleteLater()
    modelo["structure"].update(table_insert=[12.0, 0.0], table_include_bim=True)
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cad.editar(techo, modelo), kind="roof"
    )
    assert any(
        entidad.dxftype() == "TEXT" and entidad.dxf.text == ALCANCE
        for entidad in sesion.document.doc.modelspace()
    )
    ruta = tmp_path / "comprobacion.csv"
    modulo(plugin, "cubiertas_estructura_cad").escribir_csv(cad.leer(techo), ruta)
    with ruta.open(encoding="utf-8-sig", newline="") as entrada:
        filas = list(csv.DictReader(entrada, delimiter=";"))
    verificaciones = [fila for fila in filas if fila["registro"] == "verificacion"]
    assert verificaciones
    assert all(fila["alcance"] == ALCANCE for fila in verificaciones)

