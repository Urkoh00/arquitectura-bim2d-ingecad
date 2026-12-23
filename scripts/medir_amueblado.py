# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: mide tiempo, entidades y operaciones del amueblado sobre modelos sintéticos crecientes.
"""Banco de medidas de la Parte 6 (rendimiento). No modifica el plugin.

Uso (desde la raíz del repositorio, con IngeCAD en ../ingecad o INGECAD_SRC):

    python scripts/medir_rendimiento.py --tamanos 1 2 3 4 --repeticiones 3 --json medidas.json

Cada tamaño ``k`` crea una cuadrícula ``k x k`` de estancias de 5 x 5 m con
muros compartidos únicos, una puerta y un recinto "Cocina" por celda. Se registran, por tamaño:

- entidades del dibujo y registros BIM leídos;
- tiempo de ``muebles_auto.barridos`` y de ``muebles_auto.proponer`` (mediana);
- llamadas a ``metadata`` (decodificación de XDATA) y a ``polygon.overlap_area``.

Las cifras dependen de la máquina: sirven para comparar antes/después en la misma
ejecución, no como valor absoluto. Los contadores de operaciones sí son estables.
"""

import argparse
import json
import os
import statistics
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
os.environ.setdefault("ARQ_PERFIL", "termico")
INGECAD = Path(os.environ.get("INGECAD_SRC", RAIZ.parent / "ingecad")).resolve()
for ruta in (str(RAIZ), str(INGECAD)):
    if ruta not in sys.path:
        sys.path.insert(0, ruta)

from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo
from tests.test_r49_ficha_y_amueblado import crear_recinto


def construir(k, lado=5.0, puertas_por_recinto=1, usos=("Cocina",)):
    """Cada lindero tiene un solo muro; las habitaciones comparten sus encuentros."""
    sesion = Sesion(cargar_perfil())
    horizontales = {}
    for i in range(k):
        for j in range(k + 1):
            horizontales[i, j] = sesion.muro(
                (i * lado, j * lado), ((i + 1) * lado, j * lado)
            )
    for i in range(k + 1):
        for j in range(k):
            sesion.muro((i * lado, j * lado), (i * lado, (j + 1) * lado))
    abiertas = set()
    for i in range(k):
        for j in range(k):
            filas = (j, j + 1) if puertas_por_recinto == 2 else (j,)
            for fila in filas:
                if (i, fila) not in abiertas:
                    sesion.hueco(horizontales[i, fila], 2.0)
                    abiertas.add((i, fila))
            x, y = i * lado, j * lado
            crear_recinto(
                sesion,
                usos[(i + j) % len(usos)],
                puntos=[
                    (x + 0.15, y + 0.15),
                    (x + lado - 0.15, y + 0.15),
                    (x + lado - 0.15, y + lado - 0.15),
                    (x + 0.15, y + lado - 0.15),
                ],
            )
    return sesion


class Contadores:
    """Cuenta llamadas a funciones sin alterar su resultado (se restauran al salir)."""

    def __init__(self, objetivos):
        self.objetivos = objetivos
        self.cuentas = {nombre: 0 for _, nombre, _ in objetivos}
        self.originales = []

    def __enter__(self):
        for modulo_, nombre, atributo in self.objetivos:
            original = getattr(modulo_, atributo)
            self.originales.append((modulo_, atributo, original))

            def envuelto(*a, _o=original, _n=nombre, **kw):
                self.cuentas[_n] += 1
                return _o(*a, **kw)

            setattr(modulo_, atributo, envuelto)
        return self

    def __exit__(self, *_):
        for modulo_, atributo, original in self.originales:
            setattr(modulo_, atributo, original)


def mediana(funcion, repeticiones):
    tiempos = []
    for _ in range(repeticiones):
        inicio = time.perf_counter()
        funcion()
        tiempos.append(time.perf_counter() - inicio)
    return statistics.median(tiempos)


def medir(k, repeticiones):
    sesion = construir(k)
    dibujo = sesion.document.doc
    auto = modulo("muebles_auto")
    poligonos = modulo("geom.polygon")
    arquitectonico = modulo("architectural")
    recintos = sesion.entidades("space")
    objetivo = recintos[len(recintos) // 2]
    entidades = len(list(dibujo.modelspace()))

    objetivos = [
        (auto, "metadata", "metadata"),
        (poligonos, "overlap_area", "overlap_area"),
        (poligonos, "convex_parts", "convex_parts"),
    ]
    with Contadores(objetivos) as c:
        auto.barridos(dibujo, 0)
        cuentas_barridos = dict(c.cuentas)
    with Contadores(objetivos) as c:
        auto.proponer(dibujo, objetivo)
        cuentas_proponer = dict(c.cuentas)
    with Contadores([(arquitectonico, "metadata", "metadata")]) as c:
        [e for e in dibujo.modelspace() if arquitectonico.metadata(e)]
        lecturas_escaneo = c.cuentas["metadata"]

    return {
        "k": k,
        "entidades": entidades,
        "recintos": len(recintos),
        "t_barridos_s": mediana(lambda: auto.barridos(dibujo, 0), repeticiones),
        "t_proponer_s": mediana(lambda: auto.proponer(dibujo, objetivo), repeticiones),
        "operaciones_barridos": cuentas_barridos,
        "operaciones_proponer": cuentas_proponer,
        "lecturas_metadata_por_escaneo": lecturas_escaneo,
    }


def main():
    analizador = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analizador.add_argument("--tamanos", type=int, nargs="+", default=[1, 2, 3, 4])
    analizador.add_argument("--repeticiones", type=int, default=3)
    analizador.add_argument("--json", type=Path, default=None)
    argumentos = analizador.parse_args()
    if argumentos.repeticiones < 1 or any(k < 1 for k in argumentos.tamanos):
        analizador.error("Los tamaños y las repeticiones deben ser positivos")
    filas = [medir(k, argumentos.repeticiones) for k in argumentos.tamanos]
    print(
        f"{'k':>2} {'entid.':>7} {'barridos s':>11} {'proponer s':>11} "
        f"{'metadata(b)':>12} {'metadata(p)':>12} {'overlap(p)':>11}"
    )
    for f in filas:
        print(
            f"{f['k']:>2} {f['entidades']:>7} {f['t_barridos_s']:>11.4f} "
            f"{f['t_proponer_s']:>11.4f} "
            f"{f['operaciones_barridos']['metadata']:>12} "
            f"{f['operaciones_proponer']['metadata']:>12} "
            f"{f['operaciones_proponer']['overlap_area']:>11}"
        )
    if argumentos.json:
        argumentos.json.write_text(json.dumps(filas, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
