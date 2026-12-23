# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: DB-HR, opción simplificada: tabiquería, separaciones verticales, medianerías y fachadas por recinto protegido.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Aislamiento acústico por la opción simplificada del DB-HR (3.1.2), sin interfaz.

Tablas 2.1, 3.1, 3.2 y 3.4 y apartado 3.1.2.4, transcritas del DB-HR con
comentarios de 20-12-2019 y cotejadas con ``scripts/comprobar_fuentes.py``.
Los valores entre paréntesis de la tabla 3.2, que son para recintos de
instalaciones o de actividad, no se usan: esos encuentros quedan sin comprobar.

Los datos de cada elemento salen de su tipología (``acustica.prestaciones``).
Una condición de una nota que el modelo no permite verificar deja el elemento
en REVISAR con el texto de la nota; un dato que falta, en PENDIENTE.

Fuera de alcance (fila «hr»): separaciones horizontales (tabla 3.3), cubiertas
y suelos en contacto con el aire exterior, recintos de instalaciones o de
actividad, tiempo de reverberación y ruido de instalaciones.
"""
from __future__ import annotations

from . import planta_recintos as PR
from .cumplimiento import _num, detalle, fila, peor

# --- Tablas del DB-HR ------------------------------------------------------------

#: tabla 2.1: tramos de Ld (hasta 60, 65, 70 y 75 dBA; el último, más de 75)
LD_TRAMOS = (60, 65, 70, 75)
#: tabla 2.1: D2m,nT,Atr en dBA por tramo de Ld, uso del edificio y recinto protegido
D2M = {"residencial_dormitorio": (30, 32, 37, 42, 47), "residencial_estancia": (30, 30, 32, 37, 42),
       "otros_estancia": (30, 32, 37, 42, 47), "otros_aula": (30, 30, 32, 37, 42)}
#: 2.1.1: sin datos oficiales de Ld, área de uso residencial; incremento por ruido dominante de aeronaves
LD_SIN_DATO = 60
AERONAVES = 4
#: tabla 3.1: (m kg/m², RA dBA) mínimos de la tabiquería
TABIQUERIA = {"fabrica": (70, 35), "fabrica_bandas": (65, 33), "entramado": (25, 43)}
#: 3.1.2.4: RA mínimo de las medianerías
MEDIANERIA = 45
#: 3.1.2.3.4, 4: RA mínimo de las puertas entre un recinto de una unidad de uso y otro del edificio: del
#: recinto protegido, del habitable en uso residencial u hospitalario, y hacia instalaciones o actividad
PUERTAS = {"protegido": 30, "habitable": 20, "instalaciones": 30}
#: tabla 3.2, tipo 1: (m, RA, notas de la fila, ΔRA con tabiquería de fábrica, ΔRA con entramado).
#: Cada casilla: None si el elemento es inadecuado, «-» si no necesita trasdosado, o las opciones
#: (ΔRA, notas). Sin los valores entre paréntesis.
TIPO1 = (
    (67, 33, (), None, ((16, ("8", "11")),)),
    (120, 38, (), None, ((14, ("8", "11")),)),
    (150, 41, ("7",), ((16, ("8",)),), ((13, ("11",)),)),
    (180, 45, (), ((13, ()),), ((9, ("11",)),)),
    (200, 46, (), ((11, ("11",)),), ((10, ("13",)),)),
    (250, 51, (), ((6, ("13",)),), ((4, ("13",)),)),
    (300, 52, (), ((3, ("13",)), (8, ())), ((3, ("13",)),)),
    (300, 55, ("7",), "-", "-"),
    (350, 55, (), ((5, ("13",)),), ((0, ("13",)),)),
    (400, 57, (), ((0, ("13",)), (2, ("13",))), ((0, ("13",)),)),
)
#: tabla 3.2, tipo 2 (dos hojas de fábrica con bandas elásticas) y tipo 3 (entramado): (m, RA, notas)
TIPO2 = ((130, 54, ("5",)), (170, 54, ("5",)))
TIPO3 = ((44, 58, ("12",)),)
#: 3.1.2.3.4, 2: el trasdosado por una sola cara pide 4 dBA más de mejora
UNA_CARA = 4
#: tabla 3.3: (m, RA, nota 4 de entrevigado de poliestireno, tabiquería de fábrica con apoyo directo,
#: con bandas elásticas o apoyada en el suelo flotante, de entramado). Casilla: None si el forjado es
#: inadecuado, o (ΔLw del suelo flotante, parejas (ΔRA del suelo flotante, ΔRA del techo suspendido));
#: en el entramado, las parejas dependen de la fachada: {"2H": ..., "1H": ...}. Sin valores entre paréntesis.
TIPO_HORIZONTAL = (
    (175, 44, False, None, (26, ((3, 15), (15, 4))),
     (26, {"2H": ((0, 8), (2, 7), (6, 5), (7, 1), (8, 0)), "1H": ((4, 15), (9, 12), (14, 5), (15, 4), (19, 3))})),
    (200, 45, False, None, (25, ((2, 15), (8, 5), (15, 2))),
     (24, {"2H": ((0, 7), (2, 6), (4, 5), (6, 1), (7, 0)), "1H": ((2, 15), (9, 5), (15, 2))})),
    (225, 47, False, None, (24, ((0, 15), (2, 8), (5, 5), (15, 1), (17, 0))),
     (23, {"2H": ((0, 4), (2, 3), (4, 0)), "1H": ((0, 15), (2, 8), (5, 5), (9, 2), (14, 1), (15, 0))})),
    (250, 49, False, None, (22, ((0, 10), (2, 5), (9, 0))),
     (21, {"2H": ((0, 2), (2, 0)), "1H": ((0, 9), (2, 5), (9, 0))})),
    (300, 52, True, (18, ((3, 15), (8, 5), (9, 4))), (16, ((0, 4), (2, 1), (4, 0))),
     (16, {"2H": ((0, 0),), "1H": ((0, 2), (2, 0))})),
    (350, 54, True, (16, ((0, 12), (1, 8), (2, 5), (8, 1), (12, 0))), (15, ((0, 0),)),
     (14, {"2H": ((0, 0), (0, 5), (5, 0)), "1H": ((0, 0), (0, 5), (5, 0))})),
    (400, 57, True, (14, ((0, 2), (2, 0), (9, 2), (5, 5), (2, 15))), (12, ((0, 0),)),
     (11, {"2H": ((0, 0),), "1H": ((0, 0),)})),
    (450, 58, False, (12, ((0, 0), (0, 4), (5, 0))), (10, ((0, 0),)), (10, {"2H": ((0, 0),), "1H": ((0, 0),)})),
    (500, 60, False, (12, ((0, 0),)), (10, ((0, 0),)), (9, {"2H": ((0, 0),), "1H": ((0, 0),)})),
)
#: tabla 3.2, valores entre paréntesis: elementos que delimitan un recinto de instalaciones o de actividad
#: (garajes incluidos). Mismo formato que TIPO1, TIPO2 y TIPO3; sin valor entre paréntesis, la fila no vale.
TIPO1_ACTIVIDAD = (
    (180, 45, (), None, ((12, ("11",)),)),
    (200, 46, (), None, ((10, ("11",)),)),
    (250, 51, (), None, ((8, ("13",)),)),
    (300, 52, (), ((9, ()),), ((8, ("13",)),)),
    (350, 55, (), ((8, ("11",)),), ((6, ("13",)),)),
    (400, 57, (), ((6, ("13",)),), ((6, ("13",)),)),
)
TIPO2_ACTIVIDAD = ((200, 61, ("6",)),)
TIPO3_ACTIVIDAD = ((52, 64, ("9",)), (60, 68, ("10",)))
#: tabla 3.3, valores entre paréntesis, con el mismo formato que TIPO_HORIZONTAL; cada pareja lleva además
#: si es solo para garajes (nota 7)
TIPO_HORIZONTAL_ACTIVIDAD = (
    (175, 44, False, None, None,
     (31, {"2H": ((4, 15, 0), (9, 10, 0), (14, 5, 0), (15, 4, 0), (17, 1, 0), (18, 0, 0)), "1H": ()})),
    (200, 45, False, None, (30, ((14, 15, 0), (15, 14, 0), (19, 11, 0))),
     (29, {"2H": ((1, 15, 0), (2, 14, 0), (9, 7, 0), (11, 5, 0), (16, 0, 0)), "1H": ()})),
    (225, 47, False, None, (29, ((9, 15, 0), (15, 9, 0), (19, 7, 0))),
     (28, {"2H": ((0, 13, 0), (2, 11, 0), (8, 5, 0), (9, 4, 0), (12, 1, 0), (13, 0, 0)), "1H": ()})),
    (250, 49, False, None, (27, ((6, 15, 0), (9, 10, 0))),
     (26, {"2H": ((0, 11, 0), (2, 9, 0), (6, 5, 0), (9, 2, 0), (11, 0, 0)), "1H": ()})),
    (300, 52, True, None, (21, ((3, 15, 0), (7, 6, 0), (8, 5, 0), (9, 4, 0))),
     (21, {"2H": ((0, 5, 0), (2, 4, 0), (5, 0, 0), (10, 0, 1)), "1H": ((7, 15, 0), (9, 11, 0))})),
    (350, 54, True, None, (19, ((1, 11, 0), (4, 5, 0), (5, 4, 0), (8, 2, 0))),
     (19, {"2H": ((0, 3, 0), (2, 2, 0), (3, 0, 0), (8, 0, 1)), "1H": ((5, 7, 0), (7, 5, 0), (8, 4, 0))})),
    (400, 57, True, None, (17, ((0, 6, 0), (4, 1, 0), (6, 0, 0), (10, 0, 1))),
     (16, {"2H": ((0, 0, 0), (5, 0, 1)), "1H": ((0, 9, 0), (1, 7, 0), (4, 3, 0), (6, 1, 0), (8, 0, 0), (9, 0, 1))})),
    (450, 58, False, None, (15, ((0, 3, 0), (3, 0, 0), (6, 0, 1))),
     (15, {"2H": ((0, 0, 0), (4, 0, 1)), "1H": ((0, 4, 0), (3, 2, 0), (4, 0, 0), (7, 0, 1))})),
    (500, 60, False, (17, ((4, 7, 0), (5, 5, 0))), (15, ((0, 0, 0), (3, 0, 1))),
     (14, {"2H": ((0, 0, 0), (1, 0, 1)), "1H": ((0, 1, 0), (1, 0, 0), (3, 0, 1))})),
)
#: 2.2: tiempo de reverberación máximo (s) de aulas y salas de conferencias vacías, con butacas, y de
#: restaurantes y comedores; volumen máximo (m³) de las aulas y salas reguladas; absorción mínima de las
#: zonas comunes (m² por m³)
REVERBERACION = {"aula": 0.7, "aula_butacas": 0.5, "restaurante": 0.9}
VOLUMEN_AULA = 350
ABSORCION_COMUNES = 0.2
#: 3.2.3.1: αm,t = h · (a − b / √St) − c, por tipo de recinto (expresiones 3.27, 3.28 y 3.29)
TECHO_ABSORBENTE = {"aula": (0.23, 0.12), "aula_butacas": (0.32, 0.12, 0.26), "restaurante": (0.18, 0.12)}
USOS_ZONAS_COMUNES = ("Residencial Público", "Docente", "Hospitalario")
#: tabla 3.3, nota (4): dB más de ΔLw con entrevigado de poliestireno expandido
EPS = 4
#: 2.1.1: dBA menos de Ld en fachadas a patios o zonas tranquilas
PATIO = 10
#: notas de la tabla 3.2, resumidas
NOTAS = {
    "5": "cada hoja con bandas elásticas, de 150 kg/m² como máximo; con bandas en una sola hoja, la que apoya en el "
         "forjado con RA de al menos 42 dBA (45 dBA en el texto comentado)",
    "7": "bandas elásticas en los encuentros con la tabiquería de fábrica que acomete al elemento",
    "8": "no vale si acomete a una fachada o medianería de una hoja de fábrica, o ventilada con hoja interior de "
         "fábrica o de hormigón",
    "11": "forjado de al menos 250 kg/m² y suelo flotante con ΔRA de al menos 4 dBA a los dos lados",
    "12": "forjado de al menos 200 kg/m², suelo flotante con ΔRA de al menos 10 dBA y techo suspendido con ΔRA de "
          "al menos 6 dBA a los dos lados",
    "13": "forjado de al menos 175 kg/m²",
    "6": "tabiquería de entramado o de fábrica con bandas elásticas en la base, en el recinto de instalaciones y en el "
         "protegido colindante; no vale si acomete a medianerías o fachadas de una hoja ventiladas o con aislamiento por "
         "el exterior",
    "9": "suelo flotante con ΔRA de al menos 6 dBA en los dos recintos y techo suspendido en el de instalaciones o "
         "actividad con ΔRA de al menos 6 dBA (12 dBA si acomete a una medianería o fachada pesada con hoja interior de "
         "entramado)",
    "10": "forjado entre el recinto de instalaciones o de actividad y el protegido o habitable de más de 400 kg/m²",
}
#: tabla 3.4: por D2m,nT,Atr: (RA,tr de la parte ciega sin huecos, ((RA,tr de la parte ciega, RA,tr del hueco
#: hasta 15 %, de 16 a 30 %, de 31 a 60 % y de 61 a 80 %), ...), RA,tr del hueco de 81 a 100 %)
FACHADAS = {
    30: (33, ((35, (26, 29, 31, 32)), (40, (25, 28, 30, 31)), (45, (25, 28, 30, 31))), 33),
    32: (35, ((35, (30, 32, 34, 34)), (40, (27, 30, 32, 34)), (45, (26, 29, 32, 33))), 35),
    34: (36, ((40, (30, 33, 35, 36)), (45, (29, 32, 34, 36)), (50, (28, 31, 34, 35))), 36),
    36: (38, ((40, (33, 35, 37, 38)), (45, (31, 34, 36, 37)), (50, (30, 33, 36, 37))), 38),
    37: (39, ((40, (35, 37, 39, 39)), (45, (32, 35, 37, 38)), (50, (31, 34, 37, 38))), 39),
    41: (43, ((45, (39, 40, 42, 43)), (50, (36, 39, 41, 42)), (55, (35, 38, 41, 42))), 43),
    42: (44, ((50, (37, 40, 42, 43)), (55, (36, 39, 42, 43)), (60, (36, 39, 42, 43))), 44),
    46: (48, ((50, (43, 45, 47, 48)), (55, (41, 44, 46, 47)), (60, (40, 43, 46, 47))), 48),
    47: (49, ((55, (42, 45, 47, 48)), (60, (41, 44, 47, 48))), 49),
    51: (53, ((55, (48, 50, 52, 53)), (60, (46, 49, 51, 52))), 53),
}
#: tope de cada columna de porcentaje de huecos de la tabla 3.4
PORCENTAJES = (15, 30, 60, 80)

ARTICULO = "DB-HR, 3.1.2"
USOS_RESIDENCIALES = ("Residencial Vivienda", "Residencial Público", "Hospitalario")
USOS_OTROS = ("Administrativo", "Docente")
#: clase del DB-HR deducida del uso del recinto en una vivienda, del más exigente al menos
CLASE_POR_GRUPO = (("dormitorio", "Protegido (Dormitorio)"), ("estar", "Protegido (Estancia)"),
                   ("despacho", "Protegido (Despacho)"), ("cocina", "Habitable"), ("baño", "Habitable"),
                   ("acceso", "Habitable"), ("paso", "Habitable"), ("lavadero", "Habitable"),
                   ("escalera", "Habitable (Escalera)"), ("garaje", "Garaje"))
NO_SIMPLIFICADA = ("De actividad", "De instalaciones", "Garaje")
ORDEN = ("CUMPLE", "REVISAR", "INCUMPLE")


# --- Consultas de las tablas ------------------------------------------------------

def tramo_ld(ld):
    return next((i for i, tope in enumerate(LD_TRAMOS) if ld <= tope), len(LD_TRAMOS))


def exigencia_fachada(ld, aeronaves, columna):
    """D2m,nT,Atr exigido (tabla 2.1), con 4 dBA más si domina el ruido de aeronaves."""
    return D2M[columna][tramo_ld(ld)] + (AERONAVES if aeronaves else 0)


def tabiqueria(sistema, masa, ra):
    """(estado, texto) de una tabiquería frente a la tabla 3.1."""
    m, r = TABIQUERIA[sistema]
    estado = "CUMPLE" if masa >= m and ra >= r else "INCUMPLE"
    return estado, f"m {_num(masa, 0)} ≥ {m} kg/m² y RA {_num(ra, 0)} ≥ {r} dBA"


def _notas(notas, condiciones):
    """(False si alguna no se cumple, notas sin verificar)."""
    sin_verificar = []
    for nota in notas:
        valor = condiciones.get(nota)
        if valor is False:
            return False, ()
        if valor is None:
            sin_verificar.append(nota)
    return True, tuple(sin_verificar)


def _texto_notas(notas):
    return "; ".join(f"nota ({n}): {NOTAS[n]}" for n in notas)


def separacion_vertical(sistema, masa, ra, mejora, columnas, condiciones=None, una_cara=False, actividad=False):
    """(estado, texto) de un elemento de separación vertical frente a la tabla 3.2.

    Con ``actividad``, el elemento delimita un recinto de instalaciones o de actividad (o un
    garaje) y se usan los valores entre paréntesis.

    ``mejora`` es el ΔRA del trasdosado de cada lado (0 sin trasdosado); ``columnas``, las de
    la tabiquería del edificio («fabrica», «entramado»); ``condiciones`` dice, por nota, si se
    cumple (True), no (False) o no se sabe (None o ausente)."""
    condiciones = condiciones or {}
    mejora = mejora or 0.0
    declarada = mejora
    if una_cara and mejora > 0:
        mejora -= UNA_CARA                      # la tabla pide 4 dBA más al trasdosado por una cara
    if sistema in ("fabrica_bandas", "entramado"):
        if actividad:
            filas = TIPO2_ACTIVIDAD if sistema == "fabrica_bandas" else TIPO3_ACTIVIDAD
        else:
            filas = TIPO2 if sistema == "fabrica_bandas" else TIPO3
        mejor = None
        for m, r, notas in filas:
            if masa >= m and ra >= r:
                vale, pendientes = _notas(notas, condiciones)
                if vale:
                    candidato = ("REVISAR", pendientes) if pendientes else ("CUMPLE", ())
                    if mejor is None or ORDEN.index(candidato[0]) < ORDEN.index(mejor[0]):
                        mejor = candidato
        tipo = 2 if sistema == "fabrica_bandas" else 3
        minimo = " o ".join(f"m ≥ {m} y RA ≥ {r}" for m, r, _n in filas)
        if mejor is None:
            return "INCUMPLE", f"tipo {tipo}: m {_num(masa, 0)} kg/m² y RA {_num(ra, 0)} dBA; la tabla 3.2 pide {minimo}"
        texto = f"tipo {tipo}: m {_num(masa, 0)} kg/m² y RA {_num(ra, 0)} dBA (tabla 3.2: {minimo})"
        return mejor[0], texto + (f"; compruebe la {_texto_notas(mejor[1])}" if mejor[1] else "")
    estados, textos = [], []
    for columna in sorted(set(columnas)):
        indice = 3 if columna == "fabrica" else 4
        mejor, exigido = None, None
        for m, r, notas_fila, *casillas in (TIPO1_ACTIVIDAD if actividad else TIPO1):
            if masa < m or ra < r:
                continue
            casilla = casillas[indice - 3]
            if casilla is None:
                continue
            opciones = ((0, ()),) if casilla == "-" else casilla
            for valor, notas in opciones:
                vale, pendientes = _notas(notas_fila + notas, condiciones)
                if not vale:
                    continue
                if not pendientes and (exigido is None or valor < exigido):
                    exigido = valor
                if mejora + 1e-9 < valor:
                    continue
                candidato = ("REVISAR", pendientes, valor) if pendientes else ("CUMPLE", (), valor)
                if mejor is None or ORDEN.index(candidato[0]) < ORDEN.index(mejor[0]):
                    mejor = candidato
        rotulo = "tabiquería de fábrica" if columna == "fabrica" else "tabiquería de entramado"
        base = (f"tipo 1 con {rotulo}: m {_num(masa, 0)} kg/m², RA {_num(ra, 0)} dBA, ΔRA {_num(declarada, 0)} dBA"
                + (f" por una cara (cuenta {_num(mejora, 0)})" if una_cara and declarada > 0 else ""))
        if mejor is None:
            falta = (f"un trasdosado con ΔRA ≥ {exigido} dBA" if exigido is not None
                     else "un elemento base de más masa o RA")
            estados.append("INCUMPLE")
            textos.append(f"{base}; la tabla 3.2 pide {falta}")
            continue
        estados.append(mejor[0])
        textos.append(f"{base} ≥ {mejor[2]} dBA" + (f"; compruebe la {_texto_notas(mejor[1])}" if mejor[1] else ""))
    texto = " · ".join(textos)
    return (max(estados, key=ORDEN.index) if estados else "PENDIENTE"), (
        f"con recinto de instalaciones o de actividad (valores entre paréntesis): {texto}" if actividad else texto)


def separacion_horizontal(masa, ra, suelo, techo, lw, columnas, fachadas, impactos, eps=None, actividad=None):
    """(estado, texto) de un forjado entre unidades de uso frente a la tabla 3.3.

    ``suelo`` y ``techo`` son los ΔRA del suelo flotante y del techo suspendido y ``lw`` el ΔLw del
    suelo flotante (0 si no los hay); ``columnas``, las tabiquerías del edificio («fabrica»,
    «fabrica_bandas», «entramado»); ``fachadas``, las condiciones 1H/2H posibles (con la tabiquería
    de entramado); ``impactos``, si hay un recinto protegido debajo; ``eps``, si el entrevigado es de
    poliestireno (None: se supone que sí); ``actividad``, None, «actividad» o «garaje»: con un recinto de
    instalaciones, de actividad o un garaje se usan los valores entre paréntesis, y los marcados con la
    nota (7) solo para garajes."""
    suelo, techo, lw = suelo or 0.0, techo or 0.0, lw or 0.0
    estados, textos = [], []
    indices = {"fabrica": 3, "fabrica_bandas": 4, "entramado": 5}
    rotulos = {"fabrica": "tabiquería de fábrica con apoyo directo", "fabrica_bandas": "tabiquería con bandas elásticas",
               "entramado": "tabiquería de entramado"}
    for columna in sorted(set(columnas)):
        casos = sorted(fachadas) if columna == "entramado" else [None]
        for fachada_ in casos:
            mejor, pedido = None, None
            for m, r, nota4, *casillas in (TIPO_HORIZONTAL_ACTIVIDAD if actividad else TIPO_HORIZONTAL):
                casilla = casillas[indices[columna] - 3]
                if masa < m or ra < r or casilla is None:
                    continue
                exigido_lw = casilla[0] + (EPS if nota4 and eps is not False else 0)
                parejas = casilla[1][fachada_] if columna == "entramado" else casilla[1]
                if actividad:
                    parejas = [(s, t) for s, t, garaje in parejas if not garaje or actividad == "garaje"]
                for s, t in parejas:
                    if pedido is None:
                        pedido = (exigido_lw, s, t)
                    if suelo + 1e-9 >= s and techo + 1e-9 >= t and (not impactos or lw + 1e-9 >= exigido_lw):
                        mejor = (m, r, exigido_lw, s, t)
                        break
                if mejor:
                    break
            rotulo = rotulos[columna] + (f" y fachada {fachada_}" if fachada_ else "")
            base = (f"{rotulo}: forjado m {_num(masa, 0)} kg/m² y RA {_num(ra, 0)} dBA, suelo flotante ΔRA {_num(suelo, 0)} "
                    f"y ΔLw {_num(lw, 0)}, techo ΔRA {_num(techo, 0)}")
            if mejor is None:
                estados.append("INCUMPLE")
                if pedido:
                    falta = f"; la tabla 3.3 pide por ejemplo ΔRA {pedido[1]} y {pedido[2]} dBA"
                    falta += f" y ΔLw {pedido[0]} dB" if impactos else ""
                else:
                    falta = "; el forjado no vale con esta tabiquería"
                textos.append(base + falta)
                continue
            estados.append("CUMPLE")
            textos.append(base + f" (fila {mejor[0]}/{mejor[1]}: ΔRA ≥ {mejor[3]} y {mejor[4]} dBA"
                          + (f", ΔLw ≥ {mejor[2]} dB" if impactos else ", sin recinto protegido debajo: sin ΔLw") + ")")
    texto = " · ".join(textos)
    if actividad:
        texto = f"con {'garaje' if actividad == 'garaje' else 'recinto de instalaciones o de actividad'} (valores entre paréntesis): {texto}"
    return (max(estados, key=ORDEN.index) if estados else "PENDIENTE"), texto


def medianeria(ra):
    return ("CUMPLE" if ra >= MEDIANERIA else "INCUMPLE"), f"RA {_num(ra, 0)} ≥ {MEDIANERIA} dBA"


def fachada(exigido, ciega, porcentaje, hueco):
    """(estado, texto) de la fachada de un recinto protegido frente a la tabla 3.4.

    ``ciega`` y ``hueco`` son RA,tr en dBA (``hueco`` None si no hay huecos); ``porcentaje``,
    el de huecos sobre la fachada vista desde el interior."""
    sin_huecos, opciones, todo_hueco = FACHADAS[exigido]
    if porcentaje <= 0:
        estado = "CUMPLE" if ciega >= sin_huecos else "INCUMPLE"
        return estado, f"sin huecos: parte ciega RA,tr {_num(ciega, 0)} ≥ {sin_huecos} dBA"
    validas = [(c, h) for c, h in opciones if ciega >= c]
    if not validas:
        return "INCUMPLE", f"parte ciega RA,tr {_num(ciega, 0)} dBA; la tabla 3.4 pide al menos {opciones[0][0]} dBA"
    columna = next((i for i, tope in enumerate(PORCENTAJES) if porcentaje <= tope), len(PORCENTAJES))
    pedido = todo_hueco if columna == len(PORCENTAJES) else min(h[columna] for _c, h in validas)
    estado = "CUMPLE" if hueco >= pedido else "INCUMPLE"
    return estado, (f"huecos {_num(porcentaje, 0)} %: parte ciega RA,tr {_num(ciega, 0)} ≥ {max(c for c, _h in validas)} "
                    f"dBA y huecos RA,tr {_num(hueco, 0)} ≥ {pedido} dBA")


# --- Lectura del modelo -----------------------------------------------------------

def grupo_de_uso(uso_dbsi):
    """«residencial», «otros» o None si el DB-HR no fija el aislamiento de ese uso."""
    if uso_dbsi in USOS_RESIDENCIALES:
        return "residencial"
    return "otros" if uso_dbsi in USOS_OTROS else None


def clase(recinto, residencial):
    """(clase del DB-HR, origen): la declarada en el recinto o, en vivienda, la que da su uso."""
    declarada = (recinto["registro"].get("cte") or {}).get("HR", "")
    if declarada:
        return declarada, "declarada"
    if residencial:
        grupos = set(recinto.get("grupos") or ())
        for grupo, etiqueta in CLASE_POR_GRUPO:
            if grupo in grupos:
                return etiqueta, "por el uso"
    return "", ""


def columna_fachada(etiqueta, grupo):
    if etiqueta == "Protegido (Dormitorio)" and grupo == "residencial":
        return "residencial_dormitorio"
    if etiqueta == "Protegido (Aula)" and grupo == "otros":
        return "otros_aula"
    return f"{grupo}_estancia"


class Tipos:
    """Prestaciones acústicas de la tipología de cada elemento, calculadas una vez."""

    def __init__(self, valores, termica):
        self.valores, self.termica, self.cache = valores, termica, {}

    def de(self, familia, registro):
        from . import tipologias as T
        from .acustica import prestaciones

        tipo, _estado = T.tipologia_de(self.valores, familia, registro)
        clave = (familia, tipo["id"] if tipo else None)
        if clave not in self.cache:
            contrato = {"muro": "muros", "forjado": "forjados", "cubierta": "cubiertas", "hueco": "huecos"}[familia]
            self.cache[clave] = (tipo, prestaciones(tipo, self.termica, contrato) if tipo else None)
        return self.cache[clave]


def _nombre(registro, tipo):
    return (tipo or {}).get("name") or registro.get("type_name") or registro.get("name") or "muro"


def _exteriores(modelo):
    """{id de recinto: {id de muro: longitud}} de los muros que dan fuera de un recinto interior."""
    import math

    from .wall_categories import category

    if "exteriores" in modelo:
        return modelo["exteriores"]
    salida, patios = {}, {}
    for muro in modelo["red"].specs.values():
        registro = modelo["muros"][muro.id]
        if category(registro) not in ("fachada", "medianera"):
            continue
        base, alto = float(registro.get("base", 0.0)), float(registro.get("height", 0.0))
        pasos = max(1, math.ceil(muro.length / 0.05))
        for i in range(pasos):
            s = muro.length * (i + 0.5) / pasos
            lados = [PR.recinto_en(modelo, muro.point(s, cara + signo * PR.SONDA), base, alto)
                     for cara, signo in ((muro.hi, 1), (muro.lo, -1))]
            for este, otro in (lados, lados[::-1]):
                if este is not None and este["interior"] and (otro is None or not otro["interior"]):
                    tramo = salida.setdefault(este["id"], {})
                    tramo[muro.id] = tramo.get(muro.id, 0.0) + muro.length / pasos
                    lado = patios.setdefault(este["id"], {})
                    a_patio = otro is not None and "patio" in PR.llano(otro["nombre"])
                    lado[muro.id] = lado.get(muro.id, True) and a_patio
    modelo["exteriores"], modelo["a_patio"] = salida, patios
    return salida


def _condiciones_forjados(modelo, tipos):
    """{nota: True, False o None} de las notas 11, 12 y 13 según los forjados del modelo."""
    masas, suelos, techos = [], [], []
    for forjado in modelo["forjados"]:
        registro = forjado["registro"]
        if registro.get("slab_kind", "forjado") != "forjado":
            continue
        _tipo, datos = tipos.de("forjado", registro)
        datos = datos or {}
        masas.append(datos.get("masa_kg_m2") if datos.get("masa_origen") == "declarado" else None)
        suelos.append(datos.get("mejora_RA_suelo_dBA"))
        techos.append(datos.get("mejora_RA_techo_dBA"))
    if not masas or None in masas:
        return {}
    masa = min(masas)
    suelo = None if None in suelos else min(suelos)
    techo = None if None in techos else min(techos)
    salida = {"13": masa >= 175, "10": masa > 400}
    salida["11"] = False if masa < 250 else (None if suelo is None else suelo >= 4)
    salida["12"] = False if masa < 200 else (None if suelo is None or techo is None else suelo >= 10 and techo >= 6)
    return salida


# --- Filas del panel ----------------------------------------------------------------

def filas(modelo, valores, termica, manejadores, dibujo=None):
    from .datos_cte import config

    usos = valores["usos"]
    grupo = grupo_de_uso(usos.get("uso_dbsi"))
    if grupo is None:
        return [fila("hr_simplificada", "DB-HR", "HR · Aislamiento acústico (opción simplificada)", ARTICULO,
                     "NO APLICA", alcance=f"El DB-HR no fija el aislamiento acústico del uso {usos.get('uso_dbsi')}")]
    tipos = Tipos(valores, termica)
    unidades = PR.unidades(modelo, usos["tipo_edificio_cee"])
    sin_unidad = unidades.get("", {}).get("recintos")
    clases = {r["id"]: clase(r, grupo == "residencial") for r in modelo["recintos"]}
    condiciones = _condiciones_forjados(modelo, tipos)
    sistemas_tabiqueria = set()
    salida = [_tabiqueria(modelo, unidades, tipos, manejadores, sin_unidad, sistemas_tabiqueria)]
    salida.append(_separaciones(modelo, unidades, tipos, manejadores, sin_unidad, clases, sistemas_tabiqueria,
                                condiciones))
    salida.append(_horizontales(modelo, unidades, tipos, manejadores, sin_unidad, clases, sistemas_tabiqueria))
    salida.append(_puertas(modelo, unidades, tipos, manejadores, sin_unidad, clases, grupo))
    salida.append(_medianerias(modelo, tipos, manejadores))
    unidad_de = {r["id"]: nombre for nombre, u in unidades.items() for r in u["recintos"]}
    ruido = config(valores["general"])["ruido"]
    salida.append(_fachadas(modelo, tipos, manejadores, clases, grupo, ruido, unidad_de))
    salida.append(_techos_y_suelos(modelo, tipos, manejadores, clases, grupo, ruido, unidad_de, dibujo))
    salida.append(_reverberacion(modelo, clases, unidades, usos.get("uso_dbsi")))
    return salida


def _datos_muro(tipos, registro):
    """(tipo, prestaciones, motivo si faltan masa o RA)."""
    tipo, datos = tipos.de("muro", registro)
    if tipo is None:
        return None, None, "sin tipología: asígnele una con TIPOLOGIAS"
    faltan = [n for n, c in (("masa", "masa_kg_m2"), ("RA", "RA_dBA")) if datos.get(c) is None]
    return tipo, datos, (f"falta {' y '.join(faltan)} en TIPOLOGIAS" if faltan else "")


def _condiciones_fachada(modelo, tipos):
    """Condiciones 1H/2H de las fachadas y medianerías del edificio; las dos si alguna no está declarada."""
    from .wall_categories import category

    salida = set()
    for registro in modelo["muros"].values():
        if category(registro) in ("fachada", "medianera"):
            tipo, _datos = tipos.de("muro", registro)
            condicion = ((tipo or {}).get("acustica") or {}).get("condicion_fachada")
            if not condicion:
                return {"1H", "2H"}, False
            salida.add(condicion)
    return (salida or {"1H", "2H"}), bool(salida)


def _horizontales(modelo, unidades, tipos, manejadores, sin_unidad, clases, sistemas):
    comun = dict(clave="hr_separacion_horizontal", documento="DB-HR", exigencia="HR · Separaciones horizontales",
                 articulo="DB-HR, 3.1.2.3.5 y tabla 3.3")
    alcance = ("Forjados entre unidades de uso distintas, salvo entre zonas comunes; ruido de impactos si debajo hay un "
               "recinto protegido. Con recintos de instalaciones, de actividad o garajes, los valores entre paréntesis, y "
               "el ruido de impactos solo si están encima de un recinto protegido o habitable")
    if sin_unidad:
        return fila(estado="PENDIENTE", alcance=alcance, **comun,
                    detalle=[detalle("Asigne las unidades de uso (UNIDADUSO)", "PENDIENTE")])
    de = {r["id"]: (nombre, u["tipo"]) for nombre, u in unidades.items() for r in u["recintos"]}
    por_tipo = {}
    for abajo, encima, forjado, _area in PR.superpuestos(modelo):
        (ua, ta), (ub, tb) = de[abajo["id"]], de[encima["id"]]
        if forjado is None or ua == ub or ta == tb == "comun":
            continue
        tipo, _datos = tipos.de("forjado", forjado["registro"])
        inferior, superior = clases[abajo["id"]][0], clases[encima["id"]][0]
        actividad = None
        if inferior in NO_SIMPLIFICADA or superior in NO_SIMPLIFICADA:
            actividad = "garaje" if "Garaje" in (inferior, superior) else "actividad"
        if actividad:
            # impactos desde el recinto de instalaciones o actividad de encima (2.1.2); uno de debajo no los transmite
            impactos = superior in NO_SIMPLIFICADA and inferior.startswith(("Protegido", "Habitable"))
        else:
            impactos = inferior.startswith("Protegido")
        grupo_ = por_tipo.setdefault((tipo["id"] if tipo else ("", forjado["handle"]), actividad or ""),
                                     {"forjado": forjado, "parejas": set(), "impactos": False, "actividad": actividad,
                                      "handles": set()})
        grupo_["parejas"].add(f"{ub} sobre {ua}")
        grupo_["handles"].add(forjado["handle"])
        grupo_["impactos"] |= impactos
    columnas = set(sistemas)
    fachadas, declaradas = _condiciones_fachada(modelo, tipos)
    lineas, estados = [], []
    for _clave, grupo_ in sorted(por_tipo.items(), key=lambda kv: str(kv[0])):
        registro = grupo_["forjado"]["registro"]
        tipo, datos = tipos.de("forjado", registro)
        nombre = f"{(tipo or {}).get('name') or registro.get('name') or 'Forjado'} ({', '.join(sorted(grupo_['parejas']))})"
        handles = sorted(grupo_["handles"])
        motivo = ""
        if tipo is None:
            motivo = "sin tipología: asígnele una con TIPOLOGIAS"
        elif datos.get("masa_origen") != "declarado" or datos.get("RA_dBA") is None:
            motivo = "declare en TIPOLOGIAS la masa y el RA del forjado, sin suelo flotante ni techo"
        elif not columnas:
            motivo = "declare el sistema acústico de la tabiquería (tabla 3.3, en función de la tabiquería)"
        if motivo:
            estados.append("PENDIENTE")
            lineas.append(detalle(f"{nombre}: {motivo}", "PENDIENTE", handles))
            continue
        estado, texto = separacion_horizontal(datos["masa_kg_m2"], datos["RA_dBA"], datos.get("mejora_RA_suelo_dBA"),
                                              datos.get("mejora_RA_techo_dBA"), datos.get("mejora_Lw_dB"), columnas,
                                              fachadas, grupo_["impactos"], datos.get("entrevigado_eps"), grupo_["actividad"])
        if estado == "INCUMPLE" and "entramado" in columnas and not declaradas:
            estado, texto = "PENDIENTE", texto + "; declare si las fachadas son de una hoja (1H) o de dos (2H)"
        if datos.get("entrevigado_eps") is None:
            texto += "; entrevigado sin declarar: se supone de poliestireno (nota 4)"
        estados.append(estado)
        lineas.append(detalle(f"{nombre}: {texto}", estado, handles))
    return fila(estado=peor(estados), detalle=lineas,
                alcance=alcance if estados else "No hay unidades de uso distintas una encima de otra", **comun)


def _tabiqueria(modelo, unidades, tipos, manejadores, sin_unidad, sistemas):
    from .incendio_si import separaciones
    from .wall_categories import category

    comun = dict(clave="hr_tabiqueria", documento="DB-HR", exigencia="HR · Tabiquería",
                 articulo="DB-HR, 3.1.2.3.3 y tabla 3.1")
    alcance = "Particiones entre recintos de una misma unidad de uso, con los datos acústicos de su tipología"
    separan = {ident for muros in separaciones(modelo, unidades).values() for ident in muros}
    usados = {}
    for muros in PR.contactos(modelo).values():
        for ident in muros:
            registro = modelo["muros"][ident]
            if ident in separan or category(registro) != "particion":
                continue
            usados.setdefault(ident, registro)
    if sin_unidad and not usados:
        return fila(estado="PENDIENTE", alcance=alcance, **comun,
                    detalle=[detalle("Asigne las unidades de uso (UNIDADUSO)", "PENDIENTE")])
    por_tipo, lineas, estados = {}, [], []
    for ident, registro in usados.items():
        tipo, _datos = tipos.de("muro", registro)
        por_tipo.setdefault(tipo["id"] if tipo else ("", _nombre(registro, None)), []).append((ident, registro))
    for _clave, muros in sorted(por_tipo.items(), key=lambda kv: str(kv[0])):
        registro = muros[0][1]
        tipo, datos, motivo = _datos_muro(tipos, registro)
        handles = [manejadores.get(i) for i, _r in muros]
        nombre = _nombre(registro, tipo)
        sistema = (tipo or {}).get("acustica", {}).get("sistema", "")
        if motivo or not sistema:
            estados.append("PENDIENTE")
            lineas.append(detalle(f"{nombre}: {motivo or 'declare su sistema acústico en TIPOLOGIAS'}", "PENDIENTE",
                                  handles))
            continue
        sistemas.add(sistema)
        estado, texto = tabiqueria(sistema, datos["masa_kg_m2"], datos["RA_dBA"])
        estados.append(estado)
        lineas.append(detalle(f"{nombre} ({len(muros)}): {texto}", estado, handles))
    return fila(estado=peor(estados), detalle=lineas, alcance=alcance if estados else "No hay tabiquería entre recintos",
                **comun)


def _separaciones(modelo, unidades, tipos, manejadores, sin_unidad, clases, sistemas, condiciones):
    from .incendio_si import separaciones

    comun = dict(clave="hr_separacion_vertical", documento="DB-HR", exigencia="HR · Separaciones verticales",
                 articulo="DB-HR, 3.1.2.3.4 y tabla 3.2")
    alcance = ("Muros entre unidades de uso distintas (UNIDADUSO), salvo entre zonas comunes. Los que lindan con recintos "
               "de instalaciones, de actividad o garajes se comprueban con los valores entre paréntesis")
    if sin_unidad:
        return fila(estado="PENDIENTE", alcance=alcance, **comun,
                    detalle=[detalle("Asigne las unidades de uso (UNIDADUSO)", "PENDIENTE")])
    de = {r["id"]: nombre for nombre, u in unidades.items() for r in u["recintos"]}
    especiales = set()
    for (a, b), _muros in PR.contactos(modelo).items():
        if de[a] != de[b] and (clases[a][0] in NO_SIMPLIFICADA or clases[b][0] in NO_SIMPLIFICADA):
            especiales |= set(_muros)
    columnas = {"entramado" if s == "entramado" else "fabrica" for s in sistemas}
    lineas, estados, vistos = [], [], {}
    for (a, b), muros in sorted(separaciones(modelo, unidades).items()):
        if unidades[a]["tipo"] == unidades[b]["tipo"] == "comun":
            continue
        for ident in muros:
            vistos.setdefault(ident, set()).add(f"{a} / {b}")
    por_tipo = {}
    for ident in vistos:
        tipo, _datos = tipos.de("muro", modelo["muros"][ident])
        por_tipo.setdefault(tipo["id"] if tipo else ("", ident), []).append(ident)
    for _clave, idents in sorted(por_tipo.items(), key=lambda kv: str(kv[0])):
        registro = modelo["muros"][idents[0]]
        tipo, datos, motivo = _datos_muro(tipos, registro)
        handles = [manejadores.get(i) for i in idents]
        entre = ", ".join(sorted(set().union(*(vistos[i] for i in idents))))
        nombre = f"{_nombre(registro, tipo)} (entre {entre})"
        actividad = any(i in especiales for i in idents)
        acustica = (tipo or {}).get("acustica", {})
        sistema = acustica.get("sistema", "")
        if not motivo and not sistema:
            motivo = "declare su sistema acústico en TIPOLOGIAS"
        if not motivo and sistema == "fabrica" and acustica.get("mejora_RA_dBA") and datos["masa_origen"] != "declarado":
            motivo = "con trasdosado, declare la masa del elemento base sin él (TIPOLOGIAS)"
        if not motivo and sistema == "fabrica" and not columnas:
            motivo = "declare el sistema acústico de la tabiquería (tabla 3.2, en función de la tabiquería)"
        if motivo:
            estados.append("PENDIENTE")
            lineas.append(detalle(f"{nombre}: {motivo}", "PENDIENTE", handles))
            continue
        estado, texto = separacion_vertical(sistema, datos["masa_kg_m2"], datos["RA_dBA"], acustica.get("mejora_RA_dBA"),
                                            columnas, condiciones, acustica.get("trasdosado_una_cara") == "una", actividad)
        estados.append(estado)
        lineas.append(detalle(f"{nombre}: {texto}", estado, handles))
    return fila(estado=peor(estados), detalle=lineas,
                alcance=alcance if estados else "No hay unidades de uso distintas en contacto", **comun)


def puerta_exigida(clase_propia, clase_otra, grupo):
    """RA mínimo de una puerta desde un recinto de una unidad de uso, o None si no se exige."""
    if clase_propia.startswith("Protegido"):
        return PUERTAS["protegido"]
    if clase_propia.startswith("Habitable"):
        if clase_otra in NO_SIMPLIFICADA:
            return PUERTAS["instalaciones"]
        return PUERTAS["habitable"] if grupo == "residencial" else None
    return None


def _puertas(modelo, unidades, tipos, manejadores, sin_unidad, clases, grupo):
    comun = dict(clave="hr_puertas", documento="DB-HR", exigencia="HR · Puertas entre unidades de uso",
                 articulo="DB-HR, 2.1.1 y 3.1.2.3.4, 4")
    alcance = "Puertas entre un recinto de una unidad de uso y otro recinto del edificio, con el RA de su tipología"
    if sin_unidad:
        return fila(estado="PENDIENTE", alcance=alcance, **comun,
                    detalle=[detalle("Asigne las unidades de uso (UNIDADUSO)", "PENDIENTE")])
    de = {r["id"]: (nombre, u["tipo"]) for nombre, u in unidades.items() for r in u["recintos"]}
    lineas, estados = [], []
    for hueco in modelo["huecos"]:
        lados = [r for r in hueco["recintos"].values() if r is not None and r["interior"]]
        if hueco["tipo"] != "door" or len(lados) != 2 or de[lados[0]["id"]][0] == de[lados[1]["id"]][0]:
            continue
        exigido = None
        for este, otro in (lados, lados[::-1]):
            if de[este["id"]][1] == "comun":
                continue
            valor = puerta_exigida(clases[este["id"]][0], clases[otro["id"]][0], grupo)
            if valor is not None and (exigido is None or valor > exigido):
                exigido = valor
        if exigido is None:
            if not all(clases[r["id"]][0] for r in lados):
                estados.append("PENDIENTE")
                lineas.append(detalle(f"Puerta entre {lados[0]['nombre']} y {lados[1]['nombre']}: indique la clase del "
                                      "DB-HR de los recintos", "PENDIENTE", [manejadores.get(hueco["id"])]))
            continue
        tipo, datos = tipos.de("hueco", hueco["registro"])
        texto = f"Puerta entre {lados[0]['nombre']} y {lados[1]['nombre']}"
        if datos is None or datos.get("RA_dBA") is None:
            estados.append("PENDIENTE")
            lineas.append(detalle(f"{texto}: falta su RA en TIPOLOGIAS (≥ {exigido} dBA)", "PENDIENTE",
                                  [manejadores.get(hueco["id"])]))
            continue
        estado = "CUMPLE" if datos["RA_dBA"] >= exigido else "INCUMPLE"
        estados.append(estado)
        lineas.append(detalle(f"{texto} ({tipo['name']}): RA {_num(datos['RA_dBA'], 0)} ≥ {exigido} dBA", estado,
                              [manejadores.get(hueco["id"])]))
    return fila(estado=peor(estados), detalle=lineas,
                alcance=alcance if estados else "No hay puertas entre unidades de uso", **comun)


def _medianerias(modelo, tipos, manejadores):
    from .wall_categories import category

    comun = dict(clave="hr_medianerias", documento="DB-HR", exigencia="HR · Medianerías", articulo="DB-HR, 3.1.2.4")
    por_tipo = {}
    for ident, registro in modelo["muros"].items():
        if category(registro) != "medianera":
            continue
        tipo, _datos = tipos.de("muro", registro)
        por_tipo.setdefault(tipo["id"] if tipo else ("", ident), []).append(ident)
    lineas, estados = [], []
    for _clave, idents in sorted(por_tipo.items(), key=lambda kv: str(kv[0])):
        registro = modelo["muros"][idents[0]]
        tipo, datos = tipos.de("muro", registro)
        handles = [manejadores.get(i) for i in idents]
        if tipo is None or datos.get("RA_dBA") is None:
            estados.append("PENDIENTE")
            lineas.append(detalle(f"{_nombre(registro, tipo)}: "
                                  + ("sin tipología" if tipo is None else "falta su RA en TIPOLOGIAS"), "PENDIENTE", handles))
            continue
        estado, texto = medianeria(datos["RA_dBA"])
        estados.append(estado)
        lineas.append(detalle(f"{_nombre(registro, tipo)} ({len(idents)}): {texto}", estado, handles))
    return fila(estado=peor(estados), detalle=lineas, **comun,
                alcance="Toda la superficie de las medianeras, esté o no construido el edificio colindante"
                if estados else "No hay medianeras")


def ld_de(ruido):
    """(Ld en dBA o None, texto de su origen)."""
    if ruido["origen_ld"] == "residencial":
        return float(LD_SIN_DATO), f"{LD_SIN_DATO} dBA: sin datos oficiales, área residencial (DB-HR, 2.1.1)"
    if ruido["origen_ld"] == "mapa" and ruido["ld"] is not None:
        return float(ruido["ld"]), f"{_num(ruido['ld'], 0)} dBA del mapa de ruido o de la administración"
    return None, ""


def _fachadas(modelo, tipos, manejadores, clases, grupo, ruido, unidad_de):
    from .wall_categories import category

    comun = dict(clave="hr_fachadas", documento="DB-HR", exigencia="HR · Fachadas de recintos protegidos",
                 articulo="DB-HR, tabla 2.1, 3.1.2.5 y tabla 3.4")
    ld, origen = ld_de(ruido)
    aeronaves = ruido["aeronaves"] == "si"
    alcance = ("Por recinto protegido, con el porcentaje de huecos de su fachada vista desde dentro y el Ld del proyecto "
               "(DATOSCTE, Ruido). Si toda la fachada del recinto da a recintos exteriores llamados «patio», Ld 10 dBA "
               "menor (2.1.1); las zonas tranquilas no se distinguen")
    if ld is None or ruido["aeronaves"] == "":
        falta = " y ".join(t for t, c in (("el Ld", ld is None), ("si domina el ruido de aeronaves", ruido["aeronaves"] == ""))
                           if c)
        return fila(estado="PENDIENTE", alcance=alcance, **comun,
                    detalle=[detalle(f"Declare {falta} en DATOSCTE (Ruido)", "PENDIENTE")])
    exteriores = _exteriores(modelo)
    lineas, estados, peor_caso = [], [], None
    for recinto in sorted(modelo["recintos"], key=lambda r: (r["base"], r["nombre"])):
        if not recinto["interior"] or recinto["id"] not in exteriores:
            continue
        etiqueta, de_donde = clases[recinto["id"]]
        if not etiqueta:
            estados.append("PENDIENTE")
            lineas.append(detalle(f"{recinto['nombre']}: indique su clase del DB-HR en la ficha del recinto", "PENDIENTE",
                                  [recinto["handle"]]))
            continue
        if not etiqueta.startswith("Protegido"):
            continue
        fachadas = {i: largo for i, largo in exteriores[recinto["id"]].items()
                    if category(modelo["muros"][i]) == "fachada"}
        if not fachadas:
            continue
        patio = all(modelo["a_patio"][recinto["id"]].get(i) for i in fachadas)
        exigido = exigencia_fachada(ld - (PATIO if patio else 0), aeronaves, columna_fachada(etiqueta, grupo))
        alto = float(recinto["registro"].get("height") or 0.0)
        total = sum(fachadas.values()) * alto
        handles = [recinto["handle"]] + [manejadores.get(i) for i in fachadas]
        faltan, ciegas = [], []
        for ident in fachadas:
            tipo, datos = tipos.de("muro", modelo["muros"][ident])
            if datos is None or datos.get("RA_tr_dBA") is None:
                faltan.append(f"RA,tr de {_nombre(modelo['muros'][ident], tipo)}")
            else:
                ciegas.append(datos["RA_tr_dBA"])
        area, huecos = 0.0, []
        for hueco, signo in recinto["huecos"]:
            if hueco["muro"] not in fachadas or not PR.en_fachada(modelo, hueco, signo):
                continue
            registro = hueco["registro"]
            area += float(registro["width"]) * float(registro["height"])
            tipo, datos = tipos.de("hueco", registro)
            if datos is None or datos.get("RA_tr_dBA") is None:
                faltan.append(f"RA,tr de {(tipo or {}).get('name') or registro.get('type_name') or 'un hueco sin tipología'}")
            else:
                huecos.append(datos["RA_tr_dBA"])
        unidad = unidad_de.get(recinto["id"])
        texto = (f"{recinto['nombre']} ({unidad + '; ' if unidad else ''}{etiqueta}"
                 + (", deducida del uso)" if de_donde == "por el uso" else ")"))
        if faltan or total <= 0:
            estados.append("PENDIENTE")
            lineas.append(detalle(f"{texto}: falta " + ", ".join(dict.fromkeys(faltan or ["la altura del recinto"])),
                                  "PENDIENTE", handles))
            continue
        porcentaje = 100.0 * area / total
        estado, resultado = fachada(exigido, min(ciegas), porcentaje, min(huecos) if huecos else None)
        estados.append(estado)
        lineas.append(detalle(f"{texto}: D2m,nT,Atr ≥ {exigido} dBA"
                              + (f" (a patio: Ld {_num(ld - PATIO, 0)} dBA)" if patio else "") + f"; {resultado}",
                              estado, handles))
        if peor_caso is None or exigido > peor_caso:
            peor_caso = exigido
    alcance = f"Ld {origen}" + (", ruido dominante de aeronaves (+4 dBA)" if aeronaves else "") + ". " + alcance
    return fila(estado=peor(estados), detalle=lineas, valor=f"{peor_caso} dBA" if peor_caso else "",
                limite="D2m,nT,Atr" if peor_caso else "",
                alcance=alcance if estados else "No hay recintos protegidos con fachada", **comun)


def _cubiertas_sobre(dibujo, recinto):
    """[(cubierta, m² de cubierta y m² de ventanas sobre el recinto, en planta)] de las cubiertas inclinadas."""
    from .architectural import metadata
    from .cubiertas import celdas_cubierta, nivel
    from .cubiertas_cad import leer
    from .geom import polygon as P
    from .levels import load

    if dibujo is None:
        return []
    catalogo, salida = load(dibujo), []
    techo = recinto["base"] + float(recinto["registro"].get("height") or 0.0)
    for entidad in dibujo.modelspace():
        if (metadata(entidad) or {}).get("kind") != "roof":
            continue
        try:
            cubierta = leer(entidad, catalogo)
            elevacion = nivel(cubierta, catalogo)["elevation"]
            entera = celdas_cubierta(cubierta, elevacion)
            perforada = celdas_cubierta(cubierta, elevacion, perforada=True)
        except ValueError:
            continue                    # ARQVALIDAR ya dice qué le pasa a esa cubierta
        piezas = recinto["sala"]["pieces"]
        encima = []
        for poligono, bajo, _alto in entera:
            area = P.overlap_area(piezas, P.convex_parts(poligono))
            if area > 0.05:
                from .cubiertas import cota

                cotas = [cota(bajo, p) for p in poligono]
                if recinto["base"] + 1.5 <= min(cotas) <= techo + 3.0 or recinto["base"] + 1.5 <= max(cotas) <= techo + 3.0:
                    encima.append(area)
        if not encima:
            continue
        total = sum(encima)
        abierto = sum(P.overlap_area(piezas, P.convex_parts(p)) for p, _b, _a in perforada)
        salida.append((cubierta, entidad.dxf.handle, total, max(0.0, total - abierto)))
    return salida


def _techos_y_suelos(modelo, tipos, manejadores, clases, grupo, ruido, unidad_de, dibujo):
    from .geom import polygon as P

    comun = dict(clave="hr_cubiertas_suelos", documento="DB-HR",
                 exigencia="HR · Cubiertas y suelos al aire exterior de recintos protegidos",
                 articulo="DB-HR, tabla 2.1, 3.1.2.5 y tabla 3.4")
    alcance = ("Cubiertas planas e inclinadas sobre recintos protegidos, con el porcentaje de ventanas de cubierta en "
               "planta, y forjados sin recinto dibujado debajo (suelos en contacto con el aire exterior)")
    ld, origen = ld_de(ruido)
    if ld is None or ruido["aeronaves"] == "":
        return fila(estado="PENDIENTE", alcance=alcance, **comun,
                    detalle=[detalle("Declare el Ld y si domina el ruido de aeronaves en DATOSCTE (Ruido)", "PENDIENTE")])
    aeronaves = ruido["aeronaves"] == "si"
    interiores = [r for r in modelo["recintos"] if r["interior"]]
    suelo_del_edificio = min((r["base"] for r in interiores), default=0.0)
    lineas, estados = [], []

    def evaluar(recinto, que, nombre, ciega, hueco, porcentaje, handles, falta):
        etiqueta = clases[recinto["id"]][0]
        exigido = exigencia_fachada(ld, aeronaves, columna_fachada(etiqueta, grupo))
        unidad = unidad_de.get(recinto["id"])
        texto = f"{recinto['nombre']} ({unidad + '; ' if unidad else ''}{etiqueta}), {que} {nombre}"
        if falta:
            estados.append("PENDIENTE")
            lineas.append(detalle(f"{texto}: falta {falta}", "PENDIENTE", handles))
            return
        estado, resultado = fachada(exigido, ciega, porcentaje, hueco)
        estados.append(estado)
        lineas.append(detalle(f"{texto}: D2m,nT,Atr ≥ {exigido} dBA; {resultado}", estado, handles))

    for recinto in sorted(interiores, key=lambda r: (r["base"], r["nombre"])):
        if not clases[recinto["id"]][0].startswith("Protegido"):
            continue
        piezas = recinto["sala"]["pieces"]
        techo = recinto["base"] + float(recinto["registro"].get("height") or 0.0)
        for forjado in modelo["forjados"]:
            registro = forjado["registro"]
            clase_ = registro.get("slab_kind", "forjado")
            tipo, datos = tipos.de("forjado", registro)
            nombre = (tipo or {}).get("name") or registro.get("name") or "Forjado"
            falta = "su tipología" if tipo is None else (
                "su RA,tr en TIPOLOGIAS" if datos.get("RA_tr_dBA") is None else "")
            if clase_ == "cubierta" and techo - 0.30 <= float(registro["base"]) <= techo + 1.0:
                if P.overlap_area(piezas, forjado["piezas"]) > 0.5:
                    evaluar(recinto, "cubierta plana", nombre, (datos or {}).get("RA_tr_dBA"), None, 0.0,
                            [recinto["handle"], forjado["handle"]], falta)
            elif (clase_ in ("forjado", "balcon") and abs(forjado["arriba"] - recinto["base"]) <= 0.30
                  and recinto["base"] > suelo_del_edificio + 0.30):
                comun_ = [c for a in piezas for b in forjado["piezas"] if len(c := P.convex_intersection(a, b)) >= 3]
                total = P.overlap_area(comun_, comun_) if comun_ else 0.0
                debajo = sum(P.overlap_area(comun_, r["sala"]["pieces"]) for r in modelo["recintos"]
                             if r is not recinto and abs(r["base"] + float(r["registro"].get("height") or 0.0)
                                                         - recinto["base"]) <= 1.0)
                if total - debajo > 0.5:
                    evaluar(recinto, f"suelo sobre el exterior ({_num(total - debajo, 1)} m² sin recinto dibujado debajo)",
                            nombre, (datos or {}).get("RA_tr_dBA"), None, 0.0, [recinto["handle"], forjado["handle"]], falta)
        for cubierta, handle, area, ventanas in _cubiertas_sobre(dibujo, recinto):
            tipo, datos = tipos.de("cubierta", cubierta)
            nombre = (tipo or {}).get("name") or cubierta.get("name") or "Cubierta"
            porcentaje = 100.0 * ventanas / area if area > 0 else 0.0
            falta = ("su tipología" if tipo is None else "su RA,tr en TIPOLOGIAS" if datos.get("RA_tr_dBA") is None
                     else "el RA,tr de sus ventanas de cubierta en TIPOLOGIAS"
                     if ventanas > 0.01 and datos.get("RA_tr_huecos_dBA") is None else "")
            evaluar(recinto, "cubierta", nombre, (datos or {}).get("RA_tr_dBA"),
                    (datos or {}).get("RA_tr_huecos_dBA") if ventanas > 0.01 else None, porcentaje if ventanas > 0.01 else 0.0,
                    [recinto["handle"], handle], falta)
    alcance = f"Ld {origen}" + (", ruido dominante de aeronaves (+4 dBA)" if aeronaves else "") + ". " + alcance
    return fila(estado=peor(estados), detalle=lineas,
                alcance=alcance if estados else "No hay recintos protegidos bajo cubierta ni sobre el exterior", **comun)


def techo_absorbente(caso, altura, techo):
    """αm,t mínimo del techo por el método simplificado (3.2.3.1) para un recinto de altura libre y techo dados."""
    a, b, *resto = TECHO_ABSORBENTE[caso]
    return altura * (a - b / techo ** 0.5) - (resto[0] if resto else 0.0)


def _area(recinto):
    from .geom import polygon as P

    return sum(abs(P.area(pieza)) for pieza in recinto["sala"]["pieces"])


def _reverberacion(modelo, clases, unidades, uso_dbsi):
    comun = dict(clave="hr_reverberacion", documento="DB-HR", exigencia="HR · Tiempo de reverberación y absorción",
                 articulo="DB-HR, 2.2 y 3.2")
    alcance = ("Aulas y salas de conferencias de hasta 350 m³, restaurantes y comedores (método simplificado: techo "
               "absorbente) y zonas comunes de edificios de uso residencial público, docente u hospitalario que comparten "
               "puertas con recintos protegidos. El plugin calcula lo que se pide; el material lo confirma el técnico")
    lineas, estados = [], []
    tipo_de = {r["id"]: u["tipo"] for u in unidades.values() for r in u["recintos"]}
    for recinto in sorted((r for r in modelo["recintos"] if r["interior"]), key=lambda r: (r["base"], r["nombre"])):
        etiqueta = clases[recinto["id"]][0]
        altura = float(recinto["registro"].get("height") or 0.0)
        techo = _area(recinto)
        volumen = techo * altura
        if techo <= 0 or altura <= 0:
            continue
        caso = {"Protegido (Aula)": "aula", "Protegido (Sala de conferencias)": "sala",
                "Protegido (Restaurante)": "restaurante"}.get(etiqueta)
        if caso in ("aula", "sala") and volumen > VOLUMEN_AULA:
            estados.append("NO APLICA")
            lineas.append(detalle(f"{recinto['nombre']}: {_num(volumen, 0)} m³, más de {VOLUMEN_AULA} m³: el DB-HR no lo "
                                  "regula", "NO APLICA", [recinto["handle"]]))
            continue
        if caso == "sala":
            estados.append("REVISAR")
            lineas.append(detalle(f"{recinto['nombre']} ({_num(volumen, 0)} m³): método general (3.2.2), T ≤ "
                                  f"{_num(REVERBERACION['aula'], 1)} s vacía y ≤ {_num(REVERBERACION['aula_butacas'], 1)} s "
                                  "con butacas", "REVISAR", [recinto["handle"]]))
            continue
        if caso:
            casos = ("aula", "aula_butacas") if caso == "aula" else ("restaurante",)
            partes = []
            for c in casos:
                alfa = techo_absorbente(c, altura, techo)
                rotulo = {"aula": "sin butacas", "aula_butacas": "con butacas tapizadas",
                          "restaurante": "restaurante o comedor"}[c]
                partes.append(f"{rotulo}: techo con αm ≥ {_num(max(alfa, 0.0), 2)}"
                              + (" (más de 1: añada tratamientos en las paredes, 3.2.3.2: Σ αm,i·Si = "
                                 f"{_num(alfa * techo, 1)} m²)" if alfa > 1 else ""))
            estados.append("REVISAR")
            lineas.append(detalle(f"{recinto['nombre']} ({_num(volumen, 0)} m³, h {_num(altura, 2)} m, techo "
                                  f"{_num(techo, 1)} m²): " + "; ".join(partes), "REVISAR", [recinto["handle"]]))
            continue
        zona_comun = etiqueta == "Habitable (Zona común)" or tipo_de.get(recinto["id"]) == "comun"
        if zona_comun and uso_dbsi in USOS_ZONAS_COMUNES and etiqueta not in NO_SIMPLIFICADA:
            vecinos = {(r or {}).get("id") for h in modelo["huecos"] if h["tipo"] == "door"
                       for r in h["recintos"].values() if recinto in h["recintos"].values()}
            if any(i and clases.get(i, ("",))[0].startswith("Protegido") for i in vecinos):
                pedido = ABSORCION_COMUNES * volumen
                estados.append("REVISAR")
                lineas.append(detalle(f"{recinto['nombre']} ({_num(volumen, 0)} m³): absorción A ≥ {_num(pedido, 1)} m² "
                                      f"(con solo el techo, αm ≥ {_num(pedido / techo, 2)})", "REVISAR",
                                      [recinto["handle"]]))
    return fila(estado=peor(estados), detalle=lineas, **comun,
                alcance=alcance if estados else "No hay aulas, salas de conferencias, restaurantes ni zonas comunes reguladas")
