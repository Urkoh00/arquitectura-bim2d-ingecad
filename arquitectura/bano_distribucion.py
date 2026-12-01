# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: propone un baño público completo y comprueba sus reservas exactas, sin certificar el edificio.
import math

from . import muebles, muebles_accesibles, muebles_catalogo
from .architectural import metadata
from .geom import polygon
from .geom.soldadura import TOLERANCIA
from .accesibilidad_bano import GIRO


def normalizar(uso):
    import unicodedata

    return "".join(
        c
        for c in unicodedata.normalize("NFD", str(uso).casefold())
        if unicodedata.category(c) != "Mn"
    )


def es_accesible(uso):
    texto = normalizar(uso)
    return any(p in texto for p in ("aseo", "bano")) and any(
        p in texto for p in ("accesible", "adaptado", "pmr")
    )


def contenido(perfil, dominio):
    piezas = polygon.convex_parts(perfil)
    area = abs(polygon.area(perfil))
    perimetro = math.fsum(
        math.dist(a, b) for a, b in zip(perfil, perfil[1:] + perfil[:1])
    )
    return abs(polygon.overlap_area(piezas, dominio) - area) <= TOLERANCIA * max(
        perimetro, 1
    )


def distancia_segmento(punto, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]
    longitud2 = vx * vx + vy * vy
    t = (
        max(0, min(1, ((punto[0] - a[0]) * vx + (punto[1] - a[1]) * vy) / longitud2))
        if longitud2
        else 0
    )
    return math.dist(punto, (a[0] + t * vx, a[1] + t * vy))


def distancia_perfil(punto, perfil):
    if polygon.point_in_polygon(punto, perfil):
        return 0
    return min(
        distancia_segmento(punto, a, b) for a, b in zip(perfil, perfil[1:] + perfil[:1])
    )


def giro_libre(centro, exterior, islas, obstaculos):
    radio = GIRO / 2
    if not polygon.point_in_polygon(centro, exterior):
        return False
    if (
        min(
            distancia_segmento(centro, a, b)
            for a, b in zip(exterior, exterior[1:] + exterior[:1])
        )
        < radio - TOLERANCIA
    ):
        return False
    return all(
        distancia_perfil(centro, perfil) >= radio - TOLERANCIA
        for perfil in [*islas, *obstaculos]
    )


def barridos_puertas(dibujo, base):
    """Caja conservadora del sector real, no del círculo completo de una puerta exterior."""
    from .geom.junctions import walls_from_records
    from . import openings

    registros = [metadata(e) for e in dibujo.modelspace() if metadata(e)]
    muros = {
        m.id: m
        for m in walls_from_records(
            [(r["id"], r) for r in registros if r.get("kind") == "wall"]
        )
    }
    cajas = []
    for r in registros:
        if r.get("kind") != "opening" or r.get("type") != "door":
            continue
        if (
            not float(r.get("base", 0)) - TOLERANCIA
            <= base
            < float(r.get("base", 0)) + float(r["height"]) - TOLERANCIA
        ):
            continue
        muro = muros.get(r.get("wall_id"))
        if muro is None:
            raise ValueError(
                "Hay una puerta sin muro: revise el modelo antes de amueblar"
            )
        for figura in openings.plan_symbol(muro, r):
            if figura[0] != "arc":
                continue
            _, centro, radio, inicio, final = figura
            amplitud = (final - inicio) % 360
            angulos = [
                inicio,
                final,
                *[a for a in (0, 90, 180, 270) if (a - inicio) % 360 <= amplitud],
            ]
            puntos = [
                centro,
                *[
                    (
                        centro[0] + radio * math.cos(math.radians(a)),
                        centro[1] + radio * math.sin(math.radians(a)),
                    )
                    for a in angulos
                ],
            ]
            xs, ys = zip(*puntos)
            if max(xs) - min(xs) > TOLERANCIA and max(ys) - min(ys) > TOLERANCIA:
                cajas.append(
                    [
                        (min(xs), min(ys)),
                        (max(xs), min(ys)),
                        (max(xs), max(ys)),
                        (min(xs), max(ys)),
                    ]
                )
    return cajas


def proponer(dibujo, entidad):
    registro = metadata(entidad) or {}
    exterior = [tuple(p) for p in entidad.get_points("xy")]
    if polygon.area(exterior) < 0:
        exterior.reverse()
    islas = [[tuple(p) for p in isla] for isla in registro.get("islands", ())]
    dominio = polygon.convex_parts(exterior)
    for isla in islas:
        dominio = polygon.subtract(dominio, isla)
    base = float(registro.get("base", 0))
    from .levels import load

    niveles = load(dibujo)["levels"]
    nivel_id = registro.get("level_id") or next(
        (n["id"] for n in niveles if abs(n["elevation"] - base) <= TOLERANCIA), None
    )
    if nivel_id is None:
        raise ValueError("El recinto no tiene una planta identificable")
    obstaculos = barridos_puertas(dibujo, base)
    for otra in dibujo.modelspace():
        datos = metadata(otra) or {}
        if datos.get("kind") == "furniture" and datos.get("space_id") == registro["id"]:
            return {
                "recinto_id": registro["id"],
                "colocadas": [],
                "omitidas": [
                    (
                        "inodoro_accesible",
                        "El recinto ya contiene mobiliario: revise su distribución sin duplicarlo.",
                    )
                ],
                "reservas": [],
                "avisos": [],
            }
        if datos.get("kind") == "column" and otra.dxftype() == "LWPOLYLINE":
            if (
                float(datos.get("base", 0)) <= base + registro["height"]
                and float(datos.get("base", 0)) + float(datos.get("height", 0)) >= base
            ):
                obstaculos.append([tuple(p) for p in otra.get_points("xy")])
    for a, b in zip(exterior, exterior[1:] + exterior[:1]):
        largo = math.dist(a, b)
        if largo <= TOLERANCIA:
            continue
        u = ((b[0] - a[0]) / largo, (b[1] - a[1]) / largo)
        v = (-u[1], u[0])
        locales = [
            (
                (p[0] - a[0]) * u[0] + (p[1] - a[1]) * u[1],
                (p[0] - a[0]) * v[0] + (p[1] - a[1]) * v[1],
            )
            for p in exterior
        ]
        x0 = min(p[0] for p in locales)
        x1 = max(p[0] for p in locales)
        alto = max(p[1] for p in locales)
        ancho = x1 - x0
        if ancho < 2.8 or alto < 2.8:
            continue
        angulo = math.degrees(math.atan2(u[1], u[0]))

        def mundo(p, origen=a, eje=u, normal=v):
            return (
                origen[0] + p[0] * eje[0] + p[1] * normal[0],
                origen[1] + p[0] * eje[1] + p[1] * normal[1],
            )

        def colocar(
            tipo, x, y, giro=0, transformar=mundo, giro_marco=angulo, **opciones
        ):
            datos = {
                **muebles_catalogo.definicion(tipo),
                **opciones,
                "base": base,
                "level_id": nivel_id,
                "level": registro.get("level", "Planta Baja"),
            }
            local = {**datos, "position": (0, 0), "rotation": giro}
            huella = muebles.puntos_planta(local, muebles_catalogo.contorno(local))
            ancla = (x - min(p[0] for p in huella), y - min(p[1] for p in huella))
            datos["rotation"] = giro_marco + giro
            return transformar(ancla), datos

        for desplazamiento in ((ancho - 0.4) / 2, 0.8, ancho - 1.2):
            x = x0 + desplazamiento
            propuestas = [
                colocar("inodoro_accesible", x, 0, 180),
                colocar("lavabo_accesible", x0 + 0.05, alto - 0.55),
                colocar("ducha_accesible", x1 - 1.2, alto - 0.8),
                colocar("griferia_ducha_accesible", x1 - 0.70, alto - 0.15),
                colocar("asiento_abatible", x1 - 0.4, alto - 0.4),
                colocar("espejo_inclinable", x0 + 0.10, alto - 0.16),
                colocar("barra_fija", x1 - 1.10, alto - 0.10),
                colocar("barra_fija", x1 - 0.10, alto - 0.75, 270),
                colocar("asidero_vertical", x1 - 0.10, alto - 0.64, 270, height=1.36),
                colocar("pulsador_asistencia", x - 0.30, 0, 180),
                colocar("senal_accesibilidad", x0 + 0.02, 0, 180),
            ]
            for signo, lado in ((-1, "izquierda"), (1, "derecha")):
                objetivo = x + 0.2 + signo * 0.675 / 2
                eje = 0.10 * (0.65 if lado == "izquierda" else 0.35)
                propuestas.append(
                    colocar(
                        "barra_abatible", objetivo - (0.10 - eje), 0, 180, lado=lado
                    )
                )
            perfiles = []
            reservas = []
            valido = True
            for posicion, datos in propuestas:
                actual = {**datos, "position": posicion}
                perfil = muebles.puntos_planta(
                    actual, muebles_catalogo.contorno(actual)
                )
                if (
                    not contenido(perfil, dominio)
                    or datos["height"] > registro["height"] + TOLERANCIA
                ):
                    valido = False
                    break
                perfiles.append(perfil)
                for zona in muebles_accesibles.zonas_reserva(datos):
                    reserva = muebles.puntos_planta(actual, zona["points"])
                    if not contenido(reserva, dominio):
                        valido = False
                        break
                    reservas.append(
                        {
                            "nombre": zona["nombre"],
                            "points": reserva,
                            "aparato": datos["furniture_type"],
                        }
                    )
            if not valido:
                continue
            # Suelo enrasado y apoyos prescritos no se tratan como armarios en
            # el área de transferencia. El resto de aparatos sí reserva su huella.
            for zona in reservas:
                for perfil, (_p, d) in zip(perfiles, propuestas):
                    if d["furniture_type"] == zona["aparato"] or d[
                        "furniture_type"
                    ] in (
                        "ducha_accesible",
                        "barra_fija",
                        "barra_abatible",
                        "asidero_vertical",
                        "griferia_ducha_accesible",
                    ):
                        continue
                    if (
                        polygon.overlap_area(
                            polygon.convex_parts(zona["points"]),
                            polygon.convex_parts(perfil),
                        )
                        > TOLERANCIA**2
                    ):
                        valido = False
                        break
                if not valido:
                    break
                if any(
                    polygon.overlap_area(
                        polygon.convex_parts(zona["points"]), polygon.convex_parts(p)
                    )
                    > TOLERANCIA**2
                    for p in obstaculos
                ):
                    valido = False
                    break
            if not valido:
                continue
            ocupadas = [
                p
                for p, (_pos, d) in zip(perfiles, propuestas)
                if d["furniture_type"] != "ducha_accesible"
            ]
            for iy in range(13):
                for ix in range(13):
                    centro = mundo(
                        (
                            x0 + 0.75 + (ancho - 1.5) * ix / 12,
                            0.75 + (alto - 1.5) * iy / 12,
                        )
                    )
                    if giro_libre(centro, exterior, islas, [*ocupadas, *obstaculos]):
                        local_centro = (
                            (centro[0] - a[0]) * u[0] + (centro[1] - a[1]) * u[1],
                            (centro[0] - a[0]) * v[0] + (centro[1] - a[1]) * v[1],
                        )
                        propuestas.append(
                            colocar(
                                "giro_150",
                                local_centro[0] - 0.75,
                                local_centro[1] - 0.75,
                            )
                        )
                        return {
                            "recinto_id": registro["id"],
                            "colocadas": propuestas,
                            "omitidas": [],
                            "reservas": reservas,
                            "giro": {"centro": centro, "diametro": GIRO},
                            "avisos": [
                                "Se verifican reservas y giro del recinto; revise itinerario exterior, puertas, fijaciones, contraste y condiciones no geométricas."
                            ],
                        }
    return {
        "recinto_id": registro["id"],
        "colocadas": [],
        "omitidas": [
            (
                "inodoro_accesible",
                "No se ha encontrado una distribución completa con reservas 0,80 × 1,20 y giro Ø1,50 libres. No se modifica el recinto.",
            )
        ],
        "reservas": [],
        "avisos": [],
    }
