# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: mide los cuatro flujos con DXF sintéticos reutilizables, operaciones y salidas comparables.
import argparse
import cProfile
import hashlib
import json
import os
import pstats
import statistics
import sys
import time
from functools import partial
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ.get("INGECAD_SRC", str(RAIZ.parent / "ingecad")), str(RAIZ)]
os.environ.setdefault("ARQ_PERFIL", "termico")

from core.commands import History
from core.document import Document

from scripts.medir_rendimiento import construir
from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo
from tests.test_rendimiento_amueblado import aseo


def canonico(valor):
    return json.dumps(
        valor,
        sort_keys=True,
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
    )


def sesion_modelo(k, carpeta):
    ruta = carpeta / f"modelo_{k}.dxf"
    if not ruta.exists():
        sesion = construir(k)
        aseo(sesion)
        sesion.document.save_as(ruta)
    sesion = Sesion(cargar_perfil())
    sesion.document = Document.load(ruta)
    sesion.history = History(sesion.document)
    sesion.servicios.window.document = sesion.document
    sesion.ctx.execute = sesion.history.execute
    return sesion, ruta


def regenerar(sesion):
    comando = modulo("wall_network").RegenerateContoursCommand()
    sesion.history.execute(comando)
    try:
        bordes = []
        for entidad in sesion.document.doc.modelspace():
            datos = sesion.datos(entidad) or {}
            if datos.get("kind") == "junction_edge":
                puntos = (
                    [list(entidad.dxf.start), list(entidad.dxf.end)]
                    if entidad.dxftype() == "LINE"
                    else list(entidad.get_points())
                )
                bordes.append(
                    {"tipo": entidad.dxftype(), "puntos": puntos, "datos": datos}
                )
        return {
            "bordes": sorted(bordes, key=canonico),
            "recintos": sorted(
                [sesion.datos(e) for e in sesion.entidades("space")],
                key=lambda r: r["id"],
            ),
        }
    finally:
        sesion.history.undo()


def medir(funcion, objetivos, repeticiones):
    # El calentamiento queda fuera del tiempo y de los contadores de operaciones.
    resultado = funcion()
    tiempos = []
    for _ in range(repeticiones):
        inicio = time.perf_counter()
        assert funcion() == resultado
        tiempos.append(time.perf_counter() - inicio)
    perfil = cProfile.Profile()
    assert perfil.runcall(funcion) == resultado
    estadisticas = pstats.Stats(perfil)
    cuentas = {}
    for nombre, destino in objetivos.items():
        codigo = destino.__code__
        clave = (codigo.co_filename, codigo.co_firstlineno, codigo.co_name)
        cuentas[nombre] = estadisticas.stats.get(clave, (0, 0, 0, 0, {}))[1]
    return {
        "mediana_s": statistics.median(tiempos),
        "tiempos_s": tiempos,
        "operaciones": cuentas,
        "llamadas_totales": estadisticas.total_calls,
    }, resultado


def ejecutar(tamanos, repeticiones, modelos, salida):
    modelos.mkdir(parents=True, exist_ok=True)
    salida.mkdir(parents=True, exist_ok=True)
    filas = []
    for k in tamanos:
        sesion, ruta = sesion_modelo(k, modelos)
        dibujo = sesion.document.doc
        espacios = sesion.entidades("space")
        cocina = next(e for e in espacios if sesion.datos(e)["use"] == "Cocina")
        bano = next(e for e in espacios if sesion.datos(e)["use"] == "Aseo accesible")
        geometria = modulo("geom.vistas")
        modelo = modulo("exchange").build(dibujo)
        camara = geometria.Camara((-1, 1), (6, 1), (1, 3), profundidad=5)
        objetivos = {
            "metadata": modulo("architectural").metadata,
            "transformaciones": geometria.Camara.local,
            "cortes_exactos": geometria._corte_elemento,
            "intersecciones": modulo("geom.polygon").overlap_area,
            "poda_cajas": modulo("geom.polygon").boxes_apart,
            "consultas_rejilla_vista": geometria._candidatas,
        }
        funciones = {
            "amueblado": partial(modulo("muebles_auto").proponer, dibujo, cocina),
            "bano": partial(modulo("bano_distribucion").proponer, dibujo, bano),
            "regeneracion_y_deshacer": partial(regenerar, sesion),
            "vista": partial(geometria.vista, modelo["elements"], camara),
        }
        huella = modulo("conversion_plan").fingerprint(dibujo)
        for nombre, funcion in funciones.items():
            medidas, resultado = medir(funcion, objetivos, repeticiones)
            texto = canonico(resultado)
            (salida / f"k{k}_{nombre}.json").write_text(texto + "\n", encoding="utf-8")
            filas.append(
                {
                    "k": k,
                    "flujo": nombre,
                    "entidades": len(list(dibujo.modelspace())),
                    "recintos": len(espacios),
                    "archivo_modelo": ruta.name,
                    "sha256_modelo": hashlib.sha256(ruta.read_bytes()).hexdigest(),
                    "sha256_salida": hashlib.sha256(texto.encode()).hexdigest(),
                    **medidas,
                }
            )
            assert modulo("conversion_plan").fingerprint(dibujo) == huella
    return filas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tamanos", nargs="+", type=int, default=[1, 2, 4])
    parser.add_argument("--repeticiones", type=int, default=5)
    parser.add_argument("--modelos", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    args = parser.parse_args()
    if args.repeticiones < 1 or any(k < 1 for k in args.tamanos):
        parser.error("Los tamaños y las repeticiones deben ser positivos")
    filas = ejecutar(args.tamanos, args.repeticiones, args.modelos, args.salida)
    (args.salida / "MEDIDAS.json").write_text(
        json.dumps(filas, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(filas, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
