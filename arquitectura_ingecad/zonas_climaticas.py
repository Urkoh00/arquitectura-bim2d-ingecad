# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: zona climática CTE por provincia y altitud (DB-HE, Tabla a-Anejo B), sin interfaz.
"""Zonas climáticas del CTE DB-HE (Anejo B, Tabla a), versión del 14-06-2022.

Transcrita del PDF oficial (codigotecnico.org, DBHE.pdf, pág. 46) a partir de
la geometría de sus celdas, no a mano: cada zona ocupa las columnas de
altitud de su celda combinada. Cada provincia es una lista de tramos
``(altitud máxima en m, zona)``; el último tramo no tiene límite (None).

La zona se escribe como en la tabla: letra de invierno (α, A…E) y cifra de
verano (1…4). El plugin guarda la letra en ``general.zona_cte`` («alfa» para
α) y la cifra en ``general.severidad_verano``.

Una comunidad autónoma puede publicar documentos reconocidos con zonas por
municipio (DB-HE, apartado 4), que prevalecen sobre la tabla. Los que trae el
plugin están en ``zonas_municipios`` (hoy, Extremadura: CTE-DR-052/16) y se
consultan con ``municipal``; para los demás, la zona se fija a mano.
"""
import math
import unicodedata

FUENTE = "CTE DB-HE, Tabla a-Anejo B (versión del 14-06-2022)"

#: Tramos de altitud de la tabla (m): «≤ 50», «51-100», …, «≥ 1301».
TABLA = {
    'Albacete': ((450, 'C3'), (950, 'D3'), (None, 'E1'),),
    'Alicante/Alacant': ((250, 'B4'), (700, 'C3'), (None, 'D3'),),
    'Almería': ((100, 'A4'), (250, 'B4'), (400, 'B3'), (800, 'C3'), (None, 'D3'),),
    'Araba/Álava': ((600, 'D1'), (None, 'E1'),),
    'Asturias': ((50, 'C1'), (550, 'D1'), (None, 'E1'),),
    'Ávila': ((550, 'D2'), (850, 'D1'), (None, 'E1'),),
    'Badajoz': ((400, 'C4'), (450, 'C3'), (None, 'D3'),),
    'Balears, Illes': ((250, 'B3'), (None, 'C3'),),
    'Barcelona': ((250, 'C2'), (450, 'D2'), (750, 'D1'), (None, 'E1'),),
    'Bizkaia': ((250, 'C1'), (None, 'D1'),),
    'Burgos': ((600, 'D1'), (None, 'E1'),),
    'Cáceres': ((600, 'C4'), (1050, 'D3'), (None, 'E1'),),
    'Cádiz': ((150, 'A3'), (450, 'B3'), (600, 'C3'), (850, 'C2'), (None, 'D2'),),
    'Cantabria': ((150, 'C1'), (650, 'D1'), (None, 'E1'),),
    'Castellón/Castelló': ((100, 'B3'), (500, 'C3'), (600, 'D3'), (1000, 'D2'), (None, 'E1'),),
    'Ceuta': ((None, 'B3'),),
    'Ciudad Real': ((450, 'C4'), (500, 'C3'), (None, 'D3'),),
    'Córdoba': ((150, 'B4'), (550, 'C4'), (None, 'D3'),),
    'Coruña, A': ((200, 'C1'), (None, 'D1'),),
    'Cuenca': ((800, 'D3'), (1050, 'D2'), (None, 'E1'),),
    'Gipuzkoa': ((400, 'D1'), (None, 'E1'),),
    'Girona': ((100, 'C2'), (600, 'D2'), (None, 'E1'),),
    'Granada': ((50, 'A4'), (350, 'B4'), (600, 'C4'), (800, 'C3'), (1300, 'D3'), (None, 'E1'),),
    'Guadalajara': ((950, 'D3'), (1000, 'D2'), (None, 'E1'),),
    'Huelva': ((50, 'A4'), (150, 'B4'), (350, 'B3'), (800, 'C3'), (None, 'D3'),),
    'Huesca': ((200, 'C3'), (400, 'D3'), (700, 'D2'), (None, 'E1'),),
    'Jaén': ((350, 'B4'), (750, 'C4'), (1250, 'D3'), (None, 'E1'),),
    'León': ((None, 'E1'),),
    'Lleida': ((100, 'C3'), (600, 'D3'), (None, 'E1'),),
    'Lugo': ((500, 'D1'), (None, 'E1'),),
    'Madrid': ((500, 'C3'), (950, 'D3'), (1000, 'D2'), (None, 'E1'),),
    'Málaga': ((100, 'A3'), (300, 'B3'), (700, 'C3'), (None, 'D3'),),
    'Melilla': ((None, 'A3'),),
    'Murcia': ((100, 'B3'), (550, 'C3'), (None, 'D3'),),
    'Navarra': ((100, 'C2'), (350, 'D2'), (600, 'D1'), (None, 'E1'),),
    'Ourense': ((150, 'C3'), (300, 'C2'), (800, 'D2'), (None, 'E1'),),
    'Palencia': ((800, 'D1'), (None, 'E1'),),
    'Palmas, Las': ((350, 'α3'), (750, 'A2'), (1000, 'B2'), (None, 'C2'),),
    'Pontevedra': ((350, 'C1'), (None, 'D1'),),
    'Rioja, La': ((200, 'C2'), (700, 'D2'), (None, 'E1'),),
    'Salamanca': ((850, 'D2'), (None, 'E1'),),
    'Santa Cruz de Tenerife': ((350, 'α3'), (750, 'A2'), (1000, 'B2'), (None, 'C2'),),
    'Segovia': ((1050, 'D2'), (None, 'E1'),),
    'Sevilla': ((200, 'B4'), (None, 'C4'),),
    'Soria': ((750, 'D2'), (800, 'D1'), (None, 'E1'),),
    'Tarragona': ((100, 'B3'), (500, 'C3'), (None, 'D3'),),
    'Teruel': ((450, 'C3'), (500, 'C2'), (1000, 'D2'), (None, 'E1'),),
    'Toledo': ((500, 'C4'), (None, 'D3'),),
    'Valencia/València': ((50, 'B3'), (500, 'C3'), (950, 'D2'), (None, 'E1'),),
    'Valladolid': ((800, 'D2'), (None, 'E1'),),
    'Zamora': ((800, 'D2'), (None, 'E1'),),
    'Zaragoza': ((200, 'C3'), (650, 'D3'), (None, 'E1'),),
}


def _clave(texto):
    texto = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return " ".join(texto.replace("/", " ").replace(",", " ").casefold().split())


_INDICE = {}
for _nombre in TABLA:
    _INDICE[_clave(_nombre)] = _nombre
    for _parte in _nombre.split("/"):
        _INDICE.setdefault(_clave(_parte), _nombre)
    if ", " in _nombre:                       # «Coruña, A» -> «A Coruña»
        _base, _articulo = _nombre.split(", ", 1)
        _INDICE.setdefault(_clave(_articulo + " " + _base), _nombre)
del _nombre, _parte


def provincias():
    """Nombres de la tabla, en su orden."""
    return list(TABLA)


def provincia(texto):
    """Nombre canónico de la tabla para ``texto`` (sin tildes ni mayúsculas), o ValueError."""
    nombre = _INDICE.get(_clave(texto))
    if nombre is None:
        raise ValueError(f"Provincia no reconocida: {texto!r}; use un nombre de la tabla del Anejo B")
    return nombre


def zona(nombre_provincia, altitud):
    """Zona de la tabla (p. ej. «C4», «α3») para una altitud en metros sobre el nivel del mar."""
    if isinstance(altitud, bool) or not isinstance(altitud, (int, float)) or not math.isfinite(altitud):
        raise ValueError("La altitud debe ser un número finito de metros")
    if not -500 <= altitud <= 4000:
        raise ValueError("Altitud fuera de rango (−500 a 4000 m)")
    for hasta, valor in TABLA[provincia(nombre_provincia)]:
        if hasta is None or altitud <= hasta:
            return valor
    raise AssertionError("tabla sin tramo final")


def municipal(nombre_provincia, municipio):
    """(municipio como lo escribe el documento, zona) del documento reconocido de la
    provincia; (None, [parecidos]) si no está; (None, None) si la provincia no tiene."""
    import difflib

    from .radon_hs6 import formas_recintos as _formas, clave
    from .zonas_municipios import MUNICIPIOS

    lista = MUNICIPIOS.get(nombre_provincia)
    if not lista:
        return None, None
    pedido = _formas(municipio)
    for nombre, valor in lista.items():
        if pedido & _formas(nombre):
            return nombre, valor
    formas = {forma: nombre for nombre in lista for forma in _formas(nombre)}
    parecidos = [formas[f] for f in difflib.get_close_matches(clave(municipio), formas, n=3, cutoff=0.78)]
    return None, list(dict.fromkeys(parecidos))


def municipios(nombre_provincia):
    """Municipios del documento reconocido de la provincia, por orden alfabético ([] si no tiene)."""
    from .radon_hs6 import clave
    from .zonas_municipios import MUNICIPIOS

    return sorted(MUNICIPIOS.get(nombre_provincia, ()), key=clave)


def separar(valor):
    """«C4» -> ('C', 4); «α3» -> ('alfa', 3): los dos campos que guarda el plugin."""
    letra, cifra = valor[:-1], int(valor[-1])
    return ("alfa" if letra == "α" else letra), cifra


def unir(letra, cifra):
    """('alfa', 3) -> «α3»; ('C', None) -> «C»."""
    texto = "α" if letra == "alfa" else str(letra or "")
    return texto + ("" if cifra is None else str(cifra))
