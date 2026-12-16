# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: parcelario sin Qt: medición de una parcela, validación gráfica frente a
#   la parcela catastral y sus colindantes, y GML de parcela catastral (INSPIRE CP).
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Parcelario: la parcela es un anillo de vértices (x, y) en metros, en las
coordenadas proyectadas del dibujo (UTM ETRS89 cuando procede de Catastro).

La validación gráfica sigue lo que comprueba la cartografía catastral al
estudiar una representación gráfica alternativa: anillo cerrado y simple,
superficie frente a la catastral, solapes con las parcelas colindantes y
holguras (vértices que casi coinciden con un lindero vecino sin coincidir).
No se redondea ninguna coordenada: la coincidencia se decide con TOLERANCIA
(soldadura) y las holguras con una distancia explícita.
"""
from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET

from .geom import origen_local as OL
from .geom import polygon as P
from .geom.soldadura import TOLERANCIA

#: Sistemas de referencia de la cartografía catastral (ETRS89 / REGCAN95, UTM).
SISTEMAS = {
    25828: "ETRS89 / UTM 28N",
    25829: "ETRS89 / UTM 29N",
    25830: "ETRS89 / UTM 30N",
    25831: "ETRS89 / UTM 31N",
    4083: "REGCAN95 / UTM 28N (Canarias)",
}
SISTEMA_INICIAL = 25830
#: Distancia por debajo de la cual un vértice que no coincide con el lindero
#: vecino se señala como holgura o solape aparente (m).
HOLGURA = 0.5
#: Diferencia relativa de superficie frente a la catastral que se señala (10 %).
DIFERENCIA_SUPERFICIE = 0.10

NS = {
    "gml": "http://www.opengis.net/gml/3.2",
    "cp": "http://inspire.ec.europa.eu/schemas/cp/4.0",
    "base": "http://inspire.ec.europa.eu/schemas/base/3.3",
    "wfs": "http://www.opengis.net/wfs/2.0",
}


def limpiar(vertices):
    """Anillo sin vértices repetidos consecutivos ni cierre duplicado."""
    anillo = []
    for v in vertices:
        punto = (float(v[0]), float(v[1]))
        if not all(math.isfinite(c) for c in punto):
            raise ValueError("Coordenada de vértice no finita")
        if not anillo or not P.mismo_punto(anillo[-1], punto):
            anillo.append(punto)
    if len(anillo) > 1 and P.mismo_punto(anillo[0], anillo[-1]):
        anillo.pop()
    return anillo


def superficie(anillo):
    return abs(P.area(anillo))


def superficie_neta(anillo, interiores=()):
    """Superficie de la parcela sin sus enclaves interiores."""
    return superficie(anillo) - sum(superficie(i) for i in interiores)


def piezas(anillo, interiores=(), origen=(0.0, 0.0)):
    """Piezas convexas de la parcela, sin los enclaves, en el origen local dado."""
    salida = P.convex_parts(P.ccw(OL.lazo_local(anillo, origen)))
    for interior in interiores:
        salida = P.subtract(salida, P.ccw(OL.lazo_local(interior, origen)))
    return salida


def contiene(anillo, interior):
    """``interior`` es un anillo simple y queda entero dentro de ``anillo``."""
    if len(anillo) < 3 or len(interior) < 3 or autointersecciones(anillo) or autointersecciones(interior):
        return False
    origen = OL.elegir(anillo) or (0.0, 0.0)
    dentro = P.overlap_area(piezas(anillo, origen=origen), piezas(interior, origen=origen))
    area = superficie(interior)
    return area > TOLERANCIA and area - dentro <= TOLERANCIA * max(1.0, perimetro(interior))


def perimetro(anillo):
    return sum(math.dist(a, b) for a, b in zip(anillo, anillo[1:] + anillo[:1]))


def lados(anillo):
    """Longitud del lado que sale de cada vértice hacia el siguiente."""
    return [math.dist(a, b) for a, b in zip(anillo, anillo[1:] + anillo[:1])]


def antihorario(anillo):
    return P.area(anillo) > 0


def _cruce(a, b, c, d):
    """True si los segmentos ab y cd se cortan o se tocan (con tolerancia)."""
    def orient(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    def sobre(p, q, r):
        return (min(p[0], q[0]) - TOLERANCIA <= r[0] <= max(p[0], q[0]) + TOLERANCIA
                and min(p[1], q[1]) - TOLERANCIA <= r[1] <= max(p[1], q[1]) + TOLERANCIA)

    o1, o2, o3, o4 = orient(a, b, c), orient(a, b, d), orient(c, d, a), orient(c, d, b)
    escala = max(math.dist(a, b), math.dist(c, d), 1.0) * TOLERANCIA
    if ((o1 > escala and o2 < -escala) or (o1 < -escala and o2 > escala)) and \
            ((o3 > escala and o4 < -escala) or (o3 < -escala and o4 > escala)):
        return True
    return any(abs(o) <= escala and sobre(p, q, r)
               for o, p, q, r in ((o1, a, b, c), (o2, a, b, d), (o3, c, d, a), (o4, c, d, b)))


def autointersecciones(anillo):
    """Pares de lados no contiguos (i, j) que se cortan: el anillo no es simple."""
    n = len(anillo)
    pares = []
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue                      # contiguos por el cierre
            if _cruce(anillo[i], anillo[(i + 1) % n], anillo[j], anillo[(j + 1) % n]):
                pares.append((i, j))
    return pares


def distancia_a_lindero(punto, anillo):
    """Distancia mínima de un punto al contorno de un anillo."""
    mejor = math.inf
    for a, b in zip(anillo, anillo[1:] + anillo[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        largo2 = dx * dx + dy * dy
        t = 0.0 if largo2 == 0 else max(0.0, min(1.0, ((punto[0] - a[0]) * dx + (punto[1] - a[1]) * dy) / largo2))
        mejor = min(mejor, math.dist(punto, (a[0] + t * dx, a[1] + t * dy)))
    return mejor


def solape(a, b, interiores_a=(), interiores_b=()):
    """Superficie común de dos parcelas (m²), sin sus enclaves."""
    origen = OL.elegir(a) or (0.0, 0.0)
    return P.overlap_area(piezas(a, interiores_a, origen), piezas(b, interiores_b, origen))


def holguras(anillo, vecino, limite=HOLGURA, interiores=()):
    """Vértices de ``anillo`` que quedan cerca del lindero de ``vecino`` sin
    estar sobre él: (índice, distancia). ``interiores`` son los enclaves de
    ``vecino``, que también son lindero. Lo mismo, cruzado, lo detecta el
    llamador al invertir los papeles."""
    salida = []
    for i, v in enumerate(anillo):
        d = min(distancia_a_lindero(v, lindero) for lindero in (vecino, *interiores))
        if TOLERANCIA < d <= limite:
            salida.append((i, d))
    return salida


def enclaves_impropios(anillo, interiores):
    """Textos de los enclaves que no son simples, salen de la parcela o se pisan."""
    salida = [f"El enclave {k} no es un anillo simple o no queda dentro de la parcela."
              for k, interior in enumerate(interiores, start=1) if not contiene(anillo, interior)]
    if not salida:
        salida = [f"Los enclaves {i + 1} y {j + 1} se pisan."
                  for i in range(len(interiores)) for j in range(i + 1, len(interiores))
                  if solape(interiores[i], interiores[j]) > TOLERANCIA]
    return salida


def validar(anillo, *, catastral=None, superficie_catastral=None, colindantes=(),
            holgura=HOLGURA, interiores=(), catastral_interiores=()):
    """Comprobaciones de la validación gráfica. Devuelve una lista de
    ``{"nivel": "error"|"aviso"|"correcto", "texto": str, "vertices": [...]}``."""
    salida = []

    def nota(nivel, texto, vertices=()):
        salida.append({"nivel": nivel, "texto": texto, "vertices": list(vertices)})

    if len(anillo) < 3:
        nota("error", "La parcela necesita al menos tres vértices distintos.")
        return salida
    cruces = autointersecciones(anillo)
    if cruces:
        nota("error", "El contorno se corta a sí mismo (lados "
             + ", ".join(f"{i + 1}-{j + 1}" for i, j in cruces) + ").",
             sorted({k for par in cruces for k in par}))
    else:
        nota("correcto", "Contorno cerrado y simple.")
    if cruces:
        return salida
    malos = enclaves_impropios(anillo, interiores)
    for texto in malos:
        nota("error", texto)
    if malos:
        return salida
    area = superficie_neta(anillo, interiores)
    nota("correcto", f"Superficie gráfica {area:.2f} m²; perímetro {perimetro(anillo):.2f} m."
         + (f" Descontados {len(interiores)} enclave(s) de {superficie(anillo) - area:.2f} m²."
            if interiores else ""))
    oficial = superficie_catastral
    if oficial is None and catastral:
        oficial = superficie_neta(catastral, catastral_interiores)
    if oficial:
        diferencia = area - oficial
        relativa = diferencia / oficial
        texto = (f"Diferencia con la superficie catastral ({oficial:.2f} m²): "
                 f"{diferencia:+.2f} m² ({relativa:+.1%}).")
        nota("aviso" if abs(relativa) > DIFERENCIA_SUPERFICIE else "correcto", texto)
    if catastral and len(catastral) >= 3:
        comun = solape(anillo, catastral, interiores, catastral_interiores)
        fuera = area - comun
        dentro = superficie_neta(catastral, catastral_interiores) - comun
        nota("aviso" if max(fuera, dentro) > TOLERANCIA else "correcto",
             f"Frente a la parcela catastral: {fuera:.2f} m² fuera de ella y "
             f"{dentro:.2f} m² de ella sin incluir.")
        lejanos = [(i, min(math.dist(v, c) for c in catastral)) for i, v in enumerate(anillo)]
        movidos = [(i, d) for i, d in lejanos if d > TOLERANCIA]
        if movidos:
            mayor = max(movidos, key=lambda par: par[1])
            nota("aviso", f"{len(movidos)} vértice(s) no coinciden con un vértice catastral "
                          f"(el mayor desplazamiento, {mayor[1]:.2f} m en el {mayor[0] + 1}).",
                 [i for i, _d in movidos])
    for numero, vecino in enumerate(colindantes, start=1):
        if len(vecino) < 3:
            continue
        nombre = f"colindante {numero}"
        comun = solape(anillo, vecino, interiores)
        if comun > TOLERANCIA:
            nota("error", f"Solape de {comun:.2f} m² con la {nombre}.")
        propios = holguras(anillo, vecino, holgura)
        ajenos = holguras(vecino, anillo, holgura, interiores)
        if propios or ajenos:
            mayor = max(d for _i, d in propios + ajenos)
            nota("aviso", f"Holgura con la {nombre}: {len(propios) + len(ajenos)} vértice(s) "
                          f"a menos de {holgura:.2f} m del lindero sin estar sobre él "
                          f"(hasta {mayor:.3f} m).", [i for i, _d in propios])
        elif comun <= TOLERANCIA:
            nota("correcto", f"Sin solapes ni holguras con la {nombre}.")
    return salida


# -- GML de parcela catastral (INSPIRE Cadastral Parcels 4.0) ----------------------

class _ArbolGML(ET.TreeBuilder):
    def doctype(self, nombre, identificador_publico, identificador_sistema):
        # INSPIRE CP no necesita DTD. Rechazarla antes de expandir entidades
        # funciona también con XML en UTF-16 y evita inspecciones por subcadenas.
        raise ValueError("El GML no admite DTD ni declaraciones de entidades")


def _anillo_gml(borde):
    """Vértices del ``gml:posList`` de un borde exterior o interior; [] si está vacío."""
    lista = borde.find(".//gml:posList", NS)
    if lista is None or not (lista.text or "").split():
        return []
    valores = [float(v) for v in lista.text.split()]
    dimension = int(lista.get("srsDimension", "2"))
    if dimension < 2 or len(valores) % dimension:
        raise ValueError("posList con un número de valores impropio")
    return limpiar([valores[k:k + 2] for k in range(0, len(valores), dimension)])


def leer_gml(texto):
    """Parcelas de un GML de Catastro: ``[{"referencia", "superficie",
    "epsg", "anillo", "interiores"}]``.

    ``interiores`` son los enclaves: suelo que el anillo rodea y que no es de
    la parcela (``superficie_neta``)."""
    try:
        raiz = ET.fromstring(texto, parser=ET.XMLParser(target=_ArbolGML()))
    except ET.ParseError as error:
        raise ValueError(f"GML ilegible: {error}") from None
    parcelas = []
    for parcela in raiz.iter(f"{{{NS['cp']}}}CadastralParcel"):
        referencia = (parcela.findtext("cp:nationalCadastralReference", "", NS)
                      or parcela.findtext("cp:label", "", NS) or "").strip()
        area = parcela.findtext("cp:areaValue", None, NS)
        epsg = None
        for superficie_gml in parcela.iter(f"{{{NS['gml']}}}MultiSurface"):
            srs = superficie_gml.get("srsName", "")
            cola = srs.replace("::", "/").rstrip("/").rsplit("/", 1)[-1].rsplit(":", 1)[-1]
            epsg = int(cola) if cola.isdigit() else None
        interiores = [anillo for interior in parcela.iter(f"{{{NS['gml']}}}interior")
                      if (anillo := _anillo_gml(interior))]
        for exterior in parcela.iter(f"{{{NS['gml']}}}exterior"):
            anillo = _anillo_gml(exterior)
            if not anillo:
                continue
            parcelas.append({"referencia": referencia,
                             "superficie": float(area) if area else None,
                             "epsg": epsg, "anillo": anillo,
                             "interiores": [i for i in interiores
                                            if P.point_in_polygon(i[0], anillo)]})
    if not parcelas:
        raise ValueError("El GML no contiene parcelas catastrales (cp:CadastralParcel)")
    return parcelas


def escribir_gml(anillo, *, epsg=SISTEMA_INICIAL, referencia="", identificador="1", interiores=()):
    """GML de parcela catastral para una representación gráfica alternativa.
    El anillo exterior se escribe en sentido antihorario y los enclaves en
    sentido horario, todos cerrados (ISO 19107)."""
    if epsg not in SISTEMAS:
        raise ValueError(f"Sistema de referencia no admitido: EPSG {epsg}")
    identificador = str(identificador)
    if not re.fullmatch(r"[\w.-]+", identificador):
        raise ValueError("El identificador de parcela solo admite letras, números, punto, guion y guion bajo")
    anillo, interiores = limpiar(anillo), [limpiar(i) for i in interiores]
    if len(anillo) < 3 or autointersecciones(anillo):
        raise ValueError("La parcela no es un anillo simple de tres o más vértices")
    malos = enclaves_impropios(anillo, interiores)
    if malos:
        raise ValueError(" ".join(malos))
    exterior = _anillo_xml("exterior", anillo if antihorario(anillo) else anillo[::-1])
    huecos = "".join(_anillo_xml("interior", i[::-1] if antihorario(i) else i) for i in interiores)
    gid = f"ES.LOCAL.CP.{identificador}"
    srs = f"http://www.opengis.net/def/crs/EPSG/0/{epsg}"
    return f'''<?xml version="1.0" encoding="utf-8"?>
<FeatureCollection xmlns="{NS['wfs']}" xmlns:gml="{NS['gml']}" xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:cp="{NS['cp']}" xsi:schemaLocation="http://www.opengis.net/wfs/2.0 http://schemas.opengis.net/wfs/2.0/wfs.xsd {NS['cp']} http://inspire.ec.europa.eu/schemas/cp/4.0/CadastralParcels.xsd" numberMatched="1" numberReturned="1">
<member>
<cp:CadastralParcel gml:id="{gid}">
<cp:areaValue uom="m2">{superficie_neta(anillo, interiores)!r}</cp:areaValue>
<cp:beginLifespanVersion xsi:nil="true" nilReason="other:unpopulated"></cp:beginLifespanVersion>
<cp:endLifespanVersion xsi:nil="true" nilReason="other:unpopulated"></cp:endLifespanVersion>
<cp:geometry>
<gml:MultiSurface gml:id="MultiSurface_{gid}" srsName="{srs}">
<gml:surfaceMember>
<gml:Surface gml:id="Surface_{gid}.1" srsName="{srs}">
<gml:patches>
<gml:PolygonPatch>
{exterior}{huecos}</gml:PolygonPatch>
</gml:patches>
</gml:Surface>
</gml:surfaceMember>
</gml:MultiSurface>
</cp:geometry>
<cp:inspireId>
<Identifier xmlns="{NS['base']}">
<localId>{identificador}</localId>
<namespace>ES.LOCAL.CP</namespace>
</Identifier>
</cp:inspireId>
<cp:label>{_texto_xml(referencia)}</cp:label>
<cp:nationalCadastralReference>{_texto_xml(referencia)}</cp:nationalCadastralReference>
</cp:CadastralParcel>
</member>
</FeatureCollection>
'''


def _anillo_xml(borde, anillo):
    """``gml:exterior`` o ``gml:interior`` con el anillo cerrado."""
    cerrado = anillo + anillo[:1]
    # Coordenadas completas (repr): el archivo no recorta la geometría del dibujo.
    pos = " ".join(f"{x!r} {y!r}" for x, y in cerrado)
    return f'''<gml:{borde}>
<gml:LinearRing>
<gml:posList srsDimension="2" count="{len(cerrado)}">{pos}</gml:posList>
</gml:LinearRing>
</gml:{borde}>
'''


def _texto_xml(texto):
    return (str(texto).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def cuadro(anillo):
    """Filas del cuadro de coordenadas: (n.º, x, y, lado al siguiente)."""
    return [(i + 1, x, y, lado) for i, ((x, y), lado) in enumerate(zip(anillo, lados(anillo)))]
