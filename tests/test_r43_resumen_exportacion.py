# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el resumen de exportación identifica el CSV como fuente de medición.
from types import SimpleNamespace

from tests import test_r37_ordenes as casos
from tests.escenarios_r27 import modulo

plugin = casos.plugin

def test_resumen_exportar_distingue_csv_e_ifc(plugin, tmp_path, monkeypatch):
    # Solo se simula la versión para conservar la rama histórica del aviso.
    origen = tmp_path / 'fuentes_modelador'
    (origen / 'core').mkdir(parents=True)
    (origen / 'core' / 'version.py').write_text('__version__ = "0.6.3.3"\n')
    monkeypatch.setenv('INGETRAZO_SRC', str(origen))
    sesion, _techo = casos.preparado(plugin)
    contexto = SimpleNamespace(
        document=sesion.document, echo=sesion.out.append, host=None, services=None
    )
    ruta = tmp_path / "modelo.arqbim"
    modulo(plugin, "bim_export").exportar_bim(contexto, str(ruta))
    assert ruta.is_file()
    texto = "\n".join(sesion.out)
    assert "IFC de IngeTrazo 0.6.3.3 no es la medición defendible" in texto
    assert "una sola planta" in texto
    assert "caja" in texto
    assert "tipo/material/Pset" in texto
    # La medición es la del propio plugin, con órdenes reales; no existe «MEDICIONES».
    assert "SUPERFICIES" in texto
    assert "cubierta, estructura y pluviales" in texto
    assert "MEDICIONES" not in texto
