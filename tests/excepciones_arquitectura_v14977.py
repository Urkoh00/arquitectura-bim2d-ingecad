# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las dependencias heredadas solo salen de la lista; ninguna nueva queda admitida.

# Cada clave retirada debe pertenecer al inventario inicial, anclado por SHA-256.
# Se añaden aquí al completar B/C: una dependencia ya saneada no vuelve a admitirse.
RESUELTAS = {
    'capas': frozenset(),
    'privados': frozenset(),
    'lecturas': frozenset(),
}
