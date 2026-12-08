# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: sesión sintética, inventario dinámico y comparación íntegra del dibujo para R40.
"""Auxiliares del arnés; no sustituyen órdenes ni motores geométricos del plugin."""
import importlib
import importlib.util
import json
import math
import os
import sys
from itertools import pairwise
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from core.commands import History
from core.document import Document
from tools.base import ToolContext

RAIZ = Path(__file__).resolve().parents[1]


def cargar_perfil():
    """Un espacio de módulos propio evita compartir el perfil con otras pruebas."""
    nombre = "aceptacion_r40_arquitectura"
    if nombre not in sys.modules:
        ruta = RAIZ / "arquitectura_ingecad" / "__init__.py"
        descripcion = importlib.util.spec_from_file_location(
            nombre, ruta, submodule_search_locations=[str(ruta.parent)]
        )
        paquete = importlib.util.module_from_spec(descripcion)
        sys.modules[nombre] = paquete
        with patch.dict(os.environ, {"ARQ_PERFIL": "planos"}):
            descripcion.loader.exec_module(paquete)
    return sys.modules[nombre].PLUGIN


def modulo(nombre):
    return importlib.import_module("aceptacion_r40_arquitectura." + nombre)


def inventario(spec):
    """Conserva la procedencia de cada nombre, incluidas variantes y alias."""
    perfiles = modulo("perfiles")
    assert perfiles.PLANOS in perfiles.PUBLICADOS
    resultado = {}

    def agregar(nombre, origen):
        assert perfiles.disponible(nombre, perfiles.PLANOS), (nombre, origen)
        resultado.setdefault(nombre, set()).add(origen)

    def menu(entradas):
        for entrada in entradas:
            if hasattr(entrada, "items"):
                menu(entrada.items)
            elif getattr(entrada, "command", None):
                agregar(entrada.command, "menú")

    menu(spec.menu)
    for entrada in spec.toolbar:
        agregar(entrada.command, "barra")
    for alias, destino in spec.aliases.items():
        agregar(destino, "alias " + alias)
    for nombre in set(spec.tools) | set(spec.commands):
        if perfiles.disponible(nombre, perfiles.PLANOS):
            agregar(nombre, "registro")
    return resultado


class Servicios:
    def __init__(self, documento):
        self.window = SimpleNamespace(document=documento)
        self.designada = None

    def pick_entity(self, punto, radius=0.05):
        if self.designada is not None:
            return self.designada
        candidatas = []
        dibujo = self.window.document.doc
        for entidad in dibujo.modelspace():
            if dibujo.layers.get(entidad.dxf.layer).is_off():
                continue
            distancia = math.inf
            if entidad.dxftype() == "LINE":
                distancia = distancia_segmento(punto, entidad.dxf.start, entidad.dxf.end)
            elif entidad.dxftype() == "LWPOLYLINE":
                vertices = list(entidad.get_points("xy"))
                if entidad.closed:
                    vertices += vertices[:1]
                distancia = min(
                    (distancia_segmento(punto, a, b) for a, b in pairwise(vertices)),
                    default=math.inf,
                )
            elif entidad.dxftype() == "ARC":
                centro = entidad.dxf.center
                angulo = math.degrees(math.atan2(punto[1] - centro.y, punto[0] - centro.x)) % 360
                inicio = entidad.dxf.start_angle % 360
                amplitud = (entidad.dxf.end_angle - inicio) % 360
                if (angulo - inicio) % 360 <= amplitud + 1e-9:
                    distancia = abs(math.dist(punto, (centro.x, centro.y)) - entidad.dxf.radius)
            if distancia <= radius:
                candidatas.append((distancia, entidad.dxf.handle, entidad))
        return min(candidatas, default=(None, None, None))[-1]


def distancia_segmento(punto, inicio, fin):
    vector = (fin[0] - inicio[0], fin[1] - inicio[1])
    longitud = vector[0] ** 2 + vector[1] ** 2
    parametro = 0.0
    if longitud:
        parametro = sum((punto[i] - inicio[i]) * vector[i] for i in range(2)) / longitud
    parametro = min(1.0, max(0.0, parametro))
    return math.dist(punto, tuple(inicio[i] + parametro * vector[i] for i in range(2)))


class Sesion:
    def __init__(self, spec):
        self.spec = spec
        self.document = Document.new()
        self.history = History(self.document)
        self.salida = []
        self.servicios = Servicios(self.document)
        self.ctx = ToolContext(
            execute=self.history.execute,
            prompt=self.salida.append,
            echo=self.salida.append,
            finish=lambda: self.salida.append("<fin>"),
            services=self.servicios,
        )
        # La inicialización del dibujo precede a la marca de la orden ensayada.
        modulo("levels").load(self.document)
        modulo("parameters_arq").load_defaults(self.document)

    def herramienta(self, nombre):
        herramienta = self.spec.tools[nombre](self.ctx)
        herramienta.start()
        return herramienta

    def entidades(self, clase):
        return [
            entidad for entidad in self.document.doc.modelspace()
            if (modulo("architectural").metadata(entidad) or {}).get("kind") == clase
        ]

    def datos(self, entidad):
        return modulo("architectural").metadata(entidad)

    def muro(self, a=(0.0, 0.0), b=(10.0, 0.0), **datos):
        cambio = modulo("architectural_v10").create_wall(a, b, 0.3, **datos)
        modulo("transactions").apply_architectural_change(self.ctx, cambio)
        return cambio.entity

    def hueco(self, muro, posicion=2.0):
        cambio = modulo("architectural_v10").create_opening(muro, posicion, 0.8, 0.0, 2.1)
        modulo("transactions").apply_architectural_change(self.ctx, cambio, kind="opening")
        return cambio.entity


def estado(sesion):
    """Geometría y XDATA exactos, capas y grupos; no se cuantiza ninguna coordenada.

    Los manejadores internos y nombres de bloques anónimos pueden cambiar al
    regenerar. Se comparan sus contenidos y las identidades del modelo.
    """
    from ezdxf.lldxf.tagwriter import TagCollector

    dibujo = sesion.document.doc

    def etiquetas(entidad):
        valores = []
        for etiqueta in TagCollector.dxftags(entidad):
            if etiqueta.code in (5, 330):
                continue
            if etiqueta.code == 60 and etiqueta.value == 0:
                continue
            # Una transformación nativa puede escribir estos valores implícitos.
            # Su presencia no cambia la geometría; los demás valores se conservan.
            if entidad.dxftype() == "LWPOLYLINE" and etiqueta.code == 38 and etiqueta.value == 0:
                continue
            if etiqueta.code in (210, 220, 230) and tuple(
                entidad.dxf.get("extrusion", (0, 0, 1))
            ) == (0, 0, 1):
                continue
            valor = str(etiqueta.value)
            if (etiqueta.code == 360 and entidad.has_extension_dict
                    and valor == entidad.get_extension_dict().dictionary.dxf.handle):
                # Diccionario de extensión (continuación del dato BIM): su contenido.
                valor = json.dumps({clave: [(t.code, str(t.value)) for t in objeto.tags]
                                    for clave, objeto in entidad.get_extension_dict().items()},
                                   sort_keys=True)
            if entidad.dxftype() == "DIMENSION" and etiqueta.code == 2 and valor.startswith("*D"):
                valor = json.dumps([etiquetas(pieza) for pieza in dibujo.blocks[valor]])
            valores.append((etiqueta.code, valor))
        return valores

    entidades = {
        entidad.dxf.handle: json.dumps(etiquetas(entidad), ensure_ascii=False)
        for entidad in dibujo.modelspace()
    }
    grupos = sorted(
        (nombre, grupo.dxf.description, sorted(entidades[e.dxf.handle] for e in grupo))
        for nombre, grupo in dibujo.groups
    )
    return {
        "entidades": sorted(entidades.values()),
        "capas": sorted(json.dumps(etiquetas(capa)) for capa in dibujo.layers),
        "grupos": grupos,
        "niveles": modulo("levels").load(sesion.document),
        "parametros": modulo("parameters_arq").load_defaults(sesion.document),
    }


def comprobar_modelo(sesion):
    modelo = modulo("architectural").collect(sesion.document)
    assert len({m["id"] for m in modelo["walls"]}) == len(modelo["walls"])
    for muro in modelo["walls"]:
        modulo("architectural").validate_wall(muro)
    assert not any(
        palabra in texto
        for texto in sesion.salida
        for palabra in ("Traceback", "KeyError", "AttributeError", "NameError")
    ), sesion.salida


def comprobar_deshacer(sesion, accion):
    antes = estado(sesion)
    profundidad = sesion.history.depth
    accion()
    assert sesion.history.depth == profundidad + 1, sesion.salida
    comprobar_modelo(sesion)
    despues = estado(sesion)
    assert despues != antes, "La orden no modificó el dibujo"
    assert sesion.history.undo() is not None
    assert sesion.history.depth == profundidad
    recuperado = estado(sesion)
    assert recuperado == antes, diferencias(antes, recuperado)
    assert sesion.history.redo() is not None
    assert sesion.history.depth == profundidad + 1
    recuperado = estado(sesion)
    assert recuperado == despues, diferencias(despues, recuperado)
    comprobar_modelo(sesion)


def diferencias(esperado, obtenido):
    resultado = {}
    for clave in esperado:
        if esperado[clave] == obtenido[clave]:
            continue
        if isinstance(esperado[clave], list):
            resultado[clave] = {
                "faltan": [valor for valor in esperado[clave] if valor not in obtenido[clave]],
                "sobran": [valor for valor in obtenido[clave] if valor not in esperado[clave]],
            }
        else:
            resultado[clave] = (esperado[clave], obtenido[clave])
    return resultado


def responder(herramienta, valores=None):
    valores = valores or {}
    for _indice in range(150):
        if getattr(herramienta, "_campos_texto", None) is None:
            return
        campo = herramienta._campos_texto[herramienta._indice_texto]
        if campo.clave in valores:
            herramienta.on_option(valores[campo.clave])
        else:
            herramienta.on_enter()
    raise AssertionError("Las preguntas no terminan: " + herramienta._prompt_source)


def puntos(herramienta, *coordenadas, terminar=True):
    for punto in coordenadas:
        herramienta.on_point(punto)
    if terminar:
        herramienta.on_enter()


def preparar_casa(spec):
    sesion = Sesion(spec)
    herramienta = sesion.herramienta("MURO")
    herramienta.thickness = 0.3
    puntos(herramienta, (0, 0), (10, 0), (10, 8), (0, 8), (0, 0))
    sesion.hueco(sesion.entidades("wall")[0])
    return sesion


def comprobar_solucion_comun(sesion):
    """Compara la planta con las franjas que alimentan los sólidos, sin exportar."""
    registros, pilares, huecos, avisos = modulo("exchange").read_model(sesion.document.doc)
    assert not avisos, avisos
    encuentros = modulo("geom.junctions")
    poligonos = modulo("geom.polygon")
    resultado = modulo("geom.bands").solve_records(registros, pilares)
    cortes = modulo("openings").opening_cuts(resultado.specs, huecos)
    esperados = encuentros.plan_items(resultado, cortes)
    restantes = list(sesion.entidades("junction_edge"))

    def coincide(item, entidad):
        propietarios = item[5] if item[0] == "arc" else item[3]
        if set(propietarios) != set(sesion.datos(entidad)["wall_ids"]):
            return False
        if item[0] == "line" and entidad.dxftype() == "LINE":
            a = tuple(entidad.dxf.start)[:2]
            b = tuple(entidad.dxf.end)[:2]
            return min(max(math.dist(a, p), math.dist(b, q))
                       for p, q in ((item[1], item[2]), (item[2], item[1]))) <= 1e-7
        if item[0] == "arc" and entidad.dxftype() == "ARC":
            return (
                math.dist(item[1], tuple(entidad.dxf.center)[:2]) <= 1e-7
                and abs(item[2] - entidad.dxf.radius) <= 1e-7
                and abs((item[3] - entidad.dxf.start_angle + 180) % 360 - 180) <= 1e-7
                and abs((item[4] - entidad.dxf.end_angle + 180) % 360 - 180) <= 1e-7
            )
        return False

    for item in esperados:
        candidatas = [entidad for entidad in restantes if coincide(item, entidad)]
        assert len(candidatas) == 1, ("Contorno ausente o duplicado", item)
        restantes.remove(candidatas[0])
    assert not restantes, "Hay contornos que no pertenecen a la solución vigente"
    piezas = list(resultado.walls.items())
    for indice, (_identidad, geometria) in enumerate(piezas):
        for _otra, contigua in piezas[indice + 1:]:
            assert poligonos.overlap_area(geometria["pieces"], contigua["pieces"]) < 1e-7
    for identidad, registro in registros:
        geometria = resultado.walls[identidad]
        propios = [hueco for hueco in huecos if hueco["wall_id"] == identidad]
        caras, volumen = modulo("geom.solids").layered_wall_solid(
            geometria["bands"], resultado.specs[identidad], registro.get("base", 0), propios
        )
        assert caras and volumen > 0
        assert math.isclose(modulo("geom.solids").face_volume(caras), volumen, abs_tol=1e-7)
        if not propios:
            assert math.isclose(volumen, geometria["area"] * registro["height"], abs_tol=1e-7)
    return resultado
