# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: propiedades frecuentes de una vista sobre la paleta pública de IngeCAD.
from core.plugins import Row

from .architectural import metadata
from .compat import require_document
from .vistas_edicion import aplicar, datos_actuales, fuente, mirada
from .incidencias_ejecucion import primero


def secciones(contexto, seleccion):
    dibujo = require_document(contexto).doc
    anclas = {}
    for entidad in seleccion:
        datos = metadata(entidad) or {}
        if datos.get('kind') not in ('arq_view', 'arq_view_detail'):
            return []
        try:
            ancla = fuente(dibujo, entidad)
        except ValueError as error:
            mensaje = str(error)
            return [('Arquitectura · vista', [Row('Aviso', 'ro', lambda _e, texto=mensaje: texto)])]
        anclas[ancla.dxf.handle] = ancla
    if len(anclas) != 1:
        return []
    ancla = next(iter(anclas.values()))
    try:
        datos = datos_actuales(ancla)
    except ValueError as error:
        mensaje = str(error)
        return [('Arquitectura · vista', [Row('Aviso', 'ro', lambda _e, texto=mensaje: texto)])]

    def cambiar(clave, valor):
        try:
            aplicar(contexto, ancla, {'accion': 'editar', clave: valor})
        except ValueError as error:
            contexto.echo('Vista sin modificar: ' + str(error))
            return False
        # La regeneración sustituye detalles; se selecciona el nuevo portador,
        # nunca una entidad eliminada que deje la paleta sin propietario.
        from core.plugins import PluginContext
        if isinstance(contexto, PluginContext):
            guia = primero((e for e in dibujo.modelspace()
                        if (m := metadata(e) or {}).get('view_id') == datos['id']
                        and m.get('role') in ('guia', 'guia_camara')), "no se encuentra el dato buscado")
            contexto.select([guia])
        return True

    def fila(etiqueta, clave, tipo='str', opciones=None):
        def leer(_entidad):
            actual = datos_actuales(ancla)
            if actual['tipo'] == 'perspectiva':
                from .perspectiva_edicion import valores
                return valores(actual)[clave]
            if clave == 'mirada':
                return mirada(actual)
            if clave == 'profundidad':
                return 'Todo' if actual['profundidad'] is None else repr(actual['profundidad'])
            if clave == 'distancia':
                return actual.get('guia_recinto', actual.get('guia_cara'))['distancia']
            return actual[clave]
        return Row(etiqueta, tipo, leer, apply=lambda valor: cambiar(clave, valor), items=opciones)

    filas = [fila('Nombre', 'nombre')]
    if datos['tipo'] == 'perspectiva':
        from .levels import load
        filas.append(fila('Planta', 'level_id', 'combo',
                          [(n['name'], n['id']) for n in load(dibujo)['levels']]))
        for titulo, clave in (('Altura del observador (m)', 'altura_ojo'),
                              ('Altura del objetivo (m)', 'altura_objetivo'),
                              ('Campo visual horizontal (°)', 'angulo'), ('Alcance (m)', 'alcance')):
            filas.append(fila(titulo, clave, 'num'))
        filas.append(Row('Recorrido', 'ro', lambda _e: 'Doble clic para navegar en la perspectiva'))
    elif 'guia_recinto' in datos:
        filas.append(fila('Distancia del observador (m)', 'distancia', 'num'))
        filas.append(Row('Definición', 'ro', lambda _e: 'Cara interior del recinto; doble clic para desvincular'))
    elif 'guia_cara' in datos:
        filas.append(fila('Distancia del observador (m)', 'distancia', 'num'))
        filas.append(Row('Definición', 'ro', lambda _e: 'Cara de muro; doble clic para pasar a Por línea'))
    else:
        filas.append(fila('Profundidad visible (m o Todo)', 'profundidad'))
        filas.append(fila('Mirada respecto a la línea', 'mirada', 'combo',
                          [('Izquierda', 1), ('Derecha', -1)]))
    from .vistas_estado import estado
    filas.append(Row('Estado', 'ro', lambda _e: estado(dibujo, metadata(ancla))['estado']))
    filas.append(Row('Identificador', 'ro', lambda _e: datos['id']))
    return [('Arquitectura · vista', filas)]
