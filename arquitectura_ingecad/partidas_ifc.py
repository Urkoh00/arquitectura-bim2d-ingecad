# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: traslada las asignaciones al IFC sin convertirlas en cantidades de presupuesto.
from collections import defaultdict

from . import mediciones
from .bc3 import unidad
from .parameters_arq import general_options


def incorporar(dibujo, contrato):
    """Añade ARQ_Partidas solo a elementos con asignaciones reales del proyecto.

    La función procede de la clave del grupo dueño de la medición. En un recinto,
    «pared» no se puede sustituir por su área de suelo. La cantidad de la partida
    pertenece a MEDICIONES-CTEX: aquí solo viajan su función y su criterio.
    """
    datos = mediciones.config(general_options(dibujo))
    if not datos['asignaciones']:
        return
    grupos, _avisos = mediciones.medir(dibujo, contrato=contrato)
    elementos = {elemento['guid']: elemento for elemento in contrato['elements']}
    por_elemento = defaultdict(list)
    for grupo in sorted(grupos, key=lambda g: g.clave):
        funcion = grupo.clave.removeprefix('demoler|').split('|')[0]
        for partida in sorted(datos['asignaciones'].get(grupo.clave, []), key=lambda p: p['codigo']):
            medida = unidad(partida['unidad'])
            if medida not in grupo.unidades:
                # MEDICIONESARQ también omite una unidad que el grupo ya no sabe medir.
                continue
            limite = mediciones.descuento_de(partida, datos['descuento'])
            for elemento in grupo.medidas:
                if elemento.guid not in elementos:
                    contrato['issues'].append(
                        f"Partida {partida['codigo']}: su elemento {elemento.guid} no se exporta; "
                        'revise los avisos del modelo antes de medir el IFC.',
                    )
                    continue
                por_elemento[elemento.guid].append({
                    'Codigo': partida['codigo'], 'Unidad': partida['unidad'],
                    'Funcion': funcion, 'Factor': partida['factor'],
                    'LimiteHuecos': limite,
                })
    for guid, partidas in por_elemento.items():
        propiedades = {}
        for numero, partida in enumerate(partidas, 1):
            propiedades.update({f'Part{numero:02d}_{campo}': valor
                                for campo, valor in partida.items()})
        elementos[guid]['psets']['ARQ_Partidas'] = propiedades
