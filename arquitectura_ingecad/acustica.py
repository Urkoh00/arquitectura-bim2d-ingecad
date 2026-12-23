# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: datos acústicos de las tipologías (masa, RA, RA,tr, mejoras de trasdosados, suelos y techos) y su origen.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Prestaciones acústicas de una tipología, sin interfaz.

El técnico las declara en TIPOLOGIAS (``tipo["acustica"]``), normalmente desde
el Catálogo de Elementos Constructivos o un ensayo, con su referencia. Lo
declarado prevalece; si falta, la masa sale de las capas por la densidad de la
biblioteca térmica y el RA, del catálogo del que procede la tipología. Un dato
que no se puede obtener queda en None con su motivo: nunca se supone.

Las usan las comprobaciones del DB-HR (``ruido_hr``) y el contrato .arqexp.
"""
from __future__ import annotations

import math

#: sistema constructivo (DB-HR, 3.1.2.3.1): decide la fila de la tabla 3.1 y el tipo de la 3.2
SISTEMAS = (("Sin declarar", ""), ("Fábrica o paneles pesados con apoyo directo", "fabrica"),
            ("Fábrica o paneles pesados con bandas elásticas", "fabrica_bandas"),
            ("Entramado autoportante", "entramado"))
#: tabla 3.3, nota (6): fachadas y medianerías de una hoja (1H) o de dos (2H)
CONDICIONES_FACHADA = (("Sin declarar", ""), ("Una hoja, o ventilada de fábrica u hormigón (1H)", "1H"),
                       ("Dos hojas (2H)", "2H"))
#: 3.1.2.3.4: trasdosado por las dos caras o por una sola (que pide 4 dBA más)
CARAS_TRASDOSADO = (("Por las dos caras", ""), ("Por una sola cara (+4 dBA)", "una"))
#: tabla 3.3, nota (4): sin declarar se supone entrevigado de poliestireno expandido (+4 dB de ΔLw)
ENTREVIGADO_EPS = (("Sin declarar (se supone que sí)", ""), ("Sí", "si"), ("No", "no"))
#: campos de opción y sus valores
OPCIONES = {"sistema": SISTEMAS, "condicion_fachada": CONDICIONES_FACHADA, "trasdosado_una_cara": CARAS_TRASDOSADO,
            "entrevigado_eps": ENTREVIGADO_EPS}
#: claves declarables por familia de tipologías y su rango admitido
NUMERICAS = {"masa_kg_m2": (1.0, 5000.0), "RA_dBA": (0.0, 100.0), "RA_tr_dBA": (0.0, 100.0),
             "RA_tr_huecos_dBA": (0.0, 100.0),
             "mejora_RA_dBA": (0.0, 40.0), "mejora_Lw_dB": (0.0, 60.0), "mejora_RA_suelo_dBA": (0.0, 40.0),
             "mejora_RA_techo_dBA": (0.0, 40.0)}
CAMPOS = {
    "muro": ("sistema", "masa_kg_m2", "RA_dBA", "mejora_RA_dBA", "trasdosado_una_cara", "RA_tr_dBA",
             "condicion_fachada", "referencia"),
    "forjado": ("masa_kg_m2", "RA_dBA", "mejora_Lw_dB", "mejora_RA_suelo_dBA", "mejora_RA_techo_dBA", "entrevigado_eps",
                "RA_tr_dBA", "referencia"),
    "cubierta": ("masa_kg_m2", "RA_dBA", "RA_tr_dBA", "RA_tr_huecos_dBA", "referencia"),
    "hueco": ("RA_dBA", "RA_tr_dBA", "referencia"),
    "pilar": (),
}
#: rótulos de la ficha y de la línea de órdenes
TITULOS = {
    "sistema": "Sistema acústico (DB-HR, 3.1.2.3.1)",
    "masa_kg_m2": "Masa del elemento base, sin trasdosados ni suelos flotantes (kg/m²; Sin_fijar: la de las capas)",
    "RA_dBA": "RA del elemento base (dBA; Sin_fijar: el del catálogo)",
    "mejora_RA_dBA": "Mejora ΔRA del trasdosado, aplicado por las dos caras (dBA; Sin_fijar: sin trasdosado)",
    "RA_tr_dBA": "RA,tr frente al ruido exterior (dBA; Sin_fijar: sin declarar)",
    "mejora_Lw_dB": "Mejora ΔLw del suelo flotante (dB; Sin_fijar: sin suelo flotante)",
    "mejora_RA_suelo_dBA": "Mejora ΔRA del suelo flotante (dBA; Sin_fijar: sin suelo flotante)",
    "mejora_RA_techo_dBA": "Mejora ΔRA del techo suspendido (dBA; Sin_fijar: sin techo suspendido)",
    "referencia": "De dónde salen los datos acústicos (catálogo, ensayo, fabricante)",
    "trasdosado_una_cara": "Trasdosado aplicado (DB-HR, 3.1.2.3.4)",
    "RA_tr_huecos_dBA": "RA,tr de sus ventanas de cubierta (dBA; Sin_fijar: sin declarar)",
    "condicion_fachada": "Fachada o medianería: una hoja (1H) o dos (2H) (tabla 3.3, nota 6)",
    "entrevigado_eps": "Entrevigado de poliestireno expandido (tabla 3.3, nota 4)",
}
SIN_RA = ("ARQBIM-CTEX no calcula el aislamiento acústico: declárelo en TIPOLOGIAS desde el Catálogo de Elementos "
          "Constructivos, un ensayo o el cálculo del DB-HR")
SIN_RA_TR = "sin RA,tr declarado en TIPOLOGIAS"


def _numero(valor, ruta, minimo, maximo):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
        raise ValueError(f"{ruta}: número")
    if not minimo <= valor <= maximo:
        raise ValueError(f"{ruta}: entre {minimo:g} y {maximo:g}")
    return float(valor)


def normalizar(familia, datos, nombre=""):
    """Copia validada de ``tipo['acustica']``; sin claves vacías. ValueError con el motivo."""
    if datos is None:
        return {}
    if not isinstance(datos, dict):
        raise ValueError(f"Tipología «{nombre}»: datos acústicos en diccionario")
    admitidas = CAMPOS.get(familia, ())
    sobran = sorted(set(datos) - set(admitidas))
    if sobran:
        raise ValueError(f"Tipología «{nombre}»: datos acústicos no admitidos: {', '.join(sobran)}")
    salida = {}
    for clave, valor in datos.items():
        if valor in (None, ""):
            continue
        ruta = f"Tipología «{nombre}»: {clave}"
        if clave in OPCIONES:
            admitidos = [v for _t, v in OPCIONES[clave] if v]
            if valor not in admitidos:
                raise ValueError(f"{ruta}: {', '.join(admitidos)}")
            salida[clave] = valor
        elif clave == "referencia":
            if not isinstance(valor, str):
                raise ValueError(f"{ruta}: texto")
            if valor.strip():
                salida[clave] = valor.strip()
        else:
            salida[clave] = _numero(valor, ruta, *NUMERICAS[clave])
    return salida


def masa_capas(tipo, termica):
    """(kg/m², motivo) de las capas × densidad de la biblioteca térmica; (None, motivo) si falta algo.

    Una capa de tipo resistencia (cámara de aire) no suma masa."""
    capas = tipo.get("layers") or []
    if not capas:
        return None, "el tipo no tiene capas"
    if termica is None:
        return None, "no hay biblioteca térmica cargada"
    from .biblioteca_termica import nombre_material

    total, faltan = 0.0, []
    for espesor, material in capas:
        nombre, _motivo = nombre_material(termica, material)
        datos = termica["materiales"].get(nombre) if nombre else None
        if datos is not None and datos.get("tipo") == "RESISTANCE":
            continue
        densidad = (datos or {}).get("densidad")
        if not isinstance(densidad, (int, float)) or densidad <= 0:
            faltan.append(str(material))
            continue
        total += float(espesor) * float(densidad)
    if faltan:
        return None, "sin densidad en la biblioteca térmica: " + ", ".join(dict.fromkeys(faltan))
    return total, ""


def prestaciones(tipo, termica, familia):
    """Masa y aislamiento de una tipología, cada valor con su origen («declarado», «calculo» o «catalogo»).

    ``familia`` es la del contrato: muros, pilares, forjados, cubiertas o huecos."""
    tipo = tipo or {}
    catalogo = tipo.get("catalogo") or {}
    declarado = tipo.get("acustica") or {}
    salida = {}
    masa, motivo = masa_capas(tipo, termica)
    catalogada = catalogo.get("masa_kg_m2")
    if isinstance(declarado.get("masa_kg_m2"), (int, float)):
        salida.update(masa_kg_m2=float(declarado["masa_kg_m2"]), masa_origen="declarado")
        if masa is not None:
            salida["masa_calculo_kg_m2"] = masa
    elif masa is not None:
        salida.update(masa_kg_m2=masa, masa_origen="calculo")
    elif isinstance(catalogada, (int, float)):
        salida.update(masa_kg_m2=float(catalogada), masa_origen="catalogo")
    else:
        salida.update(masa_kg_m2=None, masa_origen=None, masa_motivo=motivo)
    if isinstance(catalogada, (int, float)) and salida["masa_origen"] != "catalogo":
        salida["masa_catalogo_kg_m2"] = float(catalogada)    # para contrastar con el cálculo
    if isinstance(declarado.get("RA_dBA"), (int, float)):
        salida.update(RA_dBA=float(declarado["RA_dBA"]), RA_origen="declarado")
    elif isinstance(catalogo.get("RA_dBA"), (int, float)):
        salida.update(RA_dBA=float(catalogo["RA_dBA"]), RA_origen="catalogo")
    else:
        salida.update(RA_dBA=None, RA_origen=None, RA_motivo=SIN_RA)
    if familia in ("muros", "cubiertas", "huecos"):
        if isinstance(declarado.get("RA_tr_dBA"), (int, float)):
            salida.update(RA_tr_dBA=float(declarado["RA_tr_dBA"]), RA_tr_origen="declarado")
        else:
            salida.update(RA_tr_dBA=None, RA_tr_origen=None, RA_tr_motivo=SIN_RA_TR)
    if familia == "cubiertas":
        salida["RA_tr_huecos_dBA"] = declarado.get("RA_tr_huecos_dBA")
    if familia == "muros":
        salida["sistema_acustico"] = declarado.get("sistema") or None
        salida["mejora_RA_dBA"] = declarado.get("mejora_RA_dBA")
        salida["trasdosado_una_cara"] = declarado.get("trasdosado_una_cara") == "una"
        salida["condicion_fachada"] = declarado.get("condicion_fachada") or None
    if familia == "forjados":
        for clave in ("mejora_Lw_dB", "mejora_RA_suelo_dBA", "mejora_RA_techo_dBA"):
            salida[clave] = declarado.get(clave)
        salida["entrevigado_eps"] = {"si": True, "no": False}.get(declarado.get("entrevigado_eps"))
        if isinstance(declarado.get("RA_tr_dBA"), (int, float)):
            salida.update(RA_tr_dBA=float(declarado["RA_tr_dBA"]), RA_tr_origen="declarado")
        else:
            salida.update(RA_tr_dBA=None, RA_tr_origen=None, RA_tr_motivo=SIN_RA_TR)
        if isinstance(catalogo.get("Lnw_dB"), (int, float)):
            salida.update(Lnw_dB=float(catalogo["Lnw_dB"]), Lnw_origen="catalogo")
    if declarado.get("referencia"):
        salida["referencia_acustica"] = declarado["referencia"]
    return salida
