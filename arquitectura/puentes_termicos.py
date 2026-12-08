# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: transmitancia térmica lineal ψ de los encuentros (atlas del DA DB-HE/3), sin interfaz.
"""Atlas de puentes térmicos del DA DB-HE/3 (enero de 2014), apartado 5.

Se transcriben los valores Ψi (sistema de dimensiones interiores, 5.1.2): son
los que corresponden a áreas medidas por la cara interior, como las del modelo
de recintos. Cada familia tiene grupos ordenados de mejor a peor
comportamiento; cada grupo es una tabla por U del muro (filas) y, según la
familia, por U del marco, de la cubierta, del suelo, espesor del forjado o
lado del pilar (columnas).

Entre filas y columnas se interpola linealmente (5.1.3). Fuera del intervalo
tabulado se toma el extremo y se avisa: el DA admite extrapolar, pero el
plugin no lo hace en silencio.

Este módulo no carga el anfitrión ni Qt.
"""
import math

FUENTE = "DA DB-HE/3 Puentes térmicos (enero de 2014), apartado 5, valores Ψi"

#: U del muro de las filas del atlas (W/m²K).
U_MURO = (0.73, 0.44, 0.31, 0.27, 0.24)
U_MARCO = (5.7, 4.0, 3.2, 2.2, 1.8)
U_SUELO = (0.53, 0.52, 0.42, 0.37, 0.32)

#: familia: (título, variable de columna, columnas, {grupo: (descripción, filas)}).
#: ``filas`` sigue ``U_MURO`` salvo que el grupo dé sus propias filas como
#: ``{"u_muro": (...), "valores": (...)}``.
ATLAS = {
    "pilar": ("Pilares integrados en fachada", "lado_pilar", (0.25, 0.30, 0.35), {
        1: ("con continuidad del aislamiento de fachada",
            # Una sola columna (20x20 / 30x30): se repite para las tres.
            ((0.02,) * 3, (0.01,) * 3, (0.00,) * 3, (0.00,) * 3, (0.00,) * 3)),
        2: ("sin continuidad del aislamiento de fachada",
            ((1.03, 1.20, 1.36), (1.05, 1.24, 1.40), (1.00, 1.20, 1.37),
             (0.97, 1.17, 1.35), (0.94, 1.15, 1.32))),
    }),
    "jamba": ("Jambas", "u_marco", U_MARCO, {
        1: ("con continuidad entre el aislamiento de fachada y la carpintería",
            ((0.38, 0.17, 0.12, 0.07, 0.05), (0.42, 0.16, 0.10, 0.05, 0.03),
             (0.22, 0.11, 0.07, 0.04, 0.03), (0.20, 0.10, 0.07, 0.04, 0.03),
             (0.20, 0.10, 0.07, 0.04, 0.03))),
        2: ("sin continuidad entre el aislamiento y la carpintería",
            ((0.47, 0.39, 0.40, 0.41, 0.41), (0.49, 0.42, 0.43, 0.44, 0.44),
             (0.50, 0.43, 0.43, 0.44, 0.45), (0.50, 0.43, 0.43, 0.44, 0.45),
             (0.50, 0.43, 0.43, 0.44, 0.45))),
        3: ("sin continuidad y con separación importante",
            ((0.58, 0.53, 0.52, 0.52, 0.52), (0.63, 0.58, 0.58, 0.58, 0.58),
             (0.65, 0.60, 0.60, 0.60, 0.60), (0.66, 0.61, 0.61, 0.61, 0.61),
             (0.66, 0.62, 0.61, 0.61, 0.61))),
    }),
    "dintel": ("Dinteles", "u_marco", U_MARCO, {
        1: ("con continuidad entre el aislamiento de fachada y la carpintería",
            ((0.30, 0.11, 0.10, 0.12, 0.13), (0.32, 0.11, 0.10, 0.11, 0.12),
             (0.16, 0.07, 0.08, 0.09, 0.10), (0.14, 0.06, 0.06, 0.08, 0.09),
             (0.14, 0.05, 0.06, 0.08, 0.09))),
        2: ("sin continuidad entre el aislamiento y la carpintería",
            ((0.62, 0.60, 0.62, 0.64, 0.65), (0.69, 0.67, 0.68, 0.70, 0.71),
             (0.73, 0.70, 0.72, 0.74, 0.74), (0.74, 0.72, 0.73, 0.75, 0.76),
             (0.75, 0.73, 0.74, 0.76, 0.77))),
        3: ("sin continuidad, cargadero pasante y carpintería a haces exteriores",
            ((0.80, 0.81, 0.82, 0.84, 0.85), (0.88, 0.88, 0.89, 0.91, 0.92),
             (0.93, 0.93, 0.94, 0.96, 0.96), (0.95, 0.94, 0.96, 0.97, 0.98),
             (0.97, 0.96, 0.97, 0.99, 1.00))),
    }),
    "alfeizar": ("Alféizares", "u_marco", U_MARCO, {
        1: ("con continuidad entre el aislamiento de fachada y la carpintería",
            ((0.25, 0.12, 0.10, 0.09, 0.09), (0.24, 0.12, 0.10, 0.09, 0.09),
             (0.19, 0.11, 0.09, 0.08, 0.08), (0.18, 0.10, 0.09, 0.08, 0.08),
             (0.17, 0.10, 0.08, 0.08, 0.08))),
        2: ("sin continuidad y sin gran separación, o fachada de una hoja sin aislamiento",
            ((0.20, 0.14, 0.13, 0.13, 0.13), (0.23, 0.16, 0.15, 0.15, 0.15),
             (0.24, 0.17, 0.16, 0.16, 0.17), (0.25, 0.18, 0.17, 0.17, 0.17),
             (0.25, 0.18, 0.17, 0.17, 0.17))),
        3: ("sin continuidad y con gran separación",
            ((0.51, 0.44, 0.44, 0.44, 0.44), (0.54, 0.48, 0.48, 0.48, 0.48),
             (0.56, 0.50, 0.50, 0.50, 0.50), (0.57, 0.51, 0.50, 0.50, 0.51),
             (0.57, 0.51, 0.51, 0.51, 0.51))),
    }),
    "capialzado": ("Capialzados (cajón de persiana)", "u_marco", U_MARCO, {
        1: ("de PVC o madera con aislamiento",
            ((0.08, 0.05, 0.03, 0.00, -0.01), (0.11, 0.08, 0.06, 0.03, 0.02),
             (0.13, 0.10, 0.08, 0.05, 0.04), (0.13, 0.10, 0.08, 0.06, 0.04),
             (0.13, 0.09, 0.08, 0.05, 0.03))),
        2: ("de PVC o madera sin aislamiento",
            ((0.92,) * 5, (0.97,) * 5, (0.99,) * 5, (1.01,) * 5, (1.04,) * 5)),
        3: ("metálicos",
            ((1.41, 1.41, 1.41, 1.41, 1.41), (1.45, 1.45, 1.45, 1.45, 1.45),
             (1.44, 1.45, 1.45, 1.44, 1.44), (1.49, 1.48, 1.48, 1.48, 1.48),
             (1.51, 1.52, 1.52, 1.52, 1.52))),
    }),
    "frente_forjado": ("Frentes de forjado", "espesor_forjado", (0.25, 0.30, 0.35), {
        1: ("con continuidad del aislamiento de fachada",
            ((0.25, 0.29, 0.33), (0.15, 0.17, 0.19), (0.10, 0.12, 0.13),
             (0.09, 0.10, 0.12), (0.08, 0.09, 0.10))),
        2: ("sin continuidad del aislamiento de fachada",
            ((0.88, 0.97, 1.07), (0.81, 0.91, 0.99), (0.75, 0.84, 0.92),
             (0.72, 0.81, 0.89), (0.70, 0.78, 0.86))),
    }),
    # El atlas repite la columna 0,28 tres veces con los mismos valores: se toma una.
    "cubierta": ("Encuentro de fachada con cubierta plana", "u_cubierta", (0.50, 0.38, 0.28), {
        1: ("con continuidad entre el aislamiento de fachada y el de cubierta",
            ((0.37, 0.37, 0.35), (0.32, 0.30, 0.28), (0.29, 0.27, 0.25),
             (0.29, 0.27, 0.24), (0.28, 0.26, 0.24))),
        2: ("sin continuidad entre el aislamiento de fachada y el de cubierta",
            ((0.93, 0.96, 0.99), (0.90, 0.93, 0.96), (0.85, 0.88, 0.91),
             (0.82, 0.85, 0.88), (0.80, 0.83, 0.85))),
    }),
    "esquina_saliente": ("Esquinas salientes (al exterior)", None, (), {
        1: ("geométrica", ((0.11,), (0.08,), (0.06,), (0.06,), (0.05,))),
    }),
    "esquina_entrante": ("Esquinas entrantes (al interior)", None, (), {
        1: ("geométrica", ((-0.16,), (-0.11,), (-0.08,), (-0.08,), (-0.07,))),
    }),
    "forjado_aire": ("Forjados inferiores en contacto con el aire exterior", "u_suelo", U_SUELO, {
        # Fila 0,73 / columna 0,52: 0,52 en el original (los vecinos rondan 0,26); se transcribe tal cual.
        1: ("con aislamiento sobre el forjado o continuidad con el de fachada",
            ((0.26, 0.52, 0.24, 0.23, 0.22), (0.26, 0.26, 0.24, 0.23, 0.22),
             (0.27, 0.27, 0.24, 0.23, 0.22), (0.27, 0.27, 0.24, 0.23, 0.22),
             (0.27, 0.27, 0.25, 0.23, 0.22))),
        2: ("con aislamiento bajo el forjado, sin continuidad con el de fachada",
            ((0.80, 0.81, 0.84, 0.86, 0.88), (0.79, 0.79, 0.82, 0.84, 0.86),
             (0.77, 0.77, 0.80, 0.82, 0.83), (0.76, 0.76, 0.79, 0.81, 0.82),
             (0.75, 0.75, 0.78, 0.80, 0.81))),
    }),
    "solera": ("Suelos en contacto con el terreno", "u_suelo", U_SUELO, {
        1: ("con continuidad entre el aislamiento de fachada y el de solera",
            ((0.31, 0.30, 0.23, 0.19, 0.15), (0.38, 0.37, 0.30, 0.26, 0.22),
             (0.42, 0.41, 0.33, 0.29, 0.25), (0.43, 0.42, 0.35, 0.30, 0.26),
             (0.44, 0.43, 0.35, 0.31, 0.27))),
        2: ("sin continuidad entre el aislamiento de fachada y el de solera",
            ((0.44, 0.43, 0.35, 0.31, 0.26), (0.53, 0.52, 0.44, 0.40, 0.35),
             (0.57, 0.56, 0.48, 0.43, 0.39), (0.58, 0.57, 0.49, 0.45, 0.40),
             (0.59, 0.58, 0.50, 0.45, 0.41))),
        3: ("sin aislamiento en fachada (termoarcilla de 24 y 29 cm)",
            {"u_muro": (0.89, 0.84),
             "valores": ((0.34, 0.34, 0.27, 0.23, 0.18), (0.39, 0.38, 0.31, 0.27, 0.23))}),
    }),
}

NOMBRES = {"lado_pilar": "lado del pilar", "u_marco": "U del marco",
           "espesor_forjado": "espesor del forjado", "u_cubierta": "U de la cubierta",
           "u_suelo": "U del suelo"}

#: Familias cuyo grupo elige el proyectista (las esquinas son geométricas).
ELEGIBLES = tuple(f for f, datos in ATLAS.items() if len(datos[3]) > 1)


def grupos(familia):
    """[(grupo, descripción)] de una familia, de mejor a peor."""
    return [(g, d[0]) for g, d in sorted(ATLAS[familia][3].items())]


#: Grupo que se supone mientras el proyecto no declare otro: el de mayor ψ para
#: muros con aislamiento. En soleras el grupo 3 es el de muros sin aislar
#: (U del muro 0,84 a 0,89), no el peor caso general.
DESFAVORABLE = {"solera": 2}


def desfavorable(familia):
    """Grupo supuesto (desfavorable) de una familia elegible."""
    return DESFAVORABLE.get(familia, max(ATLAS[familia][3]))


def _tramo(eje, valor):
    """(i, j, t) para interpolar en un eje tabulado (creciente o decreciente)."""
    if len(eje) == 1:
        return 0, 0, 0.0, valor != eje[0]
    creciente = eje[-1] > eje[0]
    bajo, alto = (eje[0], eje[-1]) if creciente else (eje[-1], eje[0])
    fuera = valor < bajo or valor > alto
    valor = min(max(valor, bajo), alto)
    for i in range(len(eje) - 1):
        a, b = eje[i], eje[i + 1]
        if min(a, b) <= valor <= max(a, b):
            return i, i + 1, (valor - a) / (b - a), fuera
    raise AssertionError("eje sin tramo")


def psi(familia, grupo, u_muro, columna=None):
    """Ψi (W/mK) del atlas y si se ha tomado el extremo por quedar fuera de la tabla.

    ``columna`` es la variable de la familia (U del marco, espesor del forjado
    en m, etc.); las esquinas no la usan.
    """
    if familia not in ATLAS:
        raise ValueError(f"Encuentro sin familia en el atlas: {familia}")
    _titulo, variable, columnas, tablas = ATLAS[familia]
    if grupo not in tablas:
        raise ValueError(f"{ATLAS[familia][0]}: grupo {grupo} inexistente")
    comprobar = [("U del muro", u_muro)] + ([(NOMBRES[variable], columna)] if variable else [])
    for nombre, valor in comprobar:
        if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
            raise ValueError(f"{ATLAS[familia][0]}: {nombre} sin valor")
    tabla = tablas[grupo][1]
    filas_u = U_MURO
    if isinstance(tabla, dict):
        filas_u, tabla = tabla["u_muro"], tabla["valores"]
    i0, i1, ti, fuera_f = _tramo(filas_u, u_muro)
    if variable is None:
        return tabla[i0][0] + (tabla[i1][0] - tabla[i0][0]) * ti, fuera_f
    j0, j1, tj, fuera_c = _tramo(columnas, columna)

    def fila(i):
        return tabla[i][j0] + (tabla[i][j1] - tabla[i][j0]) * tj

    return fila(i0) + (fila(i1) - fila(i0)) * ti, fuera_f or fuera_c
