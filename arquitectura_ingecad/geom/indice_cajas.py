# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: índice jerárquico conservador de cajas, con candidatos en el orden de entrada.
from __future__ import annotations

from dataclasses import dataclass

from . import polygon


@dataclass(frozen=True)
class _Nodo:
    caja: tuple
    indices: tuple = ()
    hijos: tuple = ()


class IndiceCajas:
    """Descarta solo cajas separadas; la prueba geométrica sigue siendo del dueño."""

    def __init__(self, cajas):
        self.cajas = tuple(cajas)
        indices = [i for i, caja in enumerate(self.cajas) if caja is not None]
        self.raiz = self._construir(indices) if indices else None

    def _construir(self, indices):
        caja = (min(self.cajas[i][0] for i in indices),
                min(self.cajas[i][1] for i in indices),
                max(self.cajas[i][2] for i in indices),
                max(self.cajas[i][3] for i in indices))
        if len(indices) <= 8:
            return _Nodo(caja, tuple(indices))
        eje = 0 if caja[2] - caja[0] >= caja[3] - caja[1] else 1
        ordenados = sorted(indices, key=lambda i: self.cajas[i][eje])
        medio = len(ordenados) // 2
        return _Nodo(caja, hijos=(self._construir(ordenados[:medio]),
                                 self._construir(ordenados[medio:])))

    def candidatos(self, caja, *, margen=0.0):
        encontrados = []

        def visitar(nodo):
            if polygon.boxes_apart(caja, nodo.caja, margen):
                return
            for indice in nodo.indices:
                if not polygon.boxes_apart(caja, self.cajas[indice], margen):
                    encontrados.append(indice)
            for hijo in nodo.hijos:
                visitar(hijo)

        if self.raiz is not None and caja is not None:
            visitar(self.raiz)
        # Mantener el orden evita cambiar parejas elegidas y orden de las sumas.
        return sorted(encontrados)
