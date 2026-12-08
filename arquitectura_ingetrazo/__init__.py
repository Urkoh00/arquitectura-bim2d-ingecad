# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: hace de la extensión un único paquete instalable en IngeTrazo.
#
# IngeTrazo admite que una extensión sea una CARPETA-paquete (con __init__.py)
# dejada en su carpeta de plugins, además de un fichero .py suelto. Con este
# __init__ la extensión se instala copiando UNA sola carpeta —como el plugin de
# IngeCAD—, con `arq_shared/` anidado dentro (y no al nivel superior de la
# carpeta de plugins, donde el descubridor lo tomaría como una extensión más).
#
# `setup` es PEREZOSO a propósito: importar este paquete no debe arrastrar
# `arquitectura_bim` ni `arq_shared` (que requieren el núcleo de IngeTrazo).
# Así, importar el paquete en las pruebas (`from arquitectura_ingetrazo import ...`)
# sigue siendo barato y no cambia su comportamiento. El módulo real se carga
# por ruta —igual que ya hace `arquitectura_bim` con sus auxiliares— la primera
# vez que IngeTrazo llama a `setup(app)`.
from pathlib import Path


def setup(app):
    """Carga `arquitectura_bim.py` (vecino) y delega en su `setup`."""
    import importlib.util

    ruta = Path(__file__).with_name("arquitectura_bim.py")
    spec = importlib.util.spec_from_file_location("_arquitectura_ingetrazo_bim", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo.setup(app)
