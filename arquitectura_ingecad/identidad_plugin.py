# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: identifica el paquete instalado para localizar su barra y sus controles.
from pathlib import Path


# El cargador público exige que el identificador coincida con la carpeta
# (arquitectura_ingecad, en las fuentes y en el instalable desde la 1.49.08).
IDENTIFICADOR = Path(__file__).parent.name
