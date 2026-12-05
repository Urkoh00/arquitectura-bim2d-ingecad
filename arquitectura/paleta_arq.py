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
        if datos.get('kind') not in ('wall', 'opening') or datos.get('cabinet'):
            return []
        resultado[datos['id']] = fuente
    if any(not set(propietarios).intersection(resultado) for propietarios in ambiguos):
        return []
    return list(resultado.values())


def _medida_hueco(entidad, datos):
    from .geom.junctions import walls_from_records
    from .openings import measure_of

    muro = next(
        (metadata(elemento) for elemento in entidad.doc.modelspace()
         if (metadata(elemento) or {}).get('kind') == 'wall'
         and (metadata(elemento) or {}).get('id') == datos.get('wall_id')), None
    )
    if muro is None:
        raise ValueError('No se encuentra el muro anfitrión; revise la carpintería con ARQVALIDAR')
    especificacion = walls_from_records([(muro['id'], muro)])[0]
    return measure_of(especificacion, datos['width'], datos, int(datos.get('side', 1)))


def _valor(entidad, clave):
    datos = metadata(entidad)
    if clave == 'longitud':
        from .wall_operaciones import spec_of
        return spec_of(datos).length
    if clave in ('centro_x', 'centro_y'):
        indice = 0 if clave == 'centro_x' else 1
        return (datos['a'][indice] + datos['b'][indice]) / 2
    if clave == 'width':
        return _medida_hueco(entidad, datos)
    return datos.get(clave, '')


def _cambio(entidad, clave, valor, contexto):
    datos = metadata(entidad)
    if datos['kind'] == 'opening':
        valores = {**datos, 'width': _medida_hueco(entidad, datos), clave: valor}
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
            final = tuple(a + (b - a) * numero / anterior for a, b in zip(inicial, final))
        else:
            indice = 0 if clave == 'centro_x' else 1
            delta = numero - _valor(entidad, clave)
            desplazamiento = (delta, 0) if indice == 0 else (0, delta)
            inicial = tuple(a + d for a, d in zip(inicial, desplazamiento))
            final = tuple(b + d for b, d in zip(final, desplazamiento))
        return comandos_extremos(entidad, inicial, final, 1)
    return [cambio_propiedades(contexto, entidad, {clave: valor})]


def aplicar(contexto, entidades, clave, valor):
    """Valida la selección completa antes de ejecutar; ningún cambio parcial."""
    try:
        documento = require_document(contexto)
        comandos = []
        for entidad in entidades:
            if not entidad.is_alive or entidad.doc is not documento.doc:
                raise ValueError('La selección ya no pertenece al dibujo activo')
            comandos.extend(_cambio(entidad, clave, valor, contexto))
        contexto.execute(SafeArchitecturalCommand(
            'ARQ propiedades de selección', [*comandos, ArchitecturalRegeneration()]
        ))
    except ValueError as error:
        contexto.echo(f'Propiedad sin modificar: {error}')
        return False
    return True


def secciones(contexto, seleccion):
    entidades = fuentes(contexto, seleccion)
    if not entidades:
        return []
    tipos = {metadata(entidad)['kind'] for entidad in entidades}
    if len(tipos) != 1:
        return []
    if tipos == {'opening'}:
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
            accion = lambda valor: aplicar(contexto, entidades, clave, valor)
        filas.append(Row(etiqueta, tipo if editable else 'ro', leer,
                         apply=accion, items=opciones))

    fila('Nombre', 'name')
    fila('Planta', 'level', editable=False)
    fila('Tipo', 'type_name', editable=False)
    if tipos == {'wall'}:
        registros = [metadata(entidad) for entidad in entidades]
        editables = all(disponible(entidad) for entidad in entidades)
        rectos = editables and not any(datos.get('bulge') for datos in registros)
        genericos = editables and not any(datos.get('layers') for datos in registros)
        fija = editables and all(
            datos.get('height_constraint', 'fixed') == 'fixed' for datos in registros
        )
        fila('Longitud (m)', 'longitud', 'num', rectos)
        fila('Centro X (m)', 'centro_x', 'num', rectos)
        fila('Centro Y (m)', 'centro_y', 'num', rectos)
        fila('Espesor (m)', 'thickness', 'num', genericos)
        fila('Altura (m)', 'height', 'num', fija)
        fila('Referencia', 'reference', 'combo', editables,
             [('Eje', 'eje'), ('Cuerpo a la izquierda', 'izquierda'),
              ('Cuerpo a la derecha', 'derecha')])
    else:
        fila('Ancho de referencia (m)', 'width', 'num')
        fila('Posición en muro (m)', 'offset', 'num')
        fila('Altura (m)', 'height', 'num')
        fila('Antepecho (m)', 'sill', 'num')
        fila('Bisagra', 'hinge', 'combo', True, [('Inicial', 0), ('Final', 1)])
        fila('Apertura hacia', 'side', 'combo', True,
             [('Izquierda del eje', 1), ('Derecha del eje', -1)])
    return [('Arquitectura · selección', filas)]
