# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Valores por defecto del dibujo, catálogo de tipos de muro y usos (PARAMETROSARQ, TIPOSMURO,
#   USOSARQ).
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Drawing-scoped architectural defaults, in native DXF root dictionary.

No global JSON or machine-specific path: the drawing carries its defaults.
The XRECORD is written in reversible IngeCAD history commands.
"""
from __future__ import annotations
import copy
import json
import math
import csv
import shlex
from core.commands import Command
from . import openings as OP
from .incidencias_ejecucion import ERRORES_DATOS, ERRORES_ORDEN
from .indice_orden import memoria_lectura

KEY = 'ARQUITECTURA_PARAMETROS'
TIPOS_EDIFICIO_CEE = ('ViviendaUnifamiliar', 'BloqueDeViviendaCompleto', 'ViviendaIndividualEnBloque',
                      'EdificioUsoTerciario', 'LocalUsoTerciario')
# Altura por defecto de muros y pilares: 3,00 m (propietario, 19-11-2026), la
# altura de planta habitual entre caras superiores de forjado; es la misma
# convención de cota de los programas de cálculo (la cota de una planta es la
# cara superior de su forjado estructural).
DEFAULTS = {
    'schema': 1,
    'wall': {'thickness': 0.30, 'height': 3.00, 'base': 0.0,
             'reference': 'eje', 'name': 'Muro', 'type_name': 'Muro genérico',
             'material': 'Sin definir', 'level': 'Planta baja', 'wall_category':'fachada'},
    'column': {'shape': 'rect', 'width': 0.30, 'depth': 0.30, 'radius': 0.15, 'rotation': 0.0,
               'height': 3.00, 'base': 0.0, 'name': 'Pilar',
               'type_name': 'Pilar genérico', 'material': 'Hormigón armado',
               'level': 'Planta baja', 'cover': 0.07, 'cover_type': '',
               'cover_material': 'Partición de recubrimiento', 'insulation_mode': 'auto',
               'insulation_thickness': 0.05, 'insulation_material': 'Aislamiento'},
    'door': {'width': 0.90, 'height': 2.10, 'sill': 0.0},
    # Three classifications that must not be mixed (user's notes 07/11/2026):
    #   tipo_edificio_cee: <TipoDeEdificio> of the energy certificate XML
    #     (ViviendaUnifamiliar, BloqueDeViviendaCompleto, ViviendaIndividualEnBloque,
    #     EdificioUsoTerciario, LocalUsoTerciario; v2.1/v2.2, to check against v3.0);
    #   uso_dbhe: «residencial privado» or «otros usos» (DB-HE, Anejo D), the
    #     latter with load (baja/media/alta) and hours (8/12/16/24);
    #   uso_dbsi: DB-SI use (Residencial Vivienda, Administrativo, Docente, ...),
    #     never deduced from the other two.
    'usos': {'tipo_edificio_cee': 'ViviendaUnifamiliar', 'uso_dbhe': 'residencial privado',
             'carga_dbhe': '', 'horario_dbhe': '', 'uso_dbsi': 'Residencial Vivienda'},
    'window': {clave: OP.DEFAULTS['window'][clave] for clave in ('width', 'height', 'sill')},
    # Forjados (FORJADO, v1.49.01): espesor y cara superior respecto del nivel,
    # en metros; la clase decide el tipo IFC (forjado, solera o cubierta plana).
    'slab': {'thickness': 0.20, 'top_offset': 0.0, 'name': 'Forjado', 'material': 'Sin definir',
             'slab_kind': 'forjado'},
    # Cubiertas (CUBIERTAARQ, v1.49.01), en metros: «inclinada» genera faldones
    # con la pendiente (tanto por uno: 0,50 = 50 %) y el vuelo de los aleros;
    # «plana» genera una cubierta de pendiente cero con su propio espesor y
    # vuelo. ``base_offset`` es la cota de los aleros sobre el nivel.
    'roof': {'roof_mode': 'inclinada', 'name': 'Cubierta', 'material': 'Sin definir',
             'base_offset': 3.0, 'slope': 0.50, 'overhang': 0.0, 'thickness': 0.20,
             'flat_thickness': 0.35, 'flat_overhang': 0.0},
    # General options: the way of working (user, 9-11-2026).
    #   usar_usos: True = rooms are classified by their «Uso» (the name is
    #     free text and does not change the classification); False = by
    #     their name, and the use is not asked for.
    #   cota_minima: COTAMUROS leaves out of the chain the distances shorter
    #     than this (0 = all), as the user's old CT order did with 0,15.
    #   lineas: LINEASAMURO's reading of old plans: the layers of wall faces,
    #     columns and carpentry ([] = recognised by their names) and how far
    #     the faces of an old wall may stray from parallel (m).
    #   norte: where true north lies in the drawing, degrees clockwise from
    #     the drawing's +Y axis (0 = north is up). Same convention as
    #     IngeTrazo's Tools > North, which receives it (v1.34).
    #   armarios_superficie_util: 'computan' (por defecto) = la planta de los
    #     armarios adosados es superficie útil: el Decreto 10/2019 de
    #     Extremadura (art. 2.3), la normativa por defecto del plugin, solo
    #     descuenta tabiquería y divisiones, pilares y conductos de más de
    #     100 cm², suelo de menos de 1,50 m de altura libre y la escalera, y
    #     trata los armarios como mobiliario (anexo I, 2.1.A); también la
    #     habitabilidad de Baleares los incluye. 'descuentan' = el armario es
    #     una división interior fija (vivienda protegida de Madrid, tasación).
    #     Solo cambia la superficie útil del recinto: el IfcSpace llega siempre
    #     a las caras de los muros, como piden los programas de cálculo (v1.37).
    #   vista_relleno, vista_color, grosor_*: aspecto de SECCIONARQ y
    #     ALZADOARQ (v1.48.3): lo cortado se rellena de un gris de la gama
    #     (por defecto claro: el negro es duro) o se raya en diagonal o
    #     cruzado; grosores en mm de lo cortado, de la línea de tierra y de lo
    #     visto (los niveles van siempre a 0,13).
    'general': {'escala': 50, 'precision_medidas': 'cm', 'usar_usos': False, 'cota_minima': 0.05, 'norte': 0.0,
                'zona_cte': '',
                'severidad_verano': None,
                # Datos de partida de PROYECTOARQ (v1.49.02): emplazamiento y
                # origen de la zona (Anejo B o manual); véase datos_partida.py.
                'emplazamiento': {'provincia': '', 'municipio': '', 'altitud': None, 'origen_zona': ''},
                'datos_partida_confirmados': False,
                # K y qsol,jul (HEGLOBAL, v1.49.03): intervención, grupos de ψ y
                # U declaradas de suelos y cubierta; véase he_global.DEFECTOS.
                'he_global': {'intervencion': 'nueva', 'psi': {}, 'u_suelo_terreno': None,
                              'u_suelo_aire': None, 'u_cubierta': None, 'u_forjado_unidades': None, 'referencia': ''},
                # Radón, fachadas, instalaciones y bomberos (DATOSCTE, v1.49.29):
                # solo lo declarado; véase datos_cte.defectos().
                'datos_cte': {},
                # partidas de la base asignadas a cada grupo y huecos que se descuentan (mediciones.py).
                'mediciones': {},
                'g_objetivo': None,
                'materiales_constructivos': {},
                'armarios_superficie_util': 'computan',
                'vista_relleno': 'color', 'vista_color': 9,
                'grosor_corte': 0.50, 'grosor_tierra': 0.70, 'grosor_visto': 0.18,
                'lineas': {'muros': [], 'pilares': [], 'carpinteria': [], 'paralelismo': 0.005}},
    # Wall types (IfcWallType). Each one is a list of layers, from the
    # DRAWN face (the reference line) toward the body of the wall; its
    # thickness is the sum of the layers. MURO asks for the TOTAL thickness
    # first and offers the types that have it. Editable per drawing with
    # TIPOSMURO (also from a CSV file). Sources of the defaults:
    #   Termoarcilla: blocks 30 x 19 cm, 14/19/24/29 cm thick (Hispalyt).
    #   Plasterboard partitions: designation total/stud, 1x15 or 2x12.5
    #   boards per face (a manufacturer's partition guide, 2022).
    'opening_types': [],
    # Tipologías de pilares, forjados y cubiertas (TIPOLOGIAS, v1.49.04); los
    # muros y huecos siguen en wall_types y opening_types. Véase tipologias.py.
    'column_types': [],
    'slab_types': [],
    'roof_types': [],
    'wall_types': [
        {'name': 'PYL 78/48', 'wall_category':'particion', 'layers': [[0.015, 'Placa de yeso laminado'], [0.048, 'Montante 48 + lana mineral'], [0.015, 'Placa de yeso laminado']]},
        {'name': 'PYL 98/48', 'wall_category':'particion', 'layers': [[0.025, 'Placa de yeso laminado 2x12,5'], [0.048, 'Montante 48 + lana mineral'], [0.025, 'Placa de yeso laminado 2x12,5']]},
        {'name': 'PYL 100/70', 'wall_category':'particion', 'layers': [[0.015, 'Placa de yeso laminado'], [0.070, 'Montante 70 + lana mineral'], [0.015, 'Placa de yeso laminado']]},
        {'name': 'PYL 120/70', 'wall_category':'particion', 'layers': [[0.025, 'Placa de yeso laminado 2x12,5'], [0.070, 'Montante 70 + lana mineral'], [0.025, 'Placa de yeso laminado 2x12,5']]},
        {'name': 'PYL 120/90', 'wall_category':'particion', 'layers': [[0.015, 'Placa de yeso laminado'], [0.090, 'Montante 90 + lana mineral'], [0.015, 'Placa de yeso laminado']]},
        {'name': 'PYL 140/90', 'wall_category':'particion', 'layers': [[0.025, 'Placa de yeso laminado 2x12,5'], [0.090, 'Montante 90 + lana mineral'], [0.025, 'Placa de yeso laminado 2x12,5']]},
        {'name': 'Partición LHD 7 guarnecida', 'wall_category':'particion', 'layers': [[0.015, 'Guarnecido de yeso'], [0.070, 'Ladrillo hueco doble'], [0.015, 'Guarnecido de yeso']]},
        {'name': 'Termoarcilla 14', 'layers': [[0.14, 'Bloque Termoarcilla']]},
        {'name': 'Termoarcilla 19', 'layers': [[0.19, 'Bloque Termoarcilla']]},
        {'name': 'Termoarcilla 24', 'layers': [[0.24, 'Bloque Termoarcilla']]},
        {'name': 'Termoarcilla 29', 'layers': [[0.29, 'Bloque Termoarcilla']]},
        {'name': 'Fachada caravista + aislamiento + LHD (ejemplo)', 'layers': [
            [0.115, 'Ladrillo cara vista'], [0.010, 'Enfoscado de mortero'], [0.050, 'Lana mineral'],
            [0.070, 'Ladrillo hueco doble'], [0.015, 'Guarnecido de yeso']]},
    ],
}

# Los valores iniciales son tipos nuevos. Los catálogos guardados sin el
# campo de orden se conservan al cargar, para no voltear sus dibujos.
for _tipo_inicial in DEFAULTS['wall_types']:
    _tipo_inicial['orden_capas'] = (
        'cara-dibujada' if _tipo_inicial.get('wall_category') == 'particion'
        else 'exterior-interior'
    )
del _tipo_inicial


def _drawing(document):
    drawing = getattr(document, 'doc', document)
    if drawing is None or not hasattr(drawing, 'rootdict'):
        raise ValueError('No hay un documento DXF activo')
    return drawing

def _raw(drawing):
    rec = drawing.rootdict.get(KEY)
    if rec is None:
        return None
    return ''.join(str(t.value) for t in rec.tags if t.code in (1, 3))

def load_defaults(document):
    saved = _raw(_drawing(document))
    result = copy.deepcopy(DEFAULTS)
    if saved:
        payload = json.loads(saved)
        if not isinstance(payload, dict):
            raise ValueError('Configuración ARQ mal formada')
        for key in ('wall','column','door','window','slab','roof','usos','general'):
            data = payload.get(key, {})
            if isinstance(data,dict):
                result[key].update({k:v for k,v in data.items() if k in result[key]})
        lineas = (payload.get('general') or {}).get('lineas')
        if isinstance(lineas, dict):
            result['general']['lineas'] = {**DEFAULTS['general']['lineas'],
                                           **{k: v for k, v in lineas.items() if k in DEFAULTS['general']['lineas']}}
        result['opening_types']=copy.deepcopy(payload.get('opening_types',[]))
        for clave in ('column_types', 'slab_types', 'roof_types'):
            result[clave] = copy.deepcopy(payload.get(clave, []))
        types = payload.get('wall_types')
        if isinstance(types, list):
            result['wall_types'] = [t for t in types if isinstance(t, dict)]
    result['wall_types'] = [normalise_type(t) for t in result['wall_types']]
    validate_defaults(result)
    return result

@memoria_lectura
def general_options(document):
    """The drawing's general options; the defaults when there is no drawing
    or its configuration cannot be read (never an error for a reader)."""
    try:
        return dict(load_defaults(document)['general'])
    except ERRORES_DATOS:
        return dict(DEFAULTS['general'])


#: Clases de cubierta de PARAMETROSARQ: (etiqueta, valor).
MODOS_CUBIERTA = (('Inclinada (faldones)', 'inclinada'), ('Plana', 'plana'))


def _finito(valor, ruta, minimo=None, estricto=False):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
        raise ValueError(f'{ruta}: número finito en metros')
    if minimo is not None and (valor <= minimo if estricto else valor < minimo):
        raise ValueError(f"{ruta}: debe ser {'mayor que' if estricto else 'al menos'} {minimo:g}")


def _validar_forjado_y_cubierta(values):
    from .slabs import KINDS
    forjado = values.get('slab') or DEFAULTS['slab']
    _finito(forjado['thickness'], 'slab.thickness', 0.0, True)
    _finito(forjado['top_offset'], 'slab.top_offset')
    if forjado['slab_kind'] not in KINDS:
        raise ValueError('slab.slab_kind: ' + ', '.join(KINDS))
    cubierta = values.get('roof') or DEFAULTS['roof']
    if cubierta['roof_mode'] not in [v for _n, v in MODOS_CUBIERTA]:
        raise ValueError('roof.roof_mode: inclinada o plana')
    _finito(cubierta['base_offset'], 'roof.base_offset')
    _finito(cubierta['slope'], 'roof.slope', 0.0, True)
    for clave in ('thickness', 'flat_thickness'):
        _finito(cubierta[clave], 'roof.' + clave, 0.0, True)
    for clave in ('overhang', 'flat_overhang'):
        _finito(cubierta[clave], 'roof.' + clave, 0.0)


def parametros_forjado(defaults):
    """Valores iniciales de la ficha de FORJADO (copia)."""
    return dict(defaults.get('slab') or DEFAULTS['slab'])


def parametros_cubierta(defaults):
    """Argumentos de ``cubiertas.crear_fuente`` según PARAMETROSARQ (sin nivel ni geometría)."""
    r = {**DEFAULTS['roof'], **(defaults.get('roof') or {})}
    plana = r['roof_mode'] == 'plana'
    return {'desfase': float(r['base_offset']),
            'pendiente': 0.0 if plana else float(r['slope']),
            'vuelo': float(r['flat_overhang'] if plana else r['overhang']),
            'espesor': float(r['flat_thickness'] if plana else r['thickness']),
            'nombre': r['name'] or 'Cubierta', 'material': r['material'] or 'Sin definir',
            'modo': 'flat' if plana else 'automatic'}


def validate_defaults(values):
    catalog=values.get('opening_types',[])
    if not isinstance(catalog,list):raise ValueError('Catálogo de carpinterías no válido')
    names=set()
    from . import openings as OP
    for t in catalog:
        if not isinstance(t,dict)or not isinstance(t.get('name'),str)or not t['name'].strip()or t['name'].casefold()in names or t.get('type')not in OP.TYPES or not isinstance(t.get('values'),dict):raise ValueError('Tipo de carpintería no válido o duplicado')
        names.add(t['name'].casefold())
        from .roundtrip_model import OPEN_FIELDS,finite_tree
        if set(t['values'])-OPEN_FIELDS:raise ValueError('Campo no permitido en el tipo de carpintería')
        finite_tree(t['values'])
        from .he_huecos import validar as validar_he
        validar_he(t['values'])
    for kind in ('wall','column','door','window'):
        d = values[kind]
        for key in ('thickness','height','width','depth','radius'):
            if key in d and (not isinstance(d[key],(int,float)) or not math.isfinite(d[key]) or d[key]<=0):
                raise ValueError(f'{kind}.{key}: debe ser mayor que cero')
        for key in ('base','sill','rotation'):
            if key in d and (not isinstance(d[key],(int,float)) or not math.isfinite(d[key])):
                raise ValueError(f'{kind}.{key}: cota inválida')
        if d.get('reference','eje') not in ('eje','izquierda','derecha'):
            raise ValueError('Referencia de muro no válida')
        if d.get('shape','rect') not in ('rect','circ','hex','oct'):
            raise ValueError('Sección de pilar no válida')
    _validar_forjado_y_cubierta(values)
    from .materiales_constructivos import validar
    from .recubrimientos_pilar import normalizar
    normalizar(values['column'])
    g = values.get('general') or {}
    validar(g.get('materiales_constructivos', {}))
    if type(g.get('escala', 50)) is not int or g.get('escala', 50) not in (20, 25, 50):
        raise ValueError('general.escala: 20, 25 o 50')
    if g.get('precision_medidas', 'cm') not in ('cm', 'mm'):
        raise ValueError('general.precision_medidas: centímetros o milímetros')
    if not isinstance(g.get('usar_usos', False), bool):
        raise ValueError('general.usar_usos: sí o no')
    cm = g.get('cota_minima', 0.0)
    if isinstance(cm, bool) or not isinstance(cm, (int, float)) or not math.isfinite(cm) or cm < 0:
        raise ValueError('general.cota_minima: debe ser cero o positiva')
    nt = g.get('norte', 0.0)
    if isinstance(nt, bool) or not isinstance(nt, (int, float)) or not math.isfinite(nt):
        raise ValueError('general.norte: ángulo en grados')
    from .datos_partida import validar as validar_partida
    validar_partida(g)
    from .he_global import validar_config
    validar_config(g.get('he_global', {}))
    from .datos_cte import validar as validar_datos_cte
    validar_datos_cte(g.get('datos_cte', {}))
    from .mediciones import validar as validar_mediciones
    validar_mediciones(g.get('mediciones', {}))
    from .tipologias import validar_familia
    for familia, clave in (('pilar', 'column_types'), ('forjado', 'slab_types'), ('cubierta', 'roof_types')):
        values[clave] = validar_familia(familia, values.get(clave) or [])
    from .higrotermia import ZONAS
    if g.get('zona_cte', '') not in ('',) + tuple(ZONAS):
        raise ValueError('general.zona_cte: vacío (sin fijar) o alfa, A, B, C, D o E')
    verano = g.get('severidad_verano')
    if verano is not None and (type(verano) is not int or verano not in range(1, 5)):
        raise ValueError('general.severidad_verano: sin fijar o entero de 1 a 4')
    objetivo = g.get('g_objetivo')
    if objetivo is not None and (isinstance(objetivo, bool) or not isinstance(objetivo, (int, float))
                                 or not math.isfinite(objetivo) or not 0 <= objetivo <= 1):
        raise ValueError('general.g_objetivo: sin fijar o número de 0 a 1; objetivo del proyecto')
    if g.get('armarios_superficie_util', 'computan') not in ('descuentan', 'computan'):
        raise ValueError('general.armarios_superficie_util: «descuentan» o «computan»')
    from .vistas_arq import RELLENOS, GAMA, GROSORES
    if g.get('vista_relleno', 'color') not in RELLENOS:
        raise ValueError('general.vista_relleno: ' + ', '.join(RELLENOS))
    if g.get('vista_color', 9) not in [c for _n, c in GAMA]:
        raise ValueError('general.vista_color: un gris de la gama')
    for clave in ('grosor_corte', 'grosor_tierra', 'grosor_visto'):
        v = g.get(clave, 0.5)
        if isinstance(v, bool) or not any(abs(v - x) < 1e-9 for x in GROSORES):
            raise ValueError(f'general.{clave}: uno de ' + ', '.join(f'{x:g}' for x in GROSORES) + ' mm')
    ln = g.get('lineas', {})
    if not isinstance(ln, dict) or any(not isinstance(ln.get(k, []), list) or
                                       not all(isinstance(x, str) for x in ln.get(k, []))
                                       for k in ('muros', 'pilares', 'carpinteria')):
        raise ValueError('general.lineas: listas de nombres de capa')
    pt = ln.get('paralelismo', 0.005)
    if isinstance(pt, bool) or not isinstance(pt, (int, float)) or not math.isfinite(pt) or not 0 <= pt <= 0.5:
        raise ValueError('general.lineas.paralelismo: entre 0 y 0,5 m')
    u = values.get('usos')
    if u and u.get('tipo_edificio_cee') not in TIPOS_EDIFICIO_CEE:
        raise ValueError('Tipo de edificio del certificado no válido: ' + str(u.get('tipo_edificio_cee')))
    if u and u.get('uso_dbhe') not in ('residencial privado', 'otros usos'):
        raise ValueError('Uso DB-HE: «residencial privado» u «otros usos»')
    if u and u.get('uso_dbhe') == 'otros usos':
        if u.get('carga_dbhe') not in ('baja', 'media', 'alta') or str(u.get('horario_dbhe')) not in ('8', '12', '16', '24'):
            raise ValueError('Otros usos DB-HE: carga baja/media/alta y horario 8/12/16/24 h')
    names = set()
    for t in values.get('wall_types', []):
        t = normalise_type(t)
        if not t['name'] or not t['layers']:
            raise ValueError(f"Tipo de muro no válido: {t}")
        for th, _mat in t['layers']:
            if not isinstance(th, (int, float)) or not math.isfinite(th) or th <= 0:
                raise ValueError(f"Capa no válida en el tipo {t['name']}")
        if t['name'].lower() in names:
            raise ValueError(f"Tipo de muro repetido: {t['name']}")
        names.add(t['name'].lower())
    return values


def normalise_type(t, *, nuevo=False):
    """{'name', 'layers': [[thickness, material], ...], 'thickness', 'material'}.
    Accepts the v1.8.0 form {'name', 'thickness', 'material'} (one layer)."""
    name = str(t.get('name', '')).strip()
    layers = t.get('layers')
    if not layers:
        th = t.get('thickness')
        layers = [[th, str(t.get('material') or '')]] if th is not None else []
    layers = [[float(th), str(mat or '').strip()] for th, mat in layers]
    from fractions import Fraction
    from .geom.tolerancias import COHERENCIA_ESPESOR_TIPO

    # Las capas se declaran como decimales. La suma racional no trunca ninguna
    # cifra ni acumula el error binario de 0,025 + 0,07 + 0,025. Solo se convierte
    # el resultado al tipo numérico del modelo. La tolerancia agrupa la presentación.
    total = float(sum(Fraction(str(th)) for th, _m in layers))
    declarado = t.get('thickness')
    if (isinstance(declarado, (int, float)) and not isinstance(declarado, bool)
            and math.isfinite(declarado) and abs(declarado - total) <= COHERENCIA_ESPESOR_TIPO):
        # Leer un tipo ya guardado no debe recalcular su espesor nominal si
        # es coherente con sus capas; se conserva su valor, no uno redondeado.
        total = float(declarado)
    main = max(layers, key=lambda lm: lm[0])[1] if layers else ''
    from .wall_categories import category
    out = {'name': name, 'layers': layers, 'thickness': total, 'material': main, 'wall_category':category(t)}
    if nuevo and 'orden_capas' not in t:
        out['orden_capas'] = ('cara-dibujada' if out['wall_category'] == 'particion'
                              else 'exterior-interior')
    if 'orden_capas' in t:
        from .capas_envolvente import ORDENES
        if t['orden_capas'] not in ORDENES:
            raise ValueError('Orden de capas no válido')
        out['orden_capas'] = t['orden_capas']
    # Identidad y descripción de la tipología (TIPOLOGIAS, v1.49.04). Un tipo
    # anterior toma su id del nombre y lo conserva desde entonces: renombrarlo
    # no desvincula sus muros.
    for clave in ('id', 'descripcion'):
        if isinstance(t.get(clave), str) and t[clave]:
            out[clave] = t[clave]
    if 'id' not in out and name:
        from .tipologias import ident_por_nombre
        out['id'] = ident_por_nombre('muro', name)
    if t.get('resistencia_fuego'):
        from .fuego import normalizar as clase_fuego
        out['resistencia_fuego'] = clase_fuego(t['resistencia_fuego'], 'wall')
    for clave in ('reaccion_fuego', 'reaccion_camara'):
        if t.get(clave):
            from .fuego import normalizar_reaccion
            out[clave] = normalizar_reaccion(t[clave])
    from .acustica import normalizar as acustica

    datos_acusticos = acustica('muro', t.get('acustica'), name)   # DB-HR (v1.49.65)
    if datos_acusticos:
        out['acustica'] = datos_acusticos
    ref = t.get('catalogo')
    if isinstance(ref, dict) and ref.get('codigo'):
        # solución del catálogo de elementos constructivos de la que procede (v1.48.1)
        out['catalogo'] = {'codigo': str(ref['codigo']), 'fuente': str(ref.get('fuente') or '')}
        # Prestaciones declaradas por el catálogo (informativas; v1.49.63): masa y aislamiento.
        for clave in ('masa_kg_m2', 'RA_dBA'):
            valor = ref.get(clave)
            if isinstance(valor, (int, float)) and not isinstance(valor, bool) and math.isfinite(valor) and valor > 0:
                out['catalogo'][clave] = float(valor)
    return out


def texto_numero(v):
    """Texto numero; comparte la implementación usada por las órdenes."""
    return f"{v:.3f}".rstrip('0').rstrip('.').replace('.', ',')

# Alias interno conservado para los módulos que aún usan este nombre.
_num = texto_numero


def types_with_thickness(types, thickness, tol=5e-4):
    return [t for t in types if abs(t['thickness'] - float(thickness)) <= tol]


def find_wall_type(types, text):
    """A wall type by its number (1-based, in the listing order) or by the
    start of its name."""
    txt = str(text).strip().lower()
    ordered = sort_types(types)
    if txt.isdigit() and 1 <= int(txt) <= len(ordered):
        return ordered[int(txt) - 1]
    if not txt:
        return None
    hits = [t for t in ordered if t['name'].lower() == txt] or \
        [t for t in ordered if t['name'].lower().startswith(txt)]
    return hits[0] if len(hits) == 1 else None


def sort_types(types):
    return sorted(types, key=lambda t: (t['thickness'], t['name'].lower()))


def wall_types_text(types):
    """Numbered listing grouped by total thickness."""
    from .geom.tolerancias import AGRUPACION_ESPESORES_TIPO

    out, last = [], None
    for i, t in enumerate(sort_types(types), 1):
        diferente = last is None or abs(t['thickness'] - last) > AGRUPACION_ESPESORES_TIPO
        head = f"[{_num(t['thickness'])}] " if diferente else ''
        if diferente:
            last = t['thickness']
        out.append(f"{head}{i}) {t['name']}")
    return '  '.join(out)


def layers_text(t):
    partes = []
    for espesor, material in t['layers']:
        # Este texto también viaja al CSV: no puede perder decimales ni separadores.
        nombre = json.dumps(material, ensure_ascii=False) if any(c in material for c in '+;"') else material
        partes.append((str(float(espesor)).replace('.', ',') + ' ' + nombre).strip())
    return ' + '.join(partes)


def parse_type(text, *, nuevo=False):
    """'Nombre = 0,015 Yeso + 0,07 LHD' or 'Nombre 0,12 [material]'."""
    text = str(text).strip()
    if '=' in text:
        name, rest = text.split('=', 1)
        layers = []
        lector = shlex.shlex(rest, posix=True, punctuation_chars='+')
        lector.whitespace_split = True
        lector.commenters = ''
        palabras = list(lector)
        partes = [[]]
        for indice, palabra in enumerate(palabras):
            # Un signo dentro del material no separa capas; las comillas lo conservan.
            if palabra == '+' and indice + 1 < len(palabras) and _is_number(palabras[indice + 1]):
                partes.append([])
            else:
                partes[-1].append(palabra)
        for words in partes:
            if not words or not _is_number(words[0]):
                raise ValueError('Capa no válida (use «0,05 Material»)')
            layers.append([float(words[0].replace(',', '.')), ' '.join(words[1:])])
        return normalise_type({'name': name.strip(), 'layers': layers}, nuevo=nuevo)
    words = text.split()
    # the thickness is the LAST decimal value («Termoarcilla 30 ECO 0,30»):
    # whole numbers may be part of the name
    decimals = [i for i, w in enumerate(words) if _is_number(w) and (',' in w or '.' in w)]
    num = decimals[-1] if decimals else next((i for i, w in enumerate(words) if _is_number(w)), None)
    if not num:
        raise ValueError('Indique nombre y espesor, p. ej. «Termoarcilla 24 0,24» o capas con «=»')
    return normalise_type({'name': ' '.join(words[:num]),
                           'thickness': float(words[num].replace(',', '.')),
                           'material': ' '.join(words[num + 1:])}, nuevo=nuevo)


def _store(drawing, payload):
    root = drawing.rootdict
    rec = root.get(KEY)
    if payload is None:
        if rec is not None:
            root.discard(KEY)
            drawing.entitydb.delete_entity(rec)
        return
    # ASCII: the DXF says which code page it uses (ANSI_1252 in R2000) and
    # an accent written raw is read wrong by programs that trust that, or
    # rejected as text of unknown encoding. JSON escapes it.
    text = json.dumps(payload, ensure_ascii=True, separators=(',',':'), sort_keys=True)
    chunks=[(1,text[i:i+240]) for i in range(0,len(text),240)]
    if rec is None:
        rec = root.add_xrecord(KEY)
    rec.reset(chunks)

class SetArchitecturalDefaults(Command):
    name='PARAMETROSARQ'
    def __init__(self, values):
        self.values=copy.deepcopy(validate_defaults(values))
        self.before=None
        self.first=True
    def do(self, document):
        drawing=_drawing(document)
        if self.first:
            self.before=_raw(drawing)
            self.first=False
        _store(drawing,self.values)
        document.dirty=True
    def undo(self,document):
        drawing=_drawing(document)
        if self.before is None:
            _store(drawing,None)
        else:
            # Restore exactly the previously serialized record.
            rec=drawing.rootdict.get(KEY)
            if rec is None: rec=drawing.rootdict.add_xrecord(KEY)
            rec.reset([(1,self.before[i:i+240]) for i in range(0,len(self.before),240)])
        document.dirty=True

def guardar_parametros(ctx, valores):
    """La ficha y la línea de órdenes comparten la escritura y su Deshacer."""
    from .compat import require_document
    anterior = load_defaults(require_document(ctx))['general'].get('materiales_constructivos', {})
    cambio = SetArchitecturalDefaults(valores)
    if anterior != valores['general'].get('materiales_constructivos', {}):
        from .transactions import apply_architectural_change
        apply_architectural_change(ctx, cambio)
        ctx.echo('PARAMETROSARQ: clasificación guardada; pilares y recintos recalculados en el mismo Deshacer.')
    else:
        ctx.execute(cambio)
        ctx.echo('PARAMETROSARQ: parámetros iniciales guardados en este DXF.')


def zona_cte(document):
    """Zona climática CTE guardada en este dibujo ('' si no se ha fijado).

    Viaja con el DXF, como el norte: así la comprobación higrotérmica no depende
    de una variable de proceso que se pierde al cerrar, ni inventa la zona C.
    """
    return load_defaults(document)['general'].get('zona_cte', '')


def guardar_verano(ctx, severidad, objetivo):
    """Clima y objetivo explícitos, en el mismo almacén y con un solo Deshacer."""
    from .compat import require_document

    valores = load_defaults(require_document(ctx))
    from .datos_partida import marcar_manual
    marcar_manual(valores['general'], severidad=severidad)
    valores['general'].update(severidad_verano=severidad, g_objetivo=objetivo)
    validate_defaults(valores)
    ctx.execute(SetArchitecturalDefaults(valores))
    return valores['general']


def normalizar_zona(zona):
    """Normalizar zona; comparte la implementación usada por las órdenes."""
    z = str(zona).strip()
    if z.lower() == 'alfa':
        return 'alfa'
    z = z.upper()
    from .higrotermia import ZONAS
    if z in ZONAS:
        return z
    raise ValueError('zona no válida: use alfa, A, B, C, D o E')

# Alias interno conservado para los módulos que aún usan este nombre.
_normaliza_zona = normalizar_zona


def guardar_zona(ctx, zona):
    """Fija la zona climática CTE **en el dibujo** (viaja con el DXF), con un
    Deshacer. Devuelve la zona canónica guardada."""
    from .compat import require_document
    z = _normaliza_zona(zona)
    valores = load_defaults(require_document(ctx))
    from .datos_partida import marcar_manual
    marcar_manual(valores['general'], zona=z)
    valores['general']['zona_cte'] = z
    ctx.execute(SetArchitecturalDefaults(valores))
    return z


def nuevo_tipo(tipos, original=None):
    """La ficha y la variante textual crean o duplican con el mismo nombre libre."""
    base = original or {'name': 'Tipo nuevo', 'layers': [[.10, 'Material']]}
    nombre = base['name'] if original is None else base['name'] + ' (copia)'
    prefijo = nombre
    numero = 2
    while any(tipo['name'].casefold() == nombre.casefold() for tipo in tipos):
        nombre = f'{prefijo} {numero}'
        numero += 1
    # Id determinista y distinto de los existentes: un tipo renombrado conserva
    # el id de su nombre inicial, que un «Tipo nuevo» posterior no debe repetir.
    from .tipologias import ident_por_nombre
    usados = {tipo.get('id') or ident_por_nombre('muro', tipo['name']) for tipo in tipos}
    ident, vuelta = ident_por_nombre('muro', nombre), 1
    while ident in usados:
        ident, vuelta = ident_por_nombre('muro', f'{nombre}#{vuelta}'), vuelta + 1
    return normalise_type({'name': nombre, 'id': ident, 'layers': copy.deepcopy(base['layers']),
                           'wall_category': base.get('wall_category', 'fachada'),
                           'orden_capas': ('cara-dibujada' if base.get('wall_category') == 'particion'
                                           else 'exterior-interior')})


def guardar_tipos(ctx, tipos):
    nuevos = load_defaults(ctx.document)
    normalizados = [normalise_type(tipo) for tipo in tipos]
    nuevos['wall_types'] = sort_types(normalizados)
    ctx.execute(SetArchitecturalDefaults(nuevos))
    ctx.echo(f'TIPOSMURO: {len(tipos)} tipos guardados en este DXF.')


def guardar_usos(ctx, usos):
    nuevos = load_defaults(ctx.document)
    nuevos['usos'].update(usos)
    ctx.execute(SetArchitecturalDefaults(nuevos))
    ctx.echo('USOSARQ: clasificación guardada en este DXF; se exporta con el modelo BIM.')
    return nuevos['usos']


def parametros_arq(ctx,*args):
    try:
        current=load_defaults(ctx.document)
        from .bim_dialogs import available
        if not available(ctx):
            ctx.echo('PARAMETROSARQ: la ficha requiere una ventana; use -PARAMETROSARQ por texto.')
            return current
        from .bim_dialogs import architectural_defaults_dialog
        new=architectural_defaults_dialog(ctx,current)
        if new is None:
            ctx.echo('PARAMETROSARQ: sin cambios.')
            return
        modo = new.pop('_modo_funcionamiento', None)
        if new != current:
            guardar_parametros(ctx, new)
        if modo is not None:
            from . import perfiles
            if modo != perfiles.preferencia():
                perfiles.guardar_preferencia(modo)
                ctx.echo('Modo guardado: ' + perfiles.NOMBRES[modo] + '. Reinicie IngeCAD para aplicarlo.')
    except ERRORES_ORDEN as exc:
        ctx.echo(f'PARAMETROSARQ: {type(exc).__name__}: {exc}')


def tipos_muro(ctx, *args):
    """TIPOSMURO, wall types of this drawing (undoable):
      TIPOSMURO                                   lista, agrupada por espesor total
      TIPOSMURO 0,24                              tipos con ese espesor total, con sus capas
      TIPOSMURO Nombre 0,12 [material]            tipo de una capa (añade o cambia)
      TIPOSMURO Nombre = 0,015 Yeso + 0,07 LHD    tipo multicapa, desde la cara dibujada
      TIPOSMURO -Nombre                           quita un tipo
      TIPOSMURO importar ruta.csv                 «Nombre;capas» o «Nombre;espesor;material»
      TIPOSMURO exportar ruta.csv"""
    try:
        current = load_defaults(ctx.document)
        types = current['wall_types']
        text = ' '.join(str(a) for a in args).strip()
        low = text.lower()
        if not text and _dialogs(ctx):
            from .bim_dialogs import wall_types_dialog
            new = wall_types_dialog(ctx, types)
            if new is None:
                ctx.echo('TIPOSMURO: sin cambios.')
                return
            guardar_tipos(ctx, new)
            return
        if not text:
            ctx.echo('TIPOSMURO: ' + (wall_types_text(types) or '(ninguno)'))
            ctx.echo('  Ver capas: TIPOSMURO 0,24 · Añadir: TIPOSMURO Nombre = 0,015 Yeso + 0,07 LHD'
                     ' · Quitar: TIPOSMURO -Nombre · TIPOSMURO importar/exportar ruta.csv')
            return
        if _is_number(text):
            hits = types_with_thickness(types, float(text.replace(',', '.')))
            if not hits:
                ctx.echo(f'TIPOSMURO: ningún tipo de {text} m.')
            for t in hits:
                ctx.echo(f"TIPOSMURO: {t['name']}: {layers_text(t)}")
            return
        if low.startswith('exportar '):
            path = text.split(' ', 1)[1].strip().strip('"')
            from .escritura import abrir_atomico
            with abrir_atomico(path) as f:
                escritor = csv.writer(f, delimiter=';', lineterminator='\n')
                escritor.writerow(['Nombre', 'Capas', 'Categoría', 'Orden'])
                for t in sort_types(types):
                    escritor.writerow([t['name'], layers_text(t), t['wall_category'], t.get('orden_capas', '')])
            ctx.echo(f'TIPOSMURO: {len(types)} tipos exportados a {path}')
            return
        if low.startswith('importar '):
            path = text.split(' ', 1)[1].strip().strip('"')
            new = {t['name'].lower(): t for t in types}
            count = 0
            con_categoria = False
            con_orden = False
            from io import StringIO
            from .lectura_acotada import leer_fichero

            with StringIO(leer_fichero(path, 8 * 1024 * 1024).decode('utf-8-sig')) as f:
                for n, cols in enumerate(csv.reader(f, delimiter=';'), 1):
                    cols = [c.strip() for c in cols]
                    if not cols or not cols[0] or cols[0].startswith('#'):
                        continue
                    cabecera = [c.casefold() for c in cols]
                    if cabecera in (['nombre', 'capas', 'categoría', 'orden'],
                                    ['nombre', 'capas', 'categoria', 'orden']):
                        con_categoria = True
                        con_orden = True
                        continue
                    if [c.casefold() for c in cols] in (['nombre', 'capas', 'categoría'], ['nombre', 'capas', 'categoria']):
                        con_categoria = True
                        continue
                    if con_categoria:
                        from .wall_categories import CATEGORIES
                        if len(cols) != (4 if con_orden else 3) or cols[2] not in {clave for _nombre, clave in CATEGORIES}:
                            raise ValueError(f'línea {n}: categoría de muro no válida')
                        t = normalise_type({**parse_type(f'{cols[0]} = {cols[1]}', nuevo=False), 'wall_category': cols[2]})
                        if con_orden and cols[3]:
                            t = normalise_type({**t, 'orden_capas': cols[3]})
                    elif len(cols) >= 3 and _is_number(cols[1]):
                        t = normalise_type({'name': cols[0], 'material': cols[2],
                                            'thickness': float(cols[1].replace(',', '.'))})
                    elif len(cols) >= 2:
                        t = parse_type(f"{cols[0]} = {cols[1]}", nuevo=False)
                    else:
                        raise ValueError(f'línea {n}: se necesitan nombre y capas')
                    new[t['name'].lower()] = t
                    count += 1
            current['wall_types'] = list(new.values())
            ctx.execute(SetArchitecturalDefaults(current))
            ctx.echo(f'TIPOSMURO: {count} tipos importados; {len(new)} en total.')
            return
        if text.startswith('-'):
            name = text[1:].strip().lower()
            new = [t for t in types if t['name'].lower() != name]
            if len(new) == len(types):
                ctx.echo(f'TIPOSMURO: no existe el tipo {name}.')
                return
        else:
            entry = parse_type(text)
            # mismo nombre exacto: find_wall_type también acepta número o prefijo
            previous = next((t for t in types if t['name'].lower() == entry['name'].lower()), None)
            if previous is None:
                entry = normalise_type(entry, nuevo=True)
            if previous is not None:
                # Cambiar las capas conserva lo demás del tipo, como en la ficha: categoría, orden, id y clases de fuego.
                entry = normalise_type({**previous, 'name': entry['name'], 'layers': entry['layers']})
            new = [t for t in types if t['name'].lower() != entry['name'].lower()] + [entry]
            ctx.echo(f"TIPOSMURO: {entry['name']}: {layers_text(entry)} = {_num(entry['thickness'])} m")
        current['wall_types'] = new
        ctx.execute(SetArchitecturalDefaults(current))
        ctx.echo('TIPOSMURO: ' + wall_types_text(new))
    except ERRORES_ORDEN as exc:
        ctx.echo(f'TIPOSMURO: {type(exc).__name__}: {exc}')


def _dialogs(ctx):
    try:
        from .bim_dialogs import available
        return available(ctx)
    except ERRORES_ORDEN:
        return False


def _is_number(text):
    try:
        v = float(str(text).replace(',', '.'))
        return math.isfinite(v)
    except ValueError:
        return False


def usos_arq(ctx, *args):
    """USOSARQ: classification of the building (one undo step):
      USOSARQ                                  shows it
      USOSARQ edificio ViviendaUnifamiliar     <TipoDeEdificio> of the energy certificate
      USOSARQ dbhe residencial                 DB-HE: residencial privado
      USOSARQ dbhe otros media 12              DB-HE: otros usos, load and hours
      USOSARQ dbsi Docente                     DB-SI / DB-SUA use (free text)"""
    try:
        current = load_defaults(ctx.document)
        u = current['usos']
        words = ' '.join(str(a) for a in args).split()
        if not words and _dialogs(ctx):
            from .bim_dialogs import usos_dialog
            chosen = usos_dialog(ctx, u)
            if chosen is None:
                ctx.echo('USOSARQ: sin cambios.')
                return u
            return guardar_usos(ctx, chosen)
        if not words:
            ctx.echo('USOSARQ — clasificaciones independientes del edificio:')
            ctx.echo(f"  Certificado energético <TipoDeEdificio>: {u['tipo_edificio_cee']}")
            dbhe = u['uso_dbhe'] + (f", carga {u['carga_dbhe']}, {u['horario_dbhe']} h" if u['uso_dbhe'] == 'otros usos' else '')
            ctx.echo(f'  DB-HE: {dbhe}')
            ctx.echo(f"  DB-SI / DB-SUA: {u['uso_dbsi']}")
            ctx.echo('  Cambiar: USOSARQ edificio <' + '|'.join(TIPOS_EDIFICIO_CEE) + '>, '
                     'USOSARQ dbhe residencial | otros <baja|media|alta> <8|12|16|24>, USOSARQ dbsi <uso>')
            return u
        key, rest = words[0].lower(), words[1:]
        new = copy.deepcopy(current)
        nu = new['usos']
        if key == 'edificio' and rest:
            match = [t for t in TIPOS_EDIFICIO_CEE if t.lower() == rest[0].lower()]
            if not match:
                raise ValueError('valores admitidos: ' + ', '.join(TIPOS_EDIFICIO_CEE))
            nu['tipo_edificio_cee'] = match[0]
        elif key == 'dbhe' and rest:
            if rest[0].lower().startswith('res'):
                nu.update(uso_dbhe='residencial privado', carga_dbhe='', horario_dbhe='')
            else:
                if len(rest) < 3:
                    raise ValueError('otros usos: indique carga (baja/media/alta) y horario (8/12/16/24)')
                nu.update(uso_dbhe='otros usos', carga_dbhe=rest[1].lower(), horario_dbhe=rest[2])
        elif key == 'dbsi' and rest:
            nu['uso_dbsi'] = ' '.join(rest)
        else:
            raise ValueError('use USOSARQ edificio|dbhe|dbsi ...')
        return guardar_usos(ctx, nu)
    except ERRORES_ORDEN as exc:
        ctx.echo(f'USOSARQ: {type(exc).__name__}: {exc}')


# API compartida: un solo algoritmo; el nombre privado se conserva
# temporalmente para las llamadas internas y las pruebas existentes.
texto_guardado = _raw
