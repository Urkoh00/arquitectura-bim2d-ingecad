# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba flexión simple y flecha instantánea del modelo biapoyado de R37.
import math

from . import estructura_catalogo as catalogo

ALCANCE = (
    "comprobación previa (flexión y flecha); no es verificación DB-SE completa "
    "(sin cortante, pandeo ni vuelco lateral)"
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
    resultado = verificar_acciones(perfil, luz, permanente, variable, relacion=relacion)
    resultado["ancho_tributario"] = ancho
    return resultado


def respuesta_biapoyada(luz, uniforme, puntuales, gradiente=0.0):
    """Momento máximo y flecha multiplicada por EI, con cargas descendentes.

    Las reacciones son estáticas exactas; no se reparte una reacción puntual
    como carga uniforme. El momento tiene extremos donde cambia el cortante.
    Con cargas no negativas la pendiente elástica es monótona, por lo que
    su único cero interior se obtiene por bisección sin un solver externo.
    """
    reaccion = (
        uniforme * luz / 2
        + gradiente * luz**2 / 6
        + math.fsum(carga * (luz - posicion) / luz for posicion, carga in puntuales)
    )
    puntos = sorted({0.0, luz, *(posicion for posicion, _ in puntuales)})

    def momento(posicion):
        return (
            reaccion * posicion
            - uniforme * posicion**2 / 2
            - gradiente * posicion**3 / 6
            - math.fsum(
                carga * max(0.0, posicion - apoyo) for apoyo, carga in puntuales
            )
        )

    candidatos = list(puntos)
    for inicio, final in zip(puntos, puntos[1:]):
        acumulado = math.fsum(carga for punto, carga in puntuales if punto <= inicio)
        if abs(gradiente) > 0:
            discriminante = uniforme**2 + 2 * gradiente * (reaccion - acumulado)
            ceros = (
                []
                if discriminante < 0
                else [
                    (-uniforme + signo * math.sqrt(discriminante)) / gradiente
                    for signo in (-1, 1)
                ]
            )
        else:
            ceros = [(reaccion - acumulado) / uniforme] if uniforme > 0 else []
        candidatos.extend(cero for cero in ceros if inicio < cero < final)
    maximo = max(momento(punto) for punto in candidatos)
    constante = (
        -(
            reaccion * luz**3 / 6
            - uniforme * luz**4 / 24
            - gradiente * luz**5 / 120
            - math.fsum(carga * (luz - punto) ** 3 / 6 for punto, carga in puntuales)
        )
        / luz
    )

    def pendiente(posicion):
        return (
            constante
            + reaccion * posicion**2 / 2
            - uniforme * posicion**3 / 6
            - gradiente * posicion**4 / 24
            - math.fsum(
                carga * max(0.0, posicion - apoyo) ** 2 / 2
                for apoyo, carga in puntuales
            )
        )

    inferior, superior = 0.0, luz
    for _ in range(70):
        medio = (inferior + superior) / 2
        if pendiente(medio) < 0:
            inferior = medio
        else:
            superior = medio
    posicion = (inferior + superior) / 2
    flecha_ei = abs(
        constante * posicion
        + reaccion * posicion**3 / 6
        - uniforme * posicion**4 / 24
        - gradiente * posicion**5 / 120
        - math.fsum(
            carga * max(0.0, posicion - apoyo) ** 3 / 6 for apoyo, carga in puntuales
        )
    )
    return {
        "momento": max(0.0, maximo),
        "flecha_ei": flecha_ei,
        "reaccion_a": reaccion,
        "reaccion_b": uniforme * luz
        + gradiente * luz**2 / 2
        + math.fsum(carga for _, carga in puntuales)
        - reaccion,
    }


def verificar_acciones(
    perfil,
    luz,
    permanente,
    variable,
    puntuales=(),
    relacion=300,
    gradiente_g=0.0,
    gradiente_q=0.0,
):
    """Admite además reacciones (posición m, G kN, Q kN) sobre la barra."""
    catalogo.validar(perfil)
    luz = catalogo.numero(luz, "Luz")
    permanente = catalogo.numero(permanente, "G lineal", admitir_minimo=True)
    variable = catalogo.numero(variable, "Q lineal", admitir_minimo=True)
    if isinstance(relacion, bool) or relacion not in (300, 400):
        raise ValueError("La relación de flecha debe ser L/300 o L/400")
    cargas = []
    for posicion, carga_g, carga_q in puntuales:
        posicion = catalogo.numero(
            posicion, "Posición de reacción", admitir_minimo=True
        )
        if posicion > luz:
            raise ValueError("Reacción fuera de la barra")
        cargas.append(
            (
                posicion,
                catalogo.numero(carga_g, "Reacción G", admitir_minimo=True),
                catalogo.numero(carga_q, "Reacción Q", admitir_minimo=True),
            )
        )
    for carga, gradiente in ((permanente, gradiente_g), (variable, gradiente_q)):
        if (
            isinstance(gradiente, bool)
            or not isinstance(gradiente, (int, float))
            or not math.isfinite(gradiente)
        ):
            raise ValueError("Gradiente de carga no finito")
        if carga + gradiente * luz < -1e-12:
            raise ValueError("La carga descendente no puede cambiar de signo")
    carga_elu = 1.35 * permanente + 1.5 * variable
    carga_els = permanente + variable
    try:
        elu = respuesta_biapoyada(
            luz,
            carga_elu,
            [(x, 1.35 * g + 1.5 * q) for x, g, q in cargas],
            1.35 * gradiente_g + 1.5 * gradiente_q,
        )
        els = respuesta_biapoyada(
            luz,
            carga_els,
            [(x, g + q) for x, g, q in cargas],
            gradiente_g + gradiente_q,
        )
        tension = elu["momento"] * 1000 / perfil["Wy"]
        flecha = els["flecha_ei"] * 1e8 / (perfil["E"] * perfil["Iy"])
        aprovechamiento = 100 * tension / perfil["fd"]
    except (OverflowError, ZeroDivisionError) as error:
        raise ValueError("El cálculo excede el intervalo numérico finito") from error
    if not all(math.isfinite(v) for v in (tension, flecha, aprovechamiento)):
        raise ValueError("El cálculo excede el intervalo numérico finito")
    limite = luz * 1000 / relacion
    cumple_elu = tension <= perfil["fd"]
    cumple_els = flecha <= limite
    return {
        "perfil": perfil["code"],
        "luz": luz,
        "G": permanente,
        "Q": variable,
        "q_Ed": carga_elu,
        "q_ser": carga_els,
        "M_Ed": elu["momento"],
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
