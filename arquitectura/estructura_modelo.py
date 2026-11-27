# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: deriva luces, cargas y reacciones de R34 según el esquema par-hilera declarado.
import math
from copy import deepcopy

from . import cubiertas as C
from . import cubiertas_estructura as E
from . import estructura_calculo as calculo
from . import estructura_catalogo as catalogo
from . import estructura_secciones as secciones
from .geom import dominio_cubierta as D
from .geom.soldadura import TOLERANCIA

ESQUEMA = "arq.verificacion-estructura/v1"
FAMILIAS = (
    ("Todas las familias", "todas"),
    ("Tubulares SHS/RHS", "tubulares"),
    ("SHS", "SHS"),
    ("RHS", "RHS"),
    ("IPE", "IPE"),
    ("HEB", "HEB"),
    ("UPN", "UPN"),
    ("Rectangulares de madera", "rect"),
)

COLUMNAS = (
    "papel",
    "perfil",
    "estado",
    "luz",
    "sigma",
    "fd",
    "aprovechamiento",
    "flecha",
    "flecha_limite",
    "motivo",
)

TITULOS = (
    "Papel",
    "Sección",
    "Estado",
    "Luz (m)",
    "σ (MPa)",
    "fd (MPa)",
    "Uso (%)",
    "Flecha (mm)",
    "Límite (mm)",
    "Motivo",
)


def lineas(resultado):
    salida = [resultado["alcance"], " | ".join(TITULOS)]
    for fila in resultado["grupos"]:
        salida.append(
            " | ".join(
                f"{fila[k]:.6g}"
                if isinstance(fila.get(k), float)
                else str(fila.get(k, ""))
                for k in COLUMNAS
            )
        )
    return salida


def configuracion(modelo, biblioteca=None):
    anterior = modelo.get("structure", {}).get("verification")
    if anterior:
        config = deepcopy(anterior)
        config.setdefault("families", {papel: "todas" for papel in E.PAPELES})
        return config
    materiales = (biblioteca or {}).get("materiales", {})
    return {
        "schema": ESQUEMA,
        "scheme": "par-hilera",
        "snow": 0.0,
        "wind": 0.0,
        "deflection_ratio": 300,
        "densities": {
            capa["material"]: materiales.get(capa["material"], {}).get("densidad")
            or 0.0
            for capa in modelo["layers"]
        },
        "declared_supports": [],
        "families": {papel: "todas" for papel in E.PAPELES},
    }


def validar_configuracion(config):
    if not isinstance(config, dict) or config.get("schema") != ESQUEMA:
        raise ValueError("Esquema de verificación desconocido")
    if config.get("scheme") != "par-hilera":
        raise ValueError(
            "El esquema de correas requiere apoyos declarados; aún no se activa"
        )
    for clave in ("snow", "wind"):
        catalogo.numero(config.get(clave), clave, admitir_minimo=True)
    if type(config.get("deflection_ratio")) is not int or config[
        "deflection_ratio"
    ] not in (300, 400):
        raise ValueError("Relación de flecha no válida")
    if not isinstance(config.get("densities"), dict):
        raise ValueError("Densidades de proyecto no válidas")
    for valor in config["densities"].values():
        catalogo.numero(valor, "Densidad", admitir_minimo=True)
    familias = config.get("families", {papel: "todas" for papel in E.PAPELES})
    if not isinstance(familias, dict) or set(familias) != set(E.PAPELES):
        raise ValueError("Se requiere una familia admisible para cada papel")
    if any(
        not isinstance(valor, str) or valor not in {codigo for _, codigo in FAMILIAS}
        for valor in familias.values()
    ):
        raise ValueError("Familia admisible desconocida")
    # El enganche conserva identificadores; no acepta coordenadas sueltas
    # ni activa automáticamente enlaces resistentes de una fase posterior.
    if config.get("declared_supports", []) != []:
        raise ValueError(
            "La declaración de nuevos apoyos requiere resolver sus enlaces"
        )


def _area_triangular(modelo, pieza, faceta):
    base = C.base_local(faceta)
    inferior, superior = sorted((pieza["a"], pieza["b"]), key=lambda p: p[2])
    delta_s = math.fsum(
        (superior[i] - inferior[i]) * base["eje_s"][i] for i in range(2)
    )
    tercero = [inferior[i] + delta_s * base["eje_s"][i] for i in range(2)]
    triangulo = [inferior[:2], tercero, superior[:2]]
    if D.area(triangulo) < 0:
        triangulo.reverse()
    if abs(D.area(triangulo)) <= TOLERANCIA**2:
        return 0.0
    intersecciones = [
        D.interseccion(celda, triangulo)
        for celda in D.celdas(faceta["outer"], faceta["holes"])
    ]
    return math.fsum(abs(D.area(pieza)) for pieza in intersecciones if pieza) / 2


def preparar(modelo):
    """Fuente única, sin escribir en ella ni volver a generar la retícula."""
    config = configuracion(modelo)
    validar_configuracion(config)
    biblioteca = {
        "materiales": {
            nombre: {"densidad": valor} for nombre, valor in config["densities"].items()
        }
    }
    facetas = {f["id"]: f for f in modelo["solution"]["facets"]}
    peso_por_pano = {}
    motivos = []
    try:
        peso_normal = calculo.peso_paquete(modelo["layers"], biblioteca)
        for identificador, faceta in facetas.items():
            factor = math.sqrt(
                1 + math.fsum(v * v for v in faceta["plane"]["gradient"])
            )
            peso_por_pano[identificador] = peso_normal * (
                factor if modelo["thickness"]["direction"] == "normal" else 1.0
            )
    except ValueError as error:
        motivos.append(str(error))
    piezas = E.generar(modelo)
    casos = {}
    variable = max(config["snow"], config["wind"])
    for pieza in piezas:
        luz = math.dist(pieza["a"], pieza["b"])
        coseno = math.dist(pieza["a"][:2], pieza["b"][:2]) / luz
        caso = {
            "id": pieza["id"],
            "papel": pieza["role"],
            "luz": luz,
            "pieza": pieza,
            "coseno": coseno,
            "G": secciones.masa_lineal(pieza["profile"]) * 0.00981,
            "Q": 0.0,
            "gradiente_g": 0.0,
            "gradiente_q": 0.0,
            "puntuales": [],
            "motivos": list(motivos),
            "area_tributaria": 0.0,
            "apoyos": "Extremos acreditados por el esquema par-hilera",
        }
        if pieza["role"] == "par":
            ancho = modelo["structure"]["spacing_s"]
            caso["ancho_tributario"] = ancho
            caso["area_tributaria"] = ancho * luz * coseno
            caso["G"] += peso_por_pano.get(pieza["facet_ids"][0], 0.0) * ancho * coseno
            caso["Q"] = variable * ancho * coseno
        elif pieza["role"] == "lima":
            carga_g = 0.0
            carga_q = 0.0
            for identificador in pieza["facet_ids"]:
                superficie = _area_triangular(modelo, pieza, facetas[identificador])
                caso["area_tributaria"] += superficie
                carga_g += superficie * peso_por_pano.get(identificador, 0.0)
                carga_q += superficie * variable
            caso["ancho_tributario"] = caso["area_tributaria"] / luz
            signo = 1 if pieza["b"][2] > pieza["a"][2] else -1
            caso["gradiente_g"] = signo * 2 * carga_g / luz**2
            caso["gradiente_q"] = signo * 2 * carga_q / luz**2
            if signo < 0:
                caso["G"] += 2 * carga_g / luz
                caso["Q"] += 2 * carga_q / luz
        else:
            caso["ancho_tributario"] = 0.0
        if pieza["role"] == "correa":
            caso["motivos"].append(
                "Correa secundaria: no tiene apoyos transversales declarados"
            )
        casos[pieza["id"]] = caso

    from .estructura_enlaces import transferir

    transferir(modelo, casos)
    return casos, config


def comprobar_caso(caso, perfil, config):
    coseno = caso["coseno"]
    peso_anterior = secciones.masa_lineal(caso["pieza"]["profile"]) * 0.00981
    permanente = (caso["G"] - peso_anterior + perfil["peso"] * 0.00981) * coseno
    return calculo.verificar_acciones(
        perfil,
        caso["luz"],
        permanente,
        caso["Q"] * coseno,
        [(x, g * coseno, q * coseno) for x, g, q in caso["puntuales"]],
        config["deflection_ratio"],
        caso["gradiente_g"] * coseno,
        caso["gradiente_q"] * coseno,
    )


def verificar(modelo, apoyos=None):
    """apoyos resuelve los IDs de soporte de cada extremo; no modifica el modelo."""
    if not modelo.get("structure", {}).get("enabled"):
        return {"grupos": [], "por_barra": [], "alcance": calculo.ALCANCE}
    casos, config = preparar(modelo)
    filas = []
    for caso in casos.values():
        if caso["papel"] == "cumbrera":
            soportes = apoyos(caso["pieza"]) if apoyos else None
            if not soportes or len(soportes) != 2 or not all(soportes):
                caso["motivos"].append(
                    "Cumbrera sin dos hastiales o pilares acreditados"
                )
            else:
                caso["apoyos"] = " / ".join(str(soporte) for soporte in soportes)
        perfil = caso["pieza"]["profile"]
        fila = {
            "id": caso["id"],
            "papel": caso["papel"],
            "luz": caso["luz"],
            "ancho_tributario": caso["ancho_tributario"],
            "area_tributaria": caso["area_tributaria"],
            "apoyos": caso["apoyos"],
            "perfil": perfil.get("catalogue_code") or "a medida",
            "motivo": "; ".join(dict.fromkeys(caso["motivos"])),
            "estado": "SIN DATOS",
            "datos_cargas_y_apoyos": not caso["motivos"],
        }
        try:
            propiedades = secciones.propiedades(perfil)
        except ValueError as error:
            fila["motivo"] += ("; " if fila["motivo"] else "") + str(error)
        else:
            if not caso["motivos"]:
                fila.update(comprobar_caso(caso, propiedades, config))
        fila["datos_cargas_y_apoyos"] = not caso["motivos"]
        filas.append(fila)
    grupos = {}
    for fila in filas:
        perfil = casos[fila["id"]]["pieza"]["profile"]
        clave = (
            fila["papel"],
            perfil.get("catalogue_code", ""),
            perfil.get("resistance_class", ""),
            perfil["width"],
            perfil["height"],
            perfil["density"],
            perfil["material"],
        )
        grupos.setdefault(clave, []).append(fila)
    resumen = []
    for clave, miembros in sorted(grupos.items()):
        sin_datos = [f for f in miembros if f["estado"] == "SIN DATOS"]
        critico = max(
            miembros,
            key=lambda f: max(
                f.get("aprovechamiento", 0) / 100,
                f.get("flecha", 0) / f.get("flecha_limite", 1),
            ),
        )
        grupo = {
            **critico,
            "piezas": len(miembros),
            "luz_maxima": max(f["luz"] for f in miembros),
            "miembros": [f["id"] for f in miembros],
        }
        grupo["datos_cargas_y_apoyos"] = all(
            f["datos_cargas_y_apoyos"] for f in miembros
        )
        if sin_datos:
            grupo.update(
                estado="SIN DATOS",
                motivo="; ".join(sorted({f["motivo"] for f in sin_datos})),
            )
        resumen.append(grupo)
    return {"grupos": resumen, "por_barra": filas, "alcance": calculo.ALCANCE}


def candidatos(modelo, papel):
    material = modelo["structure"]["profiles"][papel]["material"]
    familia = configuracion(modelo)["families"][papel]
    formas = ("SHS", "RHS") if familia == "tubulares" else (familia,)
    return sorted(
        (
            p
            for p in catalogo.catalogo()
            if p["material"] == material
            and (familia == "todas" or p["forma"] in formas)
        ),
        key=lambda p: (p["area"], p["peso"], p["code"]),
    )


def proponer(modelo, apoyos=None):
    propuestas = []
    trabajo = deepcopy(modelo)
    for papel in ("par", "brochal", "lima", "cumbrera"):
        grupos = [
            g for g in verificar(trabajo, apoyos)["grupos"] if g["papel"] == papel
        ]
        if not grupos or not all(g.get("datos_cargas_y_apoyos") for g in grupos):
            continue
        for candidato in candidatos(trabajo, papel):
            asignado = secciones.asignar(candidato["code"])
            prueba = deepcopy(trabajo)
            prueba["structure"]["profiles"][papel] = asignado
            prueba = C.resolver(prueba)
            resultados = [
                f for f in verificar(prueba, apoyos)["grupos"] if f["papel"] == papel
            ]
            if resultados and all(f["estado"] == "OK" for f in resultados):
                propuestas.append(
                    {"papel": papel, "codigo": candidato["code"], "perfil": asignado}
                )
                trabajo = prueba
                break
    return propuestas
