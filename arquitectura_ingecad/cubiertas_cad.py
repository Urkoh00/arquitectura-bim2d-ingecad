# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: guarda cubiertas en XDATA y regenera planta y muros dependientes en una transacción.
from .indice_orden import entidades as entidades_de_orden
import math
import uuid
from copy import deepcopy

from core.commands import Command

from . import cubiertas as C
from .architectural import guardar_datos_bim as _xdata, metadata, reenlazar
from .geom.soldadura import TOLERANCIA
from . import cubiertas_huecos_cad as HC
from .cubiertas_estructura_cad import DERIVADOS as DERIVADOS_ESTRUCTURA
from .cubiertas_pluviales_cad import RED, CUADRO, ETIQUETA
from .cubiertas_representacion_cad import DERIVADOS as DERIVADOS_REPRESENTACION

#: Marca en planta de cada cazoleta de la formación de pendientes (v1.49.53).
CAZOLETA = "roof_drain_mark"
#: Rótulo en planta del pavimento elevado sobre plots, con su cota (v1.49.54).
PAVIMENTO = "roof_finish_tag"
DERIVADOS = (*DERIVADOS_ESTRUCTURA, RED, CUADRO, ETIQUETA, *DERIVADOS_REPRESENTACION, *HC.DERIVADOS,
             CAZOLETA, PAVIMENTO)

PREFIJO_GRUPO = "CUBIERTA_ARQ_"


#: El nivel de una cubierta lo resuelve el motor puro (cubiertas.py); se reexporta aquí
#: por compatibilidad con los módulos que lo importaban de cubiertas_cad.
nivel = C.nivel


def _transformar(modelo, afin, catalogo):
    if not afin.uniform or afin.kz <= 0:
        raise ValueError(
            "La cubierta requiere una transformación uniforme en planta y escala Z positiva"
        )
    nuevo = deepcopy(modelo)
    if nuevo.get("drainage"):
        from .cubiertas_reparto import conservar_aceptacion

        conservar_aceptacion(nuevo)
        pluviales = nuevo["drainage"]
        elevacion = nivel(modelo, catalogo)["elevation"]
        pluviales["ground_offset"] = afin.z(elevacion + pluviales["ground_offset"]) - elevacion
        if pluviales.get("table_insert") is not None:
            punto = afin.point([modelo["origin_xy"][i] + pluviales["table_insert"][i] for i in range(2)])
            origen_transformado = afin.point(modelo["origin_xy"])
            pluviales["table_insert"] = [punto[i] - origen_transformado[i] for i in range(2)]
    if nuevo.get('structure'):
        if abs(afin.kz - afin.scale) > TOLERANCIA:
            raise ValueError('La subestructura rectangular requiere escala uniforme en planta y altura')
        estructura = nuevo['structure']
        for clave in ('spacing_s', 'spacing_d', 'offset'):
            estructura[clave] *= afin.scale
        for perfil in estructura['profiles'].values():
            if perfil.get('catalogue_code'):
                perfil['section_scale'] = perfil.get('section_scale', 1.0) * afin.scale
            perfil['width'] *= afin.scale
            perfil['height'] *= afin.scale
        if estructura.get('table_insert') is not None:
            punto = afin.point([modelo['origin_xy'][i] + estructura['table_insert'][i] for i in range(2)])
            transformado = afin.point(modelo['origin_xy'])
            estructura['table_insert'] = [punto[i] - transformado[i] for i in range(2)]
    origen = modelo["origin_xy"]
    nuevo["origin_xy"] = afin.point(origen)
    if nuevo.get("formation"):
        for cazoleta in nuevo["formation"]["drains"]:
            punto = afin.point([origen[i] + cazoleta["xy"][i] for i in range(2)])
            cazoleta["xy"] = [punto[i] - nuevo["origin_xy"][i] for i in range(2)]
        nuevo["formation"]["slope"] *= afin.kz / afin.scale
    for anillo in [nuevo["outer"], *nuevo["holes"]]:
        for vertice in anillo["vertices"]:
            global_xy = [origen[i] + vertice["xy"][i] for i in range(2)]
            punto = afin.point(global_xy)
            vertice["xy"] = [punto[i] - nuevo["origin_xy"][i] for i in range(2)]
        if afin.mirrored:
            anillo["vertices"].reverse()
    for lado in nuevo["edges"]:
        if afin.mirrored:
            lado["start_vertex_id"], lado["end_vertex_id"] = (
                lado["end_vertex_id"],
                lado["start_vertex_id"],
            )
        if lado["slope"] is not None:
            lado["slope"] *= afin.kz / afin.scale
        lado["start_offset"] *= afin.kz
        lado["overhang"] *= afin.scale
    if modelo["thickness"]["direction"] == "normal" and abs(afin.kz - afin.scale) > TOLERANCIA:
        raise ValueError("El espesor normal requiere la misma escala en planta y altura")
    nuevo["thickness"]["value"] *= afin.kz
    for capa in nuevo["layers"]:
        capa["thickness"] *= afin.kz
    elevacion = nivel(modelo, catalogo)["elevation"]
    nuevo["base_offset"] = afin.z(elevacion + modelo["base_offset"]) - elevacion
    for faceta in nuevo.get("manual_facets", []):
        for anillo in [faceta["outer"], *faceta["holes"]]:
            for indice, punto in enumerate(anillo):
                global_xy = afin.point([origen[i] + punto[i] for i in range(2)])
                anillo[indice] = [global_xy[i] - nuevo["origin_xy"][i] for i in range(2)]
            if afin.mirrored:
                anillo.reverse()
        plano = faceta["plane"]
        punto = plano["point"]
        global_xy = afin.point([origen[i] + punto[i] for i in range(2)])
        plano["point"] = [global_xy[i] - nuevo["origin_xy"][i] for i in range(2)] + [
            punto[2] * afin.kz
        ]
        gx, gy = plano["gradient"]
        plano["gradient"] = [
            (afin.ey[1] * gx - afin.ex[1] * gy) * afin.kz / afin.det,
            (-afin.ey[0] * gx + afin.ex[0] * gy) * afin.kz / afin.det,
        ]
    from .cubiertas_huecos import transformar

    transformar(nuevo, modelo, afin)
    return C.resolver(nuevo)


def leer(entidad, catalogo=None, *, marco=None):
    """La cubierta tal como está en el dibujo. ``marco``: la transformación que acaba de
    aplicar el anfitrión, si se conoce (tras deshacer una simetría, la guardada no vale)."""
    from . import frame
    from .levels import load

    modelo = deepcopy(metadata(entidad) or {})
    if modelo.get("kind") != "roof" or entidad.dxftype() != "LWPOLYLINE" or not entidad.closed:
        raise ValueError("Seleccione una cubierta BIM")
    C.validar_solucion(modelo)
    catalogo = catalogo or load(entidad.doc)
    nivel(modelo, catalogo)
    marco = frame.read_frame(entidad) if marco is None else marco
    if frame.moved(marco):
        modelo = _transformar(modelo, frame.Affine(marco), catalogo)
    esperados = [
        [p[i] + modelo["origin_xy"][i] for i in range(2)] for p in modelo["solution"]["outer"]
    ]
    actuales = [list(p[:2]) for p in entidad.get_points("xyb")]
    if any(abs(p[2]) > 1e-14 for p in entidad.get_points("xyb")) or len(actuales) != len(esperados):
        raise ValueError(
            "Contorno CAD de cubierta alterado; use Deshacer y edite su fuente con CUBIERTAARQ"
        )
    coincide = False
    for orden in (esperados, list(reversed(esperados))):
        for inicio in range(len(orden)):
            rotados = orden[inicio:] + orden[:inicio]
            if all(math.dist(a, b) <= TOLERANCIA for a, b in zip(actuales, rotados)):
                coincide = True
                break
    if not coincide:
        raise ValueError(
            "Contorno CAD de cubierta alterado; use Deshacer y edite su fuente con CUBIERTAARQ"
        )
    return modelo


def encontrar(dibujo, identificador, catalogo=None):
    candidatos = [
        e
        for e in dibujo.modelspace()
        if (metadata(e) or {}).get("kind") == "roof"
        and (metadata(e) or {}).get("id") == identificador
    ]
    if len(candidatos) != 1:
        raise ValueError("Cubierta superior inexistente o con identidad duplicada")
    return leer(candidatos[0], catalogo)


def crear(modelo):
    from core.actions import AddEntityCommand

    from .level_layers import tagged

    modelo = deepcopy(modelo)
    modelo.setdefault("ifc_class", "IfcRoof")
    preparado = C.resolver(modelo)

    def fabrica(espacio):
        from .levels import load
        from .unidades_exportacion import exigir_metros

        exigir_metros(espacio.doc, "CUBIERTAARQ")
        catalogo = load(espacio.doc)
        nivel(preparado, catalogo)
        puntos = [
            [p[i] + preparado["origin_xy"][i] for i in range(2)]
            for p in preparado["solution"]["outer"]
        ]
        entidad = espacio.add_lwpolyline(puntos, close=True)
        return _xdata(espacio, entidad, preparado)

    return tagged(AddEntityCommand("ARQ CUBIERTA", fabrica, layer=C.CAPA), preparado)


def editar(entidad, modelo):
    from .architectural_v10 import EditArchitecturalCommand
    from .unidades_exportacion import exigir_metros

    exigir_metros(entidad.doc, "CUBIERTAARQ")
    anterior = leer(entidad)
    modelo = deepcopy(modelo)
    modelo["id"] = anterior["id"]
    if HC.DIBUJADAS in anterior:
        modelo[HC.DIBUJADAS] = anterior[HC.DIBUJADAS]
    if modelo["mode"] != "manual":
        modelo["solution"] = anterior["solution"]
    preparado = C.resolver(modelo)
    puntos = [
        [p[i] + preparado["origin_xy"][i] for i in range(2)] for p in preparado["solution"]["outer"]
    ]
    return EditArchitecturalCommand(entidad, preparado, points=puntos)


def _clave_arista(registro):
    return tuple(sorted(registro.get("facet_ids", []))), tuple(
        sorted(registro.get("source_edge_ids", []))
    )


def _remapear_ids(modelo, identidades):
    campos = {"id", "ring_id", "start_vertex_id", "end_vertex_id", "facet_id", "facet_ids", "vertex_ids"}

    def recorrer(valor, campo=None):
        if isinstance(valor, dict):
            return {k: recorrer(v, k) for k, v in valor.items()}
        if isinstance(valor, list):
            return [recorrer(v, campo) for v in valor]
        if isinstance(valor, str) and campo in campos | {"source_edge_ids"}:
            return identidades.get(valor, valor)
        return valor

    return recorrer(modelo)


class ActualizarCubiertas(Command):
    name = "ARQ cubierta y muros dependientes"
    needs_regen = True

    def __init__(self, identidades=None, marcos=None):
        self.identidades = deepcopy(identidades or {})
        self.marcos = marcos or {}
        self.cambios = None
        self.anteriores = []
        self.nuevas = []
        self.grupos = {}
        self.ids_copias = {}
        self.capa_creada = False
        self.propiedades = {}
        self.capas_representacion = None

    def referencias_destruidas(self):
        return any(not entidad.is_alive for entidad, *_resto in self.cambios or ())

    def _preparar(self, documento):
        from . import frame
        from .cubiertas_muros import altura_derivada, validar_huecos
        from .levels import load

        espacio = documento.doc.modelspace()
        filas = [(e, metadata(e) or {}) for e in espacio]
        fuentes = [(e, m) for e, m in filas if m.get("kind") == "roof"]
        if not fuentes and not any(m.get("height_constraint") == "roof" for _e, m in filas):
            # Un dibujo sin esta función no depende de su catálogo de niveles.
            self.cambios = []
            self.anteriores = [e for e, m in filas if m.get("kind") in DERIVADOS]
            self.grupos = {
                nombre: (grupo, list(grupo))
                for nombre, grupo in documento.doc.groups
                if nombre.startswith(PREFIJO_GRUPO)
            }
            return
        catalogo = load(documento)
        vistas = set()
        modelos = {}
        portadores = HC.portadores(filas)
        originales = []
        de_copias = {}
        cambios = []
        # El manejador más antiguo conserva la identidad; la copia (más reciente) estrena ids.
        for entidad, anterior in sorted(fuentes, key=lambda f: int(f[0].dxf.handle, 16)):
            modelo = leer(entidad, catalogo, marco=self.marcos.get(entidad.dxf.handle))
            identidad = self.identidades.get(entidad.dxf.handle, {})
            if modelo["id"] in vistas:
                registros = [
                    modelo,
                    modelo["outer"],
                    *modelo["holes"],
                    *modelo["edges"],
                    *modelo["layers"],
                    *modelo.get("openings", []),
                ]
                registros += [v for a in [modelo["outer"], *modelo["holes"]] for v in a["vertices"]]
                registros += modelo["solution"]["facets"]
                registros += modelo.get('structure', {}).get('identities', [])
                registros += modelo.get("drainage", {}).get("identities", [])
                mapeo = identidad.get("roof_ids") or {r["id"]: uuid.uuid4().hex for r in registros}
                if identidad.get("id"):
                    mapeo[modelo["id"]] = identidad["id"]
                if modelo.get("drainage"):
                    from .cubiertas_reparto import conservar_aceptacion

                    conservar_aceptacion(modelo)
                modelo = C.resolver(_remapear_ids(modelo, mapeo))
                self.ids_copias[entidad.dxf.handle] = mapeo
                de_copias.setdefault(anterior["id"], []).extend(
                    HC.posicion_pieza_en_dibujo(modelo, pieza) for pieza in modelo.get("openings", []))
                modelo = HC.reconciliar(entidad, anterior, modelo, [], [], self.marcos)
            else:
                originales.append(len(cambios))
            vistas.add(modelo["id"])
            modelos[modelo["id"]] = modelo
            if red_pendiente(modelo) and not red_pendiente(anterior):
                documento._arq_aviso_cubiertas = (
                    "la red de pluviales ha quedado pendiente y no se dibuja ni se exporta: "
                    + "; ".join(modelo["drainage"]["sizing_status"]["issues"])
                    + ". Revise el reparto con PLUVIALCUBIERTA o use Deshacer")
            cambios.append(
                (
                    entidad,
                    anterior,
                    modelo,
                    list(entidad.get_points("xyb")),
                    list(entidad.get_xdata(frame.FRAME_APPID))
                    if entidad.has_xdata(frame.FRAME_APPID)
                    else None,
                )
            )
        for indice in originales:
            entidad, anterior, modelo, *resto = cambios[indice]
            nuevo = HC.reconciliar(entidad, anterior, modelo, portadores.get(anterior["id"], []),
                                   de_copias.get(anterior["id"], []), self.marcos)
            cambios[indice] = (entidad, anterior, nuevo, *resto)
            modelos[nuevo["id"]] = nuevo
        previos = {aviso for _e, anterior, *_r in cambios if anterior.get("openings") for aviso in HC.avisos(anterior)}
        nuevos = [aviso for _e, _a, modelo, *_r in cambios for aviso in HC.avisos(modelo) if aviso not in previos]
        if nuevos:
            documento._arq_aviso_cubiertas = "; ".join(
                [*filter(None, [getattr(documento, "_arq_aviso_cubiertas", None)]), *nuevos])
        for entidad, anterior in filas:
            if anterior.get("kind") == "wall" and anterior.get("height_constraint") == "roof":
                modelo = modelos.get(anterior.get("roof_id"))
                if modelo is None:
                    raise ValueError("No se puede quitar una cubierta referenciada por un muro")
                nuevo = deepcopy(anterior)
                if nuevo.get("level_id"):
                    base_nivel = next(
                        (n for n in catalogo["levels"] if n["id"] == nuevo["level_id"]), None
                    )
                    if base_nivel is None:
                        raise ValueError("El muro hasta cubierta referencia un nivel inexistente")
                    nuevo["base"] = base_nivel["elevation"] + float(
                        nuevo.get("base_offset", nuevo.get("level_offset", 0.0))
                    )
                nuevo["height"] = altura_derivada(
                    nuevo, modelo, nivel(modelo, catalogo)["elevation"]
                )
                huecos = [
                    m
                    for _e, m in filas
                    if m.get("kind") == "opening" and m.get("wall_id") == nuevo["id"]
                ]
                validar_huecos(nuevo, modelo, nivel(modelo, catalogo)["elevation"], huecos)
                if nuevo != anterior:
                    cambios.append(
                        (
                            entidad,
                            anterior,
                            nuevo,
                            None,
                            list(entidad.get_xdata(frame.FRAME_APPID))
                            if entidad.has_xdata(frame.FRAME_APPID)
                            else None,
                        )
                    )
        self.cambios = cambios
        self.propiedades = {
            entidad.dxf.handle: {
                clave: entidad.dxf.get(clave) for clave in ("elevation", "invisible", "layer")
            }
            for entidad, *_resto in cambios
        }
        self.anteriores = [e for e, m in filas if m.get("kind") in DERIVADOS]
        self.grupos = {
            nombre: (grupo, list(grupo))
            for nombre, grupo in documento.doc.groups
            if nombre.startswith(PREFIJO_GRUPO)
        }

    def do(self, documento):
        from .level_layers import require_unlocked
        from .levels import load

        espacio = documento.doc.modelspace()
        primero = self.cambios is None
        if primero:
            self._preparar(documento)
        if not self.cambios and not self.anteriores:
            return
        completado = False
        try:
            if primero:
                from core.layers import NewLayerCommand
                from .cubiertas_representacion_cad import capas_activas

                necesarias = {}
                for _entidad, _antes, modelo, _puntos, _marco in self.cambios:
                    if modelo["kind"] == "roof":
                        necesarias.update(capas_activas(modelo))
                        if modelo.get("openings"):
                            necesarias[HC.CAPA] = HC.COLOR
                # Solo se poseen las capas ausentes: una capa del usuario conserva
                # sus atributos y no se retira al deshacer esta regeneración.
                self.capas_representacion = [
                    NewLayerCommand(nombre, color=color)
                    for nombre, color in necesarias.items()
                    if nombre not in documento.doc.layers
                ]
            for orden in self.capas_representacion or ():
                orden.do(documento)
            if C.CAPA not in documento.doc.layers:
                documento.doc.layers.add(C.CAPA, color=2)
                self.capa_creada = True
            for entidad, anterior, nuevo, _puntos, _marco in self.cambios:
                if nuevo != anterior:
                    require_unlocked(documento, entidad)
                _xdata(espacio, entidad, nuevo)
            for entidad in self.anteriores:
                if entidad.is_alive and entidad.dxf.owner is not None:
                    espacio.unlink_entity(entidad)
            for grupo, _miembros in self.grupos.values():
                grupo.clear()
            if primero:
                catalogo = load(documento)
                anteriores = {}
                for entidad in self.anteriores:
                    if (metadata(entidad) or {}).get('kind') != 'roof_edge':
                        continue
                    anteriores.setdefault(_clave_arista(metadata(entidad) or {}), []).append(
                        metadata(entidad)["id"]
                    )
                for entidad, _antes, modelo, _puntos, _marco in self.cambios:
                    if modelo["kind"] != "roof":
                        continue
                    puntos = [
                        [p[i] + modelo["origin_xy"][i] for i in range(2)]
                        for p in modelo["solution"]["outer"]
                    ]
                    entidad.set_points(puntos, format="xy")
                    entidad.dxf.elevation = (
                        nivel(modelo, catalogo)["elevation"] + modelo["base_offset"]
                    )
                    from .frame import set_frame

                    set_frame(entidad)
                    lineas = C.aristas(modelo)
                    multiplicidad = {}
                    vistos_clave = {}
                    for linea in lineas:
                        clave = _clave_arista(linea)
                        multiplicidad[clave] = multiplicidad.get(clave, 0) + 1
                    for linea in lineas:
                        # El portador ya dibuja el borde exterior. Solo se añaden las
                        # incidencias interiores y los patios: nunca otra red editable.
                        if len(linea["facet_ids"]) == 1 and any(
                            C.D.en_tramo(
                                [(linea["a"][i] + linea["b"][i]) / 2 for i in range(2)], a, b
                            )
                            for a, b in C.D.segmentos(modelo["solution"]["outer"])
                        ):
                            continue
                        clave = _clave_arista(linea)
                        # Ordinal estable dentro de la clave: las aristas salen ordenadas de
                        # C.aristas y las anteriores en orden de creación.
                        ordinal = vistos_clave[clave] = vistos_clave.get(clave, -1) + 1
                        candidatos = anteriores.get(clave, [])
                        identificador = (
                            candidatos[ordinal]
                            if len(candidatos) == multiplicidad[clave]
                            else uuid.uuid4().hex
                        )
                        a, b = [
                            [p[i] + modelo["origin_xy"][i] for i in range(2)]
                            for p in (linea["a"], linea["b"])
                        ]
                        dibujo = espacio.add_line(a, b, dxfattribs={"layer": entidad.dxf.layer})
                        _xdata(
                            espacio,
                            dibujo,
                            {
                                **linea,
                                "id": identificador,
                                "kind": "roof_edge",
                                "roof_id": modelo["id"],
                                "level_id": modelo["level_id"],
                            },
                        )
                        self.nuevas.append(dibujo)
                    if modelo.get("parapet"):
                        # cara interior del peto y sus testeros: el borde ya es el contorno
                        for indice, (a, b) in enumerate(C.franja_peto(modelo)[1]):
                            dibujo = espacio.add_line(
                                [a[0] + modelo["origin_xy"][0], a[1] + modelo["origin_xy"][1]],
                                [b[0] + modelo["origin_xy"][0], b[1] + modelo["origin_xy"][1]],
                                dxfattribs={"layer": entidad.dxf.layer})
                            _xdata(espacio, dibujo, {
                                "id": uuid.uuid5(uuid.NAMESPACE_URL, modelo["id"] + ":peto:" + str(indice)).hex,
                                "kind": "roof_edge", "role": "peto", "a": list(a), "b": list(b), "facet_ids": [],
                                "roof_id": modelo["id"], "level_id": modelo["level_id"]})
                            self.nuevas.append(dibujo)
                    for cazoleta in (modelo.get("formation") or {}).get("drains", []):
                        # Cuadrado de 0,20 m con su aspa: la cazoleta, con o sin red dimensionada.
                        x, y = [cazoleta["xy"][i] + modelo["origin_xy"][i] for i in range(2)]
                        r = 0.10
                        for dibujo in (
                            espacio.add_lwpolyline([(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)],
                                                   close=True, dxfattribs={"layer": entidad.dxf.layer}),
                            espacio.add_line((x - r, y - r), (x + r, y + r), dxfattribs={"layer": entidad.dxf.layer}),
                            espacio.add_line((x - r, y + r), (x + r, y - r), dxfattribs={"layer": entidad.dxf.layer}),
                        ):
                            _xdata(espacio, dibujo, {"kind": CAZOLETA, "derived": True, "drain_id": cazoleta["id"],
                                                     "roof_id": modelo["id"], "level_id": modelo["level_id"]})
                            self.nuevas.append(dibujo)
                    if modelo.get("raised_finish"):
                        from .cubiertas_acabado import medidas

                        medida = medidas(modelo)
                        mayor = max(medida["piezas"], key=C.D.area)
                        centro = C.D.centroide(mayor)
                        cota = nivel(modelo, catalogo)["elevation"] + modelo["base_offset"] + medida["cota_superior"]
                        texto = f"PAVIMENTO SOBRE PLOTS {cota:+.2f}".replace(".", ",")
                        rotulo = espacio.add_text(texto, dxfattribs={
                            "layer": entidad.dxf.layer, "height": 0.15,
                            "insert": (centro[0] + modelo["origin_xy"][0], centro[1] + modelo["origin_xy"][1] + 0.3)})
                        _xdata(espacio, rotulo, {"kind": PAVIMENTO, "derived": True, "roof_id": modelo["id"],
                                                 "level_id": modelo["level_id"]})
                        self.nuevas.append(rotulo)
                    from .cubiertas_estructura_cad import dibujar as dibujar_estructura
                    self.nuevas.extend(dibujar_estructura(
                        espacio, entidad, modelo, nivel(modelo, catalogo)['elevation']))
                    from .cubiertas_pluviales_cad import dibujar as dibujar_pluviales

                    self.nuevas.extend(dibujar_pluviales(
                        espacio, entidad, modelo, nivel(modelo, catalogo)["elevation"]))
                    from .cubiertas_representacion_cad import dibujar as dibujar_representacion

                    self.nuevas.extend(dibujar_representacion(
                        espacio, entidad, modelo, nivel(modelo, catalogo)["elevation"]))
                    self.nuevas.extend(HC.dibujar(
                        espacio, entidad, modelo, nivel(modelo, catalogo)["elevation"]))
            else:
                for entidad in self.nuevas:
                    reenlazar(espacio, entidad)
                for entidad, _antes, modelo, _puntos, _marco in self.cambios:
                    if modelo["kind"] == "roof":
                        entidad.set_points(
                            [
                                [p[i] + modelo["origin_xy"][i] for i in range(2)]
                                for p in modelo["solution"]["outer"]
                            ],
                            format="xy",
                        )
                        entidad.dxf.elevation = (
                            nivel(modelo, load(documento))["elevation"] + modelo["base_offset"]
                        )
                        from .frame import set_frame

                        set_frame(entidad)
            for entidad, _antes, modelo, _puntos, _marco in self.cambios:
                if modelo["kind"] != "roof":
                    continue
                nombre = PREFIJO_GRUPO + entidad.dxf.handle
                if nombre not in documento.doc.groups:
                    documento.doc.groups.new(nombre)
                grupo = documento.doc.groups.get(nombre)
                grupo.set_data(
                    [entidad, *[e for e in self.nuevas if metadata(e)["roof_id"] == modelo["id"]
                                and metadata(e)["kind"] not in HC.DERIVADOS]]
                )
                grupo.dxf.selectable = 1
            for identificador, miembros in HC.grupos(self.nuevas).items():
                nombre = PREFIJO_GRUPO + "P_" + identificador
                if nombre not in documento.doc.groups:
                    documento.doc.groups.new(nombre)
                grupo = documento.doc.groups.get(nombre)
                grupo.set_data(miembros)
                grupo.dxf.selectable = 1
            diccionario = documento.doc.rootdict.get("ACAD_GROUP")
            for nombre, (grupo, _miembros) in self.grupos.items():
                if not list(grupo) and diccionario is not None:
                    diccionario.discard(nombre)
            documento.dirty = True
            completado = True
        finally:
            if not completado:
                self.undo(documento)

    def undo(self, documento):
        from . import frame

        espacio = documento.doc.modelspace()
        for nombre, grupo in list(documento.doc.groups):
            if nombre.startswith(PREFIJO_GRUPO):
                grupo.clear()
                if nombre not in self.grupos:
                    documento.doc.groups.delete(nombre)
        for entidad in self.nuevas:
            if entidad.is_alive and entidad.dxf.owner is not None:
                espacio.unlink_entity(entidad)
        for entidad in self.anteriores:
            reenlazar(espacio, entidad)
        for entidad, anterior, _nuevo, puntos, marco in self.cambios or ():
            if not entidad.is_alive:
                continue
            if puntos is not None:
                entidad.set_points(puntos, format="xyb")
            _xdata(espacio, entidad, anterior)
            for clave, valor in self.propiedades[entidad.dxf.handle].items():
                if valor is None:
                    entidad.dxf.discard(clave)
                else:
                    entidad.dxf.set(clave, valor)
            if marco is None:
                if entidad.has_xdata(frame.FRAME_APPID):
                    entidad.discard_xdata(frame.FRAME_APPID)
            else:
                entidad.set_xdata(frame.FRAME_APPID, marco)
        for nombre, (grupo, miembros) in self.grupos.items():
            documento.doc.rootdict["ACAD_GROUP"][nombre] = grupo
            grupo.set_data([e for e in miembros if e.is_alive and e.dxf.owner is not None])
        for orden in reversed(self.capas_representacion or ()):
            if not any(e.dxf.layer == orden.layer_name for e in espacio):
                orden.undo(documento)
        if (
            self.capa_creada
            and C.CAPA in documento.doc.layers
            and not any(e.dxf.layer == C.CAPA for e in espacio)
        ):
            documento.doc.layers.remove(C.CAPA)
        documento.dirty = True


def red_pendiente(modelo):
    """True si la cubierta tiene pluviales activos sin resolver."""
    config = modelo.get("drainage") or {}
    return bool(config.get("enabled")) and (
        config.get("sizing_status") or {}).get("state") == "pendiente"


def avisos_pluviales(dibujo, omitir=()):
    """[(entidad, texto)] de las cubiertas cuya red no se dibuja ni se exporta, y de los
    petos que conviene revisar (``C.avisos_peto``)."""
    salida = []
    for entidad in entidades_de_orden(dibujo):
        datos = metadata(entidad) or {}
        if entidad.dxf.handle not in omitir and datos.get("kind") == "roof":
            from .cubiertas_acabado import avisos as avisos_acabado
            from .cubiertas_formacion import avisos as avisos_formacion
            from .levels import load

            elevacion = next((n["elevation"] for n in load(dibujo)["levels"] if n["id"] == datos.get("level_id")), 0.0)
            avisos = ((C.avisos_peto(datos) if datos.get("parapet") else []) + avisos_formacion(datos)
                      + avisos_acabado(datos, elevacion))
            salida += [(entidad, f"{datos.get('name') or 'Cubierta ' + datos['id'][:8]}: {aviso}")
                       for aviso in avisos]
        if entidad.dxf.handle not in omitir and datos.get("kind") == "roof" and red_pendiente(datos):
            salida.append((entidad, f"Cubierta {datos.get('name') or datos['id'][:8]}: red de pluviales "
                           "pendiente; no se exporta ninguna pieza. "
                           + "; ".join(datos["drainage"]["sizing_status"]["issues"])))
    return salida


def elementos(dibujo, omitir=(), cuerpos=None):
    from .exchange import crear_elemento as _element
    from .levels import load

    fuentes = [
        e
        for e in entidades_de_orden(dibujo)
        if e.dxf.handle not in omitir and (metadata(e) or {}).get("kind") == "roof"
    ]
    if not fuentes:
        return []
    catalogo = load(dibujo)
    resultado = []
    for entidad in fuentes:
        modelo = leer(entidad, catalogo)
        planta = nivel(modelo, catalogo)
        caras, volumen = C.solido(modelo, planta["elevation"])
        cantidades = C.medir(modelo)
        cotas = [p[2] for cara, _patios in caras for p in cara]
        registro = {**modelo, "height": max(cotas) - min(cotas), "base": min(cotas)}
        elemento = _element(
            modelo["id"],
            "IfcRoof",
            registro,
            caras,
            volumen,
            cantidades["area_planta"],
            planta["name"],
        )
        elemento["params"].update(
            roof_source=deepcopy(modelo),
            thickness=modelo["thickness"]["value"],
            thickness_direction=modelo["thickness"]["direction"],
        )
        elemento["quantities"] = {
            "GrossArea": cantidades["area_faldones"],
            "NetArea": cantidades["area_faldones"],
            "GrossVolume": volumen,
            "NetVolume": volumen,
        }
        piezas = []
        if modelo.get("openings"):
            from .cubiertas_huecos import perdida
            from .cubiertas_huecos_modelo import elementos as elementos_huecos
            from .cubiertas_huecos_modelo import huecos_de
            from .geom.solido_afin import frontera

            huecos = huecos_de(modelo, planta["elevation"])
            if huecos:
                quitado = perdida(modelo)
                elemento["openings"] = huecos
                elemento["quantities"].update(NetArea=cantidades["area_faldones"] - quitado["area_faldones"],
                                              GrossVolume=volumen + quitado["volumen"])
                cantidades["area_huecos"] = quitado["area_faldones"]
                cantidades["volumen_material"] = volumen
                if cuerpos is not None:
                    cuerpos[elemento["id"]] = {"faces": frontera(C.celdas_cubierta(modelo, planta["elevation"]))[0]}
            piezas = elementos_huecos(modelo, planta, cuerpos)
        elemento["psets"]["ARQ_Cubierta"] = cantidades
        if modelo.get("formation"):
            from . import cubiertas_formacion as F

            cantidades["formacion_pendientes"] = {
                "pendiente_pct": modelo["formation"]["slope"] * 100,
                "cazoletas": len(modelo["formation"]["drains"]),
                "espesor_maximo": F.espesor_maximo(modelo),
            }
            if F.avisos(modelo):
                cantidades["aviso"] = "; ".join(F.avisos(modelo))
        elemento["enums"] = {
            "PredefinedType": "FLAT_ROOF" if modelo["mode"] == "flat" else "FREEFORM"
        }
        resultado.append(elemento)
        resultado.extend(piezas)
        if modelo.get("parapet"):
            resultado.append(_peto(modelo, planta))
        if modelo.get("raised_finish"):
            resultado.append(_acabado(modelo, planta))
        from .cubiertas_estructura_cad import elementos as elementos_estructura
        resultado.extend(elementos_estructura(modelo, planta))
        from .cubiertas_pluviales_cad import elementos as elementos_pluviales

        resultado.extend(elementos_pluviales(modelo, planta))
    return resultado


def _peto(modelo, planta):
    """El peto perimetral de la cubierta: un IfcWall PARAPET propio, entre el borde de la
    cubierta (con su vuelo) y el contorno a su espesor, apoyado en la cara superior de
    los faldones y con la coronación horizontal (``C.celdas_peto``)."""
    from .exchange import crear_elemento as _element
    from .geom.solido_afin import frontera

    peto = modelo["parapet"]
    celdas, exterior, _interior, coronacion, franja = C.celdas_peto(modelo, planta["elevation"])
    caras, volumen = frontera(celdas)
    huella = math.fsum(C.D.area(p) for p in franja)
    base = min(v[2] for cara, _h in caras for v in cara)
    datos = {"name": f"Peto de {modelo['name'].lower()}", "height": coronacion - base, "base": base,
             "thickness": peto["thickness"], "material": modelo.get("parapet_material") or "Fábrica de ladrillo"}
    elemento = _element(modelo["id"] + "-peto", "IfcWall", datos, caras, volumen, huella, planta["name"])
    elemento["enums"] = {"PredefinedType": "PARAPET"}
    elemento["host"] = modelo["id"]
    elemento["psets"].setdefault("Pset_WallCommon", {}).update(IsExternal=True)
    elemento["psets"]["ARQ_IngeCAD"].update(Cubierta=modelo["id"], Categoria="peto de cubierta")
    con = C.lados_con_peto(modelo)
    largo = math.fsum(math.dist(a, b) for k, (a, b) in enumerate(zip(exterior, exterior[1:] + exterior[:1]))
                      if con[k % len(con)])
    elemento["quantities"] = {"Length": largo, "Height": coronacion - base, "Width": peto["thickness"],
                              "GrossFootprintArea": huella, "NetVolume": volumen,
                              "GrossSideArea": volumen / peto["thickness"], "NetSideArea": volumen / peto["thickness"]}
    elemento["psets"]["ARQ_IngeCAD"].update(AlturaSobreCubierta=peto["height"], Coronacion=coronacion,
                                            Lados=", ".join(str(k) for k, c in enumerate(con, 1) if c))
    if C.avisos_peto(modelo):
        elemento["psets"]["ARQ_IngeCAD"]["Aviso"] = "; ".join(C.avisos_peto(modelo))
    elemento["footprint"] = [[list(map(list, p)), []] for p in franja]
    return elemento


def _acabado(modelo, planta):
    """El pavimento elevado sobre plots: un IfcCovering FLOORING horizontal, por dentro del
    peto, sobre la formación de pendientes (``cubiertas_acabado``)."""
    from . import cubiertas_acabado as A
    from .exchange import crear_elemento as _element
    from .geom.solido_afin import frontera, horizontal

    acabado = modelo["raised_finish"]
    medida = A.medidas(modelo)
    base = planta["elevation"] + modelo["base_offset"]
    origen = modelo["origin_xy"]
    piezas = [[(p[0] + origen[0], p[1] + origen[1]) for p in pieza] for pieza in medida["piezas"]]
    abajo, arriba = horizontal(base + medida["cota_inferior"]), horizontal(base + medida["cota_superior"])
    caras, volumen = frontera([(pieza, abajo, arriba) for pieza in piezas])
    datos = {"name": f"Pavimento sobre plots de {modelo['name'].lower()}", "height": acabado["thickness"],
             "base": base + medida["cota_inferior"], "thickness": acabado["thickness"],
             "material": acabado["material"]}
    elemento = _element(modelo["id"] + "-acabado", "IfcCovering", datos, caras, volumen, medida["area"],
                        planta["name"])
    elemento["enums"] = {"PredefinedType": "FLOORING"}
    elemento["host"] = modelo["id"]
    elemento["params"]["roof_finish"] = True
    elemento["quantities"] = {"Width": acabado["thickness"], "GrossArea": medida["area"],
                              "NetArea": medida["area"], "NetVolume": volumen}
    elemento["psets"]["ARQ_IngeCAD"].update(
        Cubierta=modelo["id"], Categoria="pavimento elevado sobre plots",
        CotaAcabado=base + medida["cota_superior"], PlotMinimo=medida["plot_minimo"],
        PlotMaximo=medida["plot_maximo"], ModuloBaldosa=acabado["module"], PlotsEstimados=medida["plots"])
    avisos = A.avisos(modelo, planta["elevation"])
    if avisos:
        elemento["psets"]["ARQ_IngeCAD"]["Aviso"] = "; ".join(avisos)
    elemento["footprint"] = [[list(map(list, p)), []] for p in piezas]
    return elemento


def notificar_pendientes(ctx):
    documento = getattr(ctx, "document", None)
    aviso = getattr(documento, "_arq_aviso_cubiertas", None)
    if aviso:
        documento._arq_aviso_cubiertas = None
        ctx.echo("ARQBIM-CTEX: " + aviso)

guardar_datos_bim = _xdata
