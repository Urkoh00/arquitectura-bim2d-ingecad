# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: controles comunes de altura de muros y pilares, resueltos por wall_constraints.
from .compat import document_of, require_document
from .levels import load
from .wall_constraints import KEYS, resolve


def forjados_disponibles(dibujo, nivel_id):
    """La ficha ofrece fuentes reales de ese nivel; nunca deduce un forjado por su nombre."""
    from .architectural import metadata
    from .slabs import read

    resultado = []
    if dibujo is None:
        return resultado
    for entidad in dibujo.modelspace():
        registro = metadata(entidad) or {}
        if registro.get('kind') != 'slab' or registro.get('level_id') != nivel_id:
            continue
        forjado = read(entidad)
        titulo = (f"{forjado.get('name') or 'Forjado'} — "
                  f"inferior {forjado['base']:.3f} m; espesor {forjado['thickness']:.3f} m")
        resultado.append((titulo, forjado['id']))
    return resultado


def campos_referencia(ctx, datos):
    """Las variantes de línea conservan los mismos valores explícitos que la ficha."""
    from .linea_campos import Campo

    datos.setdefault('top_reference', 'level')
    datos.setdefault('top_slab_id', None)
    nivel = lambda v: v.get('height_constraint') == 'level'
    forjado = lambda v: nivel(v) and v.get('top_reference') == 'slab_underside'
    return [
        Campo('top_reference', 'Límite superior', 'opcion', (
            ('Cota nominal de planta', 'level'),
            ('Cara inferior del forjado', 'slab_underside'),
        ), cuando=nivel),
        Campo('top_slab_id', 'Forjado superior real', 'opcion',
              lambda v: [('Elija un forjado', None)] + forjados_disponibles(
                  require_document(ctx).doc, v.get('top_level_id')),
              cuando=forjado),
    ]


def campos_pilar(ctx, datos):
    """Completa los campos comunes de línea sin cambiar el modo de los pilares existentes."""
    from .linea_campos import Campo

    catalogo = load(require_document(ctx))
    datos.setdefault('height_constraint', 'fixed')
    datos.setdefault('level_id', catalogo['active'])
    superiores = [n for n in catalogo['levels'] if n['elevation'] > datos.get('base', 0)]
    datos.setdefault('top_level_id', superiores[0]['id'] if superiores else catalogo['active'])
    datos.setdefault('base_offset', datos.get('level_offset', 0.0))
    datos.setdefault('top_offset', 0.0)
    ligada = lambda v: v.get('height_constraint') == 'level'
    niveles = tuple((n['name'], n['id']) for n in catalogo['levels'])
    return [
        Campo('height_constraint', 'Altura del pilar', 'opcion', (
            ('Fija', 'fixed'), ('Vinculada a nivel superior', 'level'),
        )),
        Campo('level_id', 'Nivel base', 'opcion', niveles, cuando=ligada),
        Campo('base_offset', 'Desfase de base (m)', 'numero', cuando=ligada),
        Campo('top_level_id', 'Nivel superior', 'opcion', niveles, cuando=ligada),
        *campos_referencia(ctx, datos),
        Campo('top_offset', 'Desfase superior (m)', 'numero', cuando=ligada),
    ]


def instalar(ctx, registro, formulario, altura, base, botones, *, cubierta=False):
    """Una sola ficha de restricciones; la geometría se valida con el resolvedor del modelo."""
    from PySide6.QtWidgets import QDialogButtonBox, QLabel

    from .architectural import metadata
    from .bim_dialogs import selector as _choice, campo_longitud as _spin

    documento = document_of(ctx)
    dibujo = documento.doc if documento is not None else None
    catalogo = load(dibujo) if dibujo is not None else {'levels': [], 'active': None}
    modos = [('Altura fija', 'fixed'), ('Hasta un nivel', 'level')]
    if cubierta:
        modos.append(('Hasta cubierta', 'roof'))
    modo = _choice(modos, registro.get('height_constraint', 'fixed'))
    niveles = [(n['name'], n['id']) for n in catalogo['levels']]
    superiores = [n for n in catalogo['levels'] if n['elevation'] > registro.get('base', 0)]
    destino = superiores[0]['id'] if superiores else catalogo['active']
    nivel_base = _choice(niveles, registro.get('level_id', catalogo['active']))
    nivel_superior = _choice(niveles, registro.get('top_level_id', destino))
    desfase_base = _spin(registro.get('base_offset', registro.get('level_offset', 0)))
    desfase_superior = _spin(registro.get('top_offset', 0))
    referencia = _choice([('Cota nominal de planta', 'level'),
                         ('Cara inferior del forjado', 'slab_underside')],
                        registro.get('top_reference', 'level'))
    forjado = _choice([('Elija un forjado', None)], None)
    cubiertas = [(m['name'], m['id']) for e in (dibujo.modelspace() if dibujo is not None else ())
                 if (m := metadata(e) or {}).get('kind') == 'roof']
    techo = _choice(cubiertas, registro.get('roof_id'))
    resultado = QLabel()
    controles = {'height_constraint': modo, 'base_level': nivel_base,
                 'top_level': nivel_superior, 'base_offset': desfase_base,
                 'top_offset': desfase_superior, 'top_reference': referencia,
                 'top_slab': forjado, 'roof': techo, 'resulting_height': resultado}
    for titulo, control in (
        ('Restricción superior:', modo), ('Nivel base:', nivel_base),
        ('Desfase de base:', desfase_base), ('Nivel superior:', nivel_superior),
        ('Límite superior:', referencia), ('Forjado superior:', forjado),
        ('Cubierta superior:', techo), ('Desfase de coronación:', desfase_superior),
        ('Altura resultante (solo lectura):', resultado),
    ):
        formulario.addRow(titulo, control)

    def refrescar_forjados(*_):
        elegido = forjado.currentData() or registro.get('top_slab_id')
        opciones = [('Elija un forjado', None)] + forjados_disponibles(
            dibujo, nivel_superior.currentData())
        if elegido and elegido not in {ident for _nombre, ident in opciones}:
            # Una referencia borrada o ajena al nivel no se sustituye por la primera.
            opciones.append(('Referencia inexistente o de otro nivel', elegido))
        bloqueado = forjado.blockSignals(True)
        forjado.clear()
        for nombre, identificador in opciones:
            forjado.addItem(nombre, identificador)
        forjado.setCurrentIndex(max(0, forjado.findData(elegido)))
        forjado.blockSignals(bloqueado)

    def leer():
        valor = modo.currentData()
        if valor == 'fixed':
            return {'height_constraint': 'fixed'}
        datos = {**registro, 'height_constraint': valor, 'height': altura.value(),
                 'base': base.value(), 'level_id': nivel_base.currentData(),
                 'base_offset': desfase_base.value()}
        if valor == 'level':
            datos.update(top_level_id=nivel_superior.currentData(),
                         top_offset=desfase_superior.value(),
                         top_reference=referencia.currentData(), top_slab_id=forjado.currentData())
        else:
            datos['roof_id'] = techo.currentData()
        if valor == 'roof' and not all(k in datos for k in ('a', 'b')):
            from .cubiertas_cad import encontrar

            encontrar(dibujo, datos['roof_id'], catalogo)
            return {k: datos[k] for k in KEYS if k in datos}
        resuelto = resolve(datos, catalogo, dibujo)
        return {k: resuelto[k] for k in (*KEYS, 'height', 'base', 'level', 'level_offset')
                if k in resuelto}

    def mostrar(control, visible):
        control.setVisible(visible)
        etiqueta = formulario.labelForField(control)
        if etiqueta is not None:
            etiqueta.setVisible(visible)

    def actualizar(*_):
        valor = modo.currentData()
        altura.setEnabled(valor == 'fixed')
        base.setEnabled(valor == 'fixed')
        for control in (nivel_base, desfase_base):
            mostrar(control, valor != 'fixed')
        for control in (nivel_superior, referencia, desfase_superior):
            mostrar(control, valor == 'level')
        mostrar(forjado, valor == 'level' and referencia.currentData() == 'slab_underside')
        mostrar(techo, valor == 'roof')
        try:
            datos = leer()
            pendiente = valor == 'roof' and not all(k in registro for k in ('a', 'b'))
            resultado.setText('Se calcula al dibujar el tramo' if pendiente
                              else f"{datos.get('height', altura.value()):.4f} m")
            valido = True
        except ValueError as error:
            resultado.setText(str(error))
            valido = False
        botones.button(QDialogButtonBox.Ok).setEnabled(valido)

    refrescar_forjados()
    nivel_superior.currentIndexChanged.connect(refrescar_forjados)
    for control in (modo, nivel_base, nivel_superior, referencia, forjado, techo):
        control.currentIndexChanged.connect(actualizar)
    for control in (desfase_base, desfase_superior, altura):
        control.valueChanged.connect(actualizar)
    actualizar()
    return controles, leer
