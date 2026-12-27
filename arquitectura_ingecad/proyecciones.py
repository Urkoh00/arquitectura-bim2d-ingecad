# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: proyecciones auxiliares de plantas vecinas, derivadas del modelo y reversibles.
from .indice_orden import entidades as entidades_de_orden
import hashlib
import json
import uuid

from core.actions import AddEntityCommand, EraseCommand
from core.commands import Command
from core.layers import LayerPropertyCommand, NewLayerCommand

from .architectural import guardar_datos_bim as _xdata, metadata
from .capas_dxf import bloqueada
from .geom.soldadura import TOLERANCIA
from .incidencias_ejecucion import ERRORES_DATOS, primero

CONJUNTO = 'arq_projection_set'
DETALLE = 'arq_projection_detail'
TRAZOS = 'ARQ-TRAZOS'
CAPAS = {'arriba': 'ARQ-PROYECCION-SUPERIOR', 'abajo': 'ARQ-PROYECCION-INFERIOR'}


def huella(datos):
    contenido = json.dumps(datos, sort_keys=True, ensure_ascii=False,
                           allow_nan=False, separators=(',', ':'))
    return hashlib.sha256(contenido.encode('utf-8')).hexdigest()


def conjuntos(dibujo):
    return [(e, r) for e in entidades_de_orden(dibujo)
            if (r := metadata(e) or {}).get('kind') == CONJUNTO]


def entidades(dibujo, identidad):
    return [e for e in dibujo.modelspace()
            if (metadata(e) or {}).get('projection_id') == identidad
            or ((metadata(e) or {}).get('kind') == CONJUNTO
                and metadata(e).get('id') == identidad)]


def calcular(dibujo, nivel_id, *, encima=True, debajo=True):
    """La planta superior es la siguiente por cota; una escalera llega por su cota real."""
    from . import escaleras, levels, slabs

    catalogo = levels.load(dibujo)
    niveles = sorted(catalogo['levels'], key=lambda n: (n['elevation'], n['id']))
    nivel = primero((n for n in niveles if n['id'] == nivel_id), 'El nivel no existe')
    superiores = [n for n in niveles if n['elevation'] > nivel['elevation'] + TOLERANCIA]
    superior = superiores[0] if superiores else None
    trazos = []

    def anadir(puntos, papel, fuente, lado, cerrado=True):
        trazos.append({'puntos': [list(p[:2]) for p in puntos], 'cerrado': cerrado,
                       'papel': papel, 'fuente': fuente, 'lado': lado})

    for entidad in dibujo.modelspace():
        registro = metadata(entidad) or {}
        clase = registro.get('kind')
        if encima and clase == 'slab' and superior is not None:
            forjado = slabs.read(entidad)
            cima = forjado['base'] + forjado['thickness']
            # El vínculo conserva los desfases del forjado; la cota evita proyectar algo situado debajo.
            vinculado = forjado.get('level_id') == superior['id']
            coincide_cota = abs(cima - superior['elevation']) <= TOLERANCIA
            if (vinculado or coincide_cota) and cima > nivel['elevation'] + TOLERANCIA:
                anadir(forjado['outer'], 'forjado', registro['id'], 'arriba')
                for hueco in forjado['holes']:
                    anadir(hueco, 'hueco', registro['id'], 'arriba')
        elif debajo and clase == 'stair':
            escalera = escaleras.leer(entidad)
            if (escalera['base'] < nivel['elevation'] - TOLERANCIA
                    and abs(escalera['base'] + escalera['rise'] - nivel['elevation']) <= TOLERANCIA):
                for poligono in escaleras.huella_planta(escalera):
                    anadir(poligono, 'escalera', registro['id'], 'abajo')
        elif encima and clase == 'roof':
            from .cubiertas_cad import leer
            cubierta = leer(entidad, catalogo)
            origen = primero((n for n in niveles if n['id'] == cubierta['level_id']))
            cota = origen['elevation'] + cubierta['base_offset']
            limite = superior['elevation'] if superior else float('inf')
            if nivel['elevation'] + TOLERANCIA < cota <= limite + TOLERANCIA:
                # La solución ya incluye los vuelos; no se vuelve a resolver el esqueleto.
                origen_xy = cubierta['origin_xy']
                for indice, contorno in enumerate([cubierta['solution']['outer'], *cubierta['solution']['holes']]):
                    puntos = [(p[0] + origen_xy[0], p[1] + origen_xy[1]) for p in contorno]
                    anadir(puntos, 'alero' if indice == 0 else 'hueco', registro['id'], 'arriba')
    trazos.sort(key=lambda t: (t['fuente'], t['papel'], json.dumps(t['puntos'])))
    entrada = {'nivel': nivel, 'superior': superior, 'encima': bool(encima),
               'debajo': bool(debajo), 'trazos': trazos}
    return {'trazos': trazos, 'input_fingerprint': huella(entrada)}


def estado(dibujo, registro):
    try:
        actual = calcular(dibujo, registro['level_id'], encima=registro['encima'],
                          debajo=registro['debajo'])
        detalles = [e for e in entidades(dibujo, registro['id'])
                    if (metadata(e) or {}).get('kind') == DETALLE]
        esperados = registro.get('drawing_handles', [])
        if (actual['input_fingerprint'] != registro.get('input_fingerprint')
                or set(esperados) != {e.dxf.handle for e in detalles}):
            return 'obsoleta'
        from .vistas_trazado import equivalentes, forma
        if any(not equivalentes(forma(e, (0, 0)), metadata(e).get('forma_generada')) for e in detalles):
            return 'obsoleta'
        return 'al día'
    except ERRORES_DATOS:
        return 'obsoleta'


class TipoTrazo(Command):
    name = 'ARQ tipo de trazo auxiliar'

    def do(self, documento):
        self.creado = TRAZOS not in documento.doc.linetypes
        if self.creado:
            documento.doc.linetypes.new(TRAZOS, dxfattribs={
                'description': 'Trazos de proyección', 'pattern': [0.30, 0.20, -0.10]})

    def undo(self, documento):
        if self.creado and not any(c.dxf.linetype == TRAZOS for c in documento.doc.layers):
            documento.doc.linetypes.remove(TRAZOS)


def aplicar(ctx, nivel_id=None, *, encima=None, debajo=None, imprimible=None, eliminar=False):
    from .compat import require_document
    from .cotas import capa_de
    from .levels import load
    from .transactions import SafeArchitecturalCommand

    dibujo = require_document(ctx).doc
    nivel_id = nivel_id or load(dibujo)['active']
    existentes = [(e, r) for e, r in conjuntos(dibujo) if r['level_id'] == nivel_id]
    if len(existentes) > 1:
        raise ValueError('Hay proyecciones duplicadas en ese nivel; revise las copias')
    anterior = existentes[0][1] if existentes else {}
    identidad = anterior.get('id') or uuid.uuid4().hex
    opciones = {k: anterior.get(k, defecto) if valor is None else bool(valor)
                for k, valor, defecto in (('encima', encima, True), ('debajo', debajo, True),
                                          ('imprimible', imprimible, False))}
    calculo = calcular(dibujo, nivel_id, encima=opciones['encima'], debajo=opciones['debajo'])
    anteriores = entidades(dibujo, identidad)
    capas = {lado: capa_de(dibujo, nivel_id, prefijo) for lado, prefijo in CAPAS.items()}
    if any(bloqueada(dibujo, nombre) for nombre in capas.values()):
        raise ValueError('La capa de proyecciones está bloqueada')
    pasos = []
    if not eliminar:
        pasos.append(TipoTrazo())
        for nombre in capas.values():
            if nombre not in dibujo.layers:
                pasos.append(NewLayerCommand(nombre, color=8, linetype=TRAZOS, lineweight=13))
                pasos.append(LayerPropertyCommand(nombre, 'plot', opciones['imprimible']))
            elif imprimible is not None:
                pasos.append(LayerPropertyCommand(nombre, 'plot', opciones['imprimible']))
    if anteriores:
        pasos.append(EraseCommand(anteriores))
    if not eliminar:
        dibujos = []
        for trazo in calculo['trazos']:
            def crear(espacio, trazo=trazo):
                entidad = espacio.add_lwpolyline(trazo['puntos'], close=trazo['cerrado'])
                from .vistas_trazado import forma
                registro = {'kind': DETALLE, 'schema': 1, 'projection_id': identidad,
                            'source_id': trazo['fuente'], 'role': trazo['papel'],
                            'display_level_id': nivel_id, 'forma_generada': forma(entidad, (0, 0))}
                return _xdata(espacio, entidad, registro)
            comando = AddEntityCommand('ARQ trazo de proyección', crear, layer=capas[trazo['lado']])
            dibujos.append(comando)
            pasos.append(comando)

        def crear_ancla(espacio):
            registro = {'kind': CONJUNTO, 'schema': 1, 'id': identidad, 'level_id': nivel_id,
                        **opciones, 'input_fingerprint': calculo['input_fingerprint'],
                        'drawing_handles': [c.entity.dxf.handle for c in dibujos]}
            ancla = espacio.add_point((0, 0), dxfattribs={'invisible': 1})
            return _xdata(espacio, ancla, registro)
        pasos.append(AddEntityCommand('ARQ ancla de proyecciones', crear_ancla, layer=capas['arriba']))
    if pasos:
        ctx.execute(SafeArchitecturalCommand('ARQ proyecciones de plantas', pasos))
    return identidad

guardar_datos_bim = _xdata
