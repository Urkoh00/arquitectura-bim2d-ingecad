# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: doble clic edita la fuente; crear similar inicia explícitamente una definición nueva.
from copy import deepcopy

_PRESETS = {}


def preset(tool_name):
    """La herramienta consume una sola vez la definición elegida con Crear similar."""
    return _PRESETS.pop(tool_name, None)


def on_double_click(ctx, entity):
    from .arq_properties import editar_propiedades, resolve_arch_entity
    from .compat import document_of

    documento = document_of(ctx)
    if documento is None or entity is None:
        return False
    from .vistas_origen import es_pieza
    if es_pieza(entity):
        from .vistas_modelo import editar
        return editar(ctx, entity)
    from .cubiertas_huecos_tools import editar_pieza
    if editar_pieza(ctx, entity):
        return True
    fuente, _motivo = resolve_arch_entity(documento, entity)
    return editar_propiedades(ctx, fuente) if fuente is not None else False


def crear_similar(ctx, entity):
    from .architectural import metadata
    from .arq_properties import resolve_arch_entity
    from .compat import require_document
    from .frame import reconcile

    fuente, motivo = resolve_arch_entity(require_document(ctx), entity)
    if fuente is None:
        raise ValueError(motivo)
    from .validacion_fuentes import exigir
    exigir(metadata(fuente), entidad=fuente.dxf.handle)
    datos = deepcopy(reconcile(fuente, metadata(fuente)))
    tipo = datos['kind']
    herramienta = {'wall': 'MURO', 'opening': 'CARPINTERIA',
                   'column': 'PILAR', 'furniture': 'BLOQUE'}.get(tipo)
    if tipo == 'wall':
        if datos.get('wall_category') == 'defensa':
            herramienta = 'DEFENSA'
        elif datos.get('bulge'):
            herramienta = 'MUROCURVO'
    if tipo == 'opening':
        if datos.get('cabinet'):
            raise ValueError('El armario se define e inserta con ARMARIOBIM')
        herramienta = {'door': 'PUERTAARQ', 'window': 'VENTANAARQ'}.get(datos.get('type'), 'CARPINTERIA')
        from .paleta_arq import medida_hueco as _medida_hueco
        datos['width'] = _medida_hueco(fuente, datos)
    if herramienta is None:
        raise ValueError('Crear similar admite muros, pilares, carpinterías y mobiliario')
    _PRESETS[herramienta] = datos
    try:
        ctx.start_tool(herramienta)
    finally:
        # La activación es síncrona. También se limpia si el anfitrión rechaza
        # el arranque sin lanzar una excepción, o si se cambia de documento.
        _PRESETS.pop(herramienta, None)
    return True
