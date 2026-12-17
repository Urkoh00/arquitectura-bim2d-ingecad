# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: LINEASAMURO: papel probable de una capa por su nombre, en varios idiomas y con los códigos de capa normalizados.
"""Qué contiene una capa, a juzgar por su nombre. El operador lo confirma o lo cambia."""
import re
import unicodedata

#: Lo que nunca es un elemento (comienzo de alguna palabra del nombre).
NUNCA = ("acot", "cota", "dim", "text", "txt", "rotul", "anno", "nota", "leyend", "legend", "cajet", "mobil", "muebl", "furn", "meubl",
         "mobel", "arred", "sanit", "plumb", "elect", "ilumin", "eje", "axis", "axes", "grid", "achs", "assi", "topo", "jardin")
#: (trozos contenidos en el nombre, comienzos de palabra —con «$», la palabra entera—, papel), por orden: gana la primera fila que coincide.
PISTAS = (
    (("camara", "aislam", "cavity", "insul"), ("isol", "damm"), None),
    (("armario",), ("closet", "cabinet", "placard", "schrank", "armadi", "wardrobe"), "armarios"),
    (("escal",), ("stair", "strs", "trepp", "scala", "scale", "escad"), "escaleras"),
    (("barand",), ("rail", "hral", "garde", "gelander", "ringhier", "guarda"), "barandillas"),
    (("reja",), ("grille", "gitter"), "rejas"),
    (("medianer",), ("mitoyen", "party"), "medianeras"),
    (("tabique", "tabiquer", "partici", "trennwand"), ("partit", "prtn", "cloison", "tramezz", "divisor", "enva"), "particiones"),
    (("pilar", "soporte"), ("column", "cols", "colonn", "poteau", "pilastr", "pilier", "stutz", "saule"), "pilares"),
    (("puert",), ("door", "porte$", "portes$", "porta$", "portas$", "turen", "tueren", "tur$"), "puertas"),
    (("ventan", "fenster", "window"), ("wndw", "glaz", "fenetre", "finestr", "janela"), "ventanas"),
    (("carp",), ("menuiser", "serrament", "infiss", "caixilh", "esquadr"), "carpinteria"),
    (("hueco",), ("vano", "opening", "ouvertur", "apertur", "offnung", "abertur"), "vanos"),
    (("pared", "muro", "cerramiento", "fachada", "wall", "mauer"),
     ("murs", "mur$", "muri$", "muratur", "paret", "wand", "wande", "aussenwand", "innenwand", "alvenar", "macon", "albanil", "fabrica"), "muros"),
)


def rol_de_capa(nombre):
    """Papel que sugiere el nombre de la capa, o None."""
    llano = "".join(c for c in unicodedata.normalize("NFD", str(nombre)) if not unicodedata.combining(c)).casefold()
    palabras = [p for p in re.split(r"[^a-z]+", llano) if p]
    if any(p.startswith(NUNCA) for p in palabras):
        return None
    for trozos, comienzos, papel in PISTAS:
        if any(t in llano for t in trozos) or any((p + "$").startswith(comienzos) for p in palabras):
            return papel
    return None
