# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: contraventanas, mallorquinas y persianas de una carpintería: datos, piezas 3D, planta y texto.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Protección exterior de una puerta o una ventana.

Se guarda en el registro de la carpintería (claves ``proteccion*``) y de él
salen la planta, los sólidos y la medición. En el modelo es un elemento propio,
``IfcShadingDevice``, cuyo ``host`` es la carpintería.

Las piezas usan las coordenadas del muro: ``s`` a lo largo, ``o`` a través y
``z`` en vertical. Las posiciones se razonan con ``d``, la distancia a la cara
exterior: positiva hacia el interior del muro y negativa por delante de la fachada.

El módulo es puro: también viaja a la extensión de IngeTrazo.
"""
from __future__ import annotations

import math

TIPOS = ("ninguna", "contraventana", "mallorquina", "persiana")
NOMBRES = {"contraventana": "Contraventana", "mallorquina": "Mallorquina", "persiana": "Persiana enrollable"}
APERTURAS = ("abatible", "corredera")
CAJONES = ("compacto", "exterior", "dintel")
NOMBRES_CAJON = {"compacto": "cajón compacto", "exterior": "cajón exterior", "dintel": "cajón en el dintel"}
MATERIALES = {"contraventana": "Madera", "mallorquina": "Madera", "persiana": "Aluminio"}
DEFECTOS = {
    "proteccion": "ninguna", "proteccion_hojas": 0, "proteccion_apertura": "abatible", "proteccion_cierre": 0.0,
    "proteccion_cajon": "compacto", "proteccion_alto_cajon": 0.20, "proteccion_material": "",
}
CLAVES = tuple(DEFECTOS)
#: valor de ``he_proteccion`` (DB-HE 1) que corresponde a cada elemento dibujado
TERMICA = {"contraventana": "contraventana", "mallorquina": "contraventana", "persiana": "persiana"}

HOLGURA = 0.0005                  # m: entre piezas, para que cada una sea un sólido cerrado
GRUESO_HOJA = 0.035               # m: hoja de contraventana o mallorquina
BASTIDOR = 0.07                   # m: montantes y travesaños de la hoja
PASO_LAMA = 0.05                  # m
GUIA_ANCHO, GUIA_FONDO = 0.05, 0.04
FONDO_REVEAL = 0.03               # m: guía alojada entre el cerco y la cara exterior
GRUESO_PANO = 0.014
MARGEN = 0.005                    # m: juego de la hoja en su hueco


def tipo(registro):
    """Protección de una carpintería; los armarios y los vanos no tienen."""
    if registro.get("type") == "gap" or registro.get("cabinet") or registro.get("_cabinet_front"):
        return "ninguna"
    return registro.get("proteccion") or "ninguna"


def sin_proteccion(registro):
    return {clave: valor for clave, valor in registro.items() if clave not in CLAVES}


def _numero(valor, nombre, minimo, maximo):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
        raise ValueError(f"{nombre}: número finito")
    if not minimo <= valor <= maximo:
        raise ValueError(f"{nombre}: entre {minimo:g} y {maximo:g}".replace(".", ","))
    return float(valor)


def validar(registro):
    """{clave: valor} completo de la protección, o {} si no tiene. ValueError con el motivo."""
    elegida = registro.get("proteccion") or "ninguna"
    if elegida not in TIPOS:
        raise ValueError("Protección: ninguna, contraventana, mallorquina o persiana")
    if tipo(registro) == "ninguna":
        return {}
    datos = {clave: registro.get(clave, valor) for clave, valor in DEFECTOS.items()}
    if registro.get("curve_mode") == "curva":
        raise ValueError("Las contraventanas y persianas necesitan una carpintería plana")
    datos["proteccion_material"] = str(datos["proteccion_material"] or "").strip() or MATERIALES[elegida]
    cierre = _numero(datos["proteccion_cierre"], "Cierre de la protección", 0.0, 1.0)
    datos["proteccion_cierre"] = cierre
    if elegida == "persiana":
        if datos["proteccion_cajon"] not in CAJONES:
            raise ValueError("Cajón de persiana: compacto, exterior o en el dintel")
        alto = _numero(datos["proteccion_alto_cajon"], "Alto del cajón (m)", 0.08, 0.50)
        datos["proteccion_alto_cajon"] = alto
        if datos["proteccion_cajon"] == "compacto" and "height" in registro and alto > float(registro["height"]) / 2:
            raise ValueError("El cajón compacto ocupa más de la mitad del hueco")
        datos["proteccion_hojas"], datos["proteccion_apertura"] = 0, "abatible"
        return datos
    if datos["proteccion_apertura"] not in APERTURAS:
        raise ValueError("Contraventana: abatible o corredera")
    hojas = datos["proteccion_hojas"]
    maximo = 2 if datos["proteccion_apertura"] == "corredera" else 4
    if type(hojas) is not int or not 0 <= hojas <= maximo:
        raise ValueError(f"Hojas de la contraventana: de 1 a {maximo}, o 0 para elegirlas por el ancho")
    if cierre not in (0.0, 1.0):
        raise ValueError("Una contraventana se dibuja abierta (0) o cerrada (1)")
    datos["proteccion_cajon"], datos["proteccion_alto_cajon"] = DEFECTOS["proteccion_cajon"], DEFECTOS["proteccion_alto_cajon"]
    return datos


def descuento_marco(registro):
    """m que el cajón compacto quita al alto del cerco."""
    if tipo(registro) == "persiana" and registro.get("proteccion_cajon", "compacto") == "compacto":
        return float(registro.get("proteccion_alto_cajon", DEFECTOS["proteccion_alto_cajon"]))
    return 0.0


def tiene_capialzado(registro):
    """El cajón corta el cerramiento, salvo el que va por fuera."""
    if tipo(registro) == "persiana":
        return registro.get("proteccion_cajon", "compacto") != "exterior"
    return registro.get("he_proteccion") == "persiana"


def hojas(registro):
    """Número real de hojas: el pedido o, con 0, el que corresponde al ancho."""
    pedidas = int(registro.get("proteccion_hojas") or 0)
    if pedidas:
        return pedidas
    limite = 1.0 if registro.get("proteccion_apertura") == "corredera" else 0.70
    return 1 if float(registro["width"]) <= limite + 1e-9 else 2


def alcance(registro):
    """(m antes, m después) que ocupa en la fachada fuera del hueco; (0, 0) si no sale."""
    clase = tipo(registro)
    if clase == "ninguna":
        return 0.0, 0.0
    if clase == "persiana":
        fuera = GUIA_ANCHO if registro.get("proteccion_cajon") == "exterior" else 0.0
        return fuera, fuera
    n, ancho = hojas(registro), float(registro["width"])
    corredera = registro.get("proteccion_apertura") == "corredera"
    if registro.get("proteccion_cierre") == 1.0 and not corredera:
        return 0.0, 0.0
    hoja = ancho / n + (0.03 if corredera else 0.0)
    if n == 1:
        return (hoja, 0.0) if int(registro.get("hinge") or 0) == 0 else (0.0, hoja)
    return hoja, hoja


# --- posiciones a través del muro ------------------------------------------------

class Fachada:
    """Pasa de distancias a la cara exterior a coordenadas del muro."""

    def __init__(self, muro, registro):
        from .openings import caras_tapajuntas, frame_band, con_tapajuntas_carpinteria as _carpinteria_con_tapajuntas

        f0, f1 = frame_band(muro, registro)
        interior_arriba = registro["side"] > 0
        self.cara, self.signo = (muro.lo, 1.0) if interior_arriba else (muro.hi, -1.0)
        self.cerco = f0 - muro.lo if interior_arriba else muro.hi - f1     # d de la cara exterior del cerco
        self.fondo = muro.hi - muro.lo
        self.resalte = HOLGURA
        if _carpinteria_con_tapajuntas(registro) and "exterior" in caras_tapajuntas(muro, registro):
            self.resalte += HOLGURA + float(registro.get("tapajuntas_espesor", 0.018))

    def banda(self, d0, d1):
        return tuple(sorted((self.cara + self.signo * d0, self.cara + self.signo * d1)))

# Alias interno conservado para los módulos que aún usan este nombre.
_Fachada = Fachada


def _caja(nombre, papel, material, s0, s1, banda, z0, z1):
    return {"name": nombre, "role": papel, "material": material, "box": (s0, s1, *banda, z0, z1)}


def _lamas(muro, nombre, material, s0, s1, banda, z0, z1, exterior_bajo):
    """Paño de lamas: un solo sólido con la cara exterior en diente de sierra.

    Una lama por cada 5 cm, sin repartir un sólido por lama: el dibujo enseña
    las líneas y el modelo no se llena de caras."""
    p, q = banda
    n = max(1, round((z1 - z0) / PASO_LAMA))
    paso, diente = (z1 - z0) / n, 0.6 * (q - p)
    dentado = []
    for k in range(n):
        dentado += [(p, z0 + k * paso), (p + diente, z0 + (k + 1) * paso)]
    perfil = [(q, z0), (q, z1), *reversed(dentado)]
    if not exterior_bajo:
        perfil = [(p + q - o, z) for o, z in reversed(perfil)]
    # (s, o, z) es un triedro directo: un perfil antihorario en (o, z) mira hacia +s.
    def punto(s, oz):
        return (*muro.point(s, oz[0]), oz[1])

    caras = [([punto(s1, v) for v in perfil], []), ([punto(s0, v) for v in reversed(perfil)], [])]
    area = 0.0
    for a, b in zip(perfil, perfil[1:] + perfil[:1]):
        caras.append(([punto(s0, a), punto(s0, b), punto(s1, b), punto(s1, a)], []))
        area += a[0] * b[1] - b[0] * a[1]
    return {
        "name": nombre, "role": "slat", "material": material, "faces": caras, "volume": abs(area) / 2 * (s1 - s0),
        "unrolled": {"name": nombre, "role": "slat", "material": material, "box": (s0, s1, p, q, z0, z1),
                     "rayado": [z0 + k * paso for k in range(1, n)]},
    }


def piezas(muro, registro, base):
    """Piezas de la protección, con el formato de ``openings.carpentry_parts``."""
    from .openings import normalise, proxy

    registro = normalise(registro)
    clase = tipo(registro)
    if clase == "ninguna":
        return []
    if getattr(muro, "curved", False) and clase != "persiana":
        raise ValueError("Una contraventana necesita un muro recto para abrirse")
    if getattr(muro, "curved", False) and registro["proteccion_cajon"] == "exterior":
        raise ValueError("En un muro curvo, la persiana lleva el cajón compacto o en el dintel")
    muro, registro = proxy(muro, registro)
    fachada = _Fachada(muro, registro)
    s0 = float(registro["offset"])
    s1 = s0 + float(registro["width"])
    z0 = float(base) + float(registro["sill"])
    z1 = z0 + float(registro["height"])
    if clase == "persiana":
        return _persiana(muro, registro, fachada, s0, s1, z0, z1)
    return _contraventana(muro, registro, fachada, s0, s1, z0, z1)


def _persiana(muro, registro, fachada, s0, s1, z0, z1):
    material, modo = registro["proteccion_material"], registro["proteccion_cajon"]
    alto = registro["proteccion_alto_cajon"]
    salida = []
    if modo == "exterior":
        r = fachada.resalte
        guias = fachada.banda(-r - GUIA_FONDO, -r)
        eje, techo = -r - GUIA_FONDO / 2, z1
        salida.append(_caja("Cajón", "box", material, s0 - GUIA_ANCHO, s1 + GUIA_ANCHO,
                            fachada.banda(-r - alto, -r), z1 + HOLGURA, z1 + alto))
        lados = ((s0 - GUIA_ANCHO, s0), (s1, s1 + GUIA_ANCHO))
    else:
        if fachada.cerco < FONDO_REVEAL - 1e-9:
            raise ValueError("La persiana necesita 3 cm entre el cerco y la cara exterior: "
                             "retranquee el cerco o elija el cajón exterior")
        d1 = fachada.cerco - HOLGURA
        d0 = fachada.cerco - FONDO_REVEAL
        guias, eje, techo = fachada.banda(d0, d1), (d0 + d1) / 2, z1
        if modo == "compacto":
            techo = z1 - alto
            salida.append(_caja("Cajón", "box", material, s0, s1,
                                fachada.banda(d0, min(fachada.fondo, d0 + alto)), techo + HOLGURA, z1))
        ancho = min(max(0.03, float(registro.get("frame_width") or 0.0)), (s1 - s0) / 6)
        lados = ((s0, s0 + ancho), (s1 - ancho, s1))
    for indice, (a, b) in enumerate(lados, 1):
        salida.append(_caja(f"Guía {indice}", "guide", material, a, b, guias, z0, techo))
    bajada = registro["proteccion_cierre"] * (techo - z0)
    if bajada > 1e-6:
        salida.append(_lamas(muro, "Paño de lamas", material, lados[0][1] + HOLGURA, lados[1][0] - HOLGURA,
                             fachada.banda(eje - GRUESO_PANO / 2, eje + GRUESO_PANO / 2),
                             techo - HOLGURA - min(bajada, techo - z0 - 2 * HOLGURA), techo - HOLGURA, fachada.signo > 0))
    return salida


def _hoja(muro, registro, numero, a, b, banda, z0, z1, exterior_bajo):
    material = registro["proteccion_material"]
    marco = min(BASTIDOR, (b - a) / 4, (z1 - z0) / 4)
    contorno = [(a, z0), (b, z0), (b, z1), (a, z1)]
    vacio = [(a + marco, z0 + marco), (b - marco, z0 + marco), (b - marco, z1 - marco), (a + marco, z1 - marco)]
    salida = [{"name": f"Bastidor {numero}", "role": "shutter", "material": material,
               "prism": (contorno, [vacio], *banda)}]
    a, b, z0, z1 = a + marco + HOLGURA, b - marco - HOLGURA, z0 + marco + HOLGURA, z1 - marco - HOLGURA
    p, q = banda
    dentro = (p + 0.15 * (q - p), q - 0.15 * (q - p))
    if tipo(registro) == "mallorquina":
        salida.append(_lamas(muro, f"Lamas {numero}", material, a, b, dentro, z0, z1, exterior_bajo))
    else:
        salida.append(_caja(f"Tablero {numero}", "slat", material, a, b, dentro, z0, z1))
    return salida


def _contraventana(muro, registro, fachada, s0, s1, z0, z1):
    n, ancho = hojas(registro), s1 - s0
    cerrada, e, r = registro["proteccion_cierre"] == 1.0, GRUESO_HOJA, fachada.resalte
    exterior_bajo, bisagra = fachada.signo > 0, int(registro.get("hinge") or 0)
    salida = []
    if registro["proteccion_apertura"] == "corredera":
        banda, hoja = fachada.banda(-r - 0.02 - e, -r - 0.02), ancho / n + 0.03
        if n == 1:
            centro = (s0 + s1) / 2
            tapa = (centro - hoja / 2, centro + hoja / 2)
            abierta = (s0 - hoja, s0) if bisagra == 0 else (s1, s1 + hoja)
            sitios, limites = [tapa if cerrada else abierta], (min(tapa[0], abierta[0]), max(tapa[1], abierta[1]))
        else:
            medio = (s0 + s1) / 2
            tapa = [(medio - hoja - HOLGURA, medio - HOLGURA), (medio + HOLGURA, medio + hoja + HOLGURA)]
            abierta = [(s0 - hoja, s0), (s1, s1 + hoja)]
            sitios, limites = (tapa if cerrada else abierta), (s0 - hoja, s1 + hoja)
        salida.append(_caja("Carril", "guide", "Acero", *limites, fachada.banda(-r - 0.02 - e, -r), z1 + 0.03, z1 + 0.07))
        for k, (a, b) in enumerate(sitios, 1):
            salida += _hoja(muro, registro, k, a, b, banda, z0 + MARGEN, z1 + 0.025, exterior_bajo)
        return salida
    hoja = ancho / n
    if cerrada:
        banda = fachada.banda(HOLGURA, HOLGURA + e)
        if fachada.cerco < e + 2 * HOLGURA:          # cerco a haces de fachada: la hoja va por delante
            banda = fachada.banda(-r - e, -r)
        for k in range(n):
            a, b = s0 + k * hoja + MARGEN / 2, s0 + (k + 1) * hoja - MARGEN / 2
            salida += _hoja(muro, registro, k + 1, a, b, banda, z0 + MARGEN, z1 - MARGEN, exterior_bajo)
        return salida
    izquierda = (1 if bisagra == 0 else 0) if n == 1 else (n + 1) // 2
    for k in range(n):
        # Cada lado se pliega como un libro sobre la fachada: las hojas se apilan hacia fuera.
        if k < izquierda:
            capa, a, b = k, s0 - hoja + MARGEN, s0
        else:
            capa, a, b = n - 1 - k, s1, s1 + hoja - MARGEN
        fuera = r + capa * (e + MARGEN)
        salida += _hoja(muro, registro, k + 1, a, b, fachada.banda(-fuera - e, -fuera), z0 + MARGEN, z1 - MARGEN, exterior_bajo)
    return salida


# --- planta y alzado -------------------------------------------------------------

def simbolo(muro, registro):
    """Planta, con los elementos de ``openings.plan_symbol``: lo que hay a la altura de la ventana."""
    plano = muro
    if getattr(muro, "curved", False):
        from .openings import proxy
        plano = proxy(muro, registro)[0]
    salida = []
    for pieza in piezas(muro, registro, 0.0):
        if pieza["role"] in ("box", "guide") and pieza["name"] in ("Cajón", "Carril"):
            continue                                  # quedan por encima del plano de corte
        if pieza["role"] == "slat" and pieza["name"] != "Paño de lamas":
            continue                                  # dentro del contorno de su hoja
        if "prism" in pieza:
            contorno, _huecos, p, q = pieza["prism"]
            a, b = min(v[0] for v in contorno), max(v[0] for v in contorno)
        else:
            a, b, p, q, _z0, _z1 = pieza.get("unrolled", pieza)["box"]
        salida.append(("poly", [plano.point(a, p), plano.point(b, p), plano.point(b, q), plano.point(a, q)], True))
    return salida


def ocupa_vecinos(muro, registro, otros):
    """Motivo por el que una hoja abierta no cabe en la fachada, o ''."""
    antes, despues = alcance(registro)
    if not antes and not despues:
        return ""
    s0 = float(registro["offset"])
    s1 = s0 + float(registro["width"])
    nombre = NOMBRES[tipo(registro)].lower()
    if s0 - antes < -muro.thickness - 1e-6 or s1 + despues > muro.length + muro.thickness + 1e-6:
        return f"la {nombre} sobresale del extremo del muro"
    z0, z1 = float(registro["sill"]), float(registro["sill"]) + float(registro["height"])
    for otro in otros:
        if otro.get("id") == registro.get("id"):
            continue
        o0 = float(otro["offset"])
        o1, oz0 = o0 + float(otro["width"]), float(otro["sill"])
        if min(z1, oz0 + float(otro["height"])) - max(z0, oz0) <= 1e-6:
            continue
        a, d = alcance(otro)
        if min(s1 + despues, o1 + d) - max(s0 - antes, o0 - a) > 1e-6:
            return f"la {nombre} choca con otra carpintería del mismo muro"
    return ""


def choques(muros, huecos):
    """[(texto, id de la carpintería)] de las hojas abiertas que no caben, para ARQVALIDAR."""
    from .geom import junctions as J

    salida = []
    for muro in muros:
        suyos = [h for h in huecos if h.get("wall_id") == muro.get("id")]
        if not any(tipo(h) != "ninguna" for h in suyos):
            continue
        try:
            forma = J.walls_from_records([(muro["id"], muro)])[0]
            for h in suyos:
                motivo = ocupa_vecinos(forma, h, suyos)
                if motivo:
                    salida.append((f"Carpintería {h.get('mark') or h.get('name') or h['id'][:8]}: {motivo}", h["id"]))
        except (ValueError, KeyError, TypeError):
            continue                      # un dato ilegible ya lo señala la comprobación de integridad
    return salida


# --- textos ------------------------------------------------------------------------

def descripcion(registro):
    """«Persiana enrollable de aluminio, cajón compacto»; '' sin protección."""
    clase = tipo(registro)
    if clase == "ninguna":
        return ""
    material = (registro.get("proteccion_material") or MATERIALES[clase]).lower()
    if clase == "persiana":
        return f"{NOMBRES[clase]} de {material}, {NOMBRES_CAJON[registro.get('proteccion_cajon', 'compacto')]}"
    n = hojas(registro)
    return (f"{NOMBRES[clase]} {registro.get('proteccion_apertura', 'abatible')} de {material}, "
            f"{n} hoja{'' if n == 1 else 's'}")


def definicion(registro):
    """Lo que distingue un tipo de otro en la memoria: no cuenta si está abierta o cerrada."""
    if tipo(registro) == "ninguna":
        return None
    datos = {clave: registro[clave] for clave in CLAVES if clave != "proteccion_cierre"}
    datos["proteccion_hojas"] = 0 if tipo(registro) == "persiana" else hojas(registro)
    return datos
