# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: adapta el modelo geométrico a la comprobación térmica sin modificarlo.
import math


def orientacion_fachada(vector, norte):
    """Sectores del DA DB-HE/1, figura 8; norte horario desde +Y, como PARAMETROSARQ."""
    azimut = (math.degrees(math.atan2(vector[0], vector[1])) - norte) % 360
    limites = ((22.5, "N"), (60, "NE"), (111, "E"), (162, "SE"),
               (198, "S"), (249, "SO"), (300, "O"), (337.5, "NO"), (360, "N"))
    return next(nombre for limite, nombre in limites if azimut < limite)


def geometria_hueco(registro, muro, especificacion, lado, norte):
    from . import openings

    if lado not in ("izquierda", "derecha"):
        return {"motivo": "Cara exterior sin resolver; confirme cara_exterior en el muro"}
    if especificacion.curved or registro.get("curve_mode") == "curva":
        return {"motivo": "Sombra de carpintería curva: declare un Fsh conjunto justificado"}
    dx = muro["b"][0] - muro["a"][0]
    dy = muro["b"][1] - muro["a"][1]
    signo = 1 if lado == "izquierda" else -1
    orientacion = orientacion_fachada((-dy * signo, dx * signo), norte)
    normalizado = openings.normalise(registro)
    piezas = openings.carpentry_parts(especificacion, normalizado, 0)
    centros = [(pieza["box"][2] + pieza["box"][3]) / 2
               for pieza in piezas if pieza["role"] == "glass"]
    if not centros:
        return {"orientacion": orientacion, "motivo": "No hay plano de acristalamiento modelado"}
    # En las correderas los vidrios ocupan planos distintos. Se toma el menos
    # protegido: nunca se concede a todo el hueco la sombra del más retranqueado.
    exterior = especificacion.hi if signo > 0 else especificacion.lo
    profundidad = min(max(0, (exterior - centro) * signo) for centro in centros)
    return {"orientacion": orientacion, "retranqueo": profundidad}


def preparar(dibujo):
    from .exchange import read_model, read_spaces
    from .geom.bands import solve_records
    from .geom.junctions import walls_from_records
    from .capas_envolvente import lados_del_modelo

    muros, pilares, huecos, avisos = read_model(dibujo)
    if avisos:
        raise ValueError("Revise ARQVALIDAR antes del informe térmico: " + "; ".join(avisos))
    lados = lados_del_modelo(solve_records(muros, pilares), read_spaces(dibujo)) if muros else {}
    return dict(muros=dict(muros), especificaciones={m.id: m for m in walls_from_records(muros)},
                lados=lados, huecos=huecos)


def contexto(registro, modelo, general):
    from .capas_envolvente import lado_exterior

    identificador = registro.get("wall_id")
    muro = modelo["muros"].get(identificador)
    if muro is None:
        return {"motivo": "Designe el muro para resolver la orientación y el retranqueo reales"}
    lado = lado_exterior(muro, modelo["lados"])
    return geometria_hueco(registro, muro, modelo["especificaciones"][identificador],
                          lado, general.get("norte", 0))
