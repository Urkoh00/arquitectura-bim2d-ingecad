# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: adapta el modelo geométrico a la comprobación térmica sin modificarlo.
from .indice_orden import entidades as entidades_de_orden
import csv
import math
from pathlib import Path
from .incidencias_ejecucion import primero

COLUMNAS = (
    "tipo",
    "id",
    "nombre",
    "zona_invierno",
    "severidad_verano",
    "U_W_m2K",
    "U_lim_W_m2K",
    "estado_U",
    "clase_aire",
    "clase_minima",
    "estado_aire",
    "g_efectivo",
    "g_objetivo",
    "Fsh",
    "estado_solar",
    "orientacion",
    "retranqueo_m",
    "motivo_U",
    "motivo_aire",
    "motivo_solar",
    "referencia",
    "alcance",
    "Fsh_causa",
    "Fsh_retranqueo",
    "Fsh_voladizo",
    "Fsh_lamas",
    "voladizo_L_m",
    "voladizo_D_m",
    "voladizo_de",
    "Fsh_geometrico",
    "Fsh_directa",
    "Fsh_difusa",
    "sombra_de",
    "clima",
    "doble_ventana",
)


def orientacion_fachada(vector, norte):
    """Sectores del DA DB-HE/1, figura 8; norte horario desde +Y, como PARAMETROSARQ."""
    azimut = (math.degrees(math.atan2(vector[0], vector[1])) - norte) % 360
    limites = (
        (22.5, "N"),
        (60, "NE"),
        (111, "E"),
        (162, "SE"),
        (198, "S"),
        (249, "SO"),
        (300, "O"),
        (337.5, "NO"),
        (360, "N"),
    )
    return primero((nombre for limite, nombre in limites if azimut < limite), "el valor queda fuera de la tabla")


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
    try:
        piezas = openings.carpentry_parts(especificacion, normalizado, 0)
        if openings.DB.tiene(normalizado):
            # Con doble carpintería cuenta el vidrio de la exterior: es el que recibe el sol.
            piezas = openings.carpentry_parts(especificacion, openings.DB.segunda(normalizado), 0)
    except ValueError as error:
        # Una carpintería que no se puede formar no detiene la tabla de toda la envolvente.
        return {"orientacion": orientacion, "motivo": str(error)}
    centros = [
        (pieza["box"][2] + pieza["box"][3]) / 2 for pieza in piezas if pieza["role"] == "glass"
    ]
    if not centros:
        return {"orientacion": orientacion, "motivo": "No hay plano de acristalamiento modelado"}
    # En las correderas los vidrios ocupan planos distintos. Se toma el menos
    # protegido: nunca se concede a todo el hueco la sombra del más retranqueado.
    exterior = especificacion.hi if signo > 0 else especificacion.lo
    profundidad = min(max(0, (exterior - centro) * signo) for centro in centros)
    return {"orientacion": orientacion, "retranqueo": profundidad}


def preparar(dibujo):
    from .capas_envolvente import lados_para_capas
    from .exchange import read_model, read_spaces
    from .geom.bands import solve_records
    from .geom.junctions import walls_from_records

    muros, pilares, huecos, avisos = read_model(dibujo)
    if avisos:
        raise ValueError("Revise ARQVALIDAR antes del informe térmico: " + "; ".join(avisos))
    lados = lados_para_capas(solve_records(muros, pilares), read_spaces(dibujo), muros) if muros else {}
    return {
        "dibujo": dibujo,
        "voladizos": superficies_voladizo(dibujo),
        "muros": dict(muros),
        "especificaciones": {m.id: m for m in walls_from_records(muros)},
        "lados": lados,
        "huecos": huecos,
        "pilares": pilares,
    }


def superficies_voladizo(dibujo):
    """Forjados y cubiertas que pueden volar sobre un hueco, para ``sombras.voladizo``."""
    from .architectural import metadata
    from .slabs import read as leer_forjado

    salida = []
    niveles = None
    for entidad in entidades_de_orden(dibujo):
        datos = metadata(entidad) or {}
        try:
            if datos.get("kind") == "slab" and entidad.dxftype() == "HATCH":
                forjado = leer_forjado(entidad, vincular=False)
                salida.append({"id": forjado["id"], "nombre": forjado.get("name") or "Forjado",
                               "celdas": [([forjado["outer"], *forjado.get("holes", [])],
                                           lambda _p, z=forjado["base"]: z)]})
            elif datos.get("kind") == "roof":
                from . import cubiertas as C
                from .cubiertas_cad import leer
                from .levels import load

                modelo = leer(entidad)
                if niveles is None:
                    niveles = {n["id"]: float(n["elevation"]) for n in load(dibujo)["levels"]}
                celdas = C.celdas_cubierta(modelo, niveles.get(modelo["level_id"], 0.0), perforada=True)
                salida.append({"id": modelo["id"], "nombre": modelo.get("name") or "Cubierta",
                               "celdas": [([poligono], lambda p, plano=bajo: C.cota(plano, p))
                                          for poligono, bajo, _alto in celdas]})
        except ValueError:
            continue                    # ARQVALIDAR ya dice qué le pasa a ese elemento
    return salida


def voladizo_hueco(registro, muro, especificacion, lado, superficies):
    """{'id', 'nombre', 'vuelo', 'separacion'} del voladizo sobre el hueco, o None."""
    from . import openings
    from .sombras import voladizo

    if lado not in ("izquierda", "derecha") or especificacion.curved or not superficies:
        return None
    signo = 1 if lado == "izquierda" else -1
    cara = especificacion.hi if signo > 0 else especificacion.lo
    rec = openings.normalise(registro)
    fachada = {"origen": especificacion.point(0.0, cara), "t": especificacion.u,
               "n": (especificacion.n[0] * signo, especificacion.n[1] * signo),
               "s0": float(rec["offset"]), "s1": float(rec["offset"]) + float(rec["width"])}
    cota = float(muro.get("base", 0.0)) + float(rec["sill"]) + float(rec["height"])
    return voladizo(fachada, superficies, cota)


def contexto(registro, modelo, general):
    from .capas_envolvente import lado_exterior

    identificador = registro.get("wall_id")
    muro = modelo["muros"].get(identificador)
    if muro is None:
        return {"motivo": "Designe el muro para resolver la orientación y el retranqueo reales"}
    lado = lado_exterior(muro, modelo["lados"])
    especificacion = modelo["especificaciones"][identificador]
    geometria = geometria_hueco(registro, muro, especificacion, lado, general.get("norte", 0))
    if geometria.get("orientacion"):
        vuelo = voladizo_hueco(registro, muro, especificacion, lado, modelo.get("voladizos"))
        if vuelo:
            geometria["voladizo"] = vuelo
        sombra = sombra_geometrica(registro, muro, especificacion, lado, geometria, modelo, general)
        geometria.update(sombra)
    return geometria


def _escena(modelo):
    """Caras del modelo que pueden dar sombra, leídas una vez por informe."""
    if "_escena" not in modelo:
        from .exchange import build
        from .sombras_geom import escena

        modelo["_escena"] = escena(build(modelo["dibujo"])["elements"])
    return modelo["_escena"]


def hueco_en_su_vidrio(registro, muro, especificacion, lado, retranqueo):
    """``sombras_geom.Hueco`` en el plano del vidrio más exterior."""
    from . import openings
    from .sombras_geom import Hueco

    signo = 1 if lado == "izquierda" else -1
    cara = especificacion.hi if signo > 0 else especificacion.lo
    rec = openings.normalise(registro)
    n = (especificacion.n[0] * signo, especificacion.n[1] * signo)
    x, y = especificacion.point(float(rec["offset"]), cara)
    origen = (x - n[0] * retranqueo, y - n[1] * retranqueo, float(muro.get("base", 0.0)) + float(rec["sill"]))
    return Hueco(origen, especificacion.u, n, float(rec["width"]), float(rec["height"]))


def sombra_geometrica(registro, muro, especificacion, lado, geometria, modelo, general):
    """{'sombra': resultado de ``sombras_geom.factor`` y su perfil} o {'motivo_clima': por qué no}."""
    from .clima_referencia import clima
    from .sombras_geom import factor, perfil

    if modelo.get("dibujo") is None or geometria.get("retranqueo") is None:
        return {}
    try:
        datos = clima(general)
    except ValueError as error:
        return {"motivo_clima": str(error)}
    propios = {registro["id"], registro["id"] + "-doble"}
    grupos = [g for g in _escena(modelo) if g[0] not in propios]
    hueco = hueco_en_su_vidrio(registro, muro, especificacion, lado, geometria["retranqueo"])
    resultado = factor(hueco, grupos, datos, float(general.get("norte", 0.0) or 0.0))
    lejanos = [g for g in grupos if g[0] != registro.get("wall_id")]
    if registro.get("wall_id") in resultado["nombres"]:
        resultado["nombres"][registro["wall_id"]] = "Jambas y dintel"
    resultado.update(clima=datos["nombre"], perfil=perfil(hueco, lejanos))
    return {"sombra": resultado}


def _fila(registro, general, resultado, geometria=None):
    from .he_huecos import sombras_modelo

    geometria = geometria or {}
    sombras, causa = {}, ""
    if registro.get("type") in ("door", "window") and geometria:
        try:
            sombras, causa = sombras_modelo(registro, geometria)
        except ValueError:
            sombras, causa = {}, ""     # la comprobación del hueco ya dice qué dato falta
    transmitancia = resultado["transmitancia"]
    aire = resultado["aire"]
    solar = resultado["solar"]
    return {
        "tipo": registro.get("type", registro.get("kind")),
        "id": registro["id"],
        "nombre": registro.get("name") or registro.get("mark", ""),
        "zona_invierno": general.get("zona_cte"),
        "severidad_verano": general.get("severidad_verano"),
        "U_W_m2K": transmitancia["valor"],
        "U_lim_W_m2K": transmitancia["limite"],
        "estado_U": transmitancia["estado"],
        "clase_aire": aire["valor"],
        "clase_minima": aire["limite"],
        "estado_aire": aire["estado"],
        "g_efectivo": solar["valor"],
        "g_objetivo": solar["limite"],
        "Fsh": solar.get("Fsh"),
        "estado_solar": solar["estado"],
        "orientacion": geometria.get("orientacion"),
        "retranqueo_m": geometria.get("retranqueo"),
        "motivo_U": transmitancia["motivo"],
        "motivo_aire": aire["motivo"],
        "motivo_solar": solar["motivo"],
        "referencia": registro.get("he_referencia", ""),
        "alcance": resultado["alcance"],
        "Fsh_causa": causa,
        **{f"Fsh_{c}": sombras.get(c) for c in ("retranqueo", "voladizo", "lamas")},
        "voladizo_L_m": (geometria.get("voladizo") or {}).get("vuelo"),
        "voladizo_D_m": (geometria.get("voladizo") or {}).get("separacion"),
        "voladizo_de": (geometria.get("voladizo") or {}).get("nombre", ""),
        "Fsh_geometrico": (geometria.get("sombra") or {}).get("Fsh"),
        "Fsh_directa": (geometria.get("sombra") or {}).get("directa"),
        "Fsh_difusa": (geometria.get("sombra") or {}).get("difusa"),
        "sombra_de": _desglose(geometria.get("sombra")),
        "clima": (geometria.get("sombra") or {}).get("clima", geometria.get("motivo_clima", "")),
        "doble_ventana": "sí" if registro.get("doble") else "",
    }


def desglose_capas(sombra):
    """«Balcón 0,46; Aleta 0,87»: el Fsh que daría cada elemento solo."""
    if not sombra:
        return ""
    partes = sorted(sombra["por_elemento"].items(), key=lambda par: par[1])
    return "; ".join(f"{sombra['nombres'][g]} {v:.2f}".replace(".", ",") for g, v in partes)

# Alias interno conservado para los módulos que aún usan este nombre.
_desglose = desglose_capas


def _opaco(registro, general, biblioteca):
    from . import higrotermia
    from .wall_categories import category

    categoria = category(registro) if registro["kind"] == "wall" else "cubierta"
    elemento = (
        categoria if categoria in ("cubierta", "medianera")
        else higrotermia.ELEMENTO_POR_CATEGORIA.get(categoria)
    )
    no_aplica = {
        "estado": "NO APLICA",
        "valor": None,
        "limite": None,
        "motivo": "Criterio de huecos",
    }
    transmitancia = {"estado": "PENDIENTE", "valor": None, "limite": None, "motivo": ""}
    resultado = {
        "transmitancia": transmitancia,
        "aire": dict(no_aplica),
        "solar": dict(no_aplica),
        "alcance": "U del elemento; no certifica K, condensaciones ni el DB-HE completo",
    }
    if elemento is None:
        transmitancia.update(
            estado="NO APLICA", motivo="Categoría fuera de la comprobación de U de opacos"
        )
        return resultado
    if general.get("zona_cte") not in higrotermia.ZONAS:
        transmitancia["motivo"] = "Zona de invierno no fijada o no válida"
        return resultado
    transmitancia["limite"] = higrotermia.u_lim(elemento, general["zona_cte"])
    if biblioteca is None:
        transmitancia["motivo"] = "Biblioteca térmica no instalada"
        return resultado
    capas = registro.get("layers") or []
    if not capas:
        transmitancia["motivo"] = "No hay composición por capas"
        return resultado
    if registro["kind"] == "roof":
        capas = [(capa["thickness"], capa["material"]) for capa in capas]
    from .biblioteca_termica import resolver_capas

    capas, motivo = resolver_capas(biblioteca, capas)
    if motivo:
        transmitancia["motivo"] = motivo[0].upper() + motivo[1:]
        return resultado
    # Se reutiliza la misma U que en los tipos de muro; el orden de capas no
    # autoriza aquí a dar por comprobadas las condensaciones.
    calculo = higrotermia.comprobar(
        biblioteca, [(m, e) for e, m in capas], elemento=elemento, zona=general["zona_cte"]
    )
    transmitancia.update(valor=calculo["U"], estado="CUMPLE" if calculo["cumple_U"] else "INCUMPLE")
    if elemento == "medianera" and not calculo["cumple_U"]:
        # El modelo no sabe si al otro lado hay un edificio habitable.
        transmitancia.update(estado="REVISAR", motivo="Supera el límite de medianerías de la envolvente "
                             "térmica (tabla 3.1.1.a); confirme si esta lo es")
    return resultado


def filas(dibujo):
    from . import he_huecos
    from .architectural import metadata
    from .biblioteca_termica import cargar
    from .cubiertas_cad import leer
    from .parameters_arq import general_options
    from .unidades_exportacion import exigir_metros

    # U = 1/(Rsi + Σ e/λ + Rse) exige espesores en metros: en mm daría U≈0 y «CUMPLE».
    exigir_metros(dibujo, "BIBLIOTECAHE envolvente")
    general = general_options(dibujo)
    modelo = preparar(dibujo)
    biblioteca = cargar()
    resultado = []
    for registro in modelo["muros"].values():
        resultado.append(_fila(registro, general, _opaco(registro, general, biblioteca)))
    for registro in modelo["huecos"]:
        geometria = contexto(registro, modelo, general)
        comprobacion = he_huecos.comprobar(registro, general, geometria=geometria)
        resultado.append(_fila(registro, general, comprobacion, geometria))
    for entidad in entidades_de_orden(dibujo):
        if (metadata(entidad) or {}).get("kind") == "roof":
            registro = leer(entidad)
            resultado.append(_fila(registro, general, _opaco(registro, general, biblioteca)))
            from .cubiertas_huecos import energia, nombre

            for parte in energia(registro):
                pieza = parte["pieza"]
                ventana = {"id": pieza["id"], "type": "window", "name": nombre(pieza), "he_envolvente": "si",
                           "he_uh": pieza["u_value"], "he_clase_aire": pieza["air_class"]}
                resultado.append(_fila(ventana, general, he_huecos.comprobar(
                    ventana, general, geometria={"motivo": "Hueco de la cubierta: calcule su ganancia solar aparte"})))
    return resultado


def escribir_csv(dibujo, ruta):
    from .escritura import abrir_atomico

    ruta = Path(ruta)
    if ruta.suffix.lower() != ".csv":
        raise ValueError("La ruta de la envolvente debe terminar en .csv")
    datos = filas(dibujo)
    with abrir_atomico(ruta) as fichero:
        escritor = csv.DictWriter(fichero, fieldnames=COLUMNAS, delimiter=";", lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(datos)
    return ruta


def perfiles(dibujo):
    """Filas del perfil de obstrucción de cada hueco: lo que tapa el horizonte desde su centro.

    Cuentan los obstáculos y el resto del edificio; no el muro del propio hueco, cuyas
    jambas y dintel van como retranqueo en esos programas."""
    from .parameters_arq import general_options
    from .sombras_geom import perfil

    general = general_options(dibujo)
    norte = float(general.get("norte", 0.0) or 0.0)
    modelo = preparar(dibujo)
    salida = []
    for registro in modelo["huecos"]:
        muro = modelo["muros"].get(registro.get("wall_id"))
        if muro is None:
            continue
        from .capas_envolvente import lado_exterior

        lado = lado_exterior(muro, modelo["lados"])
        especificacion = modelo["especificaciones"][registro["wall_id"]]
        geometria = geometria_hueco(registro, muro, especificacion, lado, norte)
        if not geometria.get("orientacion") or geometria.get("retranqueo") is None:
            continue                               # sin vidrio no hay perfil que dar
        hueco = hueco_en_su_vidrio(registro, muro, especificacion, lado, geometria["retranqueo"])
        fachada = math.degrees(math.atan2(hueco.n[0], hueco.n[1])) - norte
        lejanos = [g for g in _escena(modelo) if g[0] not in (registro["id"], registro.get("wall_id"))]
        for relativo, elevacion in perfil(hueco, lejanos):
            norte_ = (fachada + relativo) % 360.0
            sur = norte_ - 180.0                       # 0 al sur, negativo hacia el este, como el .MET
            salida.append({"id": registro["id"], "nombre": registro.get("name") or registro.get("mark", ""),
                           "orientacion": geometria["orientacion"], "azimut_relativo": f"{relativo:.1f}",
                           "azimut_desde_norte": f"{norte_:.1f}", "azimut_desde_sur": f"{sur:.1f}",
                           "elevacion": f"{elevacion:.1f}"})
    return salida


def escribir_perfiles(dibujo, ruta):
    from .escritura import abrir_atomico

    ruta = Path(ruta)
    if ruta.suffix.lower() != ".csv":
        raise ValueError("La ruta de los perfiles debe terminar en .csv")
    datos = perfiles(dibujo)
    columnas = ("id", "nombre", "orientacion", "azimut_relativo", "azimut_desde_norte", "azimut_desde_sur", "elevacion")
    with abrir_atomico(ruta) as fichero:
        escritor = csv.DictWriter(fichero, fieldnames=columnas, delimiter=";", lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(datos)
    return ruta
