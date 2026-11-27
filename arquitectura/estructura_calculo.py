# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba flexión simple y flecha instantánea del modelo biapoyado de R37.
import math

from . import estructura_catalogo as catalogo

ALCANCE = (
    "Flexión simple y flecha instantánea; no es una verificación completa del DB-SE"
)


def verificar(
    perfil, luz, ancho_tributario, peso_cubierta, nieve, viento, relacion=300
):
    """Calcula una viga con carga uniforme transversal y apoyos ya definidos.

    luz y ancho: m; peso_cubierta, nieve y viento: kN/m²; resultado: MPa y mm.
    El llamador debe justificar los apoyos y la superficie de referencia de
    las cargas. Aquí no se infieren apoyos de simples cruces de una retícula.
    """
    catalogo.validar(perfil)
    luz = catalogo.numero(luz, "Luz")
    ancho = catalogo.numero(ancho_tributario, "Ancho tributario")
    peso = catalogo.numero(peso_cubierta, "Peso de cubierta", admitir_minimo=True)
    nieve = catalogo.numero(nieve, "Nieve", admitir_minimo=True)
    viento = catalogo.numero(viento, "Viento descendente", admitir_minimo=True)
    if isinstance(relacion, bool) or relacion not in (300, 400):
        raise ValueError("La relación de flecha debe ser L/300 o L/400")
    permanente = peso * ancho + perfil["peso"] * 0.00981
    variable = max(nieve, viento) * ancho
    carga_elu = 1.35 * permanente + 1.5 * variable
    carga_els = permanente + variable
    try:
        momento = carga_elu * luz**2 / 8
        tension = momento * 1000 / perfil["Wy"]
        flecha = 5 * carga_els * luz**4 * 1e8 / (384 * perfil["E"] * perfil["Iy"])
    except (OverflowError, ZeroDivisionError) as error:
        raise ValueError("El cálculo excede el intervalo numérico finito") from error
    limite = luz * 1000 / relacion
    if not all(
        math.isfinite(valor) for valor in (permanente, variable, tension, flecha)
    ):
        raise ValueError("El cálculo excede el intervalo numérico finito")
    cumple_elu = tension <= perfil["fd"]
    cumple_els = flecha <= limite
    aprovechamiento = 100 * tension / perfil["fd"]
    if not math.isfinite(aprovechamiento):
        raise ValueError("Aprovechamiento fuera del intervalo numérico finito")
    return {
        "perfil": perfil["code"],
        "luz": luz,
        "ancho_tributario": ancho,
        "G": permanente,
        "Q": variable,
        "q_Ed": carga_elu,
        "q_ser": carga_els,
        "M_Ed": momento,
        "sigma": tension,
        "fd": perfil["fd"],
        "aprovechamiento": aprovechamiento,
        "flecha": flecha,
        "flecha_limite": limite,
        "cumple_elu": cumple_elu,
        "cumple_els": cumple_els,
        "estado": "OK" if cumple_elu and cumple_els else "NO CUMPLE",
        "alcance": ALCANCE,
    }


def proponer(
    material, luz, ancho_tributario, peso_cubierta, nieve, viento, relacion=300
):
    """Menor área que pasa, recalculando el peso de cada candidato; no asigna.

    El material se mantiene. Área, peso y código fijan un orden determinista
    incluso entre familias distintas. Ninguna dimensión se redondea.
    """
    if material not in ("madera", "acero"):
        raise ValueError("Material resistente desconocido")
    candidatos = sorted(
        (perfil for perfil in catalogo.catalogo() if perfil["material"] == material),
        key=lambda perfil: (perfil["area"], perfil["peso"], perfil["code"]),
    )
    for perfil in candidatos:
        resultado = verificar(
            perfil,
            luz,
            ancho_tributario,
            peso_cubierta,
            nieve,
            viento,
            relacion,
        )
        if resultado["estado"] == "OK":
            return {"perfil": perfil, "resultado": resultado}
    return None


def peso_paquete(capas, biblioteca, factor_superficie=1.0):
    """Peso por m² de referencia a partir de espesores normales y densidades.

    factor_superficie convierte área real a la de referencia de las cargas.
    No se consulta el disco ni se asigna una densidad por el nombre del material.
    La integración debe obtener esta biblioteca de la fuente compartida.
    """
    factor = catalogo.numero(factor_superficie, "Factor de superficie")
    if not isinstance(capas, (list, tuple)) or not capas:
        raise ValueError("SIN DATOS: falta el paquete multicapa de la cubierta")
    if not isinstance(biblioteca, dict) or not isinstance(
        biblioteca.get("materiales"), dict
    ):
        raise ValueError("SIN DATOS: falta la biblioteca de materiales")
    pesos = []
    for capa in capas:
        if not isinstance(capa, dict):
            raise ValueError("SIN DATOS: capa de cubierta no válida")
        espesor = catalogo.numero(capa.get("thickness"), "Espesor de capa")
        material = biblioteca["materiales"].get(capa.get("material"))
        if not isinstance(material, dict):
            raise ValueError("SIN DATOS: material de capa ausente en la biblioteca")
        densidad = catalogo.numero(material.get("densidad"), "Densidad de capa")
        pesos.append(espesor * densidad * 0.00981)
    resultado = math.fsum(pesos) * factor
    if not math.isfinite(resultado):
        raise ValueError("Peso de paquete no finito")
    return resultado
