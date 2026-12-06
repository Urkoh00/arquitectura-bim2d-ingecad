# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: identifica el paquete instalado para localizar su barra y sus controles.
from pathlib import Path


# El cargador público exige que el identificador coincida con la carpeta.
# El repositorio conserva su ruta de desarrollo; el instalable usa la solicitada.
IDENTIFICADOR = Path(__file__).parent.name
