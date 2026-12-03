# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: escritura atómica con temporales propios; CSV y JSON conservan su codificación.
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def abrir_atomico(ruta, encoding="utf-8-sig", newline="", *, modo_json=False):
    """Sustituye el destino solo después de escribir y cerrar el temporal completo.

    CSV conserva utf-8-sig y newline vacío. El modo JSON usa utf-8 sin BOM y
    saltos LF. Cada operación reserva un nombre único en el mismo directorio:
    no pisa temporales ajenos ni comparte el fichero con otra escritura.
    """
    ruta = Path(ruta)
    if modo_json:
        encoding = "utf-8"
        newline = "\n"
    fichero = None
    temporal = None
    try:
        fichero = tempfile.NamedTemporaryFile(
            mode="w", encoding=encoding, newline=newline,
            dir=ruta.parent, prefix=f".{ruta.name}.", suffix=".tmp", delete=False,
        )
        temporal = Path(fichero.name)
        yield fichero
        fichero.close()
        os.replace(temporal, ruta)
    finally:
        # También se intenta limpiar si el cierre o la sustitución fallan.
        try:
            if fichero is not None:
                fichero.close()
        finally:
            if temporal is not None:
                temporal.unlink(missing_ok=True)
