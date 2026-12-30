# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: datos del CTE que el dibujo no contiene (radón, incendio, aparcamiento, rayo, saneamiento, agua caliente, fotovoltaica y ruido): campos y validación.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Datos declarados de DATOSCTE, guardados en ``general.datos_cte``.

Un dato sin declarar vale ``""`` o ``None`` y deja su exigencia PENDIENTE: nunca
se supone. Cada apartado trae sus campos, que son los mismos en la ficha y en la
línea de órdenes. Sin Qt.
"""
from __future__ import annotations

import math
from copy import deepcopy

from .linea_campos import Campo

SI_NO = (("Sin declarar", ""), ("Sí", "si"), ("No", "no"))
APARTADOS = (("radon", "Radón"), ("fachadas", "Fachadas"), ("instalaciones", "Instalaciones"), ("bomberos", "Bomberos"),
             ("aparcamiento", "Aparcamiento"), ("rayo", "Rayo"), ("saneamiento", "Saneamiento"),
             ("acs", "Agua caliente"), ("fotovoltaica", "Fotovoltaica"), ("ruido", "Ruido"))
#: origen del índice de ruido día, Ld (DB-HR, 2.1.1)
ORIGENES_LD = (("Sin declarar", ""), ("Mapa de ruido o dato de la administración", "mapa"),
               ("Sin datos oficiales, área de uso residencial: 60 dBA", "residencial"))
#: datos del DB-HR que el dibujo no contiene
RUIDO = {"origen_ld": "", "ld": None, "aeronaves": ""}


def defectos():
    from . import (acs_he4, aparcamiento_cte, fotovoltaica_he5, incendio_bomberos, incendio_fachadas, incendio_instalaciones,
                   radon_hs6, rayo_sua8, saneamiento_cte)

    salida = {"radon": dict(radon_hs6.DEFECTOS), "fachadas": dict(incendio_fachadas.DEFECTOS),
            "instalaciones": dict(incendio_instalaciones.DEFECTOS), "bomberos": dict(incendio_bomberos.DEFECTOS),
              "aparcamiento": dict(aparcamiento_cte.DEFECTOS), "rayo": dict(rayo_sua8.DEFECTOS),
              "saneamiento": dict(saneamiento_cte.DEFECTOS),
              "acs": dict(acs_he4.DEFECTOS), "fotovoltaica": dict(fotovoltaica_he5.DEFECTOS), "ruido": dict(RUIDO)}
    for datos in salida.values():
        datos["referencia"] = ""
    return salida


def apartado_de(clave):
    """Apartado del que depende una fila del panel, o None."""
    return next((a for inicio, a in (("hs6", "radon"), ("si2_reaccion", "fachadas"), ("si4", "instalaciones"),
                                     ("si5", "bomberos"), ("sua9_plazas", "aparcamiento"), ("he6", "aparcamiento"),
                                     ("sua8", "rayo"),
                                     ("hs5_residuales", "saneamiento"), ("he4", "acs"), ("he5", "fotovoltaica"),
                                     ("hr_fachadas", "ruido")) if clave.startswith(inicio)), None)


def con_referencia(filas, general):
    """Añade al alcance de cada fila de dónde salen los datos declarados."""
    datos = config(general)
    for f in filas:
        apartado = apartado_de(f["clave"])
        if apartado and datos[apartado]["referencia"]:
            f["alcance"] += f". Datos declarados según: {datos[apartado]['referencia']}"
    return filas


def config(general):
    """Datos completos: los guardados sobre los valores por defecto."""
    salida, guardado = defectos(), general.get("datos_cte") or {}
    for clave, valor in guardado.items():
        if isinstance(valor, dict) and clave in salida:
            salida[clave].update(valor)
    return salida


def campos(apartado, general):
    return [*_campos(apartado, general), Campo("referencia", "De dónde salen estos datos (certificado, medición, plano)")]


def _enteros(apartado):
    """Claves que cuentan cosas: no admiten decimales."""
    from .aparcamiento_cte import ENTEROS

    return {"instalaciones": ("hidrantes",), "aparcamiento": ENTEROS, "saneamiento": ("bombas",)}.get(apartado, ())


def _campos(apartado, general):
    from . import acs_he4 as H
    from . import aparcamiento_cte as A
    from . import incendio_bomberos as B
    from . import incendio_instalaciones as I
    from . import radon_hs6 as R
    from . import rayo_sua8 as Y
    from . import saneamiento_cte as S

    def opcional(clave, titulo, minimo, maximo, cuando=None):
        return Campo(clave, titulo + " (Sin_fijar: sin declarar)", "opcional", minimo=minimo, maximo=maximo, cuando=cuando)

    if apartado == "radon":
        con_barrera = lambda v: v["barrera"] in ("lamina", "calculada")
        return [
            Campo("no_figura", "He comprobado que el municipio no figura en el apéndice B", "logico"),
            Campo("separado", "Locales habitables separados del terreno por un espacio abierto", "logico"),
            Campo("barrera", "Barrera de protección", "opcion", R.BARRERAS),
            opcional("difusion", "Coeficiente de difusión de la barrera, en 10⁻¹² m²/s", 0.0001, 1e6, con_barrera),
            opcional("espesor", "Espesor de la barrera, en mm", 0.01, 2000.0, con_barrera),
            opcional("caudal", "Ventilación del local por m² de barrera, en m³/h·m²", 0.001, 1000.0,
                     lambda v: v["barrera"] == "calculada"),
            Campo("sistema", "Cámara o despresurización", "opcion", R.SISTEMAS),
            opcional("aberturas", "Aberturas de la cámara, en cm² por metro de perímetro", 0.0, 10000.0,
                     lambda v: v["sistema"] == "camara"),
            opcional("medido", "Edificio existente: promedio anual medido, en Bq/m³", 0.0, 1e6,
                     lambda v: general["he_global"].get("intervencion", "nueva") != "nueva"),
        ]
    if apartado == "fachadas":
        return [
            Campo("reaccion", "Reacción al fuego, si no está en la tipología del muro (p. ej. B-s3,d0)"),
            Campo("camara_ventilada", "Hay fachadas con cámara ventilada", "opcion", SI_NO),
            Campo("reaccion_camara", "Reacción al fuego del aislamiento de la cámara ventilada",
                  cuando=lambda v: v["camara_ventilada"] == "si"),
            Campo("barreras", "Barreras E 30 en los forjados que separan sectores", "opcion", SI_NO,
                  cuando=lambda v: v["camara_ventilada"] == "si"),
            Campo("arranque", "El público llega al arranque de la fachada", "opcion", SI_NO),
            opcional("altura", "Altura total de la fachada, en m; sin fijar, la del modelo", 0.5, 1000.0),
        ]
    if apartado == "instalaciones":
        return ([Campo(clave, titulo, "opcion", SI_NO) for clave, titulo in I.DECLARABLES]
                + [opcional("hidrantes", "Hidrantes exteriores a menos de 100 m de la fachada accesible", 0.0, 100.0),
                   opcional("cocina", "Potencia de la mayor cocina que no es de vivienda, en kW", 0.0, 10000.0),
                   Campo("robotizado", "El aparcamiento es robotizado", "logico")])
    if apartado == "aparcamiento":
        otros = lambda v: v["uso"] != "vivienda"
        return [
            opcional("plazas", "Plazas de aparcamiento del edificio, también las exteriores; 0 si no hay", 0.0, 100000.0),
            Campo("uso", "A qué sirve el aparcamiento; sin declarar, al uso del edificio", "opcion", A.USOS),
            opcional("accesibles", "Plazas accesibles previstas", 0.0, 100000.0),
            opcional("alojamientos", "Alojamientos del establecimiento", 0.0, 100000.0, lambda v: v["uso"] in ("", "alojamiento")),
            opcional("reservadas", "Plazas reservadas para usuarios de silla de ruedas en salas con asientos", 0.0, 10000.0, otros),
            opcional("conduccion", "Plazas con conducción de cables para recarga", 0.0, 100000.0),
            opcional("estaciones", "Estaciones de recarga previstas", 0.0, 100000.0, otros),
            Campo("estado_titular", "Edificio de la Administración General del Estado", "logico", cuando=otros),
        ]
    if apartado == "rayo":
        return [
            opcional("ng", "Ng, impactos por año y km², del mapa de la figura 1.1 del DB-SUA 8", *Y.NG),
            Campo("entorno", "Situación del edificio (C1)", "opcion", Y.ENTORNO),
            Campo("estructura", "Estructura (C2)", "opcion", Y.ESTRUCTURA),
            Campo("cubierta", "Estructura de la cubierta (C2)", "opcion", Y.ESTRUCTURA),
            Campo("inflamable", "Contenido inflamable (C3)", "opcion", SI_NO),
            Campo("desocupado", "Edificio no ocupado normalmente (C4)", "logico"),
            Campo("imprescindible", "Su deterioro corta un servicio imprescindible o daña el ambiente (C5)", "opcion", SI_NO),
            Campo("peligrosas", "Se manipulan sustancias tóxicas, radiactivas, muy inflamables o explosivas", "opcion", SI_NO),
            Campo("instalacion", "Instalación de protección contra el rayo", "opcion", Y.INSTALACION),
        ]
    if apartado == "saneamiento":
        return [
            Campo("descarga", "Descarga de los inodoros", "opcion", S.DESCARGA),
            Campo("sifones", "Sifones de baños y aseos", "opcion", S.SIFONES),
            Campo("evacuacion", "Red de evacuación", "opcion", S.EVACUACION),
            Campo("colocacion", "Colector general", "opcion", S.COLOCACION),
            opcional("pendiente", "Pendiente del colector general, en %", 0.1, 20.0),
            Campo("colector", "Diámetro del colector general", "opcion", S.ADOPTADO),
            Campo("bajo_acometida", "Parte de la red queda por debajo de la cota de acometida", "opcion", SI_NO),
            opcional("bombas", "Bombas previstas", 0.0, 100.0, lambda v: v["bajo_acometida"] == "si"),
        ]
    if apartado == "acs":
        con_bomba = lambda v: v["bomba"] != ""
        return [
            Campo("centralizada", "Producción centralizada para varias viviendas", "opcion", SI_NO),
            Campo("consumo", "Consumo de lo que no es vivienda", "opcion", H.CONSUMO),
            opcional("personas", "Personas de ese uso", 0.0, 100000.0, lambda v: v["consumo"] not in ("", H.NINGUNO)),
            opcional("perdidas", "Pérdidas por distribución, acumulación y recirculación, en %", 0.0, 500.0),
            Campo("bomba", "Bomba de calor", "opcion", H.BOMBA),
            opcional("scop", "SCOPdhw de la bomba de calor", 1.0, 20.0, con_bomba),
            opcional("cubre_bomba", "Parte de la demanda que cubre la bomba de calor, en %", 0.0, 100.0, con_bomba),
            opcional("solar", "Parte que cubre la solar térmica, en %", 0.0, 100.0),
            opcional("fotovoltaica", "Parte que cubre la fotovoltaica conectada al agua caliente, en %", 0.0, 100.0),
            opcional("cubre_biomasa", "Parte que cubre la biomasa sólida o la red de distrito, en %", 0.0, 100.0),
            opcional("renovable_biomasa", "Energía primaria renovable de esa biomasa o red, en % de la total", 0.0, 100.0),
        ]
    if apartado == "ruido":
        return [
            Campo("origen_ld", "Índice de ruido día, Ld (DB-HR, 2.1.1)", "opcion", ORIGENES_LD),
            opcional("ld", "Ld de la zona, en dBA; en esquina, el mayor", 0.0, 120.0, lambda v: v["origen_ld"] == "mapa"),
            Campo("aeronaves", "El ruido exterior dominante es de aeronaves (huella acústica de un aeropuerto)", "opcion",
                  SI_NO),
        ]
    if apartado == "fotovoltaica":
        return [
            opcional("potencia", "Potencia de generación eléctrica renovable prevista, en kW", 0.0, 100000.0),
            opcional("cubierta", "Cubierta no transitable, en m²", 0.0, 1e6),
            opcional("captadores", "Cubierta ocupada por captadores solares térmicos, en m²", 0.0, 1e6),
            Campo("imposible", "Hay razones urbanísticas, arquitectónicas o de protección que impiden llegar a la mínima", "opcion", SI_NO),
        ]
    return ([opcional(clave, titulo, 0.0, 1000.0) for clave, titulo, *_resto in B.MEDIDAS]
            + [Campo(clave, titulo, "opcion", SI_NO) for clave, titulo in B.CONDICIONES])


def planos(apartado, general):
    """Valores para preguntar: el coeficiente va en 10⁻¹² m²/s y la confirmación, en sí o no."""
    datos = config(general)[apartado]
    if apartado == "radon":
        datos["no_figura"] = bool(datos["no_figura"]) and datos["no_figura"] == _sitio(general)
        if datos["difusion"] is not None:
            datos["difusion"] *= 1e12
    return datos


def _sitio(general):
    from .datos_partida import emplazamiento

    sitio = emplazamiento(general)
    return f"{sitio['municipio'].strip()} {sitio['provincia']}".strip()


def aplicar(valores, apartado, nuevos):
    """Copia de PARAMETROSARQ con el apartado cambiado y validado."""
    from . import fuego

    salida = deepcopy(valores)
    general = salida["general"]
    datos = config(general)
    cambio = {**datos[apartado], **{k: v for k, v in nuevos.items() if k in datos[apartado]}}
    if apartado == "radon":
        # Se confirma un municipio concreto: si cambia el emplazamiento, la confirmación deja de valer.
        cambio["no_figura"] = _sitio(general) if cambio["no_figura"] else ""
        if cambio["difusion"] is not None:
            cambio["difusion"] *= 1e-12
    if apartado == "fachadas":
        for clave in ("reaccion", "reaccion_camara"):
            cambio[clave] = fuego.normalizar_reaccion(cambio[clave]) if str(cambio[clave] or "").strip() else ""
    for clave in _enteros(apartado):
        if cambio[clave] is not None:
            if float(cambio[clave]) != int(cambio[clave]):
                raise ValueError(f"{dict(APARTADOS)[apartado]}: {clave} debe ser un número entero")
            cambio[clave] = int(cambio[clave])
    datos[apartado] = cambio
    general["datos_cte"] = validar(datos)
    return salida


def validar(datos):
    """Los datos si son válidos; ValueError con la clave que no lo es."""
    from . import acs_he4, aparcamiento_cte, fuego, radon_hs6, rayo_sua8, saneamiento_cte

    if not isinstance(datos, dict):
        raise ValueError("general.datos_cte: diccionario")
    base = defectos()
    if set(datos) - set(base):
        raise ValueError("general.datos_cte: claves desconocidas " + ", ".join(sorted(set(datos) - set(base))))
    listas = {"barrera": radon_hs6.BARRERAS, "sistema": radon_hs6.SISTEMAS, "uso": aparcamiento_cte.USOS,
              "entorno": rayo_sua8.ENTORNO, "estructura": rayo_sua8.ESTRUCTURA, "cubierta": rayo_sua8.ESTRUCTURA,
              "instalacion": rayo_sua8.INSTALACION, "sifones": saneamiento_cte.SIFONES,
              "descarga": saneamiento_cte.DESCARGA, "evacuacion": saneamiento_cte.EVACUACION,
              "colocacion": saneamiento_cte.COLOCACION, "colector": saneamiento_cte.ADOPTADO,
              "consumo": acs_he4.CONSUMO, "bomba": acs_he4.BOMBA, "origen_ld": ORIGENES_LD}
    textos = ("no_figura", "reaccion", "reaccion_camara", "referencia")
    for apartado, _titulo in APARTADOS:
        grupo = datos.get(apartado, {})
        # Los mismos límites que la ficha; ``general`` solo lo usan las condiciones de visibilidad.
        limites = {c.clave: (c.minimo, c.maximo) for c in _campos(apartado, None) if c.tipo == "opcional"}
        if not isinstance(grupo, dict) or set(grupo) - set(base[apartado]):
            raise ValueError(f"general.datos_cte.{apartado}: datos no reconocidos")
        for clave, valor in grupo.items():
            ruta, modelo = f"general.datos_cte.{apartado}.{clave}", base[apartado][clave]
            if isinstance(modelo, bool):
                valido = isinstance(valor, bool)
            elif modelo is None:
                valido = valor is None or (not isinstance(valor, bool) and isinstance(valor, (int, float))
                                           and math.isfinite(valor) and valor >= 0)
            elif clave in textos:
                valido = isinstance(valor, str)
                if valido and valor and clave.startswith("reaccion"):
                    fuego.leer_reaccion(valor)
            else:
                valido = valor in [v for _t, v in listas.get(clave, SI_NO)]
            if not valido:
                raise ValueError(f"{ruta}: valor no válido")
            minimo, maximo = limites.get(clave, (None, None))
            # La ficha pregunta el coeficiente de difusión en 10⁻¹² m²/s (planos/aplicar).
            visto = valor * 1e12 if (apartado, clave) == ("radon", "difusion") and valor is not None else valor
            if isinstance(visto, (int, float)) and not isinstance(visto, bool) and (
                    (minimo is not None and visto < minimo) or (maximo is not None and visto > maximo)):
                raise ValueError(f"{ruta}: {visto:g} fuera de [{minimo:g}, {maximo:g}]")
        if any(grupo.get(c) is not None and grupo[c] != int(grupo[c]) for c in _enteros(apartado)):
            raise ValueError(f"general.datos_cte.{apartado}: plazas, estaciones e hidrantes son números enteros")
        if any(grupo.get(c) == 0 for c in ("difusion", "espesor", "caudal")):
            raise ValueError("general.datos_cte.radon: la barrera y su ventilación deben ser mayores que cero")
        if apartado == "acs" and grupo.get("scop") is not None and grupo["scop"] < 1:
            raise ValueError("general.datos_cte.acs: el SCOPdhw no puede ser menor que 1")
    return datos
