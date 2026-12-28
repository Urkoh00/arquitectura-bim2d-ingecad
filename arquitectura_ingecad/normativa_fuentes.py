# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: registro de la edición, la página y el módulo de cada tabla del CTE que usa el plugin.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Registro de fuentes normativas.

``DOCUMENTOS`` identifica el PDF oficial con el que se cotejó cada Documento
Básico: fechas y huella SHA-256. ``TABLAS`` dice de qué apartado y página sale
cada tabla del código. ``scripts/comprobar_fuentes.py`` las coteja con los PDF.

Al cambiar la norma se añade aquí la edición nueva y se revisan sus tablas. Un
proyecto se rige por la edición en vigor en la fecha de su licencia: mientras
convivan dos, ``EN_TRAMITE`` lo advierte y el plugin sigue aplicando la de aquí.
"""
from collections import namedtuple

Documento = namedtuple("Documento", "titulo articulado comentarios paginas sha256")
Tabla = namedtuple("Tabla", "documento apartado paginas codigo")

WEB = "https://www.codigotecnico.org/DocumentosCTE/DocumentosCTE.html"
REVISADO = "16-12-2026"
EN_TRAMITE = ("Hay un proyecto de real decreto que modifica el CTE, en audiencia pública desde el 07-11-2025; el "
              f"{REVISADO} seguía sin aprobarse")
DOCUMENTOS = {
    "DB-HE": Documento("Ahorro de energía", "14-06-2022", "22-12-2023", 60,
                       "16945033342928c4f9795e04110fd170eb7bac5a937b831740deb9ffb2564959"),
    "DB-HS": Documento("Salubridad", "14-06-2022", "12-02-2025", 194,
                       "9552bf50f2d0cc7351dd8308e0e1c224d7ce38a95ed559f8a2863ecdcc172d42"),
    "DB-SUA": Documento("Seguridad de utilización y accesibilidad", "14-06-2022", "15-07-2024", 79,
                        "1bc0a3fe0bdf78f2f5bff14d7afe1c9ed5512b2a603333a9bc53f17a54a8785c"),
    "DB-SI": Documento("Seguridad en caso de incendio", "04-03-2025", "04-03-2025", 125,
                       "de8b214d7b2e5c5218b366c5185d514f0b51555e4c498f448d3cb7014abedc27"),
    "DB-HR": Documento("Protección frente al ruido", "20-12-2019", "20-12-2019", 92,
                       "785e2fb9dcf3cdb206118f5dda2ac4b87b8e8635c95ee8eeffd371932044859b"),
}
TABLAS = (
    Tabla("DB-HE", "HE 1, tabla 3.1.1.a", (17,), "higrotermia:U_LIM"),
    Tabla("DB-HE", "HE 1, tablas 3.1.1.b y 3.1.1.c", (18,), "he_global:K_LIM"),
    Tabla("DB-HE", "HE 1, tabla 3.1.2", (19,), "he_global:QSOL_LIM"),
    Tabla("DB-HE", "HE 1, tabla 3.2", (20,), "particiones_he:MISMO_USO"),
    Tabla("DB-HE", "HE 1, tabla 3.2", (20,), "particiones_he:DISTINTO_USO"),
    Tabla("DB-HE", "HE 3, tabla 3.1", (26,), "iluminacion_he3:VEEI"),
    Tabla("DB-HE", "HE 3, tabla 3.2", (27,), "iluminacion_he3:POTENCIA"),
    Tabla("DB-HE", "HE 3, 3.4", (27,), "iluminacion_he3:LUZ_NATURAL"),
    Tabla("DB-HE", "HE 4, 1.1", (31,), "acs_he4:UMBRAL"),
    Tabla("DB-HE", "HE 4, 3.1.1", (32,), "acs_he4:GRANDE"),
    Tabla("DB-HE", "HE 4, 3.1.1", (32,), "acs_he4:MINIMO"),
    Tabla("DB-HE", "HE 4, 3.1.1", (32,), "acs_he4:MINIMO_REDUCIDO"),
    Tabla("DB-HE", "HE 4, 3.1.4", (32,), "acs_he4:SCOP_MINIMO"),
    Tabla("DB-HE", "Anejo F, 1", (56,), "acs_he4:LITROS"),
    Tabla("DB-HE", "Anejo F, tabla a", (56,), "acs_he4:PERSONAS"),
    Tabla("DB-HE", "Anejo F, tabla b", (56,), "acs_he4:CENTRALIZACION"),
    Tabla("DB-HE", "Anejo F, tabla c", (56, 57), "acs_he4:CRITERIOS"),
    Tabla("DB-HE", "Anejo G, tabla a", (58,), "acs_he4:AGUA_FRIA"),
    Tabla("DB-HE", "Anejo G, 2", (59,), "acs_he4:GRADIENTE"),
    Tabla("DB-HE", "HE 5, 1.1", (35,), "fotovoltaica_he5:UMBRAL"),
    Tabla("DB-HE", "HE 5, 3.1", (35,), "fotovoltaica_he5:F_VIVIENDA"),
    Tabla("DB-HE", "HE 5, 3.1", (35,), "fotovoltaica_he5:F_OTROS"),
    Tabla("DB-HE", "HE 5, 3.1", (35,), "fotovoltaica_he5:CUBIERTA"),
    Tabla("DB-HS", "HS 3, tabla 2.1", (68,), "ventilacion_hs3:TABLA"),
    Tabla("DB-HS", "HS 5, tabla 4.1", (125,), "saneamiento_hs5:APARATOS"),
    Tabla("DB-HS", "HS 5, tabla 4.1", (125,), "saneamiento_hs5:FLUXOMETRO"),
    Tabla("DB-HS", "HS 5, tabla 4.1: cuartos completos", (125,), "saneamiento_hs5:CUARTOS"),
    Tabla("DB-HS", "HS 5, tabla 4.3", (126,), "saneamiento_hs5:RAMALES"),
    Tabla("DB-HS", "HS 5, tabla 4.4", (126,), "saneamiento_hs5:BAJANTES"),
    Tabla("DB-HS", "HS 5, tabla 4.5", (127,), "saneamiento_hs5:COLECTORES"),
    Tabla("DB-HS", "HS 5, tabla 4.7", (127,), "pluviales_hs5:CANALONES"),
    Tabla("DB-HS", "HS 5, tabla 4.8", (128,), "pluviales_hs5:BAJANTES"),
    Tabla("DB-HS", "HS 5, tabla 4.9", (128,), "saneamiento_hs5:COLECTORES_PLUVIALES"),
    Tabla("DB-HS", "HS 5, 4.3.2", (128, 129), "saneamiento_hs5:MIXTO"),
    Tabla("DB-HS", "HS 5, tabla 4.10", (129,), "saneamiento_hs5:VENTILACION"),
    Tabla("DB-HS", "HS 5, tabla 4.11", (130,), "saneamiento_hs5:VENTILACION_CADA_PLANTA"),
    Tabla("DB-HS", "HS 5, 3.3.1.2", (121,), "saneamiento_cte:A_BAJANTE"),
    Tabla("DB-HS", "HS 5, 3.3.1.2", (121,), "saneamiento_cte:BOTE_BAJANTE"),
    Tabla("DB-HS", "HS 5, 3.3.1.2", (121,), "saneamiento_cte:AL_BOTE"),
    Tabla("DB-HS", "HS 5, 3.3.1.2", (121,), "saneamiento_cte:MANGUETON"),
    Tabla("DB-HS", "HS 5, 3.3.1.4", (122,), "saneamiento_cte:PENDIENTE_MINIMA"),
    Tabla("DB-HS", "HS 5, 3.3.3.1", (124,), "saneamiento_cte:PROLONGACION"),
    Tabla("DB-HS", "HS 5, 3.3.3.1 y 3.3.3.3", (124,), "saneamiento_cte:RAMAL_LARGO"),
    Tabla("DB-HS", "HS 6, 2.1", (147,), "radon_hs6:NIVEL"),
    Tabla("DB-HS", "HS 6, 3.1.1.2", (148,), "radon_hs6:ESPESOR"),
    Tabla("DB-HS", "HS 6, 3.1.2", (149,), "radon_hs6:RENOVACIONES"),
    Tabla("DB-HS", "HS 6, 3.2.3 y 3.2.4", (149,), "radon_hs6:ABERTURAS"),
    Tabla("DB-HS", "HS 6, apéndice B", tuple(range(156, 191)), "radon_municipios:MUNICIPIOS"),
    Tabla("DB-HR", "HR, tabla 2.1", (12,), "ruido_hr:D2M"),
    Tabla("DB-HR", "HR, 2.1.1: sin datos de Ld", (12,), "ruido_hr:LD_SIN_DATO"),
    Tabla("DB-HR", "HR, 2.1.1: aeronaves", (13,), "ruido_hr:AERONAVES"),
    Tabla("DB-HR", "HR, tabla 2.1: tramos de Ld", (12,), "ruido_hr:LD_TRAMOS"),
    Tabla("DB-HR", "HR, tabla 3.1", (20,), "ruido_hr:TABIQUERIA"),
    Tabla("DB-HR", "HR, tabla 3.2: tipo 1", (24,), "ruido_hr:TIPO1"),
    Tabla("DB-HR", "HR, tabla 3.2: tipo 2", (24,), "ruido_hr:TIPO2"),
    Tabla("DB-HR", "HR, tabla 3.2: tipo 3", (24,), "ruido_hr:TIPO3"),
    Tabla("DB-HR", "HR, 3.1.2.4", (30,), "ruido_hr:MEDIANERIA"),
    Tabla("DB-HR", "HR, tabla 3.3", (28, 29, 30), "ruido_hr:TIPO_HORIZONTAL"),
    Tabla("DB-HR", "HR, tabla 3.3, nota 4", (30,), "ruido_hr:EPS"),
    Tabla("DB-HR", "HR, 2.2: tiempo de reverberación", (15,), "ruido_hr:REVERBERACION"),
    Tabla("DB-HR", "HR, 2.2: volumen de aulas", (15,), "ruido_hr:VOLUMEN_AULA"),
    Tabla("DB-HR", "HR, 2.2: zonas comunes", (15,), "ruido_hr:ABSORCION_COMUNES"),
    Tabla("DB-HR", "HR, 3.2.3.1: expresiones 3.27 a 3.29", (45,), "ruido_hr:TECHO_ABSORBENTE"),
    Tabla("DB-HR", "HR, tabla 3.2: tipo 1 entre paréntesis", (24,), "ruido_hr:TIPO1_ACTIVIDAD"),
    Tabla("DB-HR", "HR, tabla 3.2: tipo 2 entre paréntesis", (24,), "ruido_hr:TIPO2_ACTIVIDAD"),
    Tabla("DB-HR", "HR, tabla 3.2: tipo 3 entre paréntesis", (24, 25), "ruido_hr:TIPO3_ACTIVIDAD"),
    Tabla("DB-HR", "HR, tabla 3.3 entre paréntesis", (28, 29, 30), "ruido_hr:TIPO_HORIZONTAL_ACTIVIDAD"),
    Tabla("DB-HR", "HR, 2.1.1: patios y zonas tranquilas", (12, 13), "ruido_hr:PATIO"),
    Tabla("DB-HR", "HR, 3.1.2.3.4, 2: trasdosado por una cara", (20,), "ruido_hr:UNA_CARA"),
    Tabla("DB-HR", "HR, 3.1.2.3.4, 4", (21,), "ruido_hr:PUERTAS"),
    Tabla("DB-HR", "HR, tabla 3.4", (32,), "ruido_hr:FACHADAS"),
    Tabla("DB-HR", "HR, tabla 3.4: porcentaje de huecos", (32,), "ruido_hr:PORCENTAJES"),
    Tabla("DB-SI", "SI 1, tabla 1.2", (18,), "incendio_zonas:PAREDES"),
    Tabla("DB-SI", "SI 1, tabla 2.2", (25,), "incendio_zonas:RIESGO"),
    Tabla("DB-SI", "SI 2, 1.2", (29,), "incendio_fachadas:SEPARACION"),
    Tabla("DB-SI", "SI 2, 1.3", (30,), "incendio_fachadas:FRANJA"),
    Tabla("DB-SI", "SI 2, 1.4", (31,), "incendio_fachadas:SISTEMA"),
    Tabla("DB-SI", "SI 2, 1.5", (31,), "incendio_fachadas:CAMARA"),
    Tabla("DB-SI", "SI 2, 1.6", (31,), "incendio_fachadas:ARRANQUE"),
    Tabla("DB-SI", "SI 3, tabla 2.1", (35, 36, 37), "incendio_si:DENSIDAD"),
    Tabla("DB-SI", "SI 4, tabla 1.1: bocas de incendio", (55, 56, 57, 58), "incendio_instalaciones:BIE"),
    Tabla("DB-SI", "SI 4, tabla 1.1: columna seca", (56, 57), "incendio_instalaciones:COLUMNA"),
    Tabla("DB-SI", "SI 4, tabla 1.1: columna seca de aparcamientos", (58,), "incendio_instalaciones:PLANTAS_COLUMNA"),
    Tabla("DB-SI", "SI 4, tabla 1.1: alarma", (56, 57), "incendio_instalaciones:ALARMA"),
    Tabla("DB-SI", "SI 4, tabla 1.1: detección", (56, 57, 58), "incendio_instalaciones:DETECCION"),
    Tabla("DB-SI", "SI 4, tabla 1.1: detección en todo el edificio", (56, 57), "incendio_instalaciones:DETECCION_TODO"),
    Tabla("DB-SI", "SI 4, tabla 1.1: hidrantes", (56, 57, 58), "incendio_instalaciones:HIDRANTE"),
    Tabla("DB-SI", "SI 4, tabla 1.1: hidrantes de pública concurrencia", (57,), "incendio_instalaciones:HIDRANTE_PUBLICO"),
    Tabla("DB-SI", "SI 4, tabla 1.1: hidrantes en general", (56,), "incendio_instalaciones:HIDRANTE_ALTURA"),
    Tabla("DB-SI", "SI 4, tabla 1.1: extinción automática", (56,), "incendio_instalaciones:EXTINCION_HOTEL"),
    Tabla("DB-SI", "SI 5, 1.1 y 1.2", (60, 61), "incendio_bomberos:MEDIDAS"),
    Tabla("DB-SI", "SI 5, 1.2.1.c", (60,), "incendio_bomberos:SEPARACION"),
    Tabla("DB-SI", "SI 5, 2.1", (61,), "incendio_bomberos:HUECO"),
    Tabla("DB-SI", "SI 6, tabla 3.1", (64,), "incendio_zonas:ESTRUCTURA"),
    Tabla("DB-HE", "HE 6, 1.2.a", (37,), "aparcamiento_cte:EXCLUIDAS"),
    Tabla("DB-HE", "HE 6, 3.2", (38,), "aparcamiento_cte:ESTACION"),
    Tabla("DB-HE", "HE 6, 3.2: plazas accesibles", (38,), "aparcamiento_cte:ACCESIBLES_ESTACION"),
    Tabla("DB-SUA", "SUA 1, tabla 1.1", (14,), "seguridad_sua:RD"),
    Tabla("DB-SUA", "SUA 1, tabla 1.2: zonas secas", (15,), "seguridad_sua:SECA"),
    Tabla("DB-SUA", "SUA 1, tabla 1.2: zonas húmedas", (15,), "seguridad_sua:HUMEDA"),
    Tabla("DB-SUA", "SUA 1, tabla 1.2: exteriores, piscinas y duchas", (15,), "seguridad_sua:EXTERIOR"),
    Tabla("DB-SUA", "SUA 1, tabla 4.1 y 4.2.2", (23,), "escaleras:ANCHURA_GENERAL"),
    Tabla("DB-SUA", "SUA 2, 1.3.2: antepecho", (33,), "seguridad_sua:ANTEPECHO"),
    Tabla("DB-SUA", "SUA 2, 1.3.2: puertas, altura", (33,), "seguridad_sua:ALTO_PUERTA"),
    Tabla("DB-SUA", "SUA 2, 1.3.2: puertas, anchura", (33,), "seguridad_sua:JUNTO_PUERTA"),
    Tabla("DB-SUA", "SUA 2, tabla 1.1: desnivel menor", (33,), "seguridad_sua:DESNIVEL_BAJO"),
    Tabla("DB-SUA", "SUA 2, tabla 1.1: desnivel mayor", (33,), "seguridad_sua:DESNIVEL_ALTO"),
    Tabla("DB-SUA", "SUA 8, 1.2", (48,), "rayo_sua8:ALTURA_SIEMPRE"),
    Tabla("DB-SUA", "SUA 8, tabla 1.1", (49,), "rayo_sua8:C1"),
    Tabla("DB-SUA", "SUA 8, tabla 1.2", (50,), "rayo_sua8:C2"),
    Tabla("DB-SUA", "SUA 8, tabla 1.3", (50,), "rayo_sua8:C3"),
    Tabla("DB-SUA", "SUA 8, tabla 1.4", (50,), "rayo_sua8:C4"),
    Tabla("DB-SUA", "SUA 8, tabla 1.5", (50,), "rayo_sua8:C5"),
    Tabla("DB-SUA", "SUA 8, tabla 2.1", (51,), "rayo_sua8:NIVELES"),
    Tabla("DB-SUA", "SUA 9, tabla 1.1", (56,), "aparcamiento_cte:ALOJAMIENTOS"),
    Tabla("DB-SUA", "SUA 9, 1.2.3: uso público", (56,), "aparcamiento_cte:PUBLICAS"),
    Tabla("DB-SUA", "SUA 9, 1.2.3: otros usos", (56,), "aparcamiento_cte:OTRAS"),
    Tabla("DB-SUA", "SUA 9, 1.2.3: otros usos, límite", (56,), "aparcamiento_cte:OTRAS_HASTA"),
    Tabla("DB-SUA", "SUA 9, 1.2.3: otros usos, más plazas", (56,), "aparcamiento_cte:OTRAS_MAS"),
)


#: documentos citados de los que el plugin no toma tablas: su edición vigente según codigotecnico.org, sin
#: cotejar con la huella de su PDF (no hay tablas que comprobar). Al cambiar la norma se actualizan aquí.
EDICIONES_CITADAS = {
    "CTE": "CTE, Parte I: versión de 14-06-2022 (Real Decreto 450/2022)",
    "DB-SE": ("DB-SE (Seguridad estructural): DB-SE 20-12-2019, SE-AE abril de 2009, SE-C 20-12-2019, "
              "SE-A enero de 2008, SE-F 20-12-2019 y SE-M 20-12-2019"),
}
CITADAS_REVISADO = "23-12-2026"

# La confirmación del propietario abarca las alturas, no el cotejo completo del decreto.
EDICIONES_PENDIENTES = {
    "Habitabilidad": {
        "edicion": "Decreto 10/2019, de 12 de febrero (DOE n.º 33, de 18-02-2019)",
        "motivo": "Cotejo completo pendiente; el propietario solo confirmó las alturas el 07-11-2026.",
    },
}


def edicion(documento):
    """«DB-SI, articulado de 04-03-2025 y comentarios de 04-03-2025», o '' si no está registrado."""
    if documento in EDICIONES_PENDIENTES:
        return EDICIONES_PENDIENTES[documento]["edicion"]
    d = DOCUMENTOS.get(documento)
    if d:
        return f"{documento} ({d.titulo}): articulado de {d.articulado}, comentarios de {d.comentarios}"
    citada = EDICIONES_CITADAS.get(documento)
    return (f"{citada}, según {WEB} el {CITADAS_REVISADO}; sin cotejar con su PDF, porque el plugin no usa sus tablas"
            if citada else "")


def valor(tabla):
    """El objeto del código al que se refiere una entrada."""
    from importlib import import_module

    modulo, atributo = tabla.codigo.split(":")
    return getattr(import_module("." + modulo, __package__), atributo)


def numeros(objeto):
    """Números finitos de una tabla del código, sin repetir."""
    import math

    if isinstance(objeto, bool) or objeto is None or isinstance(objeto, str):
        return set()
    if isinstance(objeto, (int, float)):
        return {objeto} if math.isfinite(objeto) else set()
    partes = objeto.values() if isinstance(objeto, dict) else objeto
    return set().union(*(numeros(p) for p in partes)) if partes else set()
