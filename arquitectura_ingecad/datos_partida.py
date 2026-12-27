# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: datos de partida del proyecto (emplazamiento, zona climática, norte y usos), sin interfaz.
"""Datos de partida del proyecto para las comprobaciones del CTE.

PROYECTOARQ los reúne en un solo paso. Se guardan en ``general`` y ``usos``
de PARAMETROSARQ, dentro del DXF, con un solo Deshacer:

* ``general.emplazamiento``: provincia y altitud (deciden la zona por la
  Tabla a-Anejo B del DB-HE), municipio y ``origen_zona``: «tabla» si la zona
  sale de la tabla; «documento» si sale del documento reconocido de la
  comunidad autónoma por el municipio (``zonas_municipios``), que prevalece
  sobre la tabla; y «manual» si se fija a mano (BIBLIOTECAHE zona…).
* ``general.zona_cte`` y ``general.severidad_verano``: lo que usan los cálculos.
* ``general.datos_partida_confirmados``: el técnico ha revisado norte y usos.
  Un norte 0° o un uso por defecto no se distinguen de un dato real; esta
  marca evita tomarlos por revisados.

Con ``origen_zona`` «tabla» o «documento», una zona guardada que no coincide
con su fuente se rechaza: no puede haber dos verdades en el mismo dibujo.
"""
import copy
import math

ORIGENES = ("", "tabla", "documento", "manual")
EMPLAZAMIENTO = {"provincia": "", "municipio": "", "altitud": None, "origen_zona": ""}


def emplazamiento(general):
    """Copia completa del emplazamiento guardado (con los campos por defecto)."""
    return {**EMPLAZAMIENTO, **(general.get("emplazamiento") or {})}


def validar(general):
    """Comprueba los datos de partida de ``general``; ValueError si no son coherentes."""
    from . import zonas_climaticas as Z

    sitio = general.get("emplazamiento", EMPLAZAMIENTO)
    if not isinstance(sitio, dict) or set(sitio) - set(EMPLAZAMIENTO):
        raise ValueError("general.emplazamiento: provincia, municipio, altitud y origen_zona")
    sitio = emplazamiento(general)
    for clave in ("provincia", "municipio"):
        if not isinstance(sitio[clave], str):
            raise ValueError(f"general.emplazamiento.{clave}: texto")
    altitud = sitio["altitud"]
    if altitud is not None and (isinstance(altitud, bool) or not isinstance(altitud, (int, float))
                                or not math.isfinite(altitud) or not -500 <= altitud <= 4000):
        raise ValueError("general.emplazamiento.altitud: metros sobre el nivel del mar (−500 a 4000)")
    if sitio["origen_zona"] not in ORIGENES:
        raise ValueError("general.emplazamiento.origen_zona: tabla, documento o manual")
    if sitio["provincia"]:
        Z.provincia(sitio["provincia"])
    if sitio["origen_zona"] == "documento":
        from .zonas_municipios import REFERENCIA

        nombre, valor = Z.municipal(sitio["provincia"], sitio["municipio"])
        if nombre is None:
            raise ValueError(f"«{sitio['municipio']}» no está en el documento reconocido de {sitio['provincia'] or 'la provincia'}")
        if (general.get("zona_cte"), general.get("severidad_verano")) != Z.separar(valor):
            raise ValueError(
                f"La zona guardada ({Z.unir(general.get('zona_cte'), general.get('severidad_verano'))}) "
                f"no coincide con la del {REFERENCIA} para {nombre} ({valor}); fíjela como manual o corrija el emplazamiento")
    if sitio["origen_zona"] == "tabla":
        if not sitio["provincia"] or altitud is None:
            raise ValueError("Zona por tabla: indique provincia y altitud")
        letra, cifra = Z.separar(Z.zona(sitio["provincia"], altitud))
        if (general.get("zona_cte"), general.get("severidad_verano")) != (letra, cifra):
            raise ValueError(
                f"La zona guardada ({Z.unir(general.get('zona_cte'), general.get('severidad_verano'))}) "
                f"no coincide con la del Anejo B para {sitio['provincia']} a {altitud:g} m "
                f"({Z.unir(letra, cifra)}); fíjela como manual o corrija el emplazamiento")
    if not isinstance(general.get("datos_partida_confirmados", False), bool):
        raise ValueError("general.datos_partida_confirmados: sí o no")


def aplicar(valores, *, provincia, municipio="", altitud=None, zona_manual=None,
            severidad_manual=None, norte=None, usos=None):
    """Copia de ``valores`` (PARAMETROSARQ completo) con los datos de partida aplicados.

    Sin ``zona_manual`` la zona sale de la tabla (provincia y altitud
    obligatorias). Con ``zona_manual`` (letra) y ``severidad_manual`` (1…4)
    se guarda como manual y la provincia y la altitud quedan solo como dato."""
    from . import zonas_climaticas as Z

    nuevo = copy.deepcopy(valores)
    general = nuevo["general"]
    canonica = Z.provincia(provincia) if str(provincia or "").strip() else ""
    if altitud is not None:
        altitud = float(altitud)
    sitio = {"provincia": canonica, "municipio": str(municipio or "").strip(),
             "altitud": altitud, "origen_zona": "manual" if zona_manual else "tabla"}
    if zona_manual:
        from .parameters_arq import normalizar_zona as _normaliza_zona
        general["zona_cte"] = _normaliza_zona(zona_manual)
        if severidad_manual is not None and (type(severidad_manual) is not int
                                             or severidad_manual not in range(1, 5)):
            raise ValueError("Severidad de verano: entero de 1 a 4")
        general["severidad_verano"] = severidad_manual
    else:
        nombre, valor = Z.municipal(canonica, sitio["municipio"]) if sitio["municipio"] else (None, None)
        if nombre:
            # Documento reconocido de la comunidad autónoma: prevalece sobre la tabla (DB-HE, apartado 4).
            sitio.update(municipio=nombre, origen_zona="documento")
            general["zona_cte"], general["severidad_verano"] = Z.separar(valor)
        elif valor is not None:
            from .zonas_municipios import REFERENCIA

            raise ValueError(f"«{sitio['municipio']}» no está en el {REFERENCIA} de {canonica}"
                             + (f"; ¿{' o '.join(valor)}?" if valor else "")
                             + ". Escríbalo como en el documento, déjelo en blanco para usar la altitud o fije la zona a mano")
        else:
            if not canonica or altitud is None:
                raise ValueError("Indique provincia y altitud, o fije la zona a mano")
            general["zona_cte"], general["severidad_verano"] = Z.separar(Z.zona(canonica, altitud))
    general["emplazamiento"] = sitio
    if norte is not None:
        general["norte"] = float(norte)
    if usos is not None:
        nuevo["usos"].update(usos)
    general["datos_partida_confirmados"] = True
    validar(general)
    return nuevo


def zona_texto(general):
    """«C4 (Anejo B: Badajoz, 186 m)», «D (manual)» o «sin fijar»."""
    from . import zonas_climaticas as Z

    letra = general.get("zona_cte") or ""
    if not letra:
        return "sin fijar"
    texto = Z.unir(letra, general.get("severidad_verano"))
    sitio = emplazamiento(general)
    if sitio["origen_zona"] == "tabla":
        return f"{texto} (Anejo B: {sitio['provincia']}, {sitio['altitud']:g} m)"
    if sitio["origen_zona"] == "documento":
        from .zonas_municipios import REFERENCIA

        return f"{texto} ({REFERENCIA}: {sitio['municipio']})"
    return f"{texto} (fijada a mano)"


def radon_texto(provincia, municipio):
    """«Guareña, zona II» del apéndice B del DB-HS 6, o por qué no se sabe."""
    from .radon_hs6 import buscar

    if not provincia or not str(municipio or "").strip():
        return "indique provincia y municipio"
    nombre, zona = buscar(provincia, municipio)
    if nombre:
        return f"{nombre}, zona {zona}"
    from . import zonas_climaticas as Z

    conocido, _zona = Z.municipal(provincia, municipio)
    if conocido:
        # El municipio existe (documento de la comunidad): que no esté en el apéndice es el dato.
        return f"{conocido}: no figura en el apéndice B del DB-HS 6; sin exigencia de radón"
    return f"«{str(municipio).strip()}» no está en la lista de {provincia}" + (f"; ¿{' o '.join(zona)}?" if zona else "")


def pendientes(valores):
    """Datos de partida que faltan o están sin revisar, como frases para el usuario."""
    general = valores["general"]
    out = []
    if not general.get("zona_cte"):
        out.append("zona climática de invierno sin fijar")
    if general.get("severidad_verano") is None:
        out.append("severidad climática de verano sin fijar")
    if not emplazamiento(general)["provincia"]:
        out.append("emplazamiento (provincia y altitud) sin indicar")
    if not general.get("datos_partida_confirmados"):
        out.append("norte y usos del edificio sin revisar (pueden ser los valores por defecto)")
    return out


def marcar_manual(general, zona=None, severidad=None):
    """Una zona o severidad fijada fuera de PROYECTOARQ deja de ser «de la tabla»."""
    sitio = emplazamiento(general)
    if sitio["origen_zona"] not in ("tabla", "documento"):
        return
    if (zona is not None and zona != general.get("zona_cte")) or (
            severidad is not None and severidad != general.get("severidad_verano")):
        general["emplazamiento"] = {**sitio, "origen_zona": "manual"}
