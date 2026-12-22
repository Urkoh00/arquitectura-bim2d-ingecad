# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: prepara y aplica altas, bajas y cambios derivados sin alterar grupos propios del usuario.
from copy import deepcopy


def informacion(grupo):
    return (grupo.ext or {}).get("arquitectura_ingecad") or {}


def _techo(elemento):
    propietario = elemento.get("psets", {}).get("ARQ_IngeCAD", {}).get("Recinto")
    return (
        elemento["ifc_class"] == "IfcCovering"
        and propietario
        and elemento["id"] == propietario + "-techo"
    )


def _metadatos(grupo, preparado, firma):
    try:
        from ._arqbim_sync import huella
    except ImportError:  # cargado suelto, sin paquete
        from _arqbim_sync import huella

    datos = {**deepcopy(grupo.ext or {}), **deepcopy(preparado.ext or {})}
    marca = datos.setdefault("arquitectura_import", {})
    marca["signature"] = firma
    # La geometría recalculada es la nueva referencia de «movido o editado a mano».
    marca["geometry"] = huella(preparado)
    datos.pop("arquitectura_virtual_pending", None)
    return datos


def preparar(
    escena,
    raiz,
    grupos,
    anteriores,
    elementos,
    preparados,
    ayudas,
    registros,
    reserva,
    digest,
):
    """No toca la escena: incluso los grupos retirados se reutilizan solo al aplicar."""
    actuales = {}
    for grupo in grupos:
        identidad = informacion(grupo).get("source_id")
        if identidad is not None:
            if identidad in actuales:
                raise ValueError("Identidad de Arquitectura repetida dentro del modelo")
            actuales[identidad] = grupo
    cache = {
        clave: dict(reserva.get(clave, {}))
        for clave in ("grupos", "capas", "materiales")
    }
    nuevos = {
        informacion(g)["source_id"]: g
        for g in preparados.groups
        if informacion(g).get("source_id") in elementos
    }
    bajas = {
        identidad
        for identidad, elemento in anteriores.items()
        if _techo(elemento) and identidad not in elementos
    }
    for identidad in bajas:
        if identidad not in actuales:
            raise ValueError("Falta el grupo del falso techo que debe retirarse")
        grupo = actuales[identidad]
        if grupo.children:
            raise ValueError(
                "El falso techo contiene grupos propios; sepárelos antes de retirarlo"
            )
        cache["grupos"][(raiz.uid, identidad)] = grupo
    cambios = []
    altas = {}
    for identidad, preparado in nuevos.items():
        grupo = actuales.get(identidad)
        if grupo is None:
            if not _techo(elementos[identidad]):
                raise ValueError("Falta un grupo dependiente del modelo")
            grupo = cache["grupos"].get((raiz.uid, identidad), preparado)
            propietario = elementos[identidad]["psets"]["ARQ_IngeCAD"]["Recinto"]
            if propietario not in actuales:
                raise ValueError("Falta el recinto del falso techo nuevo")
            altas[propietario] = grupo
        if _techo(elementos[identidad]):
            cache["grupos"][(raiz.uid, identidad)] = grupo
        cambios.append(
            (
                grupo,
                preparado.mesh,
                preparado.ifc,
                _metadatos(grupo, preparado, digest(elementos[identidad])),
            )
        )
    for grupo, registro in zip(ayudas, registros):
        datos = deepcopy(grupo.ext)
        datos["arquitectura_ingecad"]["record"] = deepcopy(registro)
        datos.setdefault("arquitectura_import", {})["signature"] = digest(registro)
        datos.pop("arquitectura_virtual_pending", None)
        cambios.append((grupo, grupo.mesh, grupo.ifc, datos))
    listas = []
    for padre in [raiz, *grupos]:
        hijos = []
        for hijo in padre.children or []:
            identidad = informacion(hijo).get("source_id")
            if identidad in bajas:
                continue
            hijos.append(hijo)
            if identidad in altas:
                hijos.append(altas[identidad])
        if hijos != (padre.children or []):
            listas.append((padre, hijos))
    return {
        "cambios": cambios,
        "listas": listas,
        "cache": cache,
        "bajas": {actuales[i] for i in bajas},
        "preparados": preparados,
    }


def _recursos(escena, plan):
    """Solo se retiran recursos creados por esta derivación y que ya no tienen uso."""
    from core.layers import layer_of

    cache = plan["cache"]
    capas = list(escena.layers)
    nombres = {c.name for c in capas}
    for capa in plan["preparados"].layers:
        if capa.name not in nombres:
            capa = cache["capas"].setdefault(capa.name, capa)
            capas.append(capa)
            nombres.add(capa.name)
    materiales = dict(escena.materials)
    for nombre, material in plan["preparados"].materials.items():
        if nombre not in materiales:
            material = cache["materiales"].setdefault(nombre, material)
            materiales[nombre] = material
    usados = set()
    pinturas = set()

    def atributos(datos):
        if isinstance(datos, dict):
            for clave, valor in datos.items():
                if clave in ("mat", "back_mat") and isinstance(valor, str):
                    pinturas.add(valor)
                elif isinstance(valor, dict):
                    atributos(valor)

    def malla(mesh):
        for entidad in [*mesh.faces, *mesh.edges]:
            usados.add(layer_of(entidad))
            atributos(getattr(entidad, "attrs", {}))
            atributos(getattr(entidad, "material", {}))

    def recorrer(grupos):
        for grupo in grupos:
            usados.add(layer_of(grupo))
            atributos(getattr(grupo, "material", {}))
            material = (grupo.ifc or {}).get("material")
            if isinstance(material, str):
                pinturas.add(material)
            malla(grupo.mesh)
            recorrer(grupo.children or [])

    recorrer(escena.groups)
    malla(escena.mesh)
    for nombre in (
        "dimensions",
        "text_labels",
        "geo_paths",
        "geo_points",
        "image_planes",
    ):
        usados.update(layer_of(e) for e in getattr(escena, nombre))
    usados.add(escena.active_layer)
    capas = [c for c in capas if c.name not in cache["capas"] or c.name in usados]
    materiales = {
        n: m
        for n, m in materiales.items()
        if n not in cache["materiales"] or n in pinturas
    }
    return capas, materiales


def aplicar(escena, plan, reserva):
    """Un fallo de aplicación restaura grupos, jerarquía, capas, materiales y selección."""
    anteriores = [(g, g.mesh, g.ifc, g.ext) for g, *_ in plan["cambios"]]
    listas = [(g, g.children, g.xform) for g, _ in plan["listas"]]
    capas = escena.layers
    materiales = escena.materials
    seleccion = escena.selection
    completado = False
    try:
        for grupo, malla, etiqueta, datos in plan["cambios"]:
            grupo.mesh, grupo.ifc, grupo.ext = malla, etiqueta, datos
        for padre, hijos in plan["listas"]:
            padre.adopt(hijos)
        escena.layers, escena.materials = _recursos(escena, plan)
        escena.selection = escena.selection - plan["bajas"]
        completado = True
    finally:
        if not completado:
            for grupo, malla, etiqueta, datos in anteriores:
                grupo.mesh, grupo.ifc, grupo.ext = malla, etiqueta, datos
            for padre, hijos, matriz in listas:
                padre.children, padre.xform = hijos, matriz
            escena.layers, escena.materials, escena.selection = capas, materiales, seleccion
    reserva.clear()
    reserva.update(plan["cache"])
