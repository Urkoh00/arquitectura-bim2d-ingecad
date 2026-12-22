# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: PROPIEDADESARQ: designar un elemento BIM por su dibujo en planta y abrir su ficha.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Select architectural objects through their 2D representation.

La paleta pública de IngeCAD 0.8 usa paleta_arq para los datos frecuentes.
Esta orden conserva la ficha completa y las mismas operaciones de cambio;
ninguna de ellas sustituye funciones internas del panel del anfitrión.
"""
from __future__ import annotations

from .incidencias_ejecucion import ERRORES_DATOS, registrar
from tools.base import Tool
from .architectural import metadata
from .esquemas_modelo import TIPOS_EDITABLES
from .compat import require_document


def resolve_arch_entity(doc, picked):
    """Return (entity, reason). Junction boundaries retain source wall ids."""
    if picked is None:
        return None, 'No se ha seleccionado una entidad.'
    data=metadata(picked) or {}
    if data.get('kind') in (*TIPOS_EDITABLES, 'furniture', 'stair', 'ramp', 'elevator', 'drain'):
        return picked, ''
    if str(data.get("kind", "")).startswith("roof_") and data.get("roof_id"):
        for entidad in doc.doc.modelspace():
            registro = metadata(entidad) or {}
            if registro.get("kind") == "roof" and registro.get("id") == data["roof_id"]:
                return entidad, ""
        return None, "No se encuentra la cubierta propietaria de esta representación."
    if data.get('kind') in ('opening_symbol','opening_mark','column_detail','space_label','roof_edge','arq_view_detail',
                            'elevator_symbol','drain_symbol','drain_label'):
        key,want={'opening_symbol':('opening_id','opening'),'opening_mark':('opening_id','opening'),'column_detail':('column_id','column'),
                  'space_label':('space_id','space'),'roof_edge':('roof_id','roof'),
                  'arq_view_detail':('view_id','arq_view'),
                  'elevator_symbol':('elevator_id','elevator'),'drain_symbol':('drain_id','drain'),'drain_label':('drain_id','drain')}[data['kind']]
        for entity in doc.doc.modelspace():
            info=metadata(entity) or {}
            if info.get('kind')==want and info.get('id')==data.get(key):
                return entity, ''
        return None, 'No se encuentra el elemento BIM original.'
    if data.get('kind') in ('arq_label', 'arq_label_leader'):
        registros = {m['id']: (e, m) for e in doc.doc.modelspace() if (m := metadata(e) or {}).get('id')}
        if data['kind'] == 'arq_label_leader':
            data = registros.get(data.get('label_id'), (None, {}))[1]
        entidad = registros.get(data.get('target_id'), (None, {}))[0]
        return (entidad, '') if entidad is not None else (None, 'No se encuentra el elemento de esta etiqueta.')
    if data.get('kind') != 'junction_edge':
        return None, 'La entidad seleccionada no pertenece al plugin ARQBIM-CTEX.'
    identifiers=list(data.get('wall_ids') or [])
    if not identifiers:
        return None, 'Segmento sin origen BIM: ejecute UNIONESARQ para regenerarlo.'
    if len(identifiers) != 1:
        return None, 'Contorno compartido por varios muros; seleccione otro segmento para evitar ambigüedades.'
    for entity in doc.doc.modelspace():
        info=metadata(entity) or {}
        if info.get('kind')=='wall' and info.get('id')==identifiers[0]:
            return entity, ''
    return None, 'No se encuentra el muro BIM original.'


def opening_change(entity, values, *, altura_resuelta=False):
    """The undoable edit of a carpentry from the values of its sheet: same
    identity; its model, size and position change (on a curved wall the
    width given is the planar one, the chord)."""
    from . import openings as OP
    from .architectural_v10 import edit_opening
    from .geom import junctions as J
    d=metadata(entity)
    wall=next((e for e in entity.doc.modelspace() if (metadata(e) or {}).get('id')==d.get('wall_id')
               and (metadata(e) or {}).get('kind')=='wall'),None)
    if wall is None:
        raise ValueError('No se encuentra el muro de la carpintería')
    w=metadata(wall)
    spec=J.walls_from_records([(w['id'],w)])[0]
    v=dict(values)
    if d.get('cabinet'):
        # Solo la tabla indica que ya calculó la altura total; en una edición
        # por texto, height sigue siendo la entrada de altura del usuario.
        if not altura_resuelta and float(v.get('height', d['height'])) != float(d['height']):
            v['altura_puertas'] = float(v['height'])
        elif 'altura_puertas' not in d and (v.get('cabinet_mode') == 'tabique' or v.get('maletero')):
            v['altura_puertas'] = float(d['height'])
    real=float(v.pop('width'))
    width=OP.span_of(spec,real,v,int(v.get('side',d.get('side',1))))
    offset=float(v.pop('offset',d['offset']))
    if 'offset' not in values:          # keep its centre
        offset=float(d['offset'])+float(d['width'])/2-width/2
    keys=('name','type_name','material','operation')
    return edit_opening(entity,offset=offset,width=width,sill=v.pop('sill'),height=v.pop('height'),
                        **{k:v.pop(k) for k in keys if k in v},
                        **{k:val for k,val in v.items() if k in OP.V3_KEYS or k=='type'})


def space_change(entity, values):
    """The undoable edit of a space's record (its outline follows the walls)."""
    import copy
    from .architectural_v10 import EditArchitecturalCommand
    d=copy.deepcopy(metadata(entity))
    for k in ('name','number','use','enclosure','height','ceiling','level','height_mode'):
        # el número y el uso se pueden vaciar; el resto, vacío, no cambia
        if k in values and (values[k] not in (None,'') or (k in ('number','use') and values[k]=='')):
            d[k]=values[k]
    if 'cte' in values:                  # an empty classification is a valid choice
        from .cte_usos import validate
        d['cte']=validate(values['cte'])
    if values.get('name')=='':
        d['name']=d.get('name') or 'Recinto'
    import math
    if not math.isfinite(float(d['height'])) or float(d['height'])<=0:
        raise ValueError('La altura del recinto debe ser positiva')
    cmd=EditArchitecturalCommand(entity,d)
    cmd.name='ARQ RECINTO'
    return cmd


def cambio_propiedades(ctx, entity, values):
    """Una única selección de operación para las fichas y sus variantes de texto."""
    from .validacion_fuentes import exigir
    exigir(metadata(entity), entidad=entity.dxf.handle)
    kind = metadata(entity)['kind']
    if kind == 'wall':
        from .architectural_v10 import edit_wall
        keys = ('thickness', 'height', 'base', 'reference', 'name', 'type_name',
                'material', 'level', 'layers', 'wall_category', 'height_constraint',
                'top_level_id', 'top_offset', 'base_offset', 'level_id',
                'defense_type', 'void_ratio', 'coping', 'coping_overhang', 'orden_capas', 'cara_exterior', 'roof_id', 'top_reference',
                'top_slab_id')
        return edit_wall(entity, **{key: values[key] for key in keys if key in values})
    if kind == 'stair':
        from .escaleras_edicion import EditarEscalera
        return EditarEscalera(entity, values)
    if kind == 'ramp':
        from .rampa_tools import EditarRampa
        return EditarRampa(entity, values)
    if kind == 'elevator':
        from .ascensor_tools import EditarAscensor
        return EditarAscensor(entity, values)
    if kind == 'drain':
        from .bajante_tools import EditarBajante
        return EditarBajante(entity, values)
    if kind == 'furniture':
        from .muebles_edicion import cambio
        return cambio(entity, values)
    if kind == 'roof':
        from .cubiertas_cad import editar
        return editar(entity, values)
    if kind == 'column':
        from .columns import EditColumnCommand
        return EditColumnCommand(entity, values)
    if kind == 'opening':
        return opening_change(entity, values)
    if kind == 'space':
        return space_change(entity, values)
    from .slab_tools import edit_change
    return edit_change(ctx, entity, values)


def cambio_propiedades_multiple(ctx, entidades, values):
    """Aplica los mismos ``values`` (propiedades comunes) a varias entidades BIM
    en un solo Deshacer, respetando por tipo las claves admitidas (vía
    ``cambio_propiedades``). Devuelve ``(aplicadas, incompatibles)``: ``aplicadas``
    es la lista de ids a los que se aplicó; ``incompatibles`` es ``[(id, motivo)]``
    de los que no admiten el cambio, que no frenan al resto. No ejecuta nada si
    ningún elemento admite el cambio."""
    comandos, aplicadas, incompatibles = [], [], []
    for entidad in entidades:
        registro = metadata(entidad) or {}
        if 'kind' not in registro:
            incompatibles.append((registro.get('id'), 'No es un elemento del plugin ARQBIM-CTEX'))
            continue
        try:
            comandos.append(cambio_propiedades(ctx, entidad, values))
            aplicadas.append(registro.get('id'))
        except (ValueError, KeyError, TypeError) as exc:
            incompatibles.append((registro.get('id'), str(exc)))
    if comandos:
        from .transactions import SafeArchitecturalCommand
        ctx.execute(SafeArchitecturalCommand('ARQ PROPIEDADES (varios elementos)', comandos))
    return aplicadas, incompatibles


def con_muro(entidad, registro):
    """Registro de una carpintería con los datos de su muro que necesita la ficha (espesor, medida vista)."""
    from . import openings as OP
    from .geom.junctions import walls_from_records

    anfitrion = next(
        (metadata(elemento) for elemento in entidad.doc.modelspace()
         if (metadata(elemento) or {}).get('id') == registro.get('wall_id')),
        None,
    )
    if not anfitrion:
        return registro
    especificacion = walls_from_records([(anfitrion['id'], anfitrion)])[0]
    return {
        **registro,
        '_wall_spec': especificacion,
        '_wall_thickness': especificacion.thickness,
        '_display_width': OP.measure_of(
            especificacion, registro['width'], registro, int(registro.get('side', 1))
        ),
    }


def editar_propiedades(contexto, entidad):
    """Atiende la ficha propia, incluso al cancelar; sin Qt devuelve False."""
    from . import bim_dialogs

    registro = metadata(entidad)
    from .validacion_fuentes import exigir
    try:
        exigir(registro, entidad=entidad.dxf.handle)
    except ValueError as error:
        contexto.echo(str(error))
        return True
    if not bim_dialogs.available(contexto):
        contexto.echo('Ficha BIM no disponible en este entorno; entidad ' + str(registro.get('id')))
        return False
    if registro['kind'] == 'stair':
        from .escaleras import leer as leer_escalera
        from .escaleras_ficha import formulario
        ficha, leer = formulario(contexto, leer_escalera(entidad))
        valores = leer() if ficha.exec() == 1 else None
    elif registro['kind'] == 'ramp':
        from .rampa_tools import formulario
        from .rampas import leer as leer_rampa
        ficha, leer = formulario(contexto, leer_rampa(entidad))
        valores = leer() if ficha.exec() == 1 else None
    elif registro['kind'] == 'elevator':
        from .ascensor_tools import formulario
        from .ascensores import leer as leer_ascensor
        ficha, leer = formulario(contexto, leer_ascensor(entidad))
        valores = leer() if ficha.exec() == 1 else None
    elif registro['kind'] == 'drain':
        from .bajante_tools import formulario
        from .bajantes import leer as leer_bajante
        ficha, leer = formulario(contexto, leer_bajante(entidad))
        valores = leer() if ficha.exec() == 1 else None
    elif registro['kind'] == 'furniture':
        from .muebles_edicion import datos_actuales
        from .muebles_ficha import formulario
        registro = datos_actuales(entidad)
        ficha, leer = formulario(contexto, registro, editar=True)
        valores = leer() if ficha.exec() == 1 else None
    elif registro['kind'] == 'arq_view':
        from .vistas_ficha import mostrar
        return mostrar(contexto, entidad)
    elif registro['kind'] == 'roof':
        from .cubiertas_cad import leer as leer_cubierta
        from .cubiertas_ficha import formulario
        registro = leer_cubierta(entidad)
        ficha, leer = formulario(contexto, registro)
        valores = leer() if ficha.exec() == 1 else None
    elif registro['kind'] == 'slab':
        from .slabs import read as leer_forjado
        from .slab_tools import form

        registro = leer_forjado(entidad)
        ficha, leer = form(contexto, registro)
        valores = leer() if ficha.exec() == 1 else None
    elif registro['kind'] == 'wall':
        valores = bim_dialogs.wall_properties(contexto, registro)
    elif registro['kind'] == 'column':
        valores = bim_dialogs.column_properties(contexto, registro)
    elif registro['kind'] == 'opening':
        registro = con_muro(entidad, registro)
        if registro.get('cabinet'):
            from .cabinets import form

            ficha, leer = form(contexto, registro)
            valores = leer() if ficha.exec() == 1 else None
        else:
            valores = bim_dialogs.carpentry_properties(contexto, registro, editing=True)
    else:
        valores = bim_dialogs.space_properties(contexto, registro)

    cambio = cambio_propiedades(contexto, entidad, valores) if valores is not None else None
    if cambio is not None:
        from .transactions import apply_architectural_change

        apply_architectural_change(contexto, cambio, kind=registro['kind'])
        contexto.echo('Elemento BIM editado. Identificador conservado: ' + str(registro.get('id')))
    return True


class ArqPropiedadesTool(Tool):
    name='PROPIEDADESARQ'
    entity_picker=True

    def start(self):
        self.name='PROPIEDADESARQ'
        self.prompt('Designe un elemento BIM en planta, alzado o sección; guía o título para editar la vista:')

    def on_point(self, point):
        try:
            services=getattr(self.ctx,'services',None)
            picked=services.pick_entity(point) if services else None
            from .vistas_origen import es_pieza
            if es_pieza(picked):
                from .vistas_modelo import editar
                if editar(self.ctx, picked):
                    self.ctx.finish()
                return
            from .cubiertas_huecos_tools import editar_pieza
            if picked is not None and editar_pieza(self.ctx, picked):
                self.ctx.finish()
                return
            entity, error=resolve_arch_entity(require_document(self.ctx), picked)
            if entity is None:
                self.ctx.echo('PROPIEDADESARQ: '+error)
                return
            if editar_propiedades(self.ctx, entity):
                self.ctx.finish()
        except ERRORES_DATOS as exc:
            registrar('PROPIEDADESARQ', exc, entidad=locals().get('entity'))
            self.ctx.echo(f'PROPIEDADESARQ: error ({type(exc).__name__}: {exc})')

    def on_enter(self):
        self.ctx.finish()
