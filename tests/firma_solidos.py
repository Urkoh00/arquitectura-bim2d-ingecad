# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: huella de un sólido que no depende del orden de las caras ni del vértice inicial.
"""Regenerar ``fixtures/solidos_mobiliario_14925.json`` (con el código de la v1.49.25)::

    python -m tests.firma_solidos tests/fixtures/solidos_mobiliario_14925.json
"""
import hashlib
import json
import sys


def _lazo(puntos):
    # seis decimales: una micra; aquí se compara una geometría, no se identifican vértices
    puntos = [[round(float(c), 6) + 0.0 for c in p] for p in puntos]
    i = puntos.index(min(puntos))
    return puntos[i:] + puntos[:i]


def firma_solido(solido):
    caras, volumen, partes = solido
    valor = [sorted([_lazo(exterior), sorted(_lazo(h) for h in huecos)] for exterior, huecos in caras),
             round(volumen, 9) + 0.0,
             [[p["name"], p["role"], p["material"], round(p["volume"], 9) + 0.0] for p in partes]]
    return hashlib.sha256(json.dumps(valor, ensure_ascii=False).encode()).hexdigest()


if __name__ == "__main__":
    from arquitectura_ingecad import muebles_catalogo, muebles_modelo
    firmas = {}
    for tipo in muebles_catalogo.tipos():
        datos = {**muebles_catalogo.definicion(tipo), "position": (0, 0), "mirrored": False}
        if not datos["solo_2d"]:
            firmas[tipo] = firma_solido(muebles_modelo.solido(datos))
    with open(sys.argv[1], "w", encoding="utf-8") as salida:
        json.dump(firmas, salida, indent=1, sort_keys=True)
        salida.write("\n")
