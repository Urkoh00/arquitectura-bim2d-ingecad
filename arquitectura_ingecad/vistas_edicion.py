# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: definición y edición transaccional de vistas ortogonales desde ficha, paleta y guías.
from copy import deepcopy
import math

from .architectural import metadata
from .compat import require_document
from .geom.soldadura import TOLERANCIA
from .linea_campos import ErrorValidacionCampo, numero


def fuente(dibujo, entidad):
    """Una representación siempre resuelve a una única ancla, nunca a la más próxima."""
    datos = metadata(entidad) or {}
    identidad = datos.get('id') if datos.get('kind') == 'arq_view' else datos.get('view_id')
    candidatas = [e for e in dibujo.modelspace()
                  if (registro := metadata(e) or {}).get('kind') == 'arq_view'
                  and registro.get('id') == identidad]
    if not identidad or len(candidatas) != 1:
        raise ValueError('La vista no existe o tiene una identidad duplicada; revise sus copias')
    return candidatas[0]


def comprobar_edicion(dibujo, ancla):
    """No se puede regenerar una representación protegida por alguna de sus capas."""
    if (not ancla.is_alive or ancla.doc is not dibujo
            or ancla.dxf.owner != dibujo.modelspace().block_record_handle):
        raise ValueError('La vista ya no pertenece al dibujo activo')
    fuente(dibujo, ancla)
    identidad = metadata(ancla)['id']
    for entidad in dibujo.modelspace():
        if entidad is not ancla and (metadata(entidad) or {}).get('view_id') != identidad:
            continue
        from .capas_dxf import bloqueada
        if bloqueada(dibujo, entidad.dxf.layer):
            raise ValueError('La vista tiene una capa bloqueada: ' + entidad.dxf.layer)


def datos_actuales(ancla):
    """La colocación del dibujo sigue su ancla, independientemente de la guía en planta."""
    from .validacion_fuentes import exigir
    from .vistas_arq import punto_insercion as _insercion
    from .vistas_cara import resolver

    datos = deepcopy(metadata(ancla))
    exigir(datos, entidad=ancla.dxf.handle)
    if datos.get('tipo') not in ('seccion', 'alzado', 'perspectiva'):
        raise ValueError('La vista no tiene un tipo válido; revise sus datos')
    datos['insert'] = list(_insercion(ancla, datos))
    if datos['tipo'] == 'perspectiva':
        from .perspectiva_modelo import resolver as resolver_perspectiva
        datos = resolver_perspectiva(ancla.doc, datos)
    else:
        datos = resolver(ancla.doc, datos)
    return datos


def profundidad(valor):
    """Todo es un recorte ausente; una medida debe ser finita y positiva en metros."""
    if valor is None or str(valor).strip().casefold() == 'todo':
        return None
    medida = numero(valor)
    if medida <= TOLERANCIA:
        raise ErrorValidacionCampo('La profundidad debe ser positiva o Todo', 'profundidad')
    return medida


def punto(valor, nombre):
    if not isinstance(valor, (tuple, list)) or len(valor) != 2:
        raise ValueError(nombre + ': se requiere un punto XY')
    return [numero(coordenada) for coordenada in valor]


def mirada(datos):
    from .vistas_estado import camara

    cam = camara(datos)
    normal = (-cam.u[1], cam.u[0])
    return 1 if sum(a * b for a, b in zip(cam.d, normal)) > 0 else -1


def normalizar(ancla, valores):
    """Una única regla de cambio sirve a las tres interfaces; no modifica entidades."""
    from .vistas_cara import resolver
    from .vistas_estado import camara

    if (metadata(ancla) or {}).get('tipo') == 'perspectiva':
        from .perspectiva_edicion import normalizar as normalizar_camara
        return normalizar_camara(ancla, valores)
    permitidos = {'accion', 'nombre', 'p', 'q', 'p_x', 'p_y', 'q_x', 'q_y',
                  'profundidad', 'mirada', 'modo', 'distancia', 'quiebros', 'cotas_alturas'}
    if set(valores) - permitidos:
        raise ValueError('Hay campos de vista desconocidos')
    anteriores = datos_actuales(ancla)
    if anteriores['tipo'] == 'perspectiva':
        raise ValueError('Esta edición corresponde a alzados y secciones')
    nuevos = deepcopy(anteriores)
    sentido = mirada(anteriores)
    if 'nombre' in valores:
        nombre = str(valores['nombre']).strip()
        if not nombre:
            raise ErrorValidacionCampo('El nombre de vista no puede estar vacío', 'nombre')
        nuevos['nombre'] = nombre
    if 'cotas_alturas' in valores:
        from .vistas_cotas import leer as leer_cotas
        try:
            elegidas = leer_cotas(valores['cotas_alturas'])
        except ValueError as error:
            raise ErrorValidacionCampo(str(error), 'cotas_alturas') from error
        nuevos.pop('cotas_alturas', None)
        if elegidas:
            nuevos['cotas_alturas'] = elegidas
    if 'quiebros' in valores:
        from .vistas_quebrada import leer as leer_quiebros
        try:
            quiebros = leer_quiebros(valores['quiebros'])
        except ValueError as error:
            raise ErrorValidacionCampo(str(error), 'quiebros') from error
        nuevos.pop('quiebros', None)
        if quiebros:
            nuevos['quiebros'] = quiebros
    vinculado = 'recinto' if 'guia_recinto' in nuevos else 'cara' if 'guia_cara' in nuevos else 'linea'
    modo = valores.get('modo', vinculado)
    if modo not in ('cara', 'linea', 'recinto'):
        raise ValueError('El modo debe ser por recinto, cara o línea')
    if modo == 'linea' and 'guia_recinto' in nuevos:
        nuevos.pop('guia_recinto')
    if modo == 'linea' and 'guia_cara' in nuevos:
        # La desvinculación es expresa y conserva el recorte vertical ya resuelto.
        nuevos.pop('guia_cara')
    if modo == 'cara':
        if 'guia_cara' not in nuevos:
            raise ValueError('Designe una cara para crear un alzado vinculado')
        if any(clave in valores for clave in ('p', 'q', 'p_x', 'p_y', 'q_x', 'q_y', 'profundidad')):
            raise ValueError('La guía sigue la cara del muro; pase a Por línea para editar sus extremos')
        if 'distancia' in valores:
            distancia = numero(valores['distancia'])
            if distancia <= TOLERANCIA:
                raise ErrorValidacionCampo('La distancia del observador debe ser positiva', 'distancia')
            nuevos['guia_cara']['distancia'] = distancia
        if valores.get('accion') == 'invertir':
            lado = nuevos['guia_cara']['side']
            nuevos['guia_cara']['side'] = 'lo' if lado == 'hi' else 'hi'
        return resolver(ancla.doc, nuevos)
    if modo == 'recinto':
        if 'guia_recinto' not in nuevos:
            raise ValueError('Designe un recinto para crear su alzado interior')
        if any(c in valores for c in ('p', 'q', 'p_x', 'p_y', 'q_x', 'q_y', 'profundidad', 'mirada')):
            raise ValueError('La guía sigue el recinto; pase a Por línea para cambiarla')
        if valores.get('accion') == 'invertir':
            raise ValueError('El alzado mira hacia su pared interior; pase a Por línea para invertirlo')
        if 'distancia' in valores:
            nuevos['guia_recinto']['distancia'] = numero(valores['distancia'])
        return resolver(ancla.doc, nuevos)
    for clave in ('p', 'q'):
        coordenadas = punto(valores.get(clave, nuevos[clave]), clave)
        for indice, sufijo in enumerate(('x', 'y')):
            campo = clave + '_' + sufijo
            if campo in valores:
                coordenadas[indice] = numero(valores[campo])
        nuevos[clave] = coordenadas
    largo = math.dist(nuevos['p'], nuevos['q'])
    if not math.isfinite(largo) or largo <= TOLERANCIA:
        raise ValueError('La línea de vista necesita dos extremos distintos y finitos')
    if 'mirada' in valores:
        sentido = numero(valores['mirada'])
        if isinstance(valores['mirada'], bool) or sentido not in (-1, 1):
            raise ValueError('La mirada debe indicar izquierda o derecha de la línea')
    if valores.get('accion') == 'invertir':
        sentido *= -1
    if sentido != mirada(anteriores) and nuevos.get('quiebros') and 'quiebros' not in valores:
        # La línea de corte no se mueve al invertir la mirada: cambia el signo de sus saltos.
        nuevos['quiebros'] = [[s, -t] for s, t in nuevos['quiebros']]
    direccion = [(b - a) / largo for a, b in zip(nuevos['p'], nuevos['q'])]
    normal = [-direccion[1] * sentido, direccion[0] * sentido]
    nuevos['lado'] = [(a + b) / 2 + n for a, b, n in zip(nuevos['p'], nuevos['q'], normal)]
    if 'profundidad' in valores:
        nuevos['profundidad'] = profundidad(valores['profundidad'])
    if 'guia_edificio' in nuevos and (
            any(math.dist(nuevos[c], anteriores[c]) > TOLERANCIA for c in ('p', 'q'))
            or sentido != mirada(anteriores) or nuevos['profundidad'] != anteriores['profundidad']):
        nuevos.pop('guia_edificio')         # la línea ya es del usuario, no del edificio
    camara(nuevos)
    return nuevos


def preparar(contexto, entidad, valores):
    from .vistas_arq import VistaArq

    dibujo = require_document(contexto).doc
    ancla = fuente(dibujo, entidad)
    comprobar_edicion(dibujo, ancla)
    nuevos = normalizar(ancla, valores)
    return VistaArq(nuevos, ancla)


def aplicar(contexto, entidad, valores):
    from .transactions import SafeArchitecturalCommand
    from .vistas_arq import actualizar

    accion = valores.get('accion', 'editar')
    if accion == 'conservar':
        return []
    dibujo = require_document(contexto).doc
    ancla = fuente(dibujo, entidad)
    comprobar_edicion(dibujo, ancla)
    if accion == 'actualizar':
        return actualizar(contexto, identificadores=[metadata(ancla)['id']])
    if accion not in ('editar', 'invertir'):
        raise ValueError('Acción de vista desconocida')
    cambio = preparar(contexto, ancla, valores)
    contexto.execute(SafeArchitecturalCommand('ARQ Editar vista', [cambio]))
    return [cambio]
