# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: lamas fijas, aletas laterales y toldo de una carpintería: datos, piezas 3D, planta y texto.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Elementos de sombra fijos delante de un hueco.

Se guardan en el registro de la carpintería, como las contraventanas, y cada uno
es un ``IfcShadingDevice`` propio cuyo ``host`` es la carpintería:

- **lamas fijas** delante del hueco, horizontales o verticales, con su ángulo;
- **aletas** a uno o a los dos lados del hueco, perpendiculares a la fachada;
- **toldo** extensible sobre el hueco, dibujado desplegado.

Las lamas cuentan en el factor de sombra (tabla 18 del DA DB-HE/1). Las aletas no
tienen tabla en el DA: se dibujan y viajan al modelo, pero no se concede su sombra.
El toldo es una protección móvil: cuenta en el g del vidrio con la protección.

Las piezas usan las coordenadas del muro (``s``, ``o``, ``z``) y se razonan con
``d``, la distancia a la cara exterior, negativa por delante de la fachada.
"""
from __future__ import annotations

import math

LAMAS = ("ninguna", "horizontales", "verticales")
DEFECTOS = {
    "lamas": "ninguna", "lamas_angulo": 0.0, "lamas_ancho": 0.15, "lamas_paso": 0.12,
    "lamas_separacion": 0.12, "lamas_material": "Aluminio",
    "aleta_inicio": 0.0, "aleta_final": 0.0, "aletas_espesor": 0.10, "aletas_material": "Hormigón",
    "toldo": False, "toldo_salida": 1.0, "toldo_angulo": 20.0, "toldo_material": "Lona",
}
CLAVES = tuple(DEFECTOS)
ESPESOR_LAMA = 0.02
MONTANTE = 0.04                  # m: montantes que sujetan el paño de lamas
HOLGURA = 0.0005
CAJA_TOLDO = 0.20                # m: alto y fondo de la caja del toldo
LONA = 0.005
NOMBRES = {"lamas": "Lamas fijas", "aletas": "Aletas", "toldo": "Toldo"}
#: PredefinedType de IfcShadingDevice
IFC = {"lamas": "JALOUSIE", "aletas": "USERDEFINED", "toldo": "AWNING"}


def _numero(valor, nombre, minimo, maximo):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
        raise ValueError(f"{nombre}: número finito")
    if not minimo <= valor <= maximo:
        raise ValueError(f"{nombre}: entre {minimo:g} y {maximo:g}".replace(".", ","))
    return float(valor)


def presentes(registro):
    """Elementos que tiene la carpintería, en orden: 'lamas', 'aletas', 'toldo'."""
    if registro.get("type") == "gap" or registro.get("cabinet") or registro.get("_cabinet_front"):
        return ()
    salida = []
    if (registro.get("lamas") or "ninguna") != "ninguna":
        salida.append("lamas")
    if registro.get("aleta_inicio") or registro.get("aleta_final"):
        salida.append("aletas")
    if registro.get("toldo"):
        salida.append("toldo")
    return tuple(salida)


def sin_sombras(registro):
    return {clave: valor for clave, valor in registro.items() if clave not in CLAVES}


def validar(registro):
    """{clave: valor} de los elementos que tiene, o {}. ValueError con el motivo."""
    if (registro.get("lamas") or "ninguna") not in LAMAS:
        raise ValueError("Lamas fijas: ninguna, horizontales o verticales")
    if not isinstance(registro.get("toldo", False), bool):
        raise ValueError("Toldo: sí o no")
    for clave in ("aleta_inicio", "aleta_final"):
        _numero(registro.get(clave, 0.0), "Aleta (m)", 0.0, 3.0)
    elementos = presentes(registro)
    if not elementos:
        return {}
    if registro.get("curve_mode") == "curva":
        raise ValueError("Las lamas, aletas y toldos necesitan una carpintería plana")
    datos = {}
    if "lamas" in elementos:
        datos["lamas"] = registro["lamas"]
        limite = 75.0 if registro["lamas"] == "horizontales" else 89.0
        minimo = 0.0 if registro["lamas"] == "horizontales" else -89.0
        datos["lamas_angulo"] = _numero(registro.get("lamas_angulo", 0.0), "Ángulo de las lamas (°)", minimo, limite)
        datos["lamas_ancho"] = _numero(registro.get("lamas_ancho", DEFECTOS["lamas_ancho"]), "Ancho de lama (m)", 0.03, 0.60)
        datos["lamas_paso"] = _numero(registro.get("lamas_paso", DEFECTOS["lamas_paso"]), "Paso entre lamas (m)",
                                      ESPESOR_LAMA + 0.01, 1.0)
        datos["lamas_separacion"] = _numero(registro.get("lamas_separacion", DEFECTOS["lamas_separacion"]),
                                            "Separación de la fachada (m)", 0.02, 1.5)
        datos["lamas_material"] = str(registro.get("lamas_material") or "").strip() or DEFECTOS["lamas_material"]
        if _fondo_lama(datos) > datos["lamas_separacion"] - HOLGURA:
            raise ValueError("Las lamas tocan la fachada: aumente su separación o reduzca su ancho")
    if "aletas" in elementos:
        for clave in ("aleta_inicio", "aleta_final"):
            datos[clave] = float(registro.get(clave) or 0.0)
        datos["aletas_espesor"] = _numero(registro.get("aletas_espesor", DEFECTOS["aletas_espesor"]),
                                          "Espesor de las aletas (m)", 0.02, 0.60)
        datos["aletas_material"] = str(registro.get("aletas_material") or "").strip() or DEFECTOS["aletas_material"]
    if "toldo" in elementos:
        datos["toldo"] = True
        datos["toldo_salida"] = _numero(registro.get("toldo_salida", 1.0), "Salida del toldo (m)", 0.3, 4.0)
        datos["toldo_angulo"] = _numero(registro.get("toldo_angulo", 20.0), "Inclinación del toldo (°)", 0.0, 80.0)
        datos["toldo_material"] = str(registro.get("toldo_material") or "").strip() or DEFECTOS["toldo_material"]
        if registro.get("proteccion") == "persiana" and registro.get("proteccion_cajon") == "exterior":
            raise ValueError("El toldo y el cajón exterior de la persiana ocupan el mismo sitio")
    if "aletas" in elementos and registro.get("proteccion") in ("contraventana", "mallorquina") \
            and registro.get("proteccion_cierre", 0.0) != 1.0 and registro.get("proteccion_apertura", "abatible") == "abatible":
        raise ValueError("Las hojas abiertas de la contraventana chocan con las aletas")
    if "lamas" in elementos and registro.get("proteccion") in ("contraventana", "mallorquina"):
        raise ValueError("La contraventana no puede cerrarse con lamas fijas delante")
    return datos


def _fondo_lama(datos):
    """Mitad del fondo que ocupa una lama girada, medido perpendicular a la fachada."""
    a = math.radians(datos["lamas_angulo"])
    return (datos["lamas_ancho"] * abs(math.cos(a)) + ESPESOR_LAMA * abs(math.sin(a))) / 2


# ----------------------------------------------------------------------- piezas

def _prisma(muro, nombre, papel, material, perfil, eje, a0, a1):
    """Sólido de un perfil cerrado extruido.

    ``eje`` 's': perfil en (o, z), de s = a0 a a1. ``eje`` 'z': perfil en (s, o), de z = a0 a a1."""
    if eje == "s":
        punto = lambda t, v: (*muro.point(t, v[0]), v[1])
    else:
        punto = lambda t, v: (*muro.point(v[0], v[1]), t)
    area = math.fsum(a[0] * b[1] - b[0] * a[1] for a, b in zip(perfil, perfil[1:] + perfil[:1])) / 2
    if area < 0:
        perfil = perfil[::-1]
    # (s, o, z) es un triedro directo: un perfil antihorario en (o, z) mira hacia +s;
    # en (s, o) mira hacia +z.
    caras = [([punto(a1, v) for v in perfil], []), ([punto(a0, v) for v in reversed(perfil)], [])]
    for a, b in zip(perfil, perfil[1:] + perfil[:1]):
        caras.append(([punto(a0, a), punto(a0, b), punto(a1, b), punto(a1, a)], []))
    os_ = [v[0] for v in perfil] if eje == "s" else [v[1] for v in perfil]
    otro = [v[1] for v in perfil] if eje == "s" else [v[0] for v in perfil]
    caja = (a0, a1, min(os_), max(os_), min(otro), max(otro)) if eje == "s" else \
        (min(otro), max(otro), min(os_), max(os_), a0, a1)
    return {"name": nombre, "role": papel, "material": material, "faces": caras,
            "volume": abs(area) * (a1 - a0), "unrolled": {"name": nombre, "role": papel, "material": material, "box": caja}}


def _girado(centro, largo, grueso, angulo):
    """Rectángulo de ``largo`` × ``grueso`` centrado y girado ``angulo`` rad."""
    c, s = math.cos(angulo), math.sin(angulo)
    return [(centro[0] + c * u - s * v, centro[1] + s * u + c * v)
            for u, v in ((-largo / 2, -grueso / 2), (largo / 2, -grueso / 2), (largo / 2, grueso / 2), (-largo / 2, grueso / 2))]


def piezas(muro, registro, base, elemento):
    """Piezas de un elemento ('lamas', 'aletas' o 'toldo'), con el formato de ``openings.carpentry_parts``."""
    from .openings import normalise
    from .protecciones import Fachada as _Fachada

    registro = normalise(registro)
    if elemento not in presentes(registro):
        return []
    if getattr(muro, "curved", False):
        raise ValueError(f"{NOMBRES[elemento]}: necesitan un muro recto")
    fachada = _Fachada(muro, registro)
    o = lambda d: fachada.cara + fachada.signo * d            # d < 0: por delante de la fachada
    s0 = float(registro["offset"])
    s1 = s0 + float(registro["width"])
    z0 = float(base) + float(registro["sill"])
    z1 = z0 + float(registro["height"])
    if elemento == "lamas":
        return _lamas(muro, registro, o, fachada.signo, s0, s1, z0, z1)
    if elemento == "aletas":
        salida = []
        e = registro["aletas_espesor"]
        for nombre, fondo, a, b in (("Aleta inicial", registro["aleta_inicio"], s0 - e, s0),
                                    ("Aleta final", registro["aleta_final"], s1, s1 + e)):
            if fondo:
                if a < -muro.thickness - 1e-6 or b > muro.length + muro.thickness + 1e-6:
                    raise ValueError("La aleta sobresale del extremo del muro")
                banda = tuple(sorted((o(-HOLGURA), o(-fondo))))
                salida.append({"name": nombre, "role": "fin", "material": registro["aletas_material"],
                               "box": (a, b, *banda, z0, z1)})
        return salida
    material = registro["toldo_material"]
    caja = tuple(sorted((o(-HOLGURA), o(-CAJA_TOLDO))))
    arriba = z1 + HOLGURA
    salida = [{"name": "Caja del toldo", "role": "box", "material": "Aluminio",
               "box": (s0, s1, *caja, arriba, arriba + CAJA_TOLDO)}]
    angulo = math.radians(registro["toldo_angulo"])
    salida_h = registro["toldo_salida"]
    largo = salida_h / math.cos(angulo)
    d0, zc = -CAJA_TOLDO - HOLGURA, arriba + LONA
    # La lona parte del borde bajo de la caja y baja hacia fuera.
    perfil = [(o(d0), zc), (o(d0 - salida_h), zc - largo * math.sin(angulo)),
              (o(d0 - salida_h), zc - largo * math.sin(angulo) + LONA), (o(d0), zc + LONA)]
    salida.append(_prisma(muro, "Lona", "canvas", material, perfil, "s", s0, s1))
    return salida


def _lamas(muro, registro, o, signo, s0, s1, z0, z1):
    material, ancho, paso = registro["lamas_material"], registro["lamas_ancho"], registro["lamas_paso"]
    centro = -registro["lamas_separacion"]
    fondo = _fondo_lama(registro) + HOLGURA
    salida = []
    a, b = s0 + MONTANTE, s1 - MONTANTE
    if b - a < paso:
        raise ValueError("El hueco es demasiado estrecho para las lamas")
    for nombre, p, q in (("Montante inicial", s0, a - HOLGURA), ("Montante final", b + HOLGURA, s1)):
        salida.append({"name": nombre, "role": "post", "material": material,
                       "box": (p, q, *sorted((o(-HOLGURA), o(centro - fondo))), z0, z1)})
    angulo = math.radians(registro["lamas_angulo"])
    if registro["lamas"] == "horizontales":
        n = max(1, math.floor((z1 - z0) / paso + 1e-9))
        margen = (z1 - z0 - n * paso) / 2
        for k in range(n):
            zc = z0 + margen + (k + 0.5) * paso
            # β positivo: el borde exterior de la lama baja.
            perfil = [(o(d), z) for d, z in _girado((centro, zc), ancho, ESPESOR_LAMA, angulo)]
            salida.append(_prisma(muro, f"Lama {k + 1}", "slat", material, perfil, "s", a + HOLGURA, b - HOLGURA))
        return salida
    n = max(1, math.floor((b - a) / paso + 1e-9))
    margen = (b - a - n * paso) / 2
    for k in range(n):
        sc = a + margen + (k + 0.5) * paso
        # σ desde la normal exterior, positivo en sentido horario visto desde arriba. (s, o) es
        # directo en planta; (s, d) lo es si o crece con d (signo 1) y está reflejado si no.
        giro = math.pi / 2 - signo * angulo
        perfil = [(s, o(d)) for s, d in _girado((sc, centro), ancho, ESPESOR_LAMA, giro)]
        salida.append(_prisma(muro, f"Lama {k + 1}", "slat", material, perfil, "z", z0 + HOLGURA, z1 - HOLGURA))
    return salida


# ------------------------------------------------------------ planta y texto

def simbolo(muro, registro):
    """Planta: lo que corta el plano de corte. El toldo queda por encima."""
    salida = []
    for elemento in presentes(registro):
        if elemento == "toldo":
            continue
        for pieza in piezas(muro, registro, 0.0, elemento):
            if "faces" in pieza and registro["lamas"] == "verticales":
                perfil = [v for v in pieza["faces"][0][0]]
                salida.append(("poly", [(p[0], p[1]) for p in perfil], True))
                continue
            a, b, p, q, _z0, _z1 = pieza.get("unrolled", pieza)["box"]
            salida.append(("poly", [muro.point(a, p), muro.point(b, p), muro.point(b, q), muro.point(a, q)], True))
    return salida


def descripcion(registro, elemento):
    if elemento == "lamas":
        tipo = registro["lamas"]
        simbolo_ = "β" if tipo == "horizontales" else "σ"
        return (f"Lamas fijas {tipo} de {registro['lamas_material'].lower()}, {simbolo_} {registro['lamas_angulo']:g}°, "
                f"ancho {registro['lamas_ancho']:.2f} m y paso {registro['lamas_paso']:.2f} m").replace(".", ",")
    if elemento == "aletas":
        lados = [f"{t} {v:.2f} m" for t, v in (("inicial", registro.get("aleta_inicio")), ("final", registro.get("aleta_final"))) if v]
        return f"Aletas de {registro['aletas_material'].lower()}: {', '.join(lados)}".replace(".", ",")
    return (f"Toldo de {registro['toldo_material'].lower()}, salida {registro['toldo_salida']:.2f} m "
            f"a {registro['toldo_angulo']:g}°").replace(".", ",")


def ocupa_vecinos(muro, registro, otros):
    """Motivo por el que una aleta no cabe junto a otra carpintería del mismo muro, o ''."""
    from .protecciones import alcance as alcance_pt

    antes, despues = alcance(registro)
    if not antes and not despues:
        return ""
    s0 = float(registro["offset"])
    s1 = s0 + float(registro["width"])
    z0, z1 = float(registro["sill"]), float(registro["sill"]) + float(registro["height"])
    for otro in otros:
        if otro.get("id") == registro.get("id"):
            continue
        o0 = float(otro["offset"])
        o1, oz0 = o0 + float(otro["width"]), float(otro["sill"])
        if min(z1, oz0 + float(otro["height"])) - max(z0, oz0) <= 1e-6:
            continue
        a, d = (max(x, y) for x, y in zip(alcance(otro), alcance_pt(otro)))
        if min(s1 + despues, o1 + d) - max(s0 - antes, o0 - a) > 1e-6:
            return "una aleta choca con otra carpintería del mismo muro"
    return ""


def resumen(registro):
    """Texto de todos sus elementos de sombra; '' si no tiene."""
    return "; ".join(descripcion(registro, e) for e in presentes(registro))


def definicion(registro):
    """Lo que distingue un tipo de otro en la memoria de carpintería."""
    return {clave: registro[clave] for clave in CLAVES if clave in registro and presentes(registro)
            and clave.startswith(tuple({"lamas": "lamas", "aletas": "alet", "toldo": "toldo"}[e] for e in presentes(registro)))}


def alcance(registro):
    """(m antes, m después) que ocupan las aletas en la fachada fuera del hueco."""
    if "aletas" not in presentes(registro):
        return 0.0, 0.0
    e = float(registro.get("aletas_espesor", DEFECTOS["aletas_espesor"]))
    return (e if registro.get("aleta_inicio") else 0.0), (e if registro.get("aleta_final") else 0.0)
