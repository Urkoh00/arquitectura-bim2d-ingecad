# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: prestaciones declaradas de huecos y sombra según DB-HE 1 y DA DB-HE/1.
"""El objetivo de g por hueco no certifica el qsol,jul global del edificio.

Las fuentes y los límites de aplicación están en docs/R47_HUECOS_DBHE.md.
Este módulo puro también viaja a la extensión; no carga el anfitrión.
"""
import math


DEFECTOS = {
    "he_envolvente": "pendiente",
    "he_uh": None,
    "he_clase_aire": 0,
    "he_fraccion_vidrio": None,
    "he_g_vidrio": None,
    "he_proteccion": "ninguna",
    "he_g_protegido": None,
    "he_obstaculo": "retranqueo",
    "he_fsh": None,
    "he_voladizo_vuelo": None,
    "he_voladizo_separacion": None,
    "he_referencia": "",
}
CLAVES = tuple(DEFECTOS)
OPCIONES = {
    "he_envolvente": (("Sin confirmar", "pendiente"), ("Sí", "si"), ("No", "no")),
    "he_proteccion": (("Ninguna", "ninguna"), ("Lamas móviles", "lamas"),
                      ("Contraventana", "contraventana"), ("Persiana", "persiana"),
                      ("Otra protección móvil", "otra")),
    "he_obstaculo": (("Retranqueo del modelo", "retranqueo"),
                     ("Sin obstáculos (confirmado)", "sin_obstaculos"),
                     ("Voladizo (medidas declaradas)", "voladizo"),
                     ("Fsh conjunto justificado", "declarado")),
}
# Filas R/H y columnas R/W: intervalos abiertos por abajo y cerrados por arriba.
_RETRANQUEO = {
    "S": ((.82, .74, .62, .39), (.76, .67, .56, .35),
          (.56, .51, .39, .27), (.35, .32, .27, .17)),
    "SE": ((.86, .81, .72, .51), (.79, .74, .66, .47),
           (.59, .56, .47, .36), (.38, .36, .32, .23)),
    "E": ((.91, .87, .81, .65), (.86, .82, .76, .61),
          (.71, .68, .61, .51), (.53, .51, .48, .39)),
}
# Filas D/H y columnas L/H, con L medido desde el centro del acristalamiento.
_VOLADIZO = {
    "S": ((.82, .50, .28, .16), (.87, .64, .39, .22), (.93, .82, .60, .39)),
    "SE": ((.90, .71, .43, .16), (.94, .82, .60, .27), (.98, .93, .84, .65)),
    "E": ((.92, .77, .55, .22), (.96, .86, .70, .43), (.99, .96, .89, .75)),
}


def validar(registro):
    """Los datos ausentes siguen ausentes; cero nunca sustituye a una Uh declarada."""
    datos = {clave: registro.get(clave, valor) for clave, valor in DEFECTOS.items()}
    for clave, opciones in OPCIONES.items():
        if datos[clave] not in [valor for _titulo, valor in opciones]:
            raise ValueError(f"{clave}: opción térmica no válida")
    clase = datos["he_clase_aire"]
    if type(clase) is not int or clase not in range(5):
        raise ValueError("Clase de aire: sin declarar (0), 1, 2, 3 o 4")
    for clave in ("he_uh", "he_fraccion_vidrio", "he_g_vidrio", "he_g_protegido",
                  "he_fsh", "he_voladizo_vuelo", "he_voladizo_separacion"):
        valor = datos[clave]
        if valor is None:
            continue
        if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
            raise ValueError(f"{clave}: número finito o sin declarar")
        if valor < 0 or (clave == "he_uh" and valor == 0):
            raise ValueError(f"{clave}: valor fuera de rango")
        if clave in ("he_fraccion_vidrio", "he_g_vidrio", "he_g_protegido", "he_fsh") and valor > 1:
            raise ValueError(f"{clave}: entre 0 y 1")
    if not isinstance(datos["he_referencia"], str):
        raise ValueError("Referencia de prestaciones: texto")
    return datos


def _grupo(orientacion):
    if orientacion not in ("N", "NE", "E", "SE", "S", "SO", "O", "NO"):
        raise ValueError("Orientación de fachada sin resolver")
    return {"SO": "SE", "O": "E"}.get(orientacion, orientacion)


def _intervalo(valor, limites):
    return next((indice for indice, limite in enumerate(limites) if valor <= limite), len(limites))


def factor_retranqueo(orientacion, profundidad, ancho, alto):
    """DA DB-HE/1, tabla 17: fuera del dominio tabulado no se concede sombra."""
    grupo = _grupo(orientacion)
    if min(ancho, alto) <= 0 or profundidad < 0:
        raise ValueError("Medidas del retranqueo no válidas")
    vertical = profundidad / alto
    horizontal = profundidad / ancho
    if grupo not in _RETRANQUEO or min(vertical, horizontal) <= .05:
        return 1.0
    fila = _intervalo(vertical, (.1, .2, .5))
    columna = _intervalo(horizontal, (.1, .2, .5))
    return _RETRANQUEO[grupo][fila][columna]


def factor_voladizo(orientacion, vuelo, separacion, alto):
    """DA DB-HE/1, tabla 16; no extrapola D/H=0 ni vuelos L/H≤0,2."""
    grupo = _grupo(orientacion)
    if alto <= 0 or min(vuelo, separacion) < 0:
        raise ValueError("Medidas del voladizo no válidas")
    if grupo not in _VOLADIZO or vuelo / alto <= .2 or separacion == 0:
        return 1.0
    fila = _intervalo(separacion / alto, (.2, .5))
    columna = _intervalo(vuelo / alto, (.5, 1, 2))
    return _VOLADIZO[grupo][fila][columna]


def _criterio(valor=None, limite=None, motivo="", *, objetivo=False):
    estado = "PENDIENTE"
    if not motivo and valor is not None and limite is not None:
        estado = "CUMPLE" if valor <= limite else "INCUMPLE"
        if objetivo:
            estado += " OBJETIVO"
    return dict(estado=estado, valor=valor, limite=limite, motivo=motivo)


def _solar(registro, proyecto, geometria):
    datos = validar(registro)
    severidad = proyecto.get("severidad_verano")
    limite = proyecto.get("g_objetivo")
    if type(severidad) is not int or severidad not in range(1, 5):
        return _criterio(motivo="Severidad de verano no fijada (1 a 4)")
    if limite is None:
        return _criterio(motivo="Objetivo g del proyecto sin fijar; no existe g_lim universal por severidad")
    if datos["he_proteccion"] == "ninguna":
        factor = datos["he_g_vidrio"]
    else:
        factor = datos["he_g_protegido"]
        if not datos["he_referencia"].strip():
            return _criterio(motivo="Falta la referencia del g conjunto vidrio y protección móvil")
    if factor is None:
        return _criterio(motivo="Factor solar declarado sin fijar")
    obstaculo = datos["he_obstaculo"]
    sombra = 1.0
    if obstaculo == "declarado":
        sombra = datos["he_fsh"]
        if sombra is None or not datos["he_referencia"].strip():
            return _criterio(motivo="Falta Fsh conjunto o su justificación")
    elif obstaculo in ("retranqueo", "voladizo"):
        orientacion = geometria.get("orientacion")
        if not orientacion:
            return _criterio(motivo=geometria.get("motivo", "Cara exterior u orientación sin resolver"))
        if obstaculo == "retranqueo":
            profundidad = geometria.get("retranqueo")
            if profundidad is None:
                return _criterio(motivo="Retranqueo real sin resolver")
            sombra = factor_retranqueo(orientacion, profundidad, registro["width"], registro["height"])
        else:
            vuelo = datos["he_voladizo_vuelo"]
            separacion = datos["he_voladizo_separacion"]
            if vuelo is None or separacion is None:
                return _criterio(motivo="Faltan L y D del voladizo, medidos según la tabla 16")
            sombra = factor_voladizo(orientacion, vuelo, separacion, registro["height"])
    resultado = _criterio(factor * sombra, limite, objetivo=True)
    resultado["Fsh"] = sombra
    return resultado


def comprobar(registro, proyecto, *, geometria=None):
    """Tres criterios independientes; no atribuye prestaciones por el material o el nombre."""
    from .higrotermia import ZONAS, u_lim

    datos = validar(registro)
    resultado = {"alcance": "Comprobación por hueco; qsol,jul global del edificio no evaluado"}
    motivos = None
    if registro.get("type") == "gap" or registro.get("cabinet") or datos["he_envolvente"] == "no":
        motivos = dict(estado="NO APLICA", valor=None, limite=None, motivo="Fuera de la envolvente térmica")
    elif datos["he_envolvente"] == "pendiente":
        motivos = _criterio(motivo="Confirme si el hueco pertenece a la envolvente térmica")
    if motivos is not None:
        resultado.update({clave: dict(motivos) for clave in ("transmitancia", "aire", "solar")})
        return resultado
    zona = proyecto.get("zona_cte")
    if zona not in ZONAS:
        resultado["transmitancia"] = _criterio(motivo="Zona de invierno no fijada o no válida")
        resultado["aire"] = _criterio(motivo="Zona de invierno no fijada o no válida")
    else:
        elemento = "hueco"
        fraccion = datos["he_fraccion_vidrio"]
        if registro.get("type") == "door" and fraccion is not None and fraccion <= .5:
            elemento = "puerta_opaca"
        motivo = ""
        if registro.get("type") == "door" and fraccion is None:
            motivo = "Declare la fracción semitransparente de la puerta (0 a 1)"
        elif datos["he_uh"] is None:
            motivo = "Uh del conjunto sin declarar (marco, vidrio y cajón si existe)"
        resultado["transmitancia"] = _criterio(datos["he_uh"], u_lim(elemento, zona), motivo)
        minima = 2 if zona in ("alfa", "A", "B") else 3
        clase = datos["he_clase_aire"]
        resultado["aire"] = dict(estado="PENDIENTE" if clase == 0 else "CUMPLE" if clase >= minima else "INCUMPLE",
                                 valor=clase or None, limite=minima,
                                 motivo="Clase de aire sin declarar" if clase == 0 else "")
    if registro.get("type") == "door" and datos["he_fraccion_vidrio"] == 0:
        resultado["solar"] = dict(estado="NO APLICA", valor=None, limite=None, motivo="Puerta sin acristalamiento")
    else:
        resultado["solar"] = _solar(registro, proyecto, geometria or {})
    return resultado


def resumen(resultado):
    lineas = []
    for clave, titulo, signo in (("transmitancia", "Uh (W/m²K)", "≤"),
                                 ("aire", "Clase de aire", "≥"), ("solar", "g efectivo (objetivo)", "≤")):
        dato = resultado[clave]
        detalle = dato["motivo"]
        if not detalle and dato["valor"] is not None:
            detalle = f"{dato['valor']:g} {signo} {dato['limite']:g}"
        lineas.append(f"{titulo}: {dato['estado']} · {detalle}")
    return "\n".join([*lineas, resultado["alcance"]])
