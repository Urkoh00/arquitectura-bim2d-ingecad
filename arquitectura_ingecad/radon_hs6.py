# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: protección frente al radón (DB-HS 6): zona del municipio y solución declarada.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""DB-HS 6 sin interfaz.

La zona sale del apéndice B con la provincia y el municipio de PROYECTOARQ. Un
municipio que no está en la lista puede estar mal escrito: se proponen los
parecidos y queda PENDIENTE hasta que el usuario confirma que no figura. La
solución (barrera, cámara, despresurización) se declara en DATOSCTE.
"""
from __future__ import annotations

import difflib
import math
import re
import unicodedata

from .cumplimiento import numero_comprobado as _num, detalle, fila
from .incidencias_ejecucion import primero

ARTICULO = "DB-HS 6, 3.1 y apéndice B"
NIVEL = 300.0                    # Bq/m³, promedio anual (2.1)
DIFUSION, ESPESOR = 1e-11, 2.0   # m²/s y mm de la lámina que no necesita cálculo (3.1.1.2)
LAMBDA = 7.56e-3                 # h⁻¹ (3.1.2)
RENOVACIONES = 0.1               # h⁻¹, si no se conoce la ventilación (3.1.2.2)
ABERTURAS = 10.0                 # cm² por metro de perímetro de la cámara (3.2.3 y 3.2.4)
BARRERAS = (("Sin declarar", ""), ("Lámina con ensayo de difusión al radón", "lamina"),
            ("Barrera calculada con el apartado 3.1.2", "calculada"), ("Sin barrera", "no"))
SISTEMAS = (("Sin declarar", ""), ("Cámara de aire con ventilación natural", "camara"),
            ("Cámara de aire con extracción mecánica", "camara_mecanica"),
            ("Local no habitable ventilado bajo los habitables", "local"),
            ("Despresurización del terreno", "despresurizacion"), ("Ninguno", "no"))
CONTENCION = ("camara", "camara_mecanica", "local")
DEFECTOS = {"no_figura": "", "separado": False, "medido": None, "barrera": "", "difusion": None, "espesor": None,
            "caudal": None, "sistema": "", "aberturas": None}


def clave(nombre):
    """Municipio sin tildes, mayúsculas ni signos, y con el artículo delante: «Zarza, La» es «la zarza»."""
    texto = unicodedata.normalize("NFD", str(nombre or "").casefold())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn").replace("’", "'")
    partes = [p.strip() for p in texto.split(",")]
    if len(partes) == 2 and partes[1] in ("el", "la", "los", "las", "els", "les", "l'", "a", "o", "as", "os", "es", "ses"):
        texto = f"{partes[1]} {partes[0]}"
    return " ".join(re.sub(r"[^a-z0-9]+", " ", texto).split())


def municipios(provincia):
    """[(nombre del documento, zona)] del apéndice B en esa provincia, por orden alfabético."""
    from .radon_municipios import MUNICIPIOS

    zonas = MUNICIPIOS.get(provincia, ("", ""))
    return sorted(((n, z) for z, lista in zip("I II".split(), zonas) for n in lista.split("|") if n),
                  key=lambda par: clave(par[0]))


def formas_recintos(nombre):
    """Claves con las que se reconoce: el nombre entero y cada una de sus formas oficiales («Sagunto/Sagunt»)."""
    return {clave(nombre), *(clave(p) for p in nombre.split("/"))}

# Alias interno conservado para los módulos que aún usan este nombre.
_formas = formas_recintos


def buscar(provincia, municipio):
    """(nombre del documento, 'I'|'II') o (None, parecidos) del municipio en su provincia."""
    lista, pedido = municipios(provincia), _formas(municipio)
    for nombre, zona in lista:
        if pedido & _formas(nombre):
            return nombre, zona
    formas = {forma: nombre for nombre, _z in lista for forma in _formas(nombre)}
    parecidos = [formas[f] for f in difflib.get_close_matches(clave(municipio), formas, n=3, cutoff=0.78)]
    return None, list(dict.fromkeys(parecidos))


def exhalacion(difusion, espesor_mm):
    """E prevista a través de la barrera, en Bq/m²·h (expresiones 3.2 y 3.3)."""
    largo = math.sqrt(difusion * 3600 / LAMBDA)
    x = espesor_mm / 1000 / largo
    return 0.0 if x > 700 else 3e5 * LAMBDA * largo / math.sinh(x)


def exhalacion_limite(caudal):
    """Elim con el caudal de ventilación por m² de barrera, en m³/h·m² (expresión 3.1)."""
    return 0.1 * NIVEL * caudal


def _barrera(datos, altura):
    """(estado, frase) de la barrera declarada."""
    tipo, d, e = datos["barrera"], datos["difusion"], datos["espesor"]
    if not tipo:
        return "PENDIENTE", "Barrera sin declarar"
    if tipo == "no":
        return "INCUMPLE", "Sin barrera"
    if d is None or e is None:
        return "PENDIENTE", "Barrera sin coeficiente de difusión o sin espesor"
    if tipo == "lamina":
        ok = d < DIFUSION and e >= ESPESOR
        return ("CUMPLE" if ok else "INCUMPLE",
                f"Lámina: difusión {_num(d * 1e12)}·10⁻¹² m²/s (menos de 10) y {_num(e)} mm (al menos 2)"
                + ("" if ok else "; justifíquela por cálculo o elija otra"))
    caudal = datos["caudal"]
    if caudal is None:
        if altura is None:
            return "PENDIENTE", "Barrera calculada: falta el caudal de ventilación por m² de barrera"
        caudal = RENOVACIONES * altura
        origen = f"0,1 renovaciones/h en {_num(altura)} m de altura libre; supone que la barrera mide lo que el suelo"
    else:
        origen = "caudal declarado"
    prevista, limite = exhalacion(d, e), exhalacion_limite(caudal)
    return ("CUMPLE" if prevista < limite else "INCUMPLE",
            f"Barrera calculada: exhalación {_num(prevista)} Bq/m²·h, límite {_num(limite)} ({origen})")


def _sistema(datos):
    """(estado, frase) del espacio de contención o la despresurización declarados."""
    tipo = datos["sistema"]
    nombre = primero((t for t, v in SISTEMAS if v == tipo), "el valor queda fuera de la tabla")
    if not tipo:
        return "PENDIENTE", "Cámara o despresurización sin declarar"
    if tipo == "no":
        return "INCUMPLE", "Sin cámara ni despresurización"
    if tipo == "camara":
        area = datos["aberturas"]
        if area is None:
            return "PENDIENTE", f"{nombre}: falta la superficie de aberturas (cm² por metro de perímetro)"
        return ("CUMPLE" if area >= ABERTURAS else "INCUMPLE",
                f"{nombre}: {_num(area)} cm² de aberturas por metro, mínimo 10")
    return "CUMPLE", nombre


MEDICION = ("La eficacia de la cámara o de la despresurización se comprueba con mediciones de radón después de la obra "
            "(3.2.7 y 3.3.6)")


def evaluar(zona, datos, altura=None, existente=False):
    """(estado, [detalles]) de la solución declarada para la zona «I» o «II»."""
    barrera, sistema = _barrera(datos, altura), _sistema(datos)
    if zona == "I":
        # Vale una de las dos. La despresurización sola no es la solución del documento para esta zona.
        opciones = [barrera] + ([sistema] if datos["sistema"] in CONTENCION else [])
        if any(o[0] == "CUMPLE" for o in opciones):
            elegidas = [o for o in opciones if o[0] == "CUMPLE"]
            estado = "CUMPLE"
        elif datos["sistema"] == "despresurizacion" and barrera[0] != "PENDIENTE":
            estado = "REVISAR"
            elegidas = [(estado, "Despresurización sin barrera: no es la solución del documento para la zona I; "
                                 "justifíquela como alternativa")]
        else:
            # Una barrera declarada que no llega incumple, aunque no se haya dicho nada de la cámara.
            falla = datos["barrera"] in ("lamina", "calculada") and barrera[0] == "INCUMPLE"
            elegidas = opciones + ([sistema] if not datos["sistema"] and not falla else [])
            estado = "PENDIENTE" if any(o[0] == "PENDIENTE" for o in elegidas) else "INCUMPLE"
    else:
        elegidas = [barrera, sistema]
        estado = primero((e for e in ("INCUMPLE", "PENDIENTE", "CUMPLE") if e in (barrera[0], sistema[0])), "no se encuentra el dato buscado")
    lineas = [detalle(texto, e) for e, texto in elegidas]
    if estado == "INCUMPLE" and existente:
        estado = "REVISAR"
        lineas.append(detalle("En un edificio existente se admiten soluciones alternativas justificadas (3.3)", "REVISAR"))
    if estado == "CUMPLE" and any(texto == sistema[1] for _e, texto in elegidas):
        lineas.append(detalle(MEDICION, "CUMPLE"))
    return estado, lineas


def filas(modelo, general, datos):
    """La fila del panel. ``modelo``: ``planta_recintos.leer``; ``datos``: los de radón de DATOSCTE."""
    from .datos_partida import emplazamiento

    comun = ("hs6_radon", "DB-HS", "HS 6 · Protección frente al radón", ARTICULO)
    sitio = emplazamiento(general)
    provincia, municipio = sitio["provincia"], sitio["municipio"].strip()
    limite = f"promedio anual de {NIVEL:.0f} Bq/m³"
    if not provincia or not municipio:
        return [fila(*comun, "PENDIENTE", limite=limite,
                     detalle=[detalle("Indique la provincia y el municipio en PROYECTOARQ", "PENDIENTE")],
                     alcance="La exigencia depende del municipio")]
    nombre, zona = buscar(provincia, municipio)
    if nombre is None:
        if clave(datos["no_figura"]) == clave(f"{municipio} {provincia}"):
            return [fila(*comun, "NO APLICA", valor=f"{municipio} no figura en el apéndice B", limite=limite,
                         alcance="Confirmado en DATOSCTE. La sección solo se aplica a los municipios del apéndice B")]
        texto = f"{municipio} no está en la lista de {provincia}"
        texto += f": ¿es {' o '.join(zona)}?" if zona else ": compruebe cómo está escrito"
        return [fila(*comun, "PENDIENTE", limite=limite, detalle=[detalle(
            texto + ". Corríjalo en PROYECTOARQ o confirme en DATOSCTE que no figura", "PENDIENTE")],
            alcance="Un municipio mal escrito no puede darse por exento")]
    valor = f"{nombre}, zona {zona}"
    if datos["separado"]:
        return [fila(*comun, "NO APLICA", valor=valor, limite=limite,
                     alcance="Declarado: los locales habitables están separados del terreno por un espacio abierto (1.2.b). "
                             "Los portales y otros puntos que toquen el terreno sí se protegen")]
    existente = general["he_global"].get("intervencion", "nueva") != "nueva"
    if existente and datos["medido"] is not None:
        medido = datos["medido"]
        if medido <= NIVEL:
            return [fila(*comun, "CUMPLE", valor=f"{valor}; medido {_num(medido, 0)} Bq/m³", limite=limite,
                         alcance="Edificio existente con mediciones según el apéndice C por debajo del nivel de referencia")]
        zona = "I" if medido <= 2 * NIVEL else "II"
        valor += f"; medido {_num(medido, 0)} Bq/m³: soluciones de zona {zona}"
    alturas = [float(r["registro"]["height"]) for r in modelo["recintos"] if r["interior"]]
    estado, lineas = evaluar(zona, datos, min(alturas, default=None), existente)
    pide = ("barrera, o cámara de aire ventilada" if zona == "I" else
            "barrera y, además, espacio de contención ventilado o despresurización del terreno")
    return [fila(*comun, estado, valor=valor, limite=limite, detalle=lineas,
                 alcance=f"Zona {zona}: {pide}. Comprueba lo declarado en DATOSCTE; no los sellados, los encuentros ni la "
                         "puesta en obra. No se aplica a los locales no habitables")]
