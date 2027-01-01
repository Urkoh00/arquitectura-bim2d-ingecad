# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: mide el modelo por grupos de elementos iguales y los reparte en partidas para el BC3.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Mediciones del modelo, sin interfaz.

Las cantidades salen del contrato ``.arqbim`` (``exchange.build``), el mismo que
llega a IngeTrazo y al IFC; los acabados, de los recintos. Cada **grupo** reúne
los elementos de un mismo tipo y sabe medirse en varias unidades. A un grupo se
le asignan una o varias partidas de la base; sin ninguna, sale con un código
propio. Lo que no se sabe medir sale por unidades: nada se queda fuera.
"""
from __future__ import annotations

import hashlib
from .indice_orden import con_indice
import json
import math
import os
import re
from collections import namedtuple
from pathlib import Path

from .bc3 import Capitulo, Linea, Partida, total, unidad

DEFECTOS = {"descuento": 0.0, "asignaciones": {}}
CAMPOS_PARTIDA = ("codigo", "unidad", "resumen", "capitulo", "titulo", "factor", "huecos")
SIN_DESCONTAR = 1e6                                  # m²: no se descuenta ningún hueco
CAPITULOS = {"DEM": "Demoliciones", "EST": "Estructura", "CUB": "Cubiertas", "MUR": "Fachadas y particiones",
             "REV": "Revestimientos", "CAR": "Carpintería", "SAN": "Saneamiento y pluviales", "APA": "Aparatos sanitarios",
             "ELE": "Elevación", "EQU": "Equipamiento", "OTR": "Otros elementos"}
CATEGORIAS = {"fachada": "Muro de fachada", "medianera": "Muro de medianera", "sotano": "Muro de sótano", "particion": "Partición",
              "carga": "Muro de carga interior", "defensa": "Barandilla"}
BUSCAR = {"muro": "fábrica", "pilar": "pilar", "forjado": "forjado", "cubierta": "cubierta", "bajante": "bajante pvc",
          "suelo": "solado", "techo": "techo", "pared": "revestimiento", "rodapie": "rodapié", "escalera": "peldaño"}
ZONAS = (("humeda", "zonas húmedas", {"baño", "cocina", "lavadero"}), ("garaje", "garajes y trasteros", {"garaje", "trastero"}))
#: un elemento medido: {unidad: (largo, ancho, alto)}; ``huecos``: [(comentario, guid, m², {unidad: medidas})] que se pueden descontar
Medida = namedtuple("Medida", "comentario guid uds medidas huecos", defaults=((),))


class Grupo:
    """Elementos que se presupuestan juntos."""

    def __init__(self, clave, capitulo, resumen, unidad_):
        self.clave, self.capitulo, self.resumen, self.unidad, self.medidas = clave, capitulo, resumen, unidad_, []

    @property
    def unidades(self):
        comunes = set.intersection(*(set(m.medidas) for m in self.medidas))
        return (self.unidad, *(u for u in ("m2", "m3", "m", "ud", "kg") if u in comunes and u != self.unidad))

    @property
    def codigo(self):
        """Código propio, estable mientras el tipo no cambie."""
        return self.capitulo + hashlib.sha256(self.clave.encode()).hexdigest()[:8].upper()

    @property
    def busqueda(self):
        """Palabras con las que empezar a buscar su partida en la base."""
        inicio = self.clave.removeprefix("demoler|").split("|")[0]
        return BUSCAR.get(inicio) or self.resumen.removeprefix("Demolición: ").split(" de ")[0].lower()

    def lineas(self, unidad_=None, factor=1.0, descuento=0.0):
        """Líneas de medición; se descuentan los huecos de más de ``descuento`` m²."""
        unidad_, salida = unidad_ or self.unidad, []
        for m in self.medidas:
            salida.append(Linea(m.comentario, m.guid, m.uds * factor, *m.medidas[unidad_]))
            salida += [Linea(c, g, -factor, *medidas[unidad_]) for c, g, area, medidas in m.huecos
                       if unidad_ in medidas and area > descuento + 1e-9]
        return salida

    def cantidad(self, unidad_=None, factor=1.0, descuento=0.0):
        return total(self.lineas(unidad_, factor, descuento))


def criterio_huecos(texto):
    """m² a partir de los que el texto de la partida descuenta los huecos; None si no lo dice."""
    from .planta_recintos import llano

    limpio = " ".join(llano(texto).split())
    numero = r"(\d+(?:[.,]\d+)?) ?m[2²]"
    caso = re.search(r"(?:sin|no) (?:deduc|dedud|descont)\w*(?: de)?(?: los)? huecos(?:[^.;]{0,30}menores[^.;\d]{0,20}" + numero + ")?", limpio)
    if caso:
        return float(caso[1].replace(",", ".")) if caso[1] else SIN_DESCONTAR
    caso = re.search(r"(?:deduc|descont)\w*(?:(?: los)? huecos| superiores a| mayores de)(?:[^.;\d]{0,40}" + numero + ")?", limpio)
    if caso:
        return float(caso[1].replace(",", ".")) if caso[1] else 0.0
    if "cinta corrida" in limpio and "%" not in limpio[limpio.index("cinta corrida"):][:60]:
        return SIN_DESCONTAR
    return None


def descuento_de(partida_, general):
    """m² que rigen una partida: los suyos o, si no los dice, los generales."""
    return general if partida_["huecos"] is None else partida_["huecos"]


def _cm(valor):
    return f"{valor:.2f}".replace(".", ",")


def config(general):
    guardado = general.get("mediciones") or {}
    return {"descuento": guardado.get("descuento", 0.0),
            "asignaciones": {k: [dict(p) for p in v] for k, v in (guardado.get("asignaciones") or {}).items()}}


def validar(datos):
    """Los datos guardados si son válidos; ValueError con lo que no lo es."""
    if not isinstance(datos, dict) or set(datos) - set(DEFECTOS):
        raise ValueError("general.mediciones: datos no reconocidos")
    descuento = datos.get("descuento", 0.0)
    if isinstance(descuento, bool) or not isinstance(descuento, (int, float)) or not 0 <= descuento <= 100:
        raise ValueError("general.mediciones.descuento: m² entre 0 y 100")
    asignaciones = datos.get("asignaciones", {})
    if not isinstance(asignaciones, dict):
        raise ValueError("general.mediciones.asignaciones: diccionario")
    for clave, partidas in asignaciones.items():
        if not isinstance(clave, str) or not isinstance(partidas, list):
            raise ValueError("general.mediciones.asignaciones: lista de partidas por grupo")
        for p in partidas:
            if (not isinstance(p, dict) or set(p) != set(CAMPOS_PARTIDA) or not p["codigo"] or unidad(p["unidad"]) is None
                    or not all(isinstance(p[c], str) for c in CAMPOS_PARTIDA[:5])):
                raise ValueError(f"general.mediciones: partida no válida en «{clave}»")
            f = p["factor"]
            if isinstance(f, bool) or not isinstance(f, (int, float)) or not math.isfinite(f) or f <= 0:
                raise ValueError(f"general.mediciones: el factor de {p['codigo']} debe ser positivo")
            h = p["huecos"]
            if h is not None and (isinstance(h, bool) or not isinstance(h, (int, float)) or not 0 <= h <= SIN_DESCONTAR):
                raise ValueError(f"general.mediciones: los huecos de {p['codigo']} no son válidos")
        if len({p["codigo"] for p in partidas}) != len(partidas):
            raise ValueError(f"general.mediciones: partida repetida en «{clave}»")
    return datos


# --- base de referencia del usuario: vale para todos sus proyectos --------------------


def ruta_config():
    from .tipologias import ruta_biblioteca

    propia = os.environ.get("ARQ_CONFIG_MEDICIONES")
    return Path(propia) if propia else ruta_biblioteca().with_name("mediciones.json")


def ruta_base():
    """Ruta de la base elegida, o ''."""
    from .lectura_acotada import MAXIMO_PREFERENCIAS, leer_json

    try:
        dato = leer_json(ruta_config(), MAXIMO_PREFERENCIAS)
    except (OSError, ValueError):
        return ""
    elegida = dato.get('base') if isinstance(dato, dict) else None
    return elegida if isinstance(elegida, str) else ''


_leidas = {}


def abrir_base(ruta=None):
    """La base BC3 elegida (o ``ruta``), leída una vez por fichero y fecha; ValueError si no se puede."""
    from .bc3 import leer

    ruta = str(ruta or ruta_base())
    if not ruta:
        raise ValueError("Elija primero su base de precios BC3")
    try:
        marca = (ruta, Path(ruta).stat().st_mtime_ns)
    except OSError as error:
        raise ValueError(f"No se puede abrir la base «{ruta}»") from error
    if marca not in _leidas:
        nueva = leer(ruta)
        _leidas.clear()
        _leidas[marca] = nueva
    return _leidas[marca]


def elegir_base(ruta):
    """Comprueba la base y la deja como referencia. La devuelve."""
    from .escritura import abrir_atomico

    base, destino = abrir_base(ruta), ruta_config()
    destino.parent.mkdir(parents=True, exist_ok=True)
    with abrir_atomico(destino, modo_json=True) as fichero:
        json.dump({"base": str(Path(ruta).resolve())}, fichero, ensure_ascii=False)
    return base


def partida(base, codigo, factor=1.0, huecos=None):
    """Datos que se guardan de una partida de la base. Sin ``huecos``, rige lo que diga su texto."""
    codigo = codigo.strip().rstrip("#")
    concepto = base.conceptos.get(codigo)
    if concepto is None or codigo not in base.partidas:
        raise ValueError(f"«{codigo}» no es una partida de la base")
    if unidad(concepto.unidad) is None:
        raise ValueError(f"{codigo} se mide en «{concepto.unidad}»: el modelo no tiene esa medida")
    capitulo = base.partidas[codigo]
    return {"codigo": codigo, "unidad": concepto.unidad, "resumen": concepto.resumen, "capitulo": capitulo,
            "titulo": base.conceptos[capitulo].resumen if capitulo in base.conceptos else "", "factor": float(factor),
            "huecos": criterio_huecos(base.textos.get(codigo, "")) if huecos is None else float(huecos)}


def asignar(valores, grupo, nueva):
    """Copia de PARAMETROSARQ con la partida añadida al grupo, o con su factor cambiado."""
    if unidad(nueva["unidad"]) not in grupo.unidades:
        raise ValueError(f"{nueva['codigo']} se mide en {nueva['unidad']} y «{grupo.resumen}», en {', '.join(grupo.unidades)}")
    datos = config(valores["general"])
    partidas = [p for p in datos["asignaciones"].get(grupo.clave, []) if p["codigo"] != nueva["codigo"]]
    datos["asignaciones"][grupo.clave] = [*partidas, nueva]
    return con(valores, datos)


def quitar(valores, clave, codigo=None):
    """Copia sin esa partida del grupo, o sin ninguna."""
    datos = config(valores["general"])
    quedan = [p for p in datos["asignaciones"].pop(clave, []) if codigo is not None and p["codigo"] != codigo]
    if quedan:
        datos["asignaciones"][clave] = quedan
    return con(valores, datos)


def con(valores, datos):
    from copy import deepcopy

    salida = deepcopy(valores)
    salida["general"]["mediciones"] = validar(datos)
    return salida


# --- medición ---------------------------------------------------------------------------


@con_indice
def medir(dibujo, *, contrato=None):
    """([Grupo], [avisos]) del dibujo. Lo existente de una reforma no se mide; lo que se derriba va aparte."""
    from .exchange import build

    contrato = build(dibujo) if contrato is None else contrato
    grupos = {}

    def grupo(clave, capitulo, resumen, unidad_, demoler=False):
        if demoler:
            clave, capitulo, resumen = "demoler|" + clave, "DEM", "Demolición: " + resumen
        return grupos.setdefault(clave, Grupo(clave, capitulo, resumen, unidad_))

    nichos = {el.get("fills") for el in contrato["elements"] if el["params"].get("cabinet_mode") == "nicho"}
    avisos = []
    plantas = sorted(((float(n["elevation"]), n["name"]) for n in contrato.get("levels") or ()), key=lambda n: n[0])
    for el in contrato["elements"]:
        estado = el.get("status")
        if estado == "EXISTING" or el["ifc_class"] == "IfcSpace" or "cabinet_id" in el["params"]:
            continue                                  # el cuerpo de un armario se cuenta con su frente
        if el["params"].get("shading_kind") == "obstaculo":
            continue                                  # un edificio vecino no se construye
        clave, capitulo, resumen, unidad_, medidas, huecos, uds = _elemento(el, nichos)
        nombre = el["name"] if el["name"].endswith(el.get("level") or "") else f"{el['name']}, {el.get('level') or 'sin planta'}"
        if el["ifc_class"] in COMPROBAR_PLANTA:
            cota = el["params"].get("base")
            if el["ifc_class"] == "IfcSlab" and isinstance(cota, (int, float)):
                cota += float(el["params"].get("thickness") or 0.0)     # un forjado pertenece a la planta que sustenta
            _comprobar_planta(plantas, el["name"], el.get("level"), cota, avisos)
        grupo(clave, capitulo, resumen, unidad_, estado == "DEMOLISH").medidas.append(
            Medida(nombre, el["guid"], uds, medidas, huecos))
    _acabados(dibujo, grupo, plantas, avisos)
    orden = list(CAPITULOS)
    return (sorted(grupos.values(), key=lambda g: (orden.index(g.capitulo), g.resumen, g.clave)),
            list(contrato["issues"]) + avisos)


#: clases cuya planta va en el comentario del BC3 y se contrasta con su cota (los huecos ya la toman de su cota)
COMPROBAR_PLANTA = ("IfcWall", "IfcColumn", "IfcSlab")
#: margen de cota para decidir la planta (m)
TOLERANCIA_PLANTA = 0.05


def planta_por_cota(plantas, cota):
    """Nombre de la planta del catálogo [(elevación, nombre)] en la que cae una cota, o None."""
    debajo = [nombre for elevacion, nombre in plantas if elevacion <= cota + TOLERANCIA_PLANTA]
    return debajo[-1] if debajo else None


def _comprobar_planta(plantas, nombre, planta, cota, avisos):
    """Aviso si el elemento está asignado a una planta y su cota cae en otra: el BC3 lo mediría en la suya."""
    if not plantas or not isinstance(cota, (int, float)) or not planta:
        return
    real = planta_por_cota(plantas, float(cota))
    if real is not None and real != planta:
        aviso = (f"{nombre}: está asignado a «{planta}», pero su cota ({cota:.2f} m) cae en «{real}». "
                 "Las mediciones por plantas lo cuentan en la suya; corríjalo con NIVELASIGNAR si no es lo que quiere.")
        if aviso not in avisos:
            avisos.append(aviso)


def _superficie(area, espesor=None):
    medidas = {"m2": (area, None, None), "ud": (None, None, None)}
    if espesor:
        medidas["m3"] = (area, espesor, None)
    return medidas


def _elemento(el, nichos=()):
    """(clave, capítulo, resumen, unidad, medidas, huecos, uds) de un elemento del contrato."""
    clase, q, p = el["ifc_class"], el.get("quantities") or {}, el["params"]
    tipo, material = el.get("type_name") or "", el.get("material") or ""
    material = "" if material == "Sin definir" else material
    sola = {"ud": (None, None, None)}
    papel = p.get("role")
    if p.get("railing_of"):
        largo = q["Length"]
        return (f"pasamanos|{tipo}|{p['height']:.3f}|{material}", "CAR", f"{tipo}, de {_cm(p['height'])} m de alto, {material.lower()}", "m",
                {"m": (largo, None, None), **sola}, (), 1)
    if clase == "IfcWall" and p.get("dormer_of"):
        # Paredes de una buhardilla: triángulos y frentes con su ventana ya descontada.
        return (f"buhardilla|{tipo}|{material}", "MUR", _frase(tipo, "", material), "m2",
                _superficie(q["NetSideArea"], q["Width"]), (), 1)
    if clase in ("IfcWall", "IfcRailing"):
        return _muro(el, q, p, tipo, material, nichos)
    if clase == "IfcColumn":
        largo, seccion = q["Length"], q["CrossSectionArea"]
        _positiva(largo, 'longitud del pilar')
        medidas = {"m3": (largo, seccion, None), "m": (largo, None, None), **sola}
        acero = "NetWeight" in q
        if acero:
            medidas["kg"] = (largo, q["NetWeight"] / largo, None)
        perfil = p.get("profile") or ""
        forma = perfil if acero else (f"Ø{_cm(2 * p['radius'])}" if p.get("shape") == "circ" and p.get("radius")
                                      else f"{_cm(p.get('width') or 0)} × {_cm(p.get('depth') or 0)} m")
        return (f"pilar|{tipo}|{forma}|{material}", "EST", _frase("Pilar", tipo or forma, material), "kg" if acero else "m3",
                medidas, (), 1)
    if clase == "IfcSlab":
        espesor = q["Width"]
        clase_ = (el.get("enums") or {}).get("PredefinedType", "")
        return (f"forjado|{clase_}|{tipo}|{espesor:.3f}|{material}", "EST", _frase(tipo or f"{el['name']} de {_cm(espesor)} m", "", material),
                "m2", _superficie(q["NetArea"], espesor), (), 1)
    if clase == "IfcRoof":
        espesor = p.get("thickness")
        medidas = _superficie(q["NetArea"])
        medidas["m3"] = (q["NetVolume"], None, None)
        return (f"cubierta|{tipo}|{espesor}|{material}", "CUB", _frase("Cubierta", tipo or f"de {_cm(espesor)} m", material), "m2", medidas, (), 1)
    if p.get("drainage"):
        nombre = tipo or f"{el['name']} DN {p.get('diameter_mm')}"
        if papel in ("canalon", "bajante"):
            return f"pluvial|{papel}|{nombre}", "SAN", nombre, "m", {"m": (q["Length"], None, None), **sola}, (), 1
        return f"pluvial|{papel}|{nombre}", "SAN", nombre, "ud", sola, (), 1
    if clase == "IfcPipeSegment":
        return f"bajante|{tipo}", "SAN", tipo, "m", {"m": (q["Length"], None, None), **sola}, (), 1
    if "GrossWeight" in q:                            # piezas de la estructura de la cubierta
        seccion = q["CrossSectionArea"]
        _positiva(q['Length'], 'longitud de estructura de cubierta')
        medidas = {"m3": (q["Length"], seccion, None), "m": (q["Length"], None, None),
                   "kg": (q["Length"], q["NetWeight"] / q["Length"], None), **sola}
        acero = "acero" in material.lower()
        return (f"estructura|{papel}|{tipo}|{material}", "CUB", _frase(el["name"].split(" ")[0], tipo, material), "kg" if acero else "m3",
                medidas, (), 1)
    if clase in ("IfcDoor", "IfcWindow"):
        armario = bool(p.get("cabinet"))
        nombre = ("Armario" if armario else "Puerta" if clase == "IfcDoor"
                  else "Ventana de tejado" if p.get("roof_window") else "Ventana")
        tipo = p["operation"] if p.get("roof_window") else tipo
        ancho, alto = q["Width"], q["Height"]
        hojas = int(p.get("leaves") or 1)
        resumen = f"{nombre} {tipo + ', ' if tipo else ''}de {_cm(ancho)} × {_cm(alto)} m, {hojas} hoja{'' if hojas == 1 else 's'}"
        return (f"{nombre.lower()}|{tipo}|{ancho:.3f}|{alto:.3f}|{hojas}|{p.get('operation')}|{material}", "CAR", resumen, "ud",
                {"m2": (ancho, None, alto), **sola}, (), 1)
    if clase == "IfcShadingDevice" and p.get("shading_kind") == "obstaculo":
        return (f"obstaculo|{el['name']}", "", el["name"], "ud", sola, (), 1)
    if clase == "IfcShadingDevice":
        ancho, alto = q["Width"], q["Height"]
        return (f"proteccion|{tipo}|{ancho:.3f}|{alto:.3f}", "CAR", f"{tipo}, para hueco de {_cm(ancho)} × {_cm(alto)} m", "ud",
                {"m2": (ancho, None, alto), **sola}, (), 1)
    if clase == "IfcCovering":
        techo = (el.get("enums") or {}).get("PredefinedType") == "CEILING"
        nombre = "Falso techo" if techo else el["name"]
        espesor = q.get("Width")
        return (f"revestimiento|{nombre}|{tipo}|{material}", "REV", _frase(nombre, tipo if tipo != nombre else "", material), "m2",
                _superficie(q["NetArea"], espesor), (), 1)
    if clase == "IfcStair":
        return (f"escalera|{tipo}|{p.get('width')}|{material}", "EST", _frase("Peldañeado de escalera", f"de {_cm(p['width'])} m de ancho", material),
                "m", {"m": (p["width"], None, None)}, (), int(p["risers"]))
    if clase == "IfcRamp":
        return (f"rampa|{tipo}|{p.get('width')}|{material}", "EST",
                _frase("Rampa", f"de {_cm(p['width'])} m de ancho y pendiente {p['slope']:g} %".replace(".", ","), material),
                "m2", {"m2": (q["GrossArea"], None, None)}, (), 1)
    if clase == "IfcTransportElement":
        return f"ascensor|{tipo}|{p.get('doors')}", "ELE", tipo or "Ascensor", "ud", sola, (), 1
    if p.get("kind") == "furniture" or "furniture_type" in p:
        medidas = {"m": (p.get("width"), None, None), **sola} if p.get("width") else sola
        sanitario = clase == "IfcSanitaryTerminal"
        return (f"mueble|{p.get('furniture_type')}|{p.get('width')}|{p.get('depth')}", "APA" if sanitario else "EQU",
                f"{p.get('name') or el['name']} de {_cm(p.get('width') or 0)} × {_cm(p.get('depth') or 0)} m", "ud", medidas, (), 1)
    return f"otro|{clase}|{tipo or el['name']}|{material}", "OTR", _frase(el["name"], tipo, material), "ud", sola, (), 1


def _frase(nombre, detalle, material):
    return " ".join(x for x in (nombre, detalle) if x) + (f", {material}" if material and material.lower() not in detalle.lower() else "")


def _positiva(valor, magnitud):
    if isinstance(valor, bool) or not isinstance(valor, (float, int)) or not math.isfinite(valor) or valor <= 0:
        raise ValueError(f'La {magnitud} debe ser finita y positiva')


def _muro(el, q, p, tipo, material, nichos):
    espesor, categoria = q["Width"], p.get("wall_category") or "particion"
    nombre = CATEGORIAS.get(categoria, "Muro")
    # La longitud media sale de la planta ya resuelta: en una esquina ningún muro cuenta la parte del otro.
    _positiva(espesor, 'anchura del muro')
    largo = q["GrossFootprintArea"] / espesor
    _positiva(largo, 'longitud del muro')
    alto = q["GrossSideArea"] / largo
    medidas = {"m2": (largo, None, alto), "m3": (largo, espesor, alto), "m": (largo, None, None), "ud": (None, None, None)}
    huecos, datos = [], []
    for h in el.get("openings", []):
        v = h["params"]
        datos.append((h, v["width"], v["height"], float(v["niche_depth"]) if h["guid"] in nichos else espesor))
    quitado = math.fsum(ancho * alto_ * fondo / espesor for _h, ancho, alto_, fondo in datos)
    # En un muro curvo el ancho del hueco es su cuerda: se ajusta a lo que de verdad falta de la pared.
    ajuste = (q["GrossSideArea"] - q["NetSideArea"]) / quitado if p.get("bulge") and quitado else 1.0
    for h, ancho, alto_, fondo in datos:
        ancho *= ajuste
        quita = {"m3": (ancho, fondo, alto_)}         # un nicho quita volumen, pero no superficie de pared
        if h["guid"] not in nichos:
            quita["m2"] = (ancho, None, alto_)
        huecos.append((f"A deducir: {h['name'].lower()}", h["guid"], ancho * alto_, quita))
    defensa = el["ifc_class"] == "IfcRailing" or categoria == "defensa"
    resumen = _frase(nombre, tipo or f"de {_cm(espesor)} m", material)
    return (f"muro|{categoria}|{tipo}|{espesor:.3f}|{material}", "CAR" if defensa else "MUR", resumen, "m" if defensa else "m2",
            medidas, tuple(huecos), 1)


@con_indice
def _acabados(dibujo, grupo, plantas=(), avisos=None):
    """Suelos, paredes, techos y rodapiés de los recintos, por zonas."""
    from . import particiones_virtuales as VP
    from . import planta_recintos as PR
    from .exchange import ifc_guid

    modelo = PR.leer(dibujo)
    virtuales = [(v["base"], v["height"], list(zip(v["points"], v["points"][1:]))) for v in VP.read(dibujo)]
    for r in modelo["recintos"]:
        registro, alto = r["registro"], float(r["registro"]["height"])
        zona = next(((c, t) for c, t, grupos in ZONAS if r["grupos"] & grupos), ("seca", "zonas secas"))
        if not r["interior"]:
            zona = ("exterior", "terrazas y zonas exteriores")
        nombre, guid = f"{r['nombre']}{f' ({r_})' if (r_ := r['unidad']) else ''}, {registro.get('level') or 'Planta baja'}", ifc_guid(r["id"])
        if avisos is not None:
            _comprobar_planta(plantas, f"Recinto {r['nombre']}", registro.get("level") or "Planta baja", r["base"], avisos)
        grupo(f"suelo|{zona[0]}", "REV", f"Solado en {zona[1]}", "m2").medidas.append(
            Medida(nombre, guid, 1, {"m2": (r["util"]["area"], None, None)}))
        if not r["interior"]:
            continue
        if not registro.get("ceiling"):
            grupo(f"techo|{zona[0]}", "REV", f"Revestimiento de techo en {zona[1]}", "m2").medidas.append(
                Medida(nombre, guid, 1, {"m2": (r["sala"]["area"], None, None)}))
        largo = _perimetro(r, [tramos for base, altura, tramos in virtuales if base - 0.30 <= r["base"] < base + altura])
        if largo <= 1e-6:
            continue
        deducir, puertas = [], 0.0
        for hueco, _signo in r["huecos"]:
            h = hueco["registro"]
            ancho, alto_hueco = float(h["width"]), min(float(h["height"]), alto)
            if hueco["tipo"] != "window" and float(h.get("sill") or 0.0) < 0.05:
                puertas += ancho
            deducir.append((f"A deducir: {'ventana' if hueco['tipo'] == 'window' else 'puerta o hueco'}", ifc_guid(hueco["id"]),
                            ancho * alto_hueco, {"m2": (ancho, None, alto_hueco)}))
        grupo(f"pared|{zona[0]}", "REV", f"Revestimiento de paredes en {zona[1]}", "m2").medidas.append(
            Medida(nombre, guid, 1, {"m2": (largo, None, alto)}, tuple(deducir)))
        if zona[0] == "seca" and largo > puertas:
            grupo("rodapie|seca", "REV", "Rodapié en zonas secas", "m").medidas.append(
                Medida(nombre, guid, 1, {"m": (largo - puertas, None, None)}))


def _perimetro(r, virtuales):
    """m de pared del recinto, sin los lados que son una partición virtual."""
    from .geom.soldadura import TOLERANCIA

    suma = 0.0
    for lazo in (r["sala"]["outer"], *r["sala"]["holes"]):
        for a, b in zip(lazo, lazo[1:] + lazo[:1]):
            medio = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            if not any(_distancia(medio, c, d) <= 10 * TOLERANCIA for tramos in virtuales for c, d in tramos):
                suma += math.dist(a, b)
    return suma


def _distancia(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    largo = dx * dx + dy * dy
    t = 0.0 if not largo else min(1.0, max(0.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / largo))
    return math.hypot(a[0] + t * dx - p[0], a[1] + t * dy - p[1])


# --- BC3 --------------------------------------------------------------------------------


def capitulos(grupos, datos, textos=None):
    """([Capitulo], [avisos]) listos para escribir. Una partida asignada a varios grupos sale una vez, con todas sus líneas."""
    textos, salida, partidas, avisos, general = textos or {}, {}, {}, [], datos["descuento"]
    for g in grupos:
        puestas = 0
        for p in datos["asignaciones"].get(g.clave, []):
            medida = unidad(p["unidad"])
            if medida not in g.unidades:
                avisos.append(f"{p['codigo']} se mide en {p['unidad']} y «{g.resumen}» ya no: se omite")
                continue
            puestas += 1
            if p["codigo"] not in partidas:
                capitulo = p["capitulo"] or "ARQ" + g.capitulo
                destino = salida.setdefault(capitulo, Capitulo(capitulo, p["titulo"] or CAPITULOS[g.capitulo], []))
                partidas[p["codigo"]] = Partida(p["codigo"], p["unidad"], p["resumen"], textos.get(p["codigo"], ""), [])
                destino.partidas.append(partidas[p["codigo"]])
            partidas[p["codigo"]].lineas.extend(g.lineas(medida, p["factor"], descuento_de(p, general)))
        if not puestas:
            capitulo = "ARQ" + g.capitulo
            destino = salida.setdefault(capitulo, Capitulo(capitulo, CAPITULOS[g.capitulo], []))
            destino.partidas.append(Partida(g.codigo, g.unidad, g.resumen, "", g.lineas(descuento=general)))
    con_base = sorted(c for c in salida if not c.startswith("ARQ"))
    return [salida[c] for c in [*con_base, *(c for c in salida if c.startswith("ARQ"))]], avisos


def exportar(documento, ruta, fecha=None):
    """Escribe el BC3. Devuelve {'partidas', 'sin_base', 'avisos'}."""
    from datetime import date

    from . import version_actual
    from .bc3 import escribir
    from .parameters_arq import load_defaults

    general = load_defaults(documento)["general"]
    datos = config(general)
    grupos, avisos = medir(documento.doc)
    if not grupos:
        raise ValueError("No hay nada que medir en el dibujo")
    textos = {}
    if any(datos["asignaciones"].get(g.clave) for g in grupos):
        try:
            textos = abrir_base().textos
        except ValueError as error:
            avisos.append(f"{error}: las partidas salen sin su texto largo")
    lista, otros = capitulos(grupos, datos, textos)
    nombre = Path(getattr(documento, "path", "") or getattr(documento, "filename", "") or "").stem
    contenido = escribir(nombre or "Mediciones del modelo", lista, f"ARQBIM-CTEX para IngeCAD {version_actual()}", fecha or date.today())
    _guardar(ruta, contenido)
    return {"partidas": sum(len(c.partidas) for c in lista), "avisos": avisos + otros,
            "sin_base": [g.resumen for g in grupos if not datos["asignaciones"].get(g.clave)]}


def _guardar(ruta, contenido):
    from .escritura import abrir_atomico

    with abrir_atomico(ruta, binario=True) as fichero:
        fichero.write(contenido)


# API compartida: un solo algoritmo; el nombre privado se conserva
# temporalmente para las llamadas internas y las pruebas existentes.
medir_elemento = _elemento
