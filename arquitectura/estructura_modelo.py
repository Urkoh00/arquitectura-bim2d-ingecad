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
        return deepcopy(anterior)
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
    # El enganche conserva identificadores; no acepta coordenadas sueltas
    # ni activa automáticamente enlaces resistentes de una fase posterior.
    if config.get("declared_supports", []) != []:
        raise ValueError(
            "La declaración de nuevos apoyos requiere resolver sus enlaces"
        )


def _parametro(punto, pieza):
    vector = [pieza["b"][i] - pieza["a"][i] for i in range(2)]
    cuadrado = math.fsum(v * v for v in vector)
    return (
        math.fsum((punto[i] - pieza["a"][i]) * vector[i] for i in range(2)) / cuadrado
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

    for brochal in [c for c in casos.values() if c["papel"] == "brochal"]:
        for punto in (brochal["pieza"]["a"], brochal["pieza"]["b"]):
            enlaces = [
                c
                for c in casos.values()
                if c["id"] != brochal["id"]
                and c["papel"] in ("par", "lima", "brochal")
                and set(c["pieza"]["facet_ids"]) & set(brochal["pieza"]["facet_ids"])
                and D.en_tramo(punto[:2], c["pieza"]["a"][:2], c["pieza"]["b"][:2])
                and min(
                    math.dist(punto[:2], c["pieza"]["a"][:2]),
                    math.dist(punto[:2], c["pieza"]["b"][:2]),
                )
                > TOLERANCIA
            ]
            if not enlaces:
                brochal["motivos"].append(
                    "Brochal de R34 sin enlace resuelto a sus miembros de apoyo"
                )

    # Solo se transfieren cargas a miembros que reciben el extremo del par.
    # Un cruce interior con una correa nunca entra en esta consulta.
    for par in [c for c in casos.values() if c["papel"] == "par"]:
        for punto in (par["pieza"]["a"], par["pieza"]["b"]):
            receptores = [
                c
                for c in casos.values()
                if c["papel"] in ("brochal", "cumbrera", "lima")
                and set(c["pieza"]["facet_ids"]) & set(par["pieza"]["facet_ids"])
                and D.en_tramo(punto[:2], c["pieza"]["a"][:2], c["pieza"]["b"][:2])
            ]
            if len(receptores) != 1:
                if len(receptores) > 1:
                    for receptor in receptores:
                        receptor["motivos"].append(
                            "Reacción en encuentro ambiguo: falta el enlace resistente"
                        )
                if any(
                    D.en_tramo(punto[:2], a, b)
                    for anillo in modelo["solution"]["holes"]
                    for a, b in D.segmentos(anillo)
                ):
                    par["motivos"].append(
                        "Par interrumpido por hueco sin brochal de R34 enlazado"
                    )
                continue
            receptor = receptores[0]
            if receptor["papel"] == "brochal" and any(
                "enlace" in motivo for motivo in receptor["motivos"]
            ):
                par["motivos"].append(
                    "El brochal receptor no tiene sus apoyos enlazados en R34"
                )
            posicion = (
                max(0.0, min(1.0, _parametro(punto, receptor["pieza"])))
                * receptor["luz"]
            )
            if receptor["papel"] == "lima":
                # Su cubierta ya está integrada por el medio triángulo exacto.
                carga_g = (
                    secciones.masa_lineal(par["pieza"]["profile"])
                    * 0.00981
                    * par["luz"]
                    / 2
                )
                carga_q = 0.0
            else:
                carga_g = par["G"] * par["luz"] / 2
                carga_q = par["Q"] * par["luz"] / 2
            receptor["puntuales"].append((posicion, carga_g, carga_q))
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


def proponer(modelo, apoyos=None):
    propuestas = []
    trabajo = deepcopy(modelo)
    for papel in ("par", "brochal", "lima", "cumbrera"):
        grupos = [
            g for g in verificar(trabajo, apoyos)["grupos"] if g["papel"] == papel
        ]
        if not grupos or not all(g.get("datos_cargas_y_apoyos") for g in grupos):
            continue
        material = trabajo["structure"]["profiles"][papel]["material"]
        for candidato in sorted(
            (p for p in catalogo.catalogo() if p["material"] == material),
            key=lambda p: (p["area"], p["peso"], p["code"]),
        ):
            try:
                asignado = secciones.asignar(candidato["code"])
            except ValueError:
                continue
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
