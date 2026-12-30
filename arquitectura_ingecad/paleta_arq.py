# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: propiedades frecuentes sobre la paleta pública; las fichas conservan su validación.
from __future__ import annotations

import math

from core.plugins import Row

from .architectural import metadata
from .arq_properties import cambio_propiedades, resolve_arch_entity
from .compat import require_document
from .muros_agarres import comandos_extremos, disponible
from .transactions import ArchitecturalRegeneration, SafeArchitecturalCommand


def fuentes(contexto, seleccion):
    """Los contornos de un grupo no multiplican las ediciones de su propietario."""
    documento = require_document(contexto)
    resultado = {}
    ambiguos = []
    for entidad in seleccion:
        fuente, _motivo = resolve_arch_entity(documento, entidad)
        if fuente is None:
            datos = metadata(entidad) or {}
            if datos.get('kind') == 'junction_edge':
                ambiguos.append(datos.get('wall_ids', []))
                continue
            return []
        datos = metadata(fuente)
        if datos.get('kind') not in ('wall', 'opening', 'furniture') or datos.get('cabinet'):
            return []
        resultado[datos.get('id') or '@' + fuente.dxf.handle] = fuente
    if any(not set(propietarios).intersection(resultado) for propietarios in ambiguos):
        return []
    return list(resultado.values())


def medida_hueco(entidad, datos):
    """Medida hueco; comparte la implementación usada por las órdenes."""
    from .geom.junctions import walls_from_records
    from .openings import measure_of

    muro = next(
        (metadata(elemento) for elemento in entidad.doc.modelspace()
         if (metadata(elemento) or {}).get('kind') == 'wall'
         and (metadata(elemento) or {}).get('id') == datos.get('wall_id')), None
    )
    if muro is None:
        raise ValueError('No se encuentra el muro anfitrión; revise la carpintería con ARQVALIDAR')
    from .validacion_fuentes import exigir
    exigir(muro)
    especificacion = walls_from_records([(muro['id'], muro)])[0]
    return measure_of(especificacion, datos['width'], datos, int(datos.get('side', 1)))

# Alias interno conservado para los módulos que aún usan este nombre.
_medida_hueco = medida_hueco


def _valor(entidad, clave):
    datos = metadata(entidad)
    if datos['kind'] == 'furniture':
        from .muebles_edicion import datos_actuales
        datos = datos_actuales(entidad)
    if clave == 'level_id':
        from .levels import load
        catalogo = load(entidad.doc)
        return datos.get('level_id') or catalogo['active']
    if clave == 'level' and datos['kind'] == 'opening':
        from .level_layers import opening_level
        anfitrion = next((metadata(e) for e in entidad.doc.modelspace()
                          if (metadata(e) or {}).get('id') == datos['wall_id']), None)
        if anfitrion is None:
            raise ValueError('No se encuentra el muro anfitrión; revise la carpintería con ARQVALIDAR')
        return opening_level(entidad.doc, datos, anfitrion)['name']
    if clave == 'type_name' and datos['kind'] == 'wall':
        return datos.get('type_name', '') if datos.get('layers') else ''
    if clave == 'longitud':
        from .wall_operaciones import spec_of
        return spec_of(datos).length
    if clave in ('centro_x', 'centro_y'):
        indice = 0 if clave == 'centro_x' else 1
        return (datos['a'][indice] + datos['b'][indice]) / 2
    if clave == 'width' and datos['kind'] == 'opening':
        return _medida_hueco(entidad, datos)
    return datos.get(clave, '')


def preparar_cambio(entidad, clave, valor, contexto):
    datos = metadata(entidad)
    if datos['kind'] == 'furniture':
        return [cambio_propiedades(contexto, entidad, {clave: valor})]
    if clave == 'level_id':
        from .levels import load
        catalogo = load(entidad.doc)
        nivel = next((n for n in catalogo['levels'] if n['id'] == valor), None)
        if nivel is None:
            raise ValueError('Elija una planta existente')
        actual = next((n for n in catalogo['levels'] if n['id'] == datos.get('level_id')),
                      catalogo['levels'][0])
        desfase = datos.get('base_offset', datos['base'] - actual['elevation'])
        valores = {'level_id': nivel['id'], 'level': nivel['name'],
                   'base': nivel['elevation'] + desfase, 'base_offset': desfase}
        return [cambio_propiedades(contexto, entidad, valores)]
    if clave == 'type_name':
        from .parameters_arq import load_defaults, normalise_type
        from .linea_fichas import normalizar_muro
        tipos = [normalise_type(t) for t in load_defaults(require_document(contexto))['wall_types']]
        tipo = next((t for t in tipos if t['name'] == valor), None)
        if valor and tipo is None:
            if valor == datos.get('type_name'):
                return []
            raise ValueError('El tipo ya no existe en el catálogo del dibujo')
        candidata = {**datos, '_tipo_elegido': valor, '_resolucion': 'catalog'}
        if tipo:
            candidata.update(thickness=tipo['thickness'], material=tipo.get('material', ''),
                             wall_category=tipo['wall_category'])
        else:
            candidata.update(type_name='', layers=[])
        valores = normalizar_muro(contexto, candidata, tipos=tipos)
        if tipo:
            # R29-E: un tipo sin orden no se reinterpreta; el muro tampoco hereda el del tipo anterior.
            valores['orden_capas'] = tipo.get('orden_capas', '')
        return [cambio_propiedades(contexto, entidad, valores)]
    if datos['kind'] == 'opening':
        valores = {**datos, 'width': _medida_hueco(entidad, datos), clave: valor}
        if clave == 'leaf':
            from .architectural import finite
            from . import fijos as FJ
            from .openings import door_width
            valores['leaf'] = finite(valor, True)
            valores['width'] = door_width(valores['leaf'], datos['leaves'],
                                         datos.get('leaf2', 0), datos['frame_width']) + FJ.laterales(datos)
        return [cambio_propiedades(contexto, entidad, valores)]
    if clave in ('longitud', 'centro_x', 'centro_y'):
        numero = float(valor)
        if not math.isfinite(numero):
            raise ValueError('La medida debe ser finita')
        inicial = tuple(datos['a'])
        final = tuple(datos['b'])
        if clave == 'longitud':
            anterior = math.dist(inicial, final)
            if datos.get('bulge') or numero <= 1e-8:
                raise ValueError('La longitud debe ser positiva y el muro recto')
            if anterior <= 1e-8:
                raise ValueError('El muro no tiene longitud: no hay dirección en la que alargarlo')
            final = tuple(a + (b - a) * numero / anterior for a, b in zip(inicial, final))
        else:
            indice = 0 if clave == 'centro_x' else 1
            delta = numero - _valor(entidad, clave)
            desplazamiento = (delta, 0) if indice == 0 else (0, delta)
            inicial = tuple(a + d for a, d in zip(inicial, desplazamiento))
            final = tuple(b + d for b, d in zip(final, desplazamiento))
        return comandos_extremos(entidad, inicial, final, 1)
    return [cambio_propiedades(contexto, entidad, {clave: valor})]


def _cambia_trazado(comando):
    nuevos = getattr(comando, 'new_record', {})
    if nuevos.get('kind') != 'wall':
        return False
    anteriores = getattr(comando, 'old_record', {}) or {}
    campos = ('a', 'b', 'thickness', 'reference', 'bulge')
    return any(nuevos.get(campo) != anteriores.get(campo) for campo in campos)


def validar_conjunto(documento, comandos):
    """Cada orden se preparó contra el estado inicial: se comprueban también juntas."""
    from .wall_constraints import openings_by_wall, validate_openings

    if any(_cambia_trazado(comando) for comando in comandos):
        from .cotas_muro_modelo import conservar_encuentros
        from .validacion_fuentes import exigir

        # Se protege el trazado como en las cotas, sin impedir un cambio
        # expreso de planta o altura que conserva las medidas en planta.
        registros = [exigir(datos, entidad=entidad.dxf.handle)
                     for entidad in documento.doc.modelspace()
                     if (datos := metadata(entidad) or {}).get('kind') == 'wall']
        conservar_encuentros(registros, comandos)
    propuestas = {c.new_record['id']: c.new_record for c in comandos
                  if hasattr(c, 'new_record') and c.new_record.get('kind') == 'opening'}
    if not propuestas:
        return
    indice = openings_by_wall(documento.doc)
    afectados = {v['wall_id'] for v in propuestas.values()}
    for identidad in afectados:
        indice[identidad] = [propuestas.get(v['id'], v) for v in indice.get(identidad, [])]
        muro = next((metadata(e) for e in documento.doc.modelspace()
                     if (metadata(e) or {}).get('id') == identidad), None)
        if muro is None:
            raise ValueError('No se encuentra el muro anfitrión')
        validate_openings(documento.doc, muro, indice)


def aplicar(contexto, entidades, clave, valor):
    """Valida la selección completa antes de ejecutar; ningún cambio parcial."""
    try:
        documento = require_document(contexto)
        comandos = []
        for entidad in entidades:
            from .validacion_fuentes import exigir
            exigir(metadata(entidad), entidad=entidad.dxf.handle)
            if (not entidad.is_alive or entidad.doc is not documento.doc
                    or entidad.dxf.owner != documento.doc.modelspace().block_record_handle):
                raise ValueError('La selección ya no pertenece al dibujo activo')
            from .level_layers import require_unlocked
            require_unlocked(documento, entidad)
            if _valor(entidad, clave) != valor:
                comandos.extend(preparar_cambio(entidad, clave, valor, contexto))
        validar_conjunto(documento, comandos)
        if not comandos:
            return True
        contexto.execute(SafeArchitecturalCommand(
            'ARQ propiedades de selección', [*comandos, ArchitecturalRegeneration()]
        ))
    except ValueError as error:
        contexto.echo(f'Propiedad sin modificar: {error}')
        return False
    return True


def secciones(contexto, seleccion):
    from .vistas_origen import es_pieza
    if seleccion and all(es_pieza(entidad) for entidad in seleccion):
        from .vistas_modelo import seleccion as seleccionar_fuentes
        try:
            contexto_fuente, originales = seleccionar_fuentes(contexto, seleccion)
            propiedades = secciones(contexto_fuente, originales)
            if propiedades:
                return propiedades
            mensaje = 'Doble clic para editar la ficha completa del elemento original'
        except ValueError as error:
            mensaje = str(error)
        return [('Arquitectura · fuente de la vista', [Row('Aviso', 'ro', lambda _e: mensaje)])]
    if seleccion and any((metadata(e) or {}).get('kind') in ('arq_view', 'arq_view_detail')
                         for e in seleccion):
        from .vistas_propiedades import secciones as propiedades_vista
        return propiedades_vista(contexto, seleccion)
    entidades = fuentes(contexto, seleccion)
    if not entidades:
        return []
    from .validacion_fuentes import exigir
    try:
        for entidad in entidades:
            exigir(metadata(entidad), entidad=entidad.dxf.handle)
    except ValueError as error:
        mensaje = str(error)
        return [('Arquitectura · selección', [Row('Aviso', 'ro', lambda _e: mensaje)])]
    tipos = {metadata(entidad)['kind'] for entidad in entidades}
    if len(tipos) != 1:
        return []
    if tipos == {'opening'}:
        if len({metadata(e)['type'] for e in entidades}) != 1:
            return []
        try:
            for entidad in entidades:
                _medida_hueco(entidad, metadata(entidad))
        except ValueError as error:
            mensaje = str(error)
            return [('Arquitectura · selección', [Row('Aviso', 'ro', lambda _e: mensaje)])]
    documento = require_document(contexto)
    filas = []

    def fila(etiqueta, clave, tipo='str', editable=True, opciones=None):
        def leer(entidad):
            fuente, _motivo = resolve_arch_entity(documento, entidad)
            return _valor(fuente if fuente is not None else entidades[0], clave)

        accion = None
        if editable:
            def accion(valor):
                return aplicar(contexto, entidades, clave, valor)
        filas.append(Row(etiqueta, tipo if editable else 'ro', leer,
                         apply=accion, items=opciones))

    fila('Nombre', 'name', editable=tipos != {'furniture'})
    if tipos in ({'wall'}, {'furniture'}):
        from .levels import load
        opciones_nivel = [(n['name'], n['id']) for n in load(documento)['levels']]
        editar_nivel = tipos == {'furniture'} or all(disponible(e) for e in entidades)
        fila('Planta', 'level_id', 'combo', editar_nivel, opciones_nivel)
    else:
        fila('Planta', 'level', editable=False)
    if tipos != {'wall'}:
        fila('Tipo', 'furniture_type' if tipos == {'furniture'} else 'type_name', editable=False)
    if tipos == {'wall'}:
        registros = [metadata(entidad) for entidad in entidades]
        editables = all(disponible(entidad) for entidad in entidades)
        rectos = (len(entidades) == 1 and editables
                  and not any(datos.get('bulge') for datos in registros))
        genericos = editables and not any(datos.get('layers') for datos in registros)
        fija = editables and all(
            datos.get('height_constraint', 'fixed') == 'fixed' for datos in registros
        )
        from .parameters_arq import load_defaults, normalise_type, sort_types
        tipos_muro = sort_types([normalise_type(t) for t in load_defaults(documento)['wall_types']])
        opciones_tipo = [('Genérico · espesor libre', '')]
        opciones_tipo.extend((t['name'], t['name']) for t in tipos_muro)
        for registro in registros:
            nombre = registro.get('type_name')
            if registro.get('layers') and nombre and nombre not in [v for _, v in opciones_tipo]:
                opciones_tipo.append((nombre + ' · tipo local', nombre))
        fila('Tipo', 'type_name', 'combo', editables, opciones_tipo)
        fila('Longitud (m)', 'longitud', 'num', rectos)
        fila('Centro X (m)', 'centro_x', 'num', rectos)
        fila('Centro Y (m)', 'centro_y', 'num', rectos)
        fila('Espesor (m)', 'thickness', 'num', genericos)
        fila('Altura (m)', 'height', 'num', fija)
        fila('Referencia', 'reference', 'combo', editables,
             [('Eje', 'eje'), ('Cuerpo a la izquierda', 'izquierda'),
              ('Cuerpo a la derecha', 'derecha')])
    elif tipos == {'furniture'}:
        for etiqueta, clave in (('Ancho (m)', 'width'), ('Fondo (m)', 'depth'),
                                ('Alto (m)', 'height'), ('Giro (°)', 'rotation'),
                                ('Altura sobre suelo (m)', 'level_offset')):
            editable = clave != 'height' or not any(metadata(e).get('solo_2d') for e in entidades)
            fila(etiqueta, clave, 'num', editable)
    else:
        puerta = metadata(entidades[0])['type'] == 'door'
        fila('Ancho de hoja (m)' if puerta else 'Ancho (m)', 'leaf' if puerta else 'width', 'num')
        fila('Posición en muro (m)', 'offset', 'num')
        fila('Altura (m)', 'height', 'num')
        fila('Antepecho (m)', 'sill', 'num')
        if puerta:
            fila('Mano', 'hinge', 'combo', True,
                 [('Izquierda · jamba inicial', 0), ('Derecha · jamba final', 1)])
            fila('Apertura hacia', 'side', 'combo', True,
                 [('Dentro · izquierda del eje', 1), ('Fuera · derecha del eje', -1)])
    return [('Arquitectura · selección', filas)]
