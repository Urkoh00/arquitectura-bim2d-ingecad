# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: genera los dos ejemplos .arqexp para MEMORIAS-CTEX de forma reproducible (identidades BIM con semilla y fecha fija).
"""Ejemplos del contrato ``.arqexp`` para MEMORIAS-CTEX, reproducibles.

Hasta la 1.49.72 los ejemplos se generaron con scripts de trabajo que creaban
las identidades BIM con ``uuid.uuid4()``: cada ejecución daba otro modelo y otra
``huella_modelo``, y el dibujo no se guardaba. Este script sustituye
``uuid.uuid4`` por una secuencia con semilla solo mientras genera, así que el
mismo código da siempre el mismo ``.arqexp``, byte a byte.

Uso (desde cualquier carpeta)::

    python scripts/generar_ejemplos_arqexp.py --raiz . --ingecad ../ingecad --salida /tmp/ejemplos

Para comprobar que un cambio no altera el modelo, se genera con el commit base y
con el nuevo, y se comparan las salidas.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import random
import sys
import types
import uuid
from pathlib import Path

SEMILLA = 1497  # fija: no cambiarla, o cambian todas las identidades de los ejemplos
FECHA_SENCILLA = datetime.datetime(2026, 12, 23, 12, 0)
FECHA_DBHR = datetime.datetime(2026, 12, 23, 12, 30)


class _Identidades:
    """``uuid.uuid4`` con semilla, restaurado al salir.

    También en ``ezdxf.tools``, que lo importa con su nombre: de ahí sale el
    ``$FINGERPRINTGUID`` del dibujo, del que deriva la identidad de la planta baja
    (``levels.default_catalog``)."""

    def __init__(self, semilla):
        self._azar = random.Random(semilla)
        self._originales = []

    def _uuid4(self):
        return uuid.UUID(int=self._azar.getrandbits(128), version=4)

    def __enter__(self):
        import ezdxf.tools

        for modulo in (uuid, ezdxf.tools):
            self._originales.append((modulo, modulo.uuid4))
            modulo.uuid4 = self._uuid4
        return self

    def __exit__(self, *_):
        for modulo, original in reversed(self._originales):
            modulo.uuid4 = original
        self._originales.clear()


def _biblioteca(carpeta: Path) -> Path:
    ruta = carpeta / "biblioteca_termica_ejemplo.json"
    material = {"grupo": "", "tipo": "PROPERTIES", "densidad": 1000, "calor_especifico": 1000}
    ruta.write_text(json.dumps({
        "formato": "arquitectura-biblioteca-termica", "version": 1, "origen": {},
        "materiales": {"Ladrillo": {**material, "conductividad": 0.5, "difusion_vapor": 10},
                       "XPS": {**material, "conductividad": 0.034, "difusion_vapor": 100}},
        "composiciones": {}, "vidrios": {}, "marcos": {}, "huecos": {}, "avisos": []}), encoding="utf-8")
    return ruta


def vivienda_sencilla(carpeta: Path):
    """La caja de una planta de ``docs/ejemplo_v1.arqexp``."""
    from arquitectura_ingecad import expediente as E
    from arquitectura_ingecad import parameters_arq as P
    from tests.test_v14903_he_global import _general
    from tests.test_v14905_cumplimiento import caja

    doc, _ = caja()
    _general(doc, u_suelo_terreno=0.5, u_cubierta=0.35,
             psi={f: 1 for f in ("jamba", "dintel", "alfeizar", "cubierta", "solera")})
    valores = P.load_defaults(doc)
    valores["wall_types"].append({
        "name": "Fachada de ejemplo", "layers": [[0.24, "Ladrillo"], [0.06, "XPS"]], "wall_category": "fachada",
        "catalogo": {"codigo": "FC ejemplo", "fuente": "Catálogo de ejemplo", "masa_kg_m2": 250.0, "RA_dBA": 52.0},
        "acustica": {"RA_tr_dBA": 48.0, "referencia": "dato de ejemplo, no de un material real"}})
    P._store(doc, P.validate_defaults(valores))
    documento = types.SimpleNamespace(doc=doc, dirty=False, path=str(carpeta / "vivienda_sencilla.dxf"))
    doc.saveas(documento.path)
    return E.construir(documento, ahora=FECHA_SENCILLA)


def edificio_dbhr(carpeta: Path):
    """El edificio de dos plantas y cuatro viviendas de ``docs/ejemplo_v1_DBHR.arqexp``."""
    from arquitectura_ingecad import expediente as E
    from tests.escenario_auditoria4 import Sesion
    from tests.test_v14967_ruido_hr_completo import _edificio

    with Sesion() as sesion:
        _edificio(sesion)
        sesion.d.doc.saveas(str(carpeta / "edificio_dbhr.dxf"))
        return E.construir(sesion.d, ahora=FECHA_DBHR)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--raiz", default=str(Path(__file__).resolve().parents[1]), help="copia del repositorio")
    p.add_argument("--ingecad", required=True, help="carpeta de IngeCAD")
    p.add_argument("--salida", required=True, help="carpeta donde dejar los .arqexp y los .dxf")
    a = p.parse_args(argv)
    raiz, salida = Path(a.raiz).resolve(), Path(a.salida).resolve()
    salida.mkdir(parents=True, exist_ok=True)
    sys.path[:0] = [str(raiz), str(Path(a.ingecad).resolve())]
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ["ARQ_BIBLIOTECA_TERMICA"] = str(_biblioteca(salida))

    from arquitectura_ingecad import expediente as E

    for nombre, generar in (("ejemplo_v1.arqexp", vivienda_sencilla), ("ejemplo_v1_DBHR.arqexp", edificio_dbhr)):
        with _Identidades(SEMILLA):
            expediente = generar(salida)
        errores = E.validar(expediente)
        if errores:
            raise SystemExit(f"{nombre}: {errores}")
        (salida / nombre).write_text(json.dumps(expediente, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(nombre, expediente["huella_modelo"])


if __name__ == "__main__":
    main()
