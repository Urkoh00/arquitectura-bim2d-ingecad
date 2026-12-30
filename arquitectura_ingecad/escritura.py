# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: escritura atómica con temporales propios; CSV y JSON conservan su codificación.
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def abrir_atomico(ruta, encoding="utf-8-sig", newline="", *, modo_json=False, binario=False):
    """Sustituye el destino solo después de escribir y cerrar el temporal completo.

    CSV conserva utf-8-sig y newline vacío. El modo JSON usa utf-8 sin BOM y
    saltos LF. ``binario`` escribe bytes (un BC3, una copia descargada). Cada operación reserva un nombre único en el mismo directorio:
    no pisa temporales ajenos ni comparte el fichero con otra escritura.
    """
    ruta = Path(ruta)
    if modo_json:
        encoding = "utf-8"
        newline = "\n"
    temporal = None
    try:
        texto = {} if binario else {"encoding": encoding, "newline": newline}
        with tempfile.NamedTemporaryFile(
            mode="wb" if binario else "w", **texto,
            dir=ruta.parent, prefix=f".{ruta.name}.", suffix=".tmp", delete=False,
        ) as fichero:
            temporal = Path(fichero.name)
            yield fichero
            # Cerrar el flujo no garantiza que el sistema haya escrito el temporal.
            fichero.flush()
            os.fsync(fichero.fileno())
        os.replace(temporal, ruta)
    finally:
        # También se intenta limpiar si el cierre o la sustitución fallan.
        if temporal is not None:
            temporal.unlink(missing_ok=True)
