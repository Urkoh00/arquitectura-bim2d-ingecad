# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el resumen de exportación identifica el CSV como fuente de medición.
from types import SimpleNamespace

from tests import test_r37_ordenes as casos
from tests.escenarios_r27 import modulo

plugin = casos.plugin

def test_resumen_exportar_distingue_csv_e_ifc(plugin, tmp_path):
    sesion, _techo = casos.preparado(plugin)
    contexto = SimpleNamespace(
        document=sesion.document, echo=sesion.out.append, host=None, services=None
    )
    ruta = tmp_path / "modelo.arqbim"
    modulo(plugin, "bim_export").exportar_bim(contexto, str(ruta))
    assert ruta.is_file()
    texto = "\n".join(sesion.out)
    assert "IFC de IngeTrazo 0.6.3.2 no es la medición defendible" in texto
    assert "una sola planta" in texto
    assert "caja" in texto
    assert "tipo/material/Pset" in texto
    assert "CSV del plugin" in texto and "MEDICIONES" in texto
