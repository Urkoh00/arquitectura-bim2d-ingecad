# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: contrato .arqexp v1: datos del proyecto, superficies, soluciones y comprobaciones para la memoria.
"""Expediente del proyecto (``.arqexp``), contrato ``arqbim-ctex.expediente/1``.

Es lo que lee MEMORIAS-CTEX para redactar la memoria. Ese programa no importa
código del plugin: solo lee este fichero. Por eso aquí no se calcula nada
nuevo. Se reúne lo que el plugin ya sabe:

* ``proyecto``: emplazamiento, zona climática, norte, usos y datos pendientes;
* ``niveles`` y ``superficies`` (cuadro de SUPERFICIES con su criterio);
* ``soluciones``: los tipos de muro, pilar, forjado, cubierta y hueco con sus
  capas, cuántos elementos del dibujo usan cada uno y sus prestaciones: la masa
  superficial (calculada con la biblioteca térmica o declarada por el catálogo)
  y el aislamiento acústico RA (solo el declarado: el plugin no lo calcula);
* ``envolvente``: la U de cada elemento con su límite (DB-HE 1);
* ``comprobaciones``: las filas de CUMPLIMIENTOCTE, con los elementos por su
  identidad BIM (no por el manejador del DXF, que cambia al guardar);
* ``normativa``: la edición de cada documento básico citado.

Nunca se presume un cumplimiento: una exigencia que el plugin no comprueba
sale como «NO COMPROBADO», y un bloque que no se puede leer va a
``incompletos`` con su motivo, sin dejar sin expediente al resto.

``huella_modelo`` es el SHA-256 de los datos BIM, de los parámetros y del
catálogo de niveles del dibujo: identifica la revisión del modelo. No depende
de la fecha ni del orden de las entidades. ``huella_contenido`` es el SHA-256
de todo lo exportado salvo la fecha y el generador: cambia también cuando el
resultado cambia por una fuente externa al dibujo (la biblioteca térmica). La
memoria está al día solo si coinciden las dos.

Una entidad con datos BIM ilegibles no se exporta: se declara en
``incompletos``. El expediente exige un dibujo en metros.

Sin dependencias de Qt.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import math
from pathlib import Path

from .incidencias_ejecucion import ERRORES_DATOS

ESQUEMA = "arqbim-ctex.expediente/1"
EXTENSION = ".arqexp"
ESTADOS = ("INCUMPLE", "PENDIENTE", "REVISAR", "CUMPLE", "NO APLICA", "NO COMPROBADO")
#: Origen de una comprobación: el cálculo del plugin. MEMORIAS-CTEX añade los suyos
#: («calculo_externo», «usuario») al completar el expediente; el plugin no los escribe.
ORIGEN = "calculo"
CLAVES = ("esquema", "generador", "fecha", "huella_modelo", "proyecto", "niveles", "superficies",
          "soluciones", "envolvente", "comprobaciones", "resumen", "normativa", "incompletos", "no_incluido")
#: Lo que el contrato v1 aún no lleva, para que la memoria lo pida en lugar de suponerlo.
NO_INCLUIDO = (
    "agentes del proyecto (promotor, proyectista y otros técnicos)",
    "referencia catastral y datos urbanísticos",
    "instalaciones calculadas (pluviales, saneamiento, agua caliente, fotovoltaica e iluminación)",
    "mediciones (BC3)",
    "documentos aportados (certificado energético, estudio geotécnico, cálculos externos)",
)
SIN_EDICION = "edición no registrada en ARQBIM-CTEX: indíquela en la memoria"
FAMILIAS = (("muros", "wall_types"), ("pilares", "column_types"), ("forjados", "slab_types"),
            ("cubiertas", "roof_types"), ("huecos", "opening_types"))
KIND_DE_FAMILIA = {"muros": ("wall",), "pilares": ("column",), "forjados": ("slab",),
                   "cubiertas": ("roof",), "huecos": ("opening",)}


def _json(valor):
    """Copia en tipos de JSON; un número no finito pasa a None (no hay dato)."""
    if isinstance(valor, dict):
        return {str(k): _json(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple, set, frozenset)):
        return [_json(v) for v in valor]
    if isinstance(valor, bool) or valor is None or isinstance(valor, (int, str)):
        return valor
    if isinstance(valor, float):
        return valor if math.isfinite(valor) else None
    return str(valor)


def _registros(dibujo):
    """[(entidad, metadatos)] de las entidades del plugin en el espacio modelo."""
    from .architectural import metadata

    salida = []
    for entidad in dibujo.modelspace():
        registro = metadata(entidad)
        if registro:
            salida.append((entidad, registro))
    return salida


def _ids(dibujo):
    return {r["id"] for _e, r in _registros(dibujo) if r.get("id")}


def _niveles_canonicos(dibujo):
    from .levels import load

    try:
        return json.dumps(_json(load(dibujo)), sort_keys=True, ensure_ascii=False)
    except ERRORES_DATOS as error:              # un catálogo dañado también es un estado distinto
        return "ilegible: " + str(error)


def huella(dibujo):
    """SHA-256 de los metadatos BIM (ordenados), de los parámetros y del catálogo de niveles."""
    from .parameters_arq import _raw

    registros = sorted((json.dumps(_json(r), sort_keys=True, ensure_ascii=False)
                        for _e, r in _registros(dibujo)))
    datos = {"elementos": registros, "parametros": _raw(dibujo) or "",
             "niveles": _niveles_canonicos(dibujo)}
    return hashlib.sha256(json.dumps(datos, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


#: Campos que no forman parte del contenido: cambian en cada exportación sin que cambie nada.
VOLATILES = ("fecha", "generador", "huella_contenido")


def huella_contenido(expediente):
    """SHA-256 de todo lo exportado salvo los campos volátiles.

    Cambia si cambia cualquier resultado, también por una fuente externa al
    dibujo (la biblioteca térmica, la edición normativa) que no altera la
    huella del modelo."""
    contenido = {k: v for k, v in expediente.items() if k not in VOLATILES}
    texto = json.dumps(contenido, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def _ilegibles(dibujo):
    """Entidades con datos BIM que no se pueden leer: se declaran, sin inventarles identidad."""
    from .architectural import ilegible

    return [f"{e.dxftype()} {e.dxf.handle} (capa {e.dxf.layer})" for e in dibujo.modelspace() if ilegible(e)]


def _bloque(nombre, funcion, incompletos):
    try:
        return funcion()
    except ERRORES_DATOS as error:
        incompletos.append({"bloque": nombre, "motivo": str(error)})
        return None


def _proyecto(valores):
    from . import datos_partida as DP

    general = valores["general"]
    return {
        "emplazamiento": DP.emplazamiento(general),
        "zona": {"invierno": general.get("zona_cte") or None, "verano": general.get("severidad_verano"),
                 "texto": DP.zona_texto(general)},
        "norte_grados": general.get("norte", 0.0),
        "datos_confirmados": bool(general.get("datos_partida_confirmados")),
        "usos": valores["usos"],
        "pendientes": DP.pendientes(valores),
    }


def _niveles(dibujo):
    from .levels import load

    return load(dibujo)


def _superficies(dibujo):
    from . import superficies

    filas, totales = superficies.table(dibujo)
    return {"criterio": superficies.DEFAULT, "recintos": filas, "totales": totales}


SIN_RA = ("ARQBIM-CTEX no calcula el aislamiento acústico: tómelo del Catálogo de Elementos "
          "Constructivos, de un ensayo o del cálculo del DB-HR")


def _masa(tipo, termica):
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


def _prestaciones(tipo, termica, familia):
    """Masa superficial y aislamiento acústico de un tipo, cada valor con su origen."""
    catalogo = tipo.get("catalogo") or {}
    masa, motivo = _masa(tipo, termica)
    declarada = catalogo.get("masa_kg_m2")
    salida = {"masa_kg_m2": masa, "masa_origen": "calculo" if masa is not None else None}
    if masa is None and isinstance(declarada, (int, float)):
        salida.update(masa_kg_m2=float(declarada), masa_origen="catalogo")
    elif masa is None:
        salida["masa_motivo"] = motivo
    if masa is not None and isinstance(declarada, (int, float)):
        salida["masa_catalogo_kg_m2"] = float(declarada)    # para contrastar con el cálculo
    ra = catalogo.get("RA_dBA")
    if isinstance(ra, (int, float)):
        salida.update(RA_dBA=float(ra), RA_origen="catalogo")
    else:
        salida.update(RA_dBA=None, RA_origen=None, RA_motivo=SIN_RA)
    if familia == "forjados" and isinstance(catalogo.get("Lnw_dB"), (int, float)):
        salida.update(Lnw_dB=float(catalogo["Lnw_dB"]), Lnw_origen="catalogo")
    return salida


def _termica():
    from . import biblioteca_termica

    return biblioteca_termica.cargar()


def _soluciones(dibujo, valores):
    usos = {}
    for _e, r in _registros(dibujo):
        nombre = r.get("type_name") or r.get("tipologia")
        if nombre:
            clave = (r.get("kind"), str(nombre))
            usos[clave] = usos.get(clave, 0) + 1
    salida = {}
    termica = _termica()
    for familia, campo in FAMILIAS:
        tipos = []
        for tipo in valores.get(campo) or []:
            nombre = str(tipo.get("name") or "")
            n = sum(usos.get((kind, nombre), 0) for kind in KIND_DE_FAMILIA[familia])
            tipos.append({"nombre": nombre, "elementos": n, "definicion": tipo,
                          "prestaciones": _prestaciones(tipo, termica, familia)})
        salida[familia] = tipos
    return salida


def _envolvente(dibujo):
    from . import he_envolvente

    return he_envolvente.filas(dibujo)


def _comprobaciones(documento, dibujo):
    from . import cumplimiento as C

    # Todas las entidades con identidad BIM (no solo las de la envolvente): rampas, escaleras…
    por_handle = {e.dxf.handle: r["id"] for e, r in _registros(dibujo) if r.get("id")}
    por_handle.update({h: i for i, h in C.manejadores_de(dibujo).items()})
    filas = []
    for f in C.evaluar(documento):
        detalle = [{"texto": d["texto"], "estado": d["estado"],
                    "elementos": [por_handle[h] for h in d["handles"] if h in por_handle]}
                   for d in f["detalle"]]
        filas.append({**{k: v for k, v in f.items() if k not in ("detalle", "semaforo")},
                      "detalle": detalle, "origen": ORIGEN})
    return filas


def _normativa(comprobaciones):
    from .normativa_fuentes import REVISADO, edicion

    # Una fila por documento citado. Sin edición registrada en el plugin, edición y revisión
    # van a null con el motivo: la memoria la pide en lugar de suponerla.
    filas = []
    for documento in dict.fromkeys(c["documento"] for c in comprobaciones):
        texto = edicion(documento)
        filas.append({"documento": documento, "edicion": texto or None,
                      "revisado": REVISADO if texto else None,
                      **({} if texto else {"motivo": SIN_EDICION})})
    return filas


def _resumen(comprobaciones):
    from . import cumplimiento as C

    exigencias = [c for c in comprobaciones if not c.get("ayuda")]
    cuenta = {}
    for c in exigencias:
        cuenta[c["estado"]] = cuenta.get(c["estado"], 0) + 1
    return {"estado": C.peor([c["estado"] for c in exigencias]), "por_estado": cuenta}


def construir(documento, *, ahora=None):
    """Diccionario del expediente para el documento de IngeCAD (``documento.doc`` es el DXF)."""
    from . import _VERSION
    from .parameters_arq import load_defaults

    from .unidades_exportacion import exigir_metros

    dibujo = documento.doc
    exigir_metros(dibujo, "EXPEDIENTEARQ")      # todo el contrato está en metros
    valores = load_defaults(documento)
    incompletos = []
    ilegibles = _ilegibles(dibujo)
    if ilegibles:
        incompletos.append({"bloque": "entidades", "motivo": f"{len(ilegibles)} con datos BIM ilegibles, "
                            "no exportadas: " + "; ".join(ilegibles[:20]) + ("…" if len(ilegibles) > 20 else "")})
    comprobaciones = _bloque("comprobaciones", lambda: _comprobaciones(documento, dibujo), incompletos) or []
    expediente = {
        "esquema": ESQUEMA,
        "generador": {"programa": "ARQBIM-CTEX", "version": _VERSION},
        "fecha": (ahora or datetime.datetime.now()).isoformat(timespec="seconds"),
        "huella_modelo": huella(dibujo),
        "proyecto": _bloque("proyecto", lambda: _proyecto(valores), incompletos),
        "niveles": _bloque("niveles", lambda: _niveles(dibujo), incompletos),
        "superficies": _bloque("superficies", lambda: _superficies(dibujo), incompletos),
        "soluciones": _bloque("soluciones", lambda: _soluciones(dibujo, valores), incompletos),
        "envolvente": _bloque("envolvente", lambda: _envolvente(dibujo), incompletos),
        "comprobaciones": comprobaciones,
        "resumen": _resumen(comprobaciones),
        "normativa": _normativa(comprobaciones),
        "incompletos": incompletos,
        "no_incluido": list(NO_INCLUIDO),
    }
    expediente = _json(expediente)
    expediente["huella_contenido"] = huella_contenido(expediente)
    return expediente


#: Tipo de cada clave de primer nivel: (tipos admitidos, admite null).
TIPOS = {"esquema": (str, False), "generador": (dict, False), "fecha": (str, False),
         "huella_modelo": (str, False), "proyecto": (dict, True), "niveles": (dict, True),
         "superficies": (dict, True), "soluciones": (dict, True), "envolvente": (list, True),
         "comprobaciones": (list, False), "resumen": (dict, False), "normativa": (list, False),
         "incompletos": (list, False), "no_incluido": (list, False), "huella_contenido": (str, False)}
CAMPOS_COMPROBACION = ("clave", "documento", "exigencia", "articulo", "estado", "origen", "detalle")


def _es_huella(valor):
    return isinstance(valor, str) and len(valor) == 64 and all(c in "0123456789abcdef" for c in valor)


def _validar_comprobacion(i, c, errores):
    if not isinstance(c, dict):
        errores.append(f"comprobación {i}: no es un objeto")
        return
    for campo in CAMPOS_COMPROBACION:
        if campo not in c:
            errores.append(f"comprobación {i}: falta «{campo}»")
    if "estado" in c and c["estado"] not in ESTADOS:
        errores.append(f"comprobación {i} ({c.get('clave')}): estado «{c.get('estado')}» desconocido")
    for campo in ("clave", "documento", "exigencia", "articulo", "origen"):
        if campo in c and not isinstance(c[campo], str):
            errores.append(f"comprobación {i}: «{campo}» debe ser texto")
    detalle = c.get("detalle", [])
    if not isinstance(detalle, list):
        errores.append(f"comprobación {i}: «detalle» debe ser una lista")
        return
    for j, d in enumerate(detalle):
        if not isinstance(d, dict) or not isinstance(d.get("elementos", []), list) \
                or not all(isinstance(x, str) for x in d.get("elementos", [])):
            errores.append(f"comprobación {i}, detalle {j}: debe ser un objeto con «elementos» como lista de textos")
        elif d.get("estado") not in ESTADOS:
            errores.append(f"comprobación {i}, detalle {j}: estado «{d.get('estado')}» desconocido")


def validar(expediente):
    """Lista de errores de forma del expediente (vacía si cumple el contrato v1).

    Comprueba el esquema, la presencia y el tipo de cada clave, la forma de cada
    comprobación y de su detalle, los estados, una fila de normativa por
    documento citado y las huellas. Nunca lanza una excepción por un dato mal
    formado: lo devuelve como error. Admite claves que no conoce (contrato /1).
    ``huella_contenido`` es opcional en ficheros anteriores a la 1.49.63."""
    if not isinstance(expediente, dict):
        return ["el expediente no es un objeto JSON"]
    errores = []
    if expediente.get("esquema") != ESQUEMA:
        errores.append(f"esquema «{expediente.get('esquema')}»: se esperaba «{ESQUEMA}»")
    for clave, (tipo, nulo) in TIPOS.items():
        if clave not in expediente:
            if clave != "huella_contenido":
                errores.append(f"falta la clave «{clave}»")
            continue
        valor = expediente[clave]
        if valor is None and nulo:
            continue
        if not isinstance(valor, tipo) or isinstance(valor, bool):
            errores.append(f"«{clave}» debe ser {'un objeto' if tipo is dict else 'una lista' if tipo is list else 'texto'}"
                           + (" o null" if nulo else ""))
    generador = expediente.get("generador")
    if isinstance(generador, dict) and not all(isinstance(generador.get(k), str) for k in ("programa", "version")):
        errores.append("«generador» debe llevar «programa» y «version» como texto")
    for clave in ("huella_modelo", "huella_contenido"):
        if isinstance(expediente.get(clave), str) and not _es_huella(expediente[clave]):
            errores.append(f"«{clave}» debe ser un SHA-256 en hexadecimal (64 caracteres)")
    if isinstance(expediente.get("huella_contenido"), str) and _es_huella(expediente["huella_contenido"]) \
            and expediente["huella_contenido"] != huella_contenido(expediente):
        errores.append("«huella_contenido» no corresponde al contenido: el fichero se ha modificado")
    niveles = expediente.get("niveles")
    if isinstance(niveles, dict) and not isinstance(niveles.get("levels"), list):
        errores.append("«niveles» debe llevar «levels» como lista")
    comprobaciones = expediente.get("comprobaciones")
    comprobaciones = comprobaciones if isinstance(comprobaciones, list) else []
    for i, c in enumerate(comprobaciones):
        _validar_comprobacion(i, c, errores)
    for nombre in ("normativa", "incompletos"):
        filas = expediente.get(nombre)
        if isinstance(filas, list) and not all(isinstance(f, dict) for f in filas):
            errores.append(f"cada fila de «{nombre}» debe ser un objeto")
    if isinstance(expediente.get("no_incluido"), list) and not all(isinstance(t, str) for t in expediente["no_incluido"]):
        errores.append("«no_incluido» debe ser una lista de textos")
    citados = {c.get("documento") for c in comprobaciones if isinstance(c, dict)}
    normativa = expediente.get("normativa") if isinstance(expediente.get("normativa"), list) else []
    listados = {n.get("documento") for n in normativa if isinstance(n, dict)}
    for documento in sorted(d for d in citados - listados if isinstance(d, str)):
        errores.append(f"la normativa no recoge «{documento}», citado en las comprobaciones")
    return errores


def ruta_sugerida(documento):
    ruta = getattr(documento, "path", None)
    return Path(ruta).with_suffix(EXTENSION) if ruta else Path("expediente" + EXTENSION)


def escribir(documento, ruta=None):
    """Escribe el expediente de forma atómica. Devuelve {'ruta', 'expediente'}."""
    from .escritura import abrir_atomico

    ruta = Path(ruta) if ruta else ruta_sugerida(documento)
    if ruta.suffix.lower() != EXTENSION:
        ruta = ruta.with_name(ruta.name + EXTENSION)
    expediente = construir(documento)
    errores = validar(expediente)
    if errores:
        raise ValueError("el expediente no cumple su contrato: " + "; ".join(errores))
    with abrir_atomico(ruta, modo_json=True) as fichero:
        json.dump(expediente, fichero, ensure_ascii=False, indent=1, sort_keys=False)
        fichero.write("\n")
    return {"ruta": ruta, "expediente": expediente}
