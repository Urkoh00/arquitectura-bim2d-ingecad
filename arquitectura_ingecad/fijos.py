# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: paños fijos de una puerta o una ventana: laterales y montante superior, con su vidrio.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Fijos laterales y montante superior.

Tres medidas en el registro de la carpintería, que solo se guardan si no son
cero. Las tres se toman desde el borde del hueco e incluyen su perfil:

- ``fijo_inicio`` y ``fijo_final``: hasta el montante que cierra la hoja, en el
  lado del inicio y en el del final del muro;
- ``fijo_superior``: hasta el travesaño que cierra las hojas por arriba.

El hueco, el cerco y los remates son los de toda la carpintería. Lo que se abre
es el ``modulo``: la misma carpintería sin los fijos, encajada entre sus
montantes. Todo lo que trata de hojas (paso libre, manillas, barrido, símbolo
de apertura) se calcula con él. El montante superior ocupa todo el ancho, sobre
los laterales.

Es puro: también viaja a la extensión de IngeTrazo.
"""
from __future__ import annotations

import math

CLAVES = ("fijo_inicio", "fijo_final", "fijo_superior")
NOMBRES = {"fijo_inicio": "Fijo del lado del inicio", "fijo_final": "Fijo del lado del final", "fijo_superior": "Montante superior"}
VIDRIO = "Vidrio"
PERFIL_MINIMO = 0.02             # m: sin cerco no hay dónde apoyar el vidrio
LUZ_MINIMA = 0.05                # m: menor luz de vidrio
HOJA_MINIMA = 0.30               # m: menor luz de la parte que se abre


def medidas(registro):
    """(inicio, final, superior) en metros."""
    return tuple(float(registro.get(clave) or 0.0) for clave in CLAVES)


def tiene(registro):
    return registro.get("type") != "gap" and any(medidas(registro))


def laterales(registro):
    """Suma de los dos fijos laterales."""
    inicio, final, _superior = medidas(registro)
    return inicio + final


def sin_fijos(registro):
    return {clave: valor for clave, valor in registro.items() if clave not in CLAVES}


def validar(registro):
    """{clave: medida} de los fijos que hay; ``ValueError`` con el motivo si no caben."""
    salida = {}
    for clave in CLAVES:
        valor = registro.get(clave) or 0.0
        if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor) or valor < 0:
            raise ValueError(f"{NOMBRES[clave]}: medida no válida")
        if valor:
            salida[clave] = float(valor)
    if not salida or registro.get("type") == "gap":
        return {}
    if registro.get("cabinet") or registro.get("_cabinet_front"):
        raise ValueError("Un frente de armario no lleva fijos")
    if registro.get("curve_mode") == "curva":
        raise ValueError("Los fijos necesitan una carpintería plana")
    perfil = float(registro.get("frame_width") or 0.0)
    if perfil < PERFIL_MINIMO - 1e-9:
        raise ValueError("Los fijos necesitan un cerco de 2 cm o más")
    for clave, valor in salida.items():
        if valor < perfil + LUZ_MINIMA - 1e-9:
            raise ValueError(f"{NOMBRES[clave]}: con ese cerco, mínimo {perfil + LUZ_MINIMA:.2f} m".replace(".", ","))
    ancho = float(registro.get("chord") or registro["width"]) if "width" in registro else None
    if ancho is not None and ancho - salida.get("fijo_inicio", 0.0) - salida.get("fijo_final", 0.0) < 2 * perfil + HOJA_MINIMA - 1e-9:
        raise ValueError("Los fijos laterales no dejan sitio para la hoja")
    if "height" in registro:
        from .protecciones import descuento_marco

        if float(registro["height"]) - descuento_marco(registro) - salida.get("fijo_superior", 0.0) < 2 * perfil + HOJA_MINIMA - 1e-9:
            raise ValueError("El montante superior no deja altura para la hoja")
    return salida


def modulo(registro):
    """La parte que se abre, como una carpintería propia. Sin fijos es la misma.

    Lleva ``_modulo``: no tiene remates ni protección, que son de la carpintería entera."""
    if not tiene(registro):
        return registro
    from .protecciones import descuento_marco, sin_proteccion
    from .doble import sin_doble
    from .sombras_fijas import sin_sombras

    inicio, final, superior = medidas(registro)
    salida = sin_doble(sin_sombras(sin_proteccion(sin_fijos(registro))))
    if salida.get("chord"):
        salida["chord"] = float(salida["chord"]) - inicio - final
    salida.update(offset=float(registro.get("offset") or 0.0) + inicio, width=float(registro["width"]) - inicio - final,
                  height=float(registro["height"]) - descuento_marco(registro) - superior, _modulo=True)
    return salida


def luces(registro, z0=0.0):
    """[(nombre, (s0, s1, z0, z1))]: huecos del cerco que ocupan los vidrios fijos."""
    if not tiene(registro):
        return []
    from .protecciones import descuento_marco

    inicio, final, superior = medidas(registro)
    perfil = float(registro["frame_width"])
    s0 = float(registro.get("offset") or 0.0)
    s1 = s0 + float(registro["width"])
    alto = z0 + float(registro["height"]) - descuento_marco(registro)
    techo = alto - superior - perfil if superior else alto - perfil
    salida = []
    if inicio:
        salida.append(("Vidrio fijo inicial", (s0 + perfil, s0 + inicio, z0 + perfil, techo)))
    if final:
        salida.append(("Vidrio fijo final", (s1 - final, s1 - perfil, z0 + perfil, techo)))
    if superior:
        salida.append(("Vidrio del montante", (s0 + perfil, s1 - perfil, alto - superior, alto - perfil)))
    return salida


def area_vidrio(registro):
    """m² de vidrio fijo."""
    return math.fsum((b - a) * (d - c) for _nombre, (a, b, c, d) in luces(registro))


def _m(valor):
    return f"{valor:.2f}".replace(".", ",")


def descripcion(registro):
    """«Fijos laterales de 0,40 y 0,40 m; montante superior de 0,50 m»; '' sin fijos."""
    if not tiene(registro):
        return ""
    inicio, final, superior = medidas(registro)
    partes = []
    if inicio and final:
        partes.append(f"fijos laterales de {_m(inicio)} y {_m(final)} m")
    elif inicio or final:
        partes.append(f"fijo lateral de {_m(inicio or final)} m")
    if superior:
        partes.append(f"montante superior de {_m(superior)} m")
    texto = "; ".join(partes)
    return texto[0].upper() + texto[1:]


def definicion(registro):
    """Lo que distingue un tipo de otro en la memoria. Los laterales, vistos desde el exterior."""
    if not tiene(registro):
        return None
    inicio, final, superior = medidas(registro)
    if registro.get("side", 1) < 0:
        inicio, final = final, inicio
    return {"izquierdo": inicio, "derecho": final, "superior": superior}
