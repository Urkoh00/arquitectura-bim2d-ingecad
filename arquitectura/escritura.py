# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: escritura atómica de ficheros de texto. Se escribe en un temporal del
#   mismo directorio y solo se sustituye el destino cuando todo termina bien, de
#   modo que un error a mitad de escritura (medición, verificación, disco) nunca
#   deja el fichero anterior truncado ni destruido.
import os
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def abrir_atomico(ruta, encoding="utf-8-sig", newline=""):
    """Abre un fichero de texto para escritura atómica.

    Entrega un objeto fichero que escribe en «<ruta>.tmp»; al salir sin error el
    temporal sustituye al destino en una sola operación (os.replace). Si el
    bloque lanza una excepción, el destino previo permanece intacto y el
    temporal se elimina.
    """
    ruta = Path(ruta)
    tmp = ruta.with_name(ruta.name + ".tmp")
    fichero = open(tmp, "w", encoding=encoding, newline=newline)
    try:
        yield fichero
        fichero.close()
        os.replace(tmp, ruta)
    except BaseException:
        fichero.close()
        try:
            tmp.unlink()
        except OSError:
            pass
        raise
