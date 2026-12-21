# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: referencias de las piezas proyectadas a sus fuentes canónicas, sin medir ni adivinar propietarios.
from .architectural import metadata

EDITABLES = frozenset(('wall', 'opening', 'column', 'slab', 'roof', 'space', 'furniture', 'stair', 'ramp', 'elevator', 'drain'))


def descripcion(entidad):
    """Las coordenadas permiten distinguir propietarios que aún no tienen nombre."""
    from .frame import reconcile

    datos = reconcile(entidad, metadata(entidad))
    nombres = {'wall': 'Muro', 'opening': 'Carpintería', 'column': 'Pilar',
               'slab': 'Forjado', 'roof': 'Cubierta', 'space': 'Recinto',
               'furniture': 'Mueble', 'stair': 'Escalera', 'ramp': 'Rampa', 'elevator': 'Ascensor', 'drain': 'Bajante'}
    partes = [datos.get('name') or nombres[datos['kind']], datos.get('level', '')]

    def punto(valor):
        return '(' + ', '.join(f'{coordenada:.3f}' for coordenada in valor[:2]) + ')'

    if datos['kind'] == 'wall':
        partes.append(punto(datos['a']) + ' → ' + punto(datos['b']) + ' m')
    elif datos['kind'] == 'opening':
        partes.append(f"Posición {datos['offset']:.3f} m en su muro")
    elif datos.get('center') is not None:
        partes.append(punto(datos['center']) + ' m')
    elif datos.get('position') is not None:
        partes.append(punto(datos['position']) + ' m')
    partes.append('ID ' + datos['id'])
    return ' · '.join(parte for parte in partes if parte)


def identificadores(valor):
    valores = (valor,) if isinstance(valor, str) else valor
    if not isinstance(valores, (list, tuple)) or not valores:
        raise ValueError('La representación no tiene identidades de origen válidas')
    if any(not isinstance(identidad, str) or not identidad for identidad in valores):
        raise ValueError('La referencia de origen está incompleta')
    return tuple(sorted(set(valores)))


def mapa(modelo, fuentes):
    """Solo se siguen relaciones declaradas; nunca prefijos de nombres o de UUID."""
    elementos = {elemento['id']: elemento for elemento in modelo['elements']}

    def resolver(identidad, visitados):
        if identidad in fuentes:
            return (identidad,)
        if identidad in visitados or identidad not in elementos:
            return ()
        elemento = elementos[identidad]
        anfitrion = elemento.get('host')
        if elemento.get('params', {}).get('cabinet_id') is not None:
            anfitrion = elemento['params']['cabinet_id']
        if (elemento.get('ifc_class') == 'IfcCovering'
                and elemento.get('enums', {}).get('PredefinedType') == 'CEILING'):
            anfitrion = elemento.get('psets', {}).get('ARQ_IngeCAD', {}).get('Recinto')
        if not isinstance(anfitrion, str) or not anfitrion:
            return ()
        return resolver(anfitrion, visitados | {identidad})

    return {identidad: resolver(identidad, set()) for identidad in elementos}


def es_pieza(entidad):
    if entidad is None:
        return False
    datos = metadata(entidad) or {}
    return (datos.get('kind') == 'arq_view_detail'
            and datos.get('role') in ('visto', 'corte', 'relleno') and 'source_ids' in datos)


def candidatas(contexto, detalle):
    """Verifica vista y fuentes vivas antes de ofrecer una edición del modelo."""
    from .compat import require_document
    from .level_layers import require_unlocked
    from .validacion_fuentes import exigir
    from .vistas_edicion import comprobar_edicion, fuente
    from .vistas_estado import estado

    documento = require_document(contexto)
    dibujo = documento.doc
    if (not detalle.is_alive or detalle.doc is not dibujo
            or detalle.dxf.owner != dibujo.modelspace().block_record_handle):
        raise ValueError('La representación ya no pertenece al dibujo activo')
    ancla = fuente(dibujo, detalle)
    comprobar_edicion(dibujo, ancla)
    if metadata(ancla)['tipo'] not in ('alzado', 'seccion'):
        raise ValueError('Esta edición corresponde a alzados y secciones')
    diagnostico = estado(dibujo, metadata(ancla))
    if diagnostico['estado'] != 'al día':
        raise ValueError('Actualice la vista antes de editar el modelo desde ella')
    ids = identificadores((metadata(detalle) or {}).get('source_ids'))
    por_id = {identidad: [] for identidad in ids}
    for entidad in dibujo.modelspace():
        datos = metadata(entidad) or {}
        if datos.get('kind') in EDITABLES and datos.get('id') in por_id:
            por_id[datos['id']].append(entidad)
    resultado = []
    for identidad in ids:
        entidades = por_id[identidad]
        if len(entidades) != 1:
            raise ValueError('Fuente inexistente o con identidad duplicada: ' + identidad)
        entidad = entidades[0]
        exigir(metadata(entidad), entidad=entidad.dxf.handle)
        require_unlocked(documento, entidad)
        resultado.append(entidad)
    return ancla, resultado
