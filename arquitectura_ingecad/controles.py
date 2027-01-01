# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: selección de valores de un desplegable sin sustituir un dato ausente por el primero.
def seleccionar_dato(control, valor):
    """True si existe; si no, limpia la selección y devuelve False explícitamente.

    El lector de la ficha decide si ese campo vacío es válido. No se asigna
    otra planta, tipo o material por la posición que ocupen en el desplegable.
    """
    indice = control.findData(valor)
    if indice < 0:
        control.setCurrentIndex(-1)
        return False
    control.setCurrentIndex(indice)
    return True
