# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: genera el inventario de órdenes y perfiles desde el plugin cargado y comprueba su manual.
import argparse
import importlib
import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
INICIO = '<!-- INICIO_INVENTARIO_ORDENES -->'
FINAL = '<!-- FIN_INVENTARIO_ORDENES -->'


def cargar():
    """Carga el contrato real del anfitrión; restaura el perfil del proceso al terminar."""
    editor = Path(os.environ.get('INGECAD_SRC', RAIZ.parent / 'ingecad'))
    sys.path[:0] = [str(editor), str(RAIZ)]
    from core.plugins import load_plugin

    cargado = load_plugin(RAIZ / 'arquitectura_ingecad', bundled=False)
    if not cargado.available:
        raise ValueError(cargado.reason)
    registro = sys.modules['ingecad_plugin_arquitectura_ingecad']
    perfiles = importlib.import_module(registro.__name__ + '.perfiles')
    anterior = os.environ.get('ARQ_PERFIL')
    especificaciones = {}
    try:
        for perfil in perfiles.ORDEN:
            os.environ['ARQ_PERFIL'] = perfil
            especificaciones[perfil] = registro.plugin_spec()
    finally:
        if anterior is None:
            os.environ.pop('ARQ_PERFIL', None)
        else:
            os.environ['ARQ_PERFIL'] = anterior
    return registro, perfiles, especificaciones


def entradas_menu(entradas, ruta=()):
    for entrada in entradas:
        if hasattr(entrada, 'items'):
            yield from entradas_menu(entrada.items, (*ruta, entrada.label))
        elif getattr(entrada, 'command', None):
            yield entrada, (*ruta, entrada.label)


def generar():
    registro, perfiles, especificaciones = cargar()
    catalogo = importlib.import_module(registro.__name__ + '.muebles_catalogo')
    parametros = importlib.import_module(registro.__name__ + '.parameters_arq')
    nombres = sorted(set().union(*(set(s.tools) | set(s.commands)
                                  for s in especificaciones.values())))
    ordenes = []
    for nombre in nombres:
        estados = {}
        for perfil, spec in especificaciones.items():
            menus = [list(ruta) for entrada, ruta in entradas_menu(spec.menu) if entrada.command == nombre]
            barras = [entrada.label for entrada in spec.toolbar if entrada.command == nombre]
            estados[perfil] = {
                'disponible': nombre in (set(spec.tools) | set(spec.commands))
                and perfiles.disponible(nombre, perfil),
                'menu': menus,
                'barra': barras,
                'alias': sorted(alias for alias, orden in spec.aliases.items() if orden == nombre),
            }
        ordenes.append({'orden': nombre, 'variante_textual': nombre.startswith('-'),
                        'perfil_minimo': perfiles.minimo_de(nombre), 'perfiles': estados})
    tipos = catalogo.tipos()
    ayudas = sum(catalogo.definicion(tipo)['solo_2d'] for tipo in tipos)
    return {
        'schema': 'arq.inventario-ordenes/v1',
        'perfiles': [{'id': perfil, 'nombre': perfiles.NOMBRES[perfil],
                      'publicado': perfil in perfiles.PUBLICADOS} for perfil in perfiles.ORDEN],
        'ordenes': ordenes,
        'catalogo': {'total': len(tipos), 'fisicas': len(tipos) - ayudas, 'ayudas_2d': ayudas},
        'valores_iniciales': {tipo: parametros.DEFAULTS[tipo] for tipo in ('door', 'window')},
    }


def tabla(datos):
    lineas = [INICIO, '',
              'Esta tabla se genera desde las especificaciones cargadas en IngeCAD.',
              '«Menú + barra», «Menú» y «Línea» indican el acceso real de cada perfil.',
              '«—» significa que la orden solo informa de que ese perfil no la ofrece.',
              'Las órdenes heredadas conservan las limitaciones que detalla AYUDAARQ.',
              'Los tres modos se ofrecen en Opciones generales; IFC y comprobaciones normativas siguen siendo experimentales.', '',
              '| Orden | Alias | Planos 2D | Modelo BIM | Modelo Térmico |',
              '| --- | --- | --- | --- | --- |']
    for orden in datos['ordenes']:
        accesos = []
        aliases = set()
        for estado in orden['perfiles'].values():
            aliases.update(estado['alias'])
            if not estado['disponible']:
                accesos.append('—')
            elif estado['menu'] and estado['barra']:
                accesos.append('Menú + barra')
            elif estado['menu']:
                accesos.append('Menú')
            elif estado['barra']:
                accesos.append('Barra')
            else:
                accesos.append('Línea')
        lineas.append('| `' + orden['orden'] + '` | ' + ', '.join(sorted(aliases))
                      + ' | ' + ' | '.join(accesos) + ' |')
    catalogo = datos['catalogo']
    lineas.extend(['', (f"**Catálogo actual:** {catalogo['total']} entradas "
                   f"({catalogo['fisicas']} físicas y {catalogo['ayudas_2d']} ayudas solo 2D).")])
    puerta = datos['valores_iniciales']['door']
    ventana = datos['valores_iniciales']['window']
    def medida(valor):
        return f'{valor:.2f}'.replace('.', ',')
    lineas.extend(['', '**Parámetros iniciales de dibujo (m):** puerta '
        + medida(puerta['width']) + ' × ' + medida(puerta['height'])
        + '; ventana ' + medida(ventana['width']) + ' × ' + medida(ventana['height'])
        + ', antepecho ' + medida(ventana['sill'])
        + '. LINEASAMURO conserva sus valores iniciales propios de conversión.'])
    lineas.extend(['', '**Variantes textuales disponibles (perfil Térmico):** ' + ', '.join(
        '`' + orden['orden'] + '`' for orden in datos['ordenes']
        if orden['variante_textual'] and orden['perfiles']['termico']['disponible']) + '.',
        '', FINAL])
    return '\n'.join(lineas)


def actualizar_manual(texto, bloque):
    if texto.count(INICIO) != 1 or texto.count(FINAL) != 1:
        raise ValueError('El manual debe tener un único bloque de inventario delimitado')
    antes, resto = texto.split(INICIO)
    _, despues = resto.split(FINAL)
    return antes + bloque + despues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--comprobar', action='store_true')
    argumentos = parser.parse_args()
    datos = generar()
    documento = json.dumps(datos, ensure_ascii=False, indent=2) + '\n'
    bloque = tabla(datos)
    ruta = RAIZ / 'docs/INVENTARIO_ORDENES.json'
    manual = RAIZ / 'docs/MANUAL.md'
    actualizado = actualizar_manual(manual.read_text(encoding='utf-8'), bloque)
    if argumentos.comprobar:
        if not ruta.is_file() or ruta.read_text(encoding='utf-8') != documento or manual.read_text(encoding='utf-8') != actualizado:
            raise SystemExit('Inventario o manual desactualizados; ejecute scripts/inventario_ordenes.py')
        print('Inventario y manual coinciden con las tres especificaciones cargadas.')
    else:
        ruta.write_text(documento, encoding='utf-8')
        manual.write_text(actualizado, encoding='utf-8')
        print(f'Inventario generado: {len(datos["ordenes"])} órdenes registradas.')


if __name__ == '__main__':
    main()
