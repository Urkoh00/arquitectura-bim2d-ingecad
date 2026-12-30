# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: prestaciones declaradas de huecos y sombra según DB-HE 1 y DA DB-HE/1.
"""El objetivo de g por hueco no certifica el qsol,jul global del edificio (véase HEGLOBAL).

Las fuentes y los límites de aplicación están en docs/R47_HUECOS_DBHE.md.
Este módulo puro también viaja a la extensión; no carga el anfitrión.
"""

import math

from .sombras import NOMBRES as NOMBRES_SOMBRA
from .sombras import combinar, factor_lamas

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
    "he_proteccion": (
        ("Ninguna", "ninguna"),
        ("Lamas móviles", "lamas"),
        ("Contraventana", "contraventana"),
        ("Persiana", "persiana"),
        ("Otra protección móvil", "otra"),
    ),
    "he_obstaculo": (
        ("Del modelo: cálculo geométrico con el clima, o tablas", "retranqueo"),
        ("Sin obstáculos (confirmado)", "sin_obstaculos"),
        ("Voladizo (medidas declaradas)", "voladizo"),
        ("Fsh conjunto justificado", "declarado"),
    ),
}
# Filas R/H y columnas R/W: intervalos abiertos por abajo y cerrados por arriba.
_RETRANQUEO = {
    "S": (
        (0.82, 0.74, 0.62, 0.39),
        (0.76, 0.67, 0.56, 0.35),
        (0.56, 0.51, 0.39, 0.27),
        (0.35, 0.32, 0.27, 0.17),
    ),
    "SE": (
        (0.86, 0.81, 0.72, 0.51),
        (0.79, 0.74, 0.66, 0.47),
        (0.59, 0.56, 0.47, 0.36),
        (0.38, 0.36, 0.32, 0.23),
    ),
    "E": (
        (0.91, 0.87, 0.81, 0.65),
        (0.86, 0.82, 0.76, 0.61),
        (0.71, 0.68, 0.61, 0.51),
        (0.53, 0.51, 0.48, 0.39),
    ),
}
# Filas D/H y columnas L/H, con L medido desde el centro del acristalamiento.
_VOLADIZO = {
    "S": ((0.82, 0.50, 0.28, 0.16), (0.87, 0.64, 0.39, 0.22), (0.93, 0.82, 0.60, 0.39)),
    "SE": ((0.90, 0.71, 0.43, 0.16), (0.94, 0.82, 0.60, 0.27), (0.98, 0.93, 0.84, 0.65)),
    "E": ((0.92, 0.77, 0.55, 0.22), (0.96, 0.86, 0.70, 0.43), (0.99, 0.96, 0.89, 0.75)),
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
    for clave in (
        "he_uh",
        "he_fraccion_vidrio",
        "he_g_vidrio",
        "he_g_protegido",
        "he_fsh",
        "he_voladizo_vuelo",
        "he_voladizo_separacion",
    ):
        valor = datos[clave]
        if valor is None:
            continue
        if (
            isinstance(valor, bool)
            or not isinstance(valor, (int, float))
            or not math.isfinite(valor)
        ):
            raise ValueError(f"{clave}: número finito o sin declarar")
        if valor < 0 or (clave == "he_uh" and valor == 0):
            raise ValueError(f"{clave}: valor fuera de rango")
        if clave in ("he_fraccion_vidrio", "he_g_vidrio", "he_g_protegido", "he_fsh") and valor > 1:
            raise ValueError(f"{clave}: entre 0 y 1")
    if not isinstance(datos["he_referencia"], str):
        # Las órdenes capturan ValueError para todos los datos de usuario.
        raise ValueError("Referencia de prestaciones: texto")  # noqa: TRY004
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
    if grupo not in _RETRANQUEO or min(vertical, horizontal) <= 0.05:
        return 1.0
    fila = _intervalo(vertical, (0.1, 0.2, 0.5))
    columna = _intervalo(horizontal, (0.1, 0.2, 0.5))
    return _RETRANQUEO[grupo][fila][columna]


def factor_voladizo(orientacion, vuelo, separacion, alto):
    """DA DB-HE/1, tabla 16; no extrapola D/H=0 ni vuelos L/H≤0,2."""
    grupo = _grupo(orientacion)
    if alto <= 0 or min(vuelo, separacion) < 0:
        raise ValueError("Medidas del voladizo no válidas")
    if grupo not in _VOLADIZO or vuelo / alto <= 0.2 or separacion == 0:
        return 1.0
    fila = _intervalo(separacion / alto, (0.2, 0.5))
    columna = _intervalo(vuelo / alto, (0.5, 1, 2))
    return _VOLADIZO[grupo][fila][columna]


def _criterio(valor=None, limite=None, motivo="", *, objetivo=False):
    estado = "PENDIENTE"
    if not motivo and valor is not None and limite is not None:
        estado = "CUMPLE" if valor <= limite else "INCUMPLE"
        if objetivo:
            estado += " OBJETIVO"
    return {"estado": estado, "valor": valor, "limite": limite, "motivo": motivo}


def factores_solares(registro, geometria):
    """ggl;sh;wi (con la protección móvil activada), Fsh;obst y FF del hueco.

    ``motivo`` explica el primer dato que falta; con motivo, g o Fsh son None.
    FF es 1 − fracción de vidrio declarada o, sin ella, el 0,25 simplificado
    del Anejo A del DB-HE; ``FF_origen`` dice cuál de los dos («declarado» o
    «simplificado») para que el resultado no lo presente como dato del proyecto.
    """
    datos = validar(registro)
    fraccion = datos["he_fraccion_vidrio"]
    salida = {"g": None, "Fsh": None, "FF": 0.25 if fraccion is None else 1 - fraccion,
              "FF_origen": "simplificado" if fraccion is None else "declarado", "motivo": ""}
    if datos["he_proteccion"] == "ninguna":
        factor = datos["he_g_vidrio"]
    else:
        factor = datos["he_g_protegido"]
        if not datos["he_referencia"].strip():
            salida["motivo"] = "Falta la referencia del g conjunto vidrio y protección móvil"
            return salida
    if factor is None:
        salida["motivo"] = "Factor solar declarado sin fijar"
        return salida
    obstaculo = datos["he_obstaculo"]
    sombra = 1.0
    if obstaculo == "declarado":
        sombra = datos["he_fsh"]
        if sombra is None or not datos["he_referencia"].strip():
            salida["motivo"] = "Falta Fsh conjunto o su justificación"
            return salida
    elif obstaculo in ("retranqueo", "voladizo"):
        orientacion = geometria.get("orientacion")
        if not orientacion:
            salida["motivo"] = geometria.get("motivo", "Cara exterior u orientación sin resolver")
            return salida
        if obstaculo == "retranqueo":
            profundidad = geometria.get("retranqueo")
            if profundidad is None:
                salida["motivo"] = "Retranqueo real sin resolver"
                return salida
            if geometria.get("sombra"):
                # Todas las sombras juntas, sin contar dos veces lo que tapan a la vez.
                sombra = geometria["sombra"]["Fsh"]
                salida.update(sombras={"geométrico": sombra}, causa="cálculo geométrico")
            else:
                sombras = _del_modelo(registro, geometria, orientacion, profundidad)
                sombra, causa = combinar(sombras)
                salida.update(sombras=sombras, causa=NOMBRES_SOMBRA.get(causa, ""))
        else:
            vuelo = datos["he_voladizo_vuelo"]
            separacion = datos["he_voladizo_separacion"]
            if vuelo is None or separacion is None:
                salida["motivo"] = "Faltan L y D del voladizo, medidos según la tabla 16"
                return salida
            sombra = factor_voladizo(orientacion, vuelo, separacion, registro["height"])
    salida.update(g=factor, Fsh=sombra)
    return salida


def _del_modelo(registro, geometria, orientacion, profundidad):
    """{causa: Fsh} de lo que hay dibujado: retranqueo, voladizo y lamas fijas."""
    sombras = {"retranqueo": factor_retranqueo(orientacion, profundidad, registro["width"], registro["height"])}
    vuelo = geometria.get("voladizo")
    if vuelo:
        # Con retranqueo, L se mide desde el acristalamiento (nota de la tabla 16).
        sombras["voladizo"] = factor_voladizo(orientacion, vuelo["vuelo"] + profundidad, vuelo["separacion"],
                                              registro["height"])
    if (registro.get("lamas") or "ninguna") != "ninguna":
        sombras["lamas"] = factor_lamas(orientacion, registro["lamas"], float(registro.get("lamas_angulo", 0.0)),
                                        float(registro["lamas_ancho"]), float(registro["lamas_paso"]))[0]
    return sombras


def uh_efectiva(registro, datos=None):
    """(U del hueco, motivo si falta). Con doble carpintería, la U del conjunto (UNE-EN ISO 10077-1)."""
    from .doble import tiene, u_conjunto

    datos = datos or validar(registro)
    if datos["he_uh"] is None:
        return None, "Uh del conjunto sin declarar (marco, vidrio y cajón si existe)"
    if not tiene(registro):
        return datos["he_uh"], ""
    u = u_conjunto(datos["he_uh"], registro.get("doble_uh"), registro.get("doble_rs"))
    if u is None:
        return None, "Doble carpintería: declare la U de la segunda y la resistencia de la cámara (Rs)"
    return u, ""


def sombras_modelo(registro, geometria):
    """(sombras {causa: Fsh}, causa) de lo dibujado, para el listado; ({}, '') si no se miden."""
    datos = validar(registro)
    if datos["he_obstaculo"] != "retranqueo" or not geometria.get("orientacion") or geometria.get("retranqueo") is None:
        return {}, ""
    sombras = _del_modelo(registro, geometria, geometria["orientacion"], geometria["retranqueo"])
    if geometria.get("sombra"):
        return sombras, "cálculo geométrico"
    return sombras, NOMBRES_SOMBRA.get(combinar(sombras)[1], "")


def _solar(registro, proyecto, geometria):
    severidad = proyecto.get("severidad_verano")
    limite = proyecto.get("g_objetivo")
    if type(severidad) is not int or severidad not in range(1, 5):
        return _criterio(motivo="Severidad de verano no fijada (1 a 4)")
    if limite is None:
        return _criterio(
            motivo="Objetivo g del proyecto sin fijar; no existe g_lim universal por severidad"
        )
    factores = factores_solares(registro, geometria)
    if factores["motivo"]:
        return _criterio(motivo=factores["motivo"])
    resultado = _criterio(factores["g"] * factores["Fsh"], limite, objetivo=True)
    resultado["Fsh"] = factores["Fsh"]
    resultado.update({clave: factores[clave] for clave in ("sombras", "causa") if clave in factores})
    return resultado


def comprobar(registro, proyecto, *, geometria=None):
    """Tres criterios independientes; no atribuye prestaciones por el material o el nombre."""
    from .higrotermia import ZONAS, u_lim

    datos = validar(registro)
    resultado = {"alcance": "Comprobación por hueco; el qsol,jul del edificio se comprueba con HEGLOBAL"}
    motivos = None
    if registro.get("type") == "gap" or registro.get("cabinet") or datos["he_envolvente"] == "no":
        motivos = {
            "estado": "NO APLICA",
            "valor": None,
            "limite": None,
            "motivo": "Fuera de la envolvente térmica",
        }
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
        if registro.get("type") == "door" and fraccion is not None and fraccion <= 0.5:
            elemento = "puerta_opaca"
        motivo = ""
        if registro.get("type") == "door" and fraccion is None:
            motivo = "Declare la fracción semitransparente de la puerta (0 a 1)"
        uh, motivo_uh = uh_efectiva(registro, datos)
        if not motivo and motivo_uh:
            motivo = motivo_uh
        resultado["transmitancia"] = _criterio(uh, u_lim(elemento, zona), motivo)
        minima = 2 if zona in ("alfa", "A", "B") else 3
        clase = datos["he_clase_aire"]
        resultado["aire"] = {
            "estado": "PENDIENTE" if clase == 0 else "CUMPLE" if clase >= minima else "INCUMPLE",
            "valor": clase or None,
            "limite": minima,
            "motivo": "Clase de aire sin declarar" if clase == 0 else "",
        }
    from .fijos import tiene as tiene_fijos

    # Como en he_global_modelo: una puerta opaca con fijos acristalados sí tiene ganancia solar.
    if registro.get("type") == "door" and datos["he_fraccion_vidrio"] == 0 and not tiene_fijos(registro):
        resultado["solar"] = {
            "estado": "NO APLICA",
            "valor": None,
            "limite": None,
            "motivo": "Puerta sin acristalamiento",
        }
    else:
        resultado["solar"] = _solar(registro, proyecto, geometria or {})
    return resultado


def resumen(resultado):
    lineas = []
    for clave, titulo, signo in (
        ("transmitancia", "Uh (W/m²K)", "≤"),
        ("aire", "Clase de aire", "≥"),
        ("solar", "g efectivo (objetivo)", "≤"),
    ):
        dato = resultado[clave]
        detalle = dato["motivo"]
        if not detalle and dato["valor"] is not None:
            detalle = f"{dato['valor']:g} {signo} {dato['limite']:g}"
        lineas.append(f"{titulo}: {dato['estado']} · {detalle}")
    return "\n".join([*lineas, resultado["alcance"]])
