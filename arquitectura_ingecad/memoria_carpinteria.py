# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: mide las carpinterías con openings y asigna marcas estables por igualdad física.
from copy import deepcopy
import math
import re

from . import openings
from .geom.soldadura import TOLERANCIA

PREFIJOS = {"door": "P", "window": "V", "gap": "H"}      # A: armarios; T: ventanas de tejado


def iguales(primera, segunda, tolerancia=TOLERANCIA):
    """La tolerancia compara medidas; nunca se redondean claves geométricas."""
    if isinstance(primera, dict) and isinstance(segunda, dict):
        return primera.keys() == segunda.keys() and all(
            iguales(primera[clave], segunda[clave], tolerancia) for clave in primera
        )
    if isinstance(primera, (list, tuple)) and isinstance(segunda, (list, tuple)):
        return len(primera) == len(segunda) and all(
            iguales(a, b, tolerancia) for a, b in zip(primera, segunda)
        )
    if isinstance(primera, bool) or isinstance(segunda, bool):
        return primera == segunda
    if isinstance(primera, (int, float)) and isinstance(segunda, (int, float)):
        return (
            math.isfinite(primera)
            and math.isfinite(segunda)
            and abs(primera - segunda) <= tolerancia
        )
    return primera == segunda


def prefijo(registro):
    return "A" if registro.get("cabinet") else PREFIJOS[registro["type"]]


def validar_marca(marca, letra):
    marca = str(marca).strip().upper()
    if marca and not re.fullmatch(letra + r"[1-9][0-9]*", marca):
        raise ValueError(f"La marca debe ser {letra} y un número entero positivo")
    return marca


def medir(muro, registro):
    """Medidas y plantillas del mismo generador utilizado por las piezas 3D."""
    registro = openings.normalise(registro)
    try:
        partes = openings.carpentry_parts(muro, registro, 0.0)
    except ValueError as error:
        identificador = registro.get("mark") or registro.get("id") or "sin identificar"
        raise ValueError(f"Carpintería {identificador}: no se puede formar su memoria; {error}") from error
    plantillas = [deepcopy(parte.get("unrolled", parte)) for parte in partes]
    plano, trasladado = openings.proxy(muro, registro)
    fondo_inicial, fondo_final = openings.frame_band(plano, trasladado)
    ancho = openings.measure_of(muro, registro["width"], registro, registro["side"])
    if registro.get("curve_mode") != "curva":
        inicio, final, _, _, base, coronacion = openings.filling_box(muro, registro, 0.0)
        ancho = final - inicio
    else:
        base = float(registro["sill"])
        coronacion = base + float(registro["height"])
    limites_hojas = {}
    for parte in plantillas:
        if parte["role"] != "leaf":
            continue
        if "box" in parte:
            inicio, final = parte["box"][:2]
        else:
            contorno = parte["prism"][0]
            inicio = min(p[0] for p in contorno)
            final = max(p[0] for p in contorno)
        anterior = limites_hojas.get(parte["name"], (inicio, final))
        limites_hojas[parte["name"]] = (min(inicio, anterior[0]), max(final, anterior[1]))
    factor = ancho / float(registro["width"]) if registro.get("curve_mode") == "curva" else 1.0
    return {
        "origen_s": float(trasladado["offset"]),
        "factor_s": factor,
        "ancho": ancho,
        "alto": coronacion - base,
        "hojas": [(final - inicio) * factor for inicio, final in limites_hojas.values()],
        "limites_hojas": [
            [
                (inicio - float(trasladado["offset"])) * factor,
                (final - float(trasladado["offset"])) * factor,
            ]
            for inicio, final in limites_hojas.values()
        ],
        "antepecho": base,
        "fondo_cerco": 0.0 if registro["type"] == "gap" else fondo_final - fondo_inicial,
        "plantillas": plantillas,
        "registro": registro,
    }


def altura_manillas(medidas):
    """Altura manillas; comparte la implementación usada por las órdenes."""
    registro = medidas["registro"]
    try:
        piezas = [pieza for pieza in medidas["plantillas"] if pieza["role"] == "handle"]
        cajas = [pieza["box"] for pieza in piezas]
        if not cajas:
            raise ValueError("Faltan las piezas de manilla de una carpintería móvil")
        alturas = []
        for pieza, caja in zip(piezas, cajas):
            if not isinstance(caja, (list, tuple)) or len(caja) != 6:
                raise ValueError("La caja de una manilla debe tener seis coordenadas")
            caja = tuple(float(valor) for valor in caja)
            if (not all(math.isfinite(valor) for valor in caja)
                    or any(caja[fin] <= caja[inicio] for inicio, fin in ((0, 1), (2, 3), (4, 5)))):
                raise ValueError("La geometría de una manilla no es finita o tiene tamaño nulo")
            eje = pieza.get('axis3')
            if eje and pieza.get('hardware_kind') != 'tirador':
                # Altura de accionamiento: el pivote, no el centro de la caja
                # de una palanca vertical que se prolonga 12 cm hacia abajo.
                altura_eje = float(eje[-1][2])
                if not math.isfinite(altura_eje) or not caja[4] <= altura_eje <= caja[5]:
                    raise ValueError('El eje de la manilla queda fuera de su geometría')
                alturas.append(altura_eje)
            else:
                alturas.append((caja[4] + caja[5]) / 2)
        altura = (min(alturas) + max(alturas)) / 2
        if not math.isfinite(altura):
            raise ValueError("La altura de las manillas no es finita")
    except (ValueError, TypeError, KeyError, IndexError, ArithmeticError) as error:
        identificador = registro.get("id") or registro.get("mark") or "sin identificador BIM"
        # Una definición incompleta no debe recibir una altura inventada ni una marca guardada.
        raise ValueError(
            f"Carpintería {identificador}: no se puede formar su memoria; {error}"
        ) from error
    return altura

# Alias interno conservado para los módulos que aún usan este nombre.
_altura_manillas = altura_manillas


def definir(muro, registro):
    medidas = medir(muro, registro)
    registro = medidas["registro"]
    campos = (
        "type",
        "type_name",
        "material",
        "leaves",
        "leaf",
        "leaf2",
        "operation",
        "frame_width",
        "leaf_thickness",
        "sill_kind",
        "curve_mode",
    )
    definicion = {clave: registro.get(clave, "") for clave in campos}
    if registro.get('_cabinet_front'):
        definicion['maletero'] = bool(registro.get('maletero', False))
        if definicion['maletero']:
            definicion['altura_division'] = registro['altura_division']
    definicion.update(
        {
            "prefijo": prefijo(registro),
            "ancho": medidas["ancho"],
            "alto": medidas["alto"],
            "antepecho": medidas["antepecho"],
            "fondo_cerco": medidas["fondo_cerco"],
            "hojas_reales": medidas["hojas"],
            "materiales": {
                papel: openings.part_material(registro, papel)
                for papel in ("frame", "leaf", "glass", "sill")
            },
        }
    )
    if registro.get('tapajuntas_ancho', 0):
        for clave in ('tapajuntas_ancho', 'tapajuntas_espesor', 'tapajuntas_caras', 'tapajuntas_umbral'):
            definicion[clave] = registro[clave]
        plano, trasladado = openings.proxy(muro, registro)
        caras = openings.caras_tapajuntas(plano, trasladado)
        definicion["tapajuntas_caras"] = "ambas" if len(caras) == 2 else caras[0]
    fijos = openings.FJ.definicion(registro)
    if fijos:
        definicion["fijos"] = fijos
        definicion["materiales"]["glass"] = definicion["materiales"]["glass"] or openings.FJ.VIDRIO
    doble = openings.DB.definicion(registro)
    if doble:
        definicion["doble"] = doble
    sombras = openings.SF.definicion(registro)
    if sombras:
        definicion["sombras"] = sombras
    proteccion = openings.PT.definicion(registro)
    if proteccion:
        definicion["proteccion"] = proteccion
    if registro["leaves"] == 2:
        definicion["main_leaf"] = registro["main_leaf"]
    if registro["type"] != "gap" and registro["operation"] != "FIXED":
        if registro['type'] == 'window':
            # La posición de la palanca distingue un herraje cerrado de uno abierto.
            definicion['manilla_vertical'] = abs(float(registro['angle'])) <= 1e-9
        definicion["handle_height"] = _altura_manillas(medidas)
        definicion["handles_mode"] = (
            registro["handles_mode"] if registro["type"] == "door"
            and registro["operation"] == "SWINGING" and registro["leaves"] == 2 else "activa"
        )
        definicion["handles"] = (
            registro["handles"] if registro["type"] == "window"
            and registro["operation"] != "SLIDING" else 1
        )
        definicion["materiales"]["handle"] = openings.part_material(registro, "handle")
    if registro["curve_mode"] == "curva":
        # Dos arcos de igual desarrollo y distinto radio no son la misma pieza.
        definicion["radio"] = muro.r
        definicion["referencia_ancho"] = registro["width_reference"]
    return definicion


def unidades(muro, registro):
    """Un armario aporta frentes reales; su cuerpo no se cuenta como una puerta."""
    if registro.get("cabinet"):
        from .cabinets import fronts

        for indice, frente in enumerate(fronts(muro, openings.normalise(registro))):
            yield {
                "origen": registro["id"],
                "indice": indice,
                "prefijo": "A",
                "definicion": {**definir(muro, frente), "prefijo": "A"},
                "medidas": medir(muro, frente),
                "registro": frente,
                "marca_solicitada": registro.get("mark", ""),
                "solicitud_manual": registro.get("mark_manual", False),
            }
    else:
        yield {
            "origen": registro["id"],
            "indice": 0,
            "prefijo": prefijo(registro),
            "definicion": definir(muro, registro),
            "medidas": medir(muro, registro),
            "registro": openings.normalise(registro),
            "marca_solicitada": registro.get("mark", ""),
            "solicitud_manual": registro.get("mark_manual", False),
        }


def coincide_tipo_anterior(anterior, actual):
    actual = deepcopy(actual)
    for campo, defecto in (("handles_mode", "activa"), ("handles", 1), ("maletero", False)):
        if campo not in anterior and campo in actual:
            if actual[campo] != defecto:
                return False
            actual.pop(campo)
    # En v1.47 no se distinguía la hoja activa: la primera de las nuevas
    # agrupaciones conserva la marca, y las demás reciben números nuevos.
    if "main_leaf" not in anterior and "main_leaf" in actual:
        actual = {clave: valor for clave, valor in actual.items() if clave != "main_leaf"}
    if "handle_height" not in anterior and "handle_height" in actual:
        inferior = actual["antepecho"] + 0.005
        superior = actual["antepecho"] + actual["alto"] - actual["frame_width"]
        automatica = (1.05 if inferior < 1.05 < superior else (inferior + superior) / 2)
        if actual["type"] == "window":
            automatica = actual["antepecho"] + actual["alto"] / 2
        if not iguales(actual["handle_height"], automatica):
            return False
        actual.pop("handle_height")
    if "handle" not in anterior["materiales"] and "handle" in actual["materiales"]:
        if actual["materiales"]["handle"] != "Acero":
            return False
        actual["materiales"].pop("handle")
    return iguales(anterior, actual)


def asignar_marcas(piezas, catalogo=None):
    """Devuelve grupos y catálogo sin modificar la entrada ni reutilizar marcas retiradas."""
    catalogo = deepcopy(catalogo or {"version": 1, "tipos": [], "siguientes": {}})
    anteriores = catalogo["tipos"]
    siguientes = {letra: int(catalogo.get("siguientes", {}).get(letra, 1)) for letra in "PVHAT"}
    for tipo in anteriores:
        letra = tipo["definicion"]["prefijo"]
        marca = validar_marca(tipo["marca"], letra)
        siguientes[letra] = max(siguientes[letra], int(marca[1:]) + 1)
    grupos = []
    for pieza in sorted(piezas, key=lambda p: (p["origen"], p["indice"])):
        candidato = next(
            (
                grupo
                for grupo in grupos
                if all(
                    iguales(miembro["definicion"], pieza["definicion"])
                    for miembro in grupo["piezas"]
                )
            ),
            None,
        )
        if candidato is None:
            candidato = {"definicion": deepcopy(pieza["definicion"]), "piezas": []}
            grupos.append(candidato)
        candidato["piezas"].append(pieza)
    usadas = set()
    for grupo in grupos:
        solicitudes = {
            validar_marca(p["marca_solicitada"], p["prefijo"])
            for p in grupo["piezas"]
            if p.get("solicitud_manual") and p.get("marca_solicitada")
        }
        if len(solicitudes) > 1:
            raise ValueError("Hay marcas manuales distintas para piezas iguales")
        if solicitudes:
            marca = solicitudes.pop()
            antiguo = next((t for t in anteriores if t["marca"] == marca), None)
            if marca in usadas or (
                antiguo is not None and not coincide_tipo_anterior(antiguo["definicion"], grupo["definicion"])
            ):
                raise ValueError("La marca solicitada ya identifica otra pieza")
            grupo["marca"] = marca
            usadas.add(marca)
            letra = marca[0]
            siguientes[letra] = max(siguientes[letra], int(marca[1:]) + 1)
    for grupo in grupos:
        if "marca" in grupo:
            continue
        anterior = next(
            (
                tipo
                for tipo in anteriores
                if tipo["marca"] not in usadas
                and all(
                    coincide_tipo_anterior(tipo["definicion"], pieza["definicion"]) for pieza in grupo["piezas"]
                )
            ),
            None,
        )
        if anterior is not None:
            grupo["marca"] = anterior["marca"]
            usadas.add(grupo["marca"])
    for grupo in grupos:
        if "marca" not in grupo:
            letra = grupo["definicion"]["prefijo"]
            grupo["marca"] = letra + str(siguientes[letra])
            siguientes[letra] += 1
        grupo["piezas"] = deepcopy(grupo["piezas"])
    tipos = [{"marca": g["marca"], "definicion": deepcopy(g["definicion"])} for g in grupos]
    return grupos, {"version": 1, "tipos": tipos, "siguientes": siguientes}


def renombrar(catalogo, marca, nueva):
    catalogo = deepcopy(catalogo)
    tipo = next((tipo for tipo in catalogo["tipos"] if tipo["marca"] == marca), None)
    if tipo is None:
        raise ValueError("Marca inexistente en el catálogo de carpinterías")
    nueva = validar_marca(nueva, tipo["definicion"]["prefijo"])
    if not nueva:
        raise ValueError("Una marca asignada no puede quedar vacía")
    if any(t["marca"] == nueva and t is not tipo for t in catalogo["tipos"]):
        raise ValueError("Esa marca ya identifica otra pieza")
    tipo["marca"] = nueva
    letra = nueva[0]
    catalogo["siguientes"][letra] = max(catalogo["siguientes"].get(letra, 1), int(nueva[1:]) + 1)
    return catalogo
