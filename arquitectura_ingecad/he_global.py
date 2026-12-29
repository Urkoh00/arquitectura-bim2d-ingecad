# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: K y qsol,jul del edificio (DB-HE 1, 3.1.1 y 3.1.2; Anejo A) a partir de partidas medidas, sin interfaz.
"""Comprobación global de la envolvente térmica.

K = Σ btr·(Σ A·U + Σ ψ·L) / Σ btr·A (DB-HE, Anejo A, forma simplificada):
btr = 1 salvo en elementos en contacto con otros edificios (medianeras), que
quedan fuera del numerador y del denominador. La compacidad V/A usa el mismo
área A.

qsol,jul = Σ Fsh;obst · ggl;sh;wi · (1 − FF) · Aw;p · Hsol;jul / Autil.

Las partidas (áreas, longitudes, U, ψ) las mide ``he_global_modelo``; aquí solo
se suman, se comparan con las tablas 3.1.1.b/c y 3.1.2 del DB-HE (junio de
2022) y se listan los datos que faltan. Un dato que falta deja el resultado
PENDIENTE: nunca se sustituye por cero.
"""
import math

FUENTES = (
    "CTE DB-HE (14-06-2022): tablas 3.1.1.b, 3.1.1.c y 3.1.2-HE1; Anejo A (K, qsol;jul, V/A)",
    "DA DB-HE/1 (enero de 2020): tablas 20 y 21, Hsol;jul",
)

ZONAS = ("alfa", "A", "B", "C", "D", "E")
#: Klim (W/m²K) para V/A ≤ 1 y V/A ≥ 4, por zona de invierno (α, A…E).
K_LIM = {
    ("residencial privado", "nueva"): (
        (0.67, 0.60, 0.58, 0.53, 0.48, 0.43), (0.86, 0.80, 0.77, 0.72, 0.67, 0.62)),
    ("residencial privado", "cambio_uso_reforma"): (
        (1.00, 0.87, 0.83, 0.73, 0.63, 0.54), (1.07, 0.94, 0.90, 0.81, 0.70, 0.62)),
    ("otros usos", "nueva"): (
        (0.96, 0.81, 0.76, 0.65, 0.54, 0.43), (1.12, 0.98, 0.92, 0.82, 0.70, 0.59)),
    ("otros usos", "cambio_uso_reforma"): (
        (0.96, 0.81, 0.76, 0.65, 0.54, 0.43), (1.12, 0.98, 0.92, 0.82, 0.70, 0.59)),
}
QSOL_LIM = {"residencial privado": 2.00, "otros usos": 4.00}
INTERVENCIONES = (
    ("Edificio nuevo o ampliación", "nueva"),
    ("Cambio de uso o reforma de más del 25 % de la envolvente", "cambio_uso_reforma"),
)

ORIENTACIONES = ("Horiz.", "NE", "E", "SE", "S", "SO", "O", "NO", "N")
#: DA DB-HE/1, tabla 20 (península, Baleares, Ceuta y Melilla), kWh/m²·mes.
HSOL_PENINSULA = {
    "A3": (220.36, 96.73, 127.81, 117.82, 89.53, 115.84, 124.7, 94.3, 59.39),
    "A4": (235.35, 99.25, 132.86, 123.7, 94.78, 123.83, 133.97, 100.69, 61.12),
    "B3": (220.33, 92.03, 121.85, 114.45, 89.73, 114.64, 122.02, 92.07, 57.92),
    "B4": (235.31, 101.7, 135.64, 125.09, 94.13, 121.94, 131.14, 98.48, 61),
    "C1": (195.77, 88.49, 114.47, 106.12, 81.72, 101.55, 108.06, 84, 56.85),
    "C2": (217.19, 96.61, 128.05, 117.89, 88.17, 111.22, 118.78, 90.17, 58.23),
    "C3": (220.34, 97.05, 128.62, 118.69, 89.37, 115.69, 125.22, 95.24, 59.61),
    "C4": (235.35, 101.78, 136.41, 126.01, 94.84, 121.68, 130.08, 97.16, 60.36),
    "D1": (195.8, 88.53, 114.54, 106.15, 81.96, 101.33, 107.19, 82.96, 56.51),
    "D2": (217.18, 94.76, 125.48, 116.31, 88.51, 113.39, 121.59, 92.18, 58.27),
    "D3": (220.32, 94.22, 124.81, 116.03, 89.15, 115.91, 125.24, 94.95, 58.91),
    "E1": (195.79, 88.95, 114.88, 106.34, 82.09, 101.16, 106.71, 82.58, 56.67),
}
#: DA DB-HE/1, tabla 21 (Islas Canarias).
HSOL_CANARIAS = {
    "A1": (195.58, 92.08, 107.59, 86.64, 53.96, 86.32, 106.2, 90.43, 60.7),
    "A2": (216.93, 100.05, 119.62, 95.52, 56.26, 91.6, 113.03, 94.66, 61.64),
    "A3": (220.08, 104.09, 123.24, 96.75, 55.46, 94.84, 119.85, 101.22, 65.16),
    "A4": (235.08, 106.01, 127.09, 100.74, 58.43, 102.22, 129.54, 108, 66.24),
    "α1": (195.56, 92.34, 108.38, 87.67, 54.6, 85.65, 104.9, 89.43, 60.59),
    "α2": (216.93, 99, 117.97, 94.19, 56, 94.88, 119.03, 99.82, 62.89),
    "α3": (220.11, 101.98, 121.5, 96.44, 56.3, 95.45, 119.73, 100.47, 63.76),
    "B1": (195.57, 94.7, 111.24, 89.32, 54.32, 86.49, 107.33, 92, 62.03),
    "B2": (216.9, 98.2, 116.52, 92.9, 55.18, 94.02, 118.23, 99.5, 62.8),
    "B3": (220.11, 103.16, 122.46, 96.54, 55.97, 95.26, 120.03, 101, 64.72),
    "B4": (235.08, 106.88, 128.05, 101.19, 57.89, 99.94, 126.41, 105.8, 66.06),
    "C1": (195.57, 91.62, 107.19, 86.49, 54.19, 88.17, 109.31, 92.94, 61.18),
    "C2": (216.91, 101.03, 119.95, 94.85, 55.33, 91.94, 114.83, 96.7, 63.06),
    "C3": (220.1, 100.28, 119.36, 95.02, 56.22, 96.18, 120.49, 100.72, 63.15),
    "C4": (235.05, 107.93, 129.02, 101.38, 57.65, 97.95, 122.21, 101.72, 64.95),
    "D1": (195.59, 89.55, 105.74, 86.9, 55.6, 85.63, 103.96, 88.3, 59.36),
    "D2": (216.92, 98.35, 116.78, 93.15, 55.16, 94.32, 118.89, 100.17, 62.98),
    "D3": (220.1, 102.24, 121.33, 95.77, 55.79, 94.87, 118.9, 99.71, 63.79),
    "E1": (195.58, 91.03, 106.12, 85.63, 53.95, 85.66, 105.32, 89.87, 60.74),
}
PROVINCIAS_CANARIAS = ("Palmas, Las", "Santa Cruz de Tenerife")
#: Fracción de marco simplificada del Anejo A cuando no se declara la de vidrio.
FF_SIMPLIFICADA = 0.25

#: general['he_global']: decisiones del proyecto que el modelo no puede deducir.
DEFECTOS = {
    "intervencion": "nueva",
    # Grupo del atlas por familia de encuentro; ausente = el más desfavorable.
    "psi": {},
    # U declaradas (W/m²K) de los elementos horizontales sin composición en el modelo.
    "u_suelo_terreno": None,
    "u_suelo_aire": None,
    "u_cubierta": None,
    "u_forjado_unidades": None,
    "referencia": "",
}
DECLARABLES = (
    ("u_suelo_terreno", "U del suelo en contacto con el terreno"),
    ("u_suelo_aire", "U del suelo en contacto con el aire exterior"),
    ("u_cubierta", "U de la cubierta (si no hay cubierta con capas sobre el recinto)"),
    ("u_forjado_unidades", "U de los forjados entre unidades que no tienen capas (tabla 3.2)"),
)

#: Permeabilidad de un hueco a 100 Pa, m³/h·m², por clase (UNE-EN 12207; DB-HE 1, tabla 3.1.3.a).
Q100 = {1: 50.0, 2: 27.0, 3: 9.0, 4: 3.0}
#: Caudal de aire de la parte opaca a 100 Pa, m³/h·m² (DB-HE, Anejo H).
C_OPACOS = {"nueva": 16.0, "cambio_uso_reforma": 29.0}
UTIL_N50 = 120.0


def n50_lim(compacidad):
    """n50 límite (h⁻¹): 6 hasta V/A = 2 y 3 desde V/A = 4, interpolando (tabla 3.1.3.b)."""
    return 6.0 - 1.5 * (min(max(compacidad, 2.0), 4.0) - 2.0)


def n50(medicion, general, uso):
    """Relación de cambio de aire a 50 Pa por el método del Anejo H, sin ensayo.

    n50 = 0,629 · (Co·Ao + Σ Ch·Ah) / V, con la parte opaca en contacto con el
    aire exterior. Devuelve {'aplica', 'n50', 'limite', 'estado', 'pendientes'}."""
    intervencion = config(general)["intervencion"]
    opacos = sum(p["area"] for p in medicion["opacos"]
                 if p["btr"] and p["tipo"] in ("fachada", "cubierta", "suelo_aire"))
    area = sum(p["area"] for p in medicion["opacos"] + medicion["huecos"] if p["btr"])
    aplica = (uso == "residencial privado" and intervencion == "nueva" and medicion["area_util"] > UTIL_N50)
    faltan = [f"{h['descripcion']}: clase de permeabilidad sin declarar (ficha del hueco, datos HE)"
              for h in medicion["huecos"] if h["btr"] and not h.get("clase_aire")]
    resultado = {"aplica": aplica, "n50": None, "limite": None, "estado": "PENDIENTE", "pendientes": faltan}
    if area <= 0 or medicion["volumen"] <= 0:
        faltan.append("No hay envolvente térmica medible")
        return resultado
    resultado["limite"] = n50_lim(medicion["volumen"] / area)
    if not faltan:
        fugas = C_OPACOS[intervencion] * opacos + sum(
            Q100[h["clase_aire"]] * h["area"] for h in medicion["huecos"] if h["btr"])
        resultado["n50"] = 0.629 * fugas / medicion["volumen"]
        resultado["estado"] = _estado(resultado["n50"], resultado["limite"])
    return resultado


def config(general):
    """Configuración HE global del proyecto con los valores por defecto."""
    guardada = general.get("he_global") or {}
    datos = {**DEFECTOS, **guardada}
    datos["psi"] = dict(datos.get("psi") or {})
    return datos


def validar_config(datos):
    from . import puentes_termicos as T

    if not isinstance(datos, dict):
        raise ValueError("general.he_global: diccionario")
    desconocidas = set(datos) - set(DEFECTOS)
    if desconocidas:
        raise ValueError("general.he_global: claves desconocidas " + ", ".join(sorted(desconocidas)))
    if datos.get("intervencion", "nueva") not in [v for _t, v in INTERVENCIONES]:
        raise ValueError("general.he_global.intervencion: nueva o cambio_uso_reforma")
    psi = datos.get("psi") or {}
    if not isinstance(psi, dict):
        raise ValueError("general.he_global.psi: diccionario familia → grupo")
    for familia, grupo in psi.items():
        if familia not in T.ELEGIBLES:
            raise ValueError(f"general.he_global.psi: familia desconocida {familia}")
        if type(grupo) is not int or grupo not in T.ATLAS[familia][3]:
            raise ValueError(f"general.he_global.psi.{familia}: grupo del atlas no válido")
    for clave, _titulo in DECLARABLES:
        valor = datos.get(clave)
        if valor is None:
            continue
        if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor) \
                or valor <= 0 or valor > 10:
            raise ValueError(f"general.he_global.{clave}: U positiva (W/m²K) o sin declarar")
    if not isinstance(datos.get("referencia", ""), str):
        raise ValueError("general.he_global.referencia: texto")
    return datos


def k_lim(zona, compacidad, uso, intervencion="nueva"):
    """Klim interpolado entre V/A = 1 y V/A = 4 (tablas 3.1.1.b y 3.1.1.c-HE1)."""
    if zona not in ZONAS:
        raise ValueError("Zona de invierno no fijada o no válida")
    if (uso, intervencion) not in K_LIM:
        raise ValueError("Uso DB-HE o tipo de intervención no válidos")
    bajo, alto = K_LIM[(uso, intervencion)]
    i = ZONAS.index(zona)
    t = (min(max(compacidad, 1.0), 4.0) - 1.0) / 3.0
    return bajo[i] + (alto[i] - bajo[i]) * t


def zona_completa(general):
    """«C4», «α3»… o None si falta la zona de invierno o la severidad de verano."""
    zona, verano = general.get("zona_cte"), general.get("severidad_verano")
    if zona not in ZONAS or type(verano) is not int:
        return None
    return ("α" if zona == "alfa" else zona) + str(verano)


def es_canarias(general):
    """True/False según la provincia del emplazamiento; None si no consta."""
    from .datos_partida import emplazamiento

    provincia = emplazamiento(general)["provincia"]
    if provincia:
        return provincia in PROVINCIAS_CANARIAS
    zona = general.get("zona_cte")
    return True if zona == "alfa" else None


def hsol_jul(general, orientacion):
    """Hsol;jul (kWh/m²·mes) del hueco; ValueError con el motivo si no se puede leer."""
    clave = zona_completa(general)
    if clave is None:
        raise ValueError("Zona climática (invierno y verano) sin fijar")
    if orientacion not in ORIENTACIONES:
        raise ValueError("Orientación del hueco sin resolver")
    canarias = es_canarias(general)
    if canarias is None:
        if (clave in HSOL_PENINSULA) == (clave in HSOL_CANARIAS):
            raise ValueError("Indique la provincia en PROYECTOARQ: Hsol;jul distingue Canarias")
        canarias = clave in HSOL_CANARIAS
    tabla = HSOL_CANARIAS if canarias else HSOL_PENINSULA
    if clave not in tabla:
        raise ValueError(f"La zona {clave} no figura en la tabla de Hsol;jul del DA DB-HE/1")
    return tabla[clave][ORIENTACIONES.index(orientacion)]


def _estado(valor, limite):
    if valor is None or limite is None:
        return "PENDIENTE"
    return "CUMPLE" if valor <= limite + 1e-12 else "INCUMPLE"


def calcular(medicion, general, uso):
    """Suma las partidas de ``medicion`` y compara con los límites.

    ``medicion``: {'opacos': [...], 'huecos': [...], 'encuentros': [...],
    'volumen', 'area_util', 'pendientes': [...]}, como la devuelve
    ``he_global_modelo.medir``. Cada partida lleva ``btr`` (0 o 1), su área o
    longitud y su U o ψ (None si falta, con ``motivo``).
    """
    datos = config(general)
    pendientes = list(medicion.get("pendientes", ()))
    suma_au = suma_psil = area = 0.0
    for partida in medicion["opacos"] + medicion["huecos"]:
        if not partida["btr"]:
            continue
        area += partida["area"]
        if partida["U"] is None:
            pendientes.append(f"{partida['descripcion']}: {partida['motivo']}")
        else:
            suma_au += partida["area"] * partida["U"]
    for encuentro in medicion["encuentros"]:
        if encuentro["psi"] is None:
            pendientes.append(f"{encuentro['descripcion']}: {encuentro['motivo']}")
        else:
            suma_psil += encuentro["psi"] * encuentro["longitud"]
    volumen = medicion["volumen"]
    compacidad = volumen / area if area > 0 else None
    resultado = {
        "fuentes": FUENTES,
        "area_intercambio": area,
        "volumen": volumen,
        "compacidad": compacidad,
        "suma_AU": suma_au,
        "suma_psiL": suma_psil,
        "area_util": medicion["area_util"],
        "intervencion": datos["intervencion"],
        "uso": uso,
        "K": None, "K_lim": None, "estado_K": "PENDIENTE",
        "qsol_jul": None, "qsol_jul_lim": QSOL_LIM.get(uso), "estado_qsol": "PENDIENTE",
        "pendientes_K": [], "pendientes_qsol": [],
        # huecos de qsol,jul con FF = 0,25 simplificado (DB-HE, Anejo A): permitido, pero no declarado
        "FF_simplificado": 0,
    }
    if area <= 0:
        pendientes.append("No hay envolvente térmica medible: dibuje recintos interiores cerrados por muros")
    resultado["pendientes_K"] = pendientes
    try:
        if compacidad is not None:
            resultado["K_lim"] = k_lim(general.get("zona_cte"), compacidad, uso, datos["intervencion"])
    except ValueError as error:
        resultado["pendientes_K"] = [*pendientes, str(error)]
    if area > 0 and not resultado["pendientes_K"]:
        resultado["K"] = (suma_au + suma_psil) / area
    resultado["estado_K"] = _estado(resultado["K"], resultado["K_lim"])

    faltan_q = []
    ganancias = 0.0
    for hueco in medicion["huecos"]:
        if not hueco["btr"] or hueco.get("sin_vidrio"):
            continue
        try:
            h = hsol_jul(general, hueco.get("orientacion"))
        except ValueError as error:
            faltan_q.append(f"{hueco['descripcion']}: {error}")
            continue
        if hueco.get("g") is None or hueco.get("Fsh") is None:
            faltan_q.append(f"{hueco['descripcion']}: {hueco.get('motivo_solar') or 'factor solar sin declarar'}")
            continue
        hueco["Hsol_jul"] = h
        hueco["Qsol_jul"] = hueco["Fsh"] * hueco["g"] * (1 - hueco["FF"]) * hueco["area"] * h
        ganancias += hueco["Qsol_jul"]
        if hueco.get("FF_origen") == "simplificado":
            resultado["FF_simplificado"] += 1
    if medicion["area_util"] <= 0:
        faltan_q.append("Superficie útil nula: dibuje recintos interiores")
    if uso not in QSOL_LIM:
        faltan_q.append("Uso DB-HE sin fijar (USOSARQ o PROYECTOARQ)")
    resultado["pendientes_qsol"] = faltan_q
    resultado["Qsol_jul"] = ganancias
    if not faltan_q:
        resultado["qsol_jul"] = ganancias / medicion["area_util"]
    resultado["estado_qsol"] = _estado(resultado["qsol_jul"], resultado["qsol_jul_lim"])
    return resultado
