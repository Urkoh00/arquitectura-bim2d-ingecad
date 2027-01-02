# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: una lectura de fuentes por revisión y herramienta, sin guardar resultados de dibujo.


def por_revision(herramienta, documento, clave, preparar):
    revision = getattr(documento, 'revision', None)
    if revision is None:
        # Los contextos sin revisión no permiten detectar cambios de forma fiable.
        return preparar()
    guardado = getattr(herramienta, '_lectura_previsualizacion', None)
    if (guardado is not None and guardado[0] is documento
            and guardado[1] == revision and guardado[2] == clave):
        return guardado[3]
    resultado = preparar()
    # Una sola entrada: designar otro elemento descarta la lectura anterior.
    herramienta._lectura_previsualizacion = (documento, revision, clave, resultado)
    return resultado
