# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: vistas de elección proyectadas desde los mismos sólidos que usan alzados y secciones.
from . import muebles_catalogo, muebles_modelo
from .geom import vistas


def proyectar(datos, vista):
    if vista == "Planta" or datos["solo_2d"]:
        return muebles_catalogo.simbolo(datos)
    locales = {
        **datos,
        "position": (0, 0),
        "rotation": 0,
        "mirrored": False,
        "base": datos.get("level_offset", 0),
    }
    caras, _volumen, _piezas = muebles_modelo.solido(locales)
    if vista == "Axonométrica":

        def punto(p):
            return (
                (p[0] + p[1]) * 0.7071067811865476,
                p[2] * 0.85 - (p[0] - p[1]) * 0.35,
            )

        ordenadas = sorted(
            caras,
            key=lambda cara: sum(p[0] - p[1] + p[2] for p in cara[0]) / len(cara[0]),
        )
        return [
            {
                "points": [punto(p) for p in exterior],
                "closed": True,
                "holes": [[punto(p) for p in h] for h in huecos],
            }
            for exterior, huecos in ordenadas
        ]
    puntos = [p for exterior, _huecos in caras for p in exterior]
    x0 = min(p[0] for p in puntos)
    x1 = max(p[0] for p in puntos)
    y0 = min(p[1] for p in puntos)
    y1 = max(p[1] for p in puntos)
    if vista == "Lateral":
        camara = vistas.Camara(
            (x0 - 1, y1 + 1), (x0 - 1, y0 - 1), (x1 + 1, y0), seccion=False
        )
    else:
        linea_y = (y0 + y1) / 2 if vista == "Sección" else y0 - 1
        camara = vistas.Camara(
            (x0 - 1, linea_y),
            (x1 + 1, linea_y),
            (x0, y1 + 1),
            seccion=vista == "Sección",
        )
    elemento = {
        "id": "vista_mueble",
        "ifc_class": "IfcBuildingElementProxy",
        "faces": [{"outer": exterior, "holes": huecos} for exterior, huecos in caras],
    }
    resultado = vistas.vista([elemento], camara)
    origen = camara.local((0, 0, 0))[0]
    trazos = [
        {"points": [(a[0] - origen, a[1]), (b[0] - origen, b[1])], "closed": False}
        for a, b, _identidad in resultado["vistos"]
    ]
    for corte in resultado["cortes"]:
        trazos.extend(
            {"points": [(x - origen, z) for x, z in anillo], "closed": True}
            for anillo in corte["anillos"]
        )
    return trazos
