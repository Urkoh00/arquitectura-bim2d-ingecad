# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: exporta la escena a USDZ con el escritor nativo, sin modificar el modelo ni perder una salida anterior.
from pathlib import Path
from tempfile import TemporaryDirectory


def exportar_usdz(scene, ruta):
    """El escritor actual omite los ocultos, incluidos los hijos; no se aplana la escena."""
    from formats.usd import save_usdz

    destino = Path(ruta)
    if destino.suffix.casefold() != ".usdz":
        raise ValueError("La salida de presentación debe tener extensión .usdz")
    # Un fallo del escritor deja intacto el archivo elegido, también en Windows.
    with TemporaryDirectory(prefix="arq_usdz_", dir=destino.parent) as carpeta:
        temporal = Path(carpeta) / destino.name
        save_usdz(scene, temporal)
        temporal.replace(destino)
    return destino
