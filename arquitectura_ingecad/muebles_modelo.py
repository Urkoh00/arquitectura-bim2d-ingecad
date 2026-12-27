# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: sólidos del mobiliario para el contrato, alzados y secciones desde una sola definición.
from .indice_orden import entidades as entidades_de_orden
import math

from . import muebles, muebles_catalogo
from .architectural import metadata
from .geom import origen_local, polygon, solids
from .geom.soldadura import TOLERANCIA
from .clases_mobiliario import clase_exportable


def solido(datos):
    """Sólido en coordenadas del dibujo: ``(caras, volumen, partes)``.

    Se une junto a un origen local: en UTM y con giro, los recortes entre piezas
    dejaban aristas abiertas y la exportación entera se detenía."""
    posicion = datos["position"]
    origen = origen_local.elegir([posicion])
    if origen is None:
        return _solido(datos)
    caras, volumen, partes = _solido({**datos, "position": origen_local.a_local(posicion, origen)})

    def lazo(puntos):
        return [(*origen_local.a_dibujo(p, origen), p[2]) for p in puntos]
    return [(lazo(exterior), [lazo(h) for h in huecos]) for exterior, huecos in caras], volumen, partes


def _solido(datos):
    """Unión por bandas: el volumen no suma dos veces los encuentros de las piezas."""
    definicion = muebles_catalogo.geometria(datos)
    piezas = definicion["piezas"]
    if not piezas:
        return [], 0.0, []
    if any("caras_locales" in pieza for pieza in piezas):
        from .muebles_fisicos import solido as ensamblar

        return ensamblar(datos, piezas)
    from .muebles_detalle3d import TIPOS, solido_detallado

    if datos["furniture_type"] in TIPOS:
        return solido_detallado(datos, piezas)
    return desde_piezas(datos, piezas)


def desde_piezas(datos, piezas):
    """Resuelve cuerpos prismáticos con el mismo motor de unión que el catálogo."""
    plantas = []
    for pieza in piezas:
        perfil = muebles.puntos_planta(datos, pieza["perfil"])
        componentes = polygon.convex_parts(perfil)
        for hueco in pieza["huecos"]:
            componentes = polygon.subtract(
                componentes, muebles.puntos_planta(datos, hueco)
            )
        plantas.append(componentes)
    cotas = sorted({pieza[clave] for pieza in piezas for clave in ("z0", "z1")})
    celdas = []
    volumenes = [0.0] * len(piezas)
    for inferior, superior in zip(cotas, cotas[1:]):
        if superior - inferior <= TOLERANCIA:
            continue
        punto_medio = (inferior + superior) / 2
        ocupadas = []
        for indice, pieza in enumerate(piezas):
            if not pieza["z0"] <= punto_medio <= pieza["z1"]:
                continue
            libres = list(plantas[indice])
            for ocupada in ocupadas:
                libres = polygon.subtract(libres, ocupada)
                if not libres:
                    break
            for perfil in libres:
                celdas.append(
                    (perfil, (datos["base"] + inferior, datos["base"] + superior))
                )
            volumenes[indice] += math.fsum(abs(polygon.area(p)) for p in libres) * (
                superior - inferior
            )
            ocupadas.extend(libres)
    caras = solids.boundary(celdas)
    partes = [
        {
            "name": pieza["nombre"],
            "role": "furniture",
            "material": pieza["material"],
            "volume": volumen,
        }
        for pieza, volumen in zip(piezas, volumenes)
        if volumen > 0
    ]
    return caras, math.fsum(volumenes), partes


def elementos(dibujo, omitir=()):
    from .exchange import ifc_guid, caras_a_json as _faces_json
    from .frame import reconcile

    salida = []
    for entidad in entidades_de_orden(dibujo):
        registro = metadata(entidad) or {}
        if registro.get("kind") != "furniture" or entidad.dxf.handle in omitir:
            continue
        datos = muebles_catalogo.validar(reconcile(entidad, registro))
        if datos["solo_2d"]:
            continue
        caras, volumen, partes = solido(datos)
        if not caras or volumen <= 0:
            raise ValueError("Mueble sin geometría física: " + datos["name"])
        huella = muebles.puntos_planta(datos, muebles_catalogo.contorno(datos))
        medidas = {
            "Width": datos["width"],
            "Length": datos["depth"],
            "Height": datos["height"],
        }
        from .muebles_r52_tipos import TIPOS as TIPOS_ACCESIBLES
        from .muebles_juveniles import TIPOS as TIPOS_JUVENILES

        if datos["furniture_type"] in TIPOS_ACCESIBLES | TIPOS_JUVENILES:
            # La altura de montaje desde el suelo no es altura de material.
            # Se mide en el marco local antes del giro, también para piezas murales.
            locales = {
                **datos,
                "position": (0, 0),
                "rotation": 0,
                "base": 0,
                "mirrored": False,
            }
            caras_locales, _volumen, _partes = solido(locales)
            puntos = [p for exterior, _huecos in caras_locales for p in exterior]
            medidas = {
                nombre: max(p[i] for p in puntos) - min(p[i] for p in puntos)
                for i, nombre in enumerate(("Width", "Length", "Height"))
            }
        # Se usa la clase concreta que ya admite el escritor oficial. Las clases
        # abstractas conservan su intención en ARQ_Mobiliario y viajan como proxy.
        salida.append(
            {
                "id": datos["id"],
                "guid": ifc_guid(datos["id"]),
                "ifc_class": clase_exportable(datos["ifc_class"]),
                "name": datos["name"],
                "level": datos.get("level", "Planta baja"),
                "material": partes[0]["material"],
                "type_name": datos["furniture_type"],
                "params": dict(datos),
                "parts": partes,
                "psets": {
                    "ARQ_Mobiliario": {
                        "Tipo": datos["furniture_type"],
                        "ClaseIFCDeclarada": datos["ifc_class"],
                        "Solo2D": False,
                        **(
                            {
                                "TipoIFCDeclarado": datos["ifc_predefined_type"],
                                "TipoPersonalizado": datos.get("ifc_object_type", ""),
                            }
                            if "ifc_predefined_type" in datos
                            else {}
                        ),
                        "Ancho": datos["width"],
                        "Fondo": datos["depth"],
                        "Alto": datos["height"],
                    }
                },
                "volume": volumen,
                "plan_area": abs(polygon.area(huella)),
                "quantities": {
                    **medidas,
                    "NetVolume": volumen,
                },
                "faces": _faces_json(caras),
                "footprint": [[list(map(list, huella)), []]],
            }
        )
    return salida
