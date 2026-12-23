# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: selección nativa por atributos del modelo, sin modificar entidades ni historial.
import math
import shlex

from .architectural import metadata
from .compat import require_document
from .ficha_unica import NOMBRES, clave
from .geom.soldadura import TOLERANCIA
from .incidencias_ejecucion import ERRORES_ORDEN

CAMPOS = ('clase', 'tipo', 'categoria', 'nivel', 'espesor', 'fase')
ALIAS = {'muro': 'wall', 'pilar': 'column', 'carpinteria': 'opening', 'recinto': 'space',
         'forjado': 'slab', 'cubierta': 'roof', 'escalera': 'stair', 'rampa': 'ramp',
         'mueble': 'furniture', 'ascensor': 'elevator', 'puerta': 'puerta', 'ventana': 'ventana',
         'armario': 'armario', 'hueco': 'hueco'}


def normalizar(filtros):
    if set(filtros) - set(CAMPOS):
        raise ValueError('Filtros desconocidos: ' + ', '.join(sorted(set(filtros) - set(CAMPOS))))
    valores = {k: v for k, v in filtros.items() if v is not None and str(v).strip()}
    if 'clase' in valores:
        texto = str(valores['clase']).strip().casefold()
        valores['clase'] = ALIAS.get(texto, texto)
        if valores['clase'] not in {*NOMBRES, 'puerta', 'ventana', 'armario', 'hueco'}:
            raise ValueError('Clase desconocida')
    if 'espesor' in valores:
        from .linea_campos import numero
        espesor = numero(valores['espesor'])
        if not math.isfinite(espesor) or espesor <= 0:
            raise ValueError('El espesor debe ser finito y positivo')
        valores['espesor'] = espesor
    if 'categoria' in valores:
        from .wall_categories import ALIASES, LAYERS
        categoria = str(valores['categoria']).casefold()
        valores['categoria'] = ALIASES.get(categoria, categoria)
        if valores['categoria'] not in LAYERS:
            raise ValueError('Categoría de muro desconocida')
    if 'fase' in valores:
        from .fases import FASES
        valores['fase'] = str(valores['fase']).casefold()
        if valores['fase'] not in (*FASES, 'sin fase'):
            raise ValueError('Fase desconocida')
    return valores


def buscar(dibujo, filtros):
    from .fases import fase_efectiva
    from .levels import bind, load
    from .wall_categories import category

    filtros = normalizar(filtros)
    registros = [(e, r) for e in dibujo.modelspace()
                 if (r := metadata(e) or {}).get('kind') in NOMBRES]
    muros = {r['id']: r for _e, r in registros if r['kind'] == 'wall'}
    niveles = {n['id']: n for n in load(dibujo)['levels']}
    resultado = []
    for entidad, original in registros:
        registro = bind(dibujo, original)
        clase, subtipo = clave(registro)
        filtro_clase = filtros.get('clase')
        if filtro_clase and filtro_clase not in (clase, subtipo):
            continue
        tipo = registro.get('type_name') or registro.get('type') or subtipo
        if 'tipo' in filtros and str(tipo).casefold() != str(filtros['tipo']).casefold():
            continue
        if 'categoria' in filtros and (clase != 'wall' or category(registro) != filtros['categoria']):
            continue
        if 'nivel' in filtros:
            nivel = niveles.get(registro.get('level_id'), {})
            if str(filtros['nivel']).casefold() not in {
                    str(nivel.get(k, '')).casefold() for k in ('id', 'name', 'codigo')}:
                continue
        if 'espesor' in filtros and (clase != 'wall'
                                    or abs(float(registro['thickness']) - filtros['espesor']) > TOLERANCIA):
            continue
        fase = fase_efectiva(registro, muros.get(registro.get('wall_id'))) or 'sin fase'
        if 'fase' in filtros and fase != filtros['fase']:
            continue
        resultado.append(entidad)
    return resultado


def aplicar(ctx, filtros):
    fuentes = buscar(require_document(ctx).doc, filtros)
    cantidad = ctx.select(fuentes)
    ctx.echo(f'SELECCIONARQ: {len(fuentes)} elementos coinciden; {cantidad} entidades en la selección nativa.')
    return fuentes


def texto(ctx, *argumentos):
    try:
        filtros = {}
        for palabra in shlex.split(' '.join(map(str, argumentos))):
            clave_filtro, separador, valor = palabra.partition('=')
            if not separador:
                raise ValueError('Use clase=, tipo=, categoria=, nivel=, espesor= y fase=; cite entre comillas los nombres con espacios')
            if clave_filtro.casefold() in filtros:
                raise ValueError('Un filtro no puede repetirse')
            filtros[clave_filtro.casefold()] = valor
        return aplicar(ctx, filtros)
    except ERRORES_ORDEN as error:
        ctx.echo('SELECCIONARQ: ' + str(error))
        return None


def formulario(ctx):
    from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit
    from .compat import dialog_parent
    from .levels import load
    from .wall_categories import CATEGORIES
    from .fases import NOMBRES as FASES

    dialogo = QDialog(dialog_parent(ctx))
    dialogo.setWindowTitle('Seleccionar elementos por atributos')
    disposicion = QFormLayout(dialogo)
    campos = {}
    for nombre in CAMPOS:
        if nombre in ('tipo', 'espesor'):
            control = QLineEdit()
            control.setPlaceholderText('Sin filtro' if nombre == 'tipo' else 'm; admite cm o mm')
        else:
            control = QComboBox()
            control.addItem('Todos', '')
            opciones = ([(v, k) for k, v in NOMBRES.items()] if nombre == 'clase'
                        else CATEGORIES if nombre == 'categoria'
                        else [(n['name'], n['id']) for n in load(require_document(ctx).doc)['levels']]
                        if nombre == 'nivel' else [(v, k) for k, v in FASES.items()] + [('Sin fase', 'sin fase')])
            for etiqueta, valor in opciones:
                control.addItem(etiqueta, valor)
        campos[nombre] = control
        disposicion.addRow(nombre.capitalize(), control)
    nota = QLabel('Combina todos los filtros. Selecciona fuentes BIM con el selector nativo; no modifica el dibujo.')
    nota.setWordWrap(True)
    disposicion.addRow(nota)
    botones = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    botones.accepted.connect(dialogo.accept)
    botones.rejected.connect(dialogo.reject)
    disposicion.addRow(botones)
    dialogo._arq = campos
    return dialogo, lambda: {k: (c.text() if isinstance(c, QLineEdit) else c.currentData())
                             for k, c in campos.items()}


def orden(ctx, *argumentos):
    from .bim_dialogs import available
    if argumentos or not available(ctx):
        return texto(ctx, *argumentos)
    try:
        dialogo, leer = formulario(ctx)
        if dialogo.exec() == 1:
            return aplicar(ctx, leer())
    except ERRORES_ORDEN as error:
        ctx.echo('SELECCIONARQ: ' + str(error))
    return None
