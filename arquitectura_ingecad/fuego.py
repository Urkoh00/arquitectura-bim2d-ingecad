# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: clase de resistencia al fuego de cada elemento: lectura, comparación y paso al contrato.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Resistencia al fuego declarada: «EI 60», «REI 120», «R 90», «E 30», «EI2 60-C5».

Se guarda en ``resistencia_fuego``, como texto, en la tipología o en el propio
elemento; el del elemento prevalece. El plugin no la calcula: la da el
fabricante, el catálogo o el Anejo del DB-SI que corresponda. Sin Qt.
"""
from __future__ import annotations

import re

CAMPO = "resistencia_fuego"
MINUTOS = (15, 20, 30, 45, 60, 90, 120, 180, 240)
KINDS = ("wall", "opening", "column", "slab", "elevator")
_FORMA = re.compile(r"(R?E?I?)([12₁₂])?\s*[- ]?\s*(\d{2,3})(?:\s*-\s*C\s*([0-5]))?", re.I)
EJEMPLOS = "EI 60, REI 120, R 90, E 30 o, en puertas, EI2 60-C5"


def leer(texto):
    """{'letras', 'sub', 'minutos', 'cierre'} de una clase escrita; ValueError si no lo es."""
    caso = _FORMA.fullmatch(" ".join(str(texto or "").split()))
    letras = caso[1].upper() if caso else ""
    if letras not in ("R", "E", "RE", "EI", "REI") or int(caso[3]) not in MINUTOS or (caso[2] and letras != "EI"):
        raise ValueError(f"Resistencia al fuego «{texto}» no válida: escriba, por ejemplo, {EJEMPLOS}")
    return {"letras": letras, "sub": {"₁": "1", "₂": "2"}.get(caso[2], caso[2] or ""), "minutos": int(caso[3]),
            "cierre": None if caso[4] is None else int(caso[4])}


def normalizar(texto, kind=None):
    """La clase en su forma única. Una puerta declarada EI se entiende EI2, que es su ensayo habitual."""
    clase = leer(texto)
    if kind == "opening" and clase["letras"] == "EI" and not clase["sub"]:
        clase["sub"] = "2"
    if kind not in (None, "opening") and clase["cierre"] is not None:
        raise ValueError("El cierre automático (C) solo se declara en puertas")
    if kind == "column" and clase["letras"] != "R":
        raise ValueError("Un pilar solo tiene resistencia portante: por ejemplo, R 90")
    return (f"{clase['letras']}{clase['sub']} {clase['minutos']}"
            + (f"-C{clase['cierre']}" if clase["cierre"] is not None else ""))


def cumple(texto, letras, minutos, cierre=None):
    """La clase declarada alcanza ``letras`` durante ``minutos`` (y el cierre, si se pide)."""
    clase = leer(texto)
    return (set(letras) <= set(clase["letras"]) and clase["minutos"] >= minutos
            and (cierre is None or (clase["cierre"] or 0) >= cierre))


def problemas(registro):
    """Para la validación de fuentes: lista vacía si la clase es válida o no hay."""
    if not registro.get(CAMPO):
        return []
    try:
        normalizar(registro[CAMPO], registro.get("kind"))
    except ValueError as error:
        return [str(error)]
    return []


class Declaradas:
    """Clase de cada elemento del dibujo, con la de su tipología por defecto.

    Sirve para cualquier dato que siga esa regla: ``campo`` es su nombre y
    ``leer(texto, kind)`` lo valida."""

    def __init__(self, valores, campo=CAMPO, leer=None):
        from .tipologias import FAMILIA_DE_KIND, lista, tipologia_de

        self._familia, self._de = FAMILIA_DE_KIND, tipologia_de
        self._valores, self._vistas = valores, {}
        self._campo, self._leer = campo, leer or normalizar
        self._hay = {familia: any(t.get(campo) for t in lista(valores, familia))
                     for familia in FAMILIA_DE_KIND.values()}

    def de(self, registro):
        """(clase, 'elemento'|'tipo'|'') del registro; una clase mal escrita cuenta como sin declarar."""
        kind = registro.get("kind")
        texto, origen = registro.get(self._campo), "elemento"
        familia = self._familia.get(kind)
        if not texto and familia and self._hay[familia]:
            clave = (familia, registro.get("tipologia"), registro.get("type_name"))
            if clave not in self._vistas:
                tipo, _motivo = self._de(self._valores, familia, registro)
                self._vistas[clave] = (tipo or {}).get(self._campo)
            texto, origen = self._vistas[clave], "tipo"
        if not texto:
            return "", ""
        try:
            return self._leer(texto, kind), origen
        except ValueError:
            return "", ""


def aplicar_al_contrato(registros, elementos, valores):
    """Pone ``FireRating`` en el Pset común de los elementos que tienen clase."""
    from .exchange import PSET

    declaradas = Declaradas(valores)
    for elemento in elementos:
        registro = registros.get(elemento.get("id"))
        pset = {**PSET, "IfcSlab": "Pset_SlabCommon"}.get(elemento["ifc_class"])
        if registro is None or pset is None or registro.get("kind") not in KINDS:
            continue
        clase, _origen = declaradas.de(registro)
        if clase:
            elemento.setdefault("psets", {}).setdefault(pset, {})["FireRating"] = clase
    return elementos


# --- reacción al fuego ---------------------------------------------------------------

REACCION, REACCION_CAMARA = "reaccion_fuego", "reaccion_camara"
CLASES = "A1 A2 B C D E F".split()
EJEMPLO_REACCION = "B-s3,d0, A2-s1,d0 o A1"
_REACCION = re.compile(r"(A1|A2|B|C|D|E|F)(?:\s*-?\s*s\s*([123])\s*[,;.\- ]?\s*d\s*([012]))?(?:-d([2]))?", re.I)


def leer_reaccion(texto):
    """(letra, s, d) de una euroclase de paredes («B-s3,d0»); ValueError si no lo es."""
    caso = _REACCION.fullmatch(" ".join(str(texto or "").split()))
    letra = caso[1].upper() if caso else ""
    completa = caso is not None and caso[2] is not None
    if not caso or completa != (letra in ("A2", "B", "C", "D")) or (caso[4] and letra != "E"):
        raise ValueError(f"Reacción al fuego «{texto}» no válida: escriba, por ejemplo, {EJEMPLO_REACCION}")
    return letra, int(caso[2] or 0), int(caso[3] or caso[4] or 0)


def normalizar_reaccion(texto):
    letra, s, d = leer_reaccion(texto)
    return f"{letra}-s{s},d{d}" if s else letra + ("-d2" if d else "")


def cumple_reaccion(texto, minima):
    """La euroclase es al menos tan buena como ``minima`` en las tres escalas."""
    (letra, s, d), (pide, hasta_s, hasta_d) = leer_reaccion(texto), leer_reaccion(minima)
    if letra == "A1":
        return True
    return CLASES.index(letra) <= CLASES.index(pide) and (letra not in "EF") and s <= hasta_s and d <= hasta_d
