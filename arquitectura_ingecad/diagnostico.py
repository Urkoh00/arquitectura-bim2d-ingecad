# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: informe de solo lectura compartido por ARQDIAG, su cuadro y su variante de texto.
import ast
from collections import Counter
import os
from pathlib import Path
import platform
import sys

from . import perfiles
from .architectural import metadata
from .compat import dialog_parent, document_of
from .incidencias_ejecucion import ERRORES_ORDEN
from .indice_orden import con_indice


TIPOS = {'column': 'Pilares', 'space': 'Recintos', 'virtual_partition': 'Particiones virtuales',
         'furniture': 'Mobiliario', 'roof': 'Cubiertas inclinadas', 'arq_view': 'Vistas derivadas'}
TIPOS_HUECO = {'door': 'Puertas', 'window': 'Ventanas', 'gap': 'Huecos'}
TIPOS_FORJADO = {'forjado': 'Forjados', 'solera': 'Soleras', 'cubierta': 'Cubiertas planas'}
TIPOS_AVISO = (
    ('Memorias', ('memoria de carpintería',)),
    ('Identidades', ('identificador', 'copia',)),
    ('Carpinterías', ('carpintería', 'hueco', 'puerta', 'ventana',)),
    ('Muros', ('muro ',)),
    ('Pilares', ('pilar ',)),
    ('Recintos', ('recinto ', 'recintos ',)),
    ('Catálogos', ('tipo ', 'material ',)),
    ('Geometría', ('contorno ', 'contornos ', 'segmento ',)),
    ('Unidades', ('unidades ',)),
)


def versiones(version_plugin):
    from core.version import __version__ as version_ingecad
    import ezdxf

    try:
        from PySide6.QtCore import qVersion
        version_qt = qVersion()
    except ImportError:
        version_qt = 'No disponible'
    return {'Arquitectura': version_plugin, 'IngeCAD': version_ingecad,
            'Python': platform.python_version(), 'ezdxf': ezdxf.__version__, 'Qt': version_qt}


def carpeta_extension():
    """Misma carpeta de usuario que core.extensions.user_plugins_dir de IngeTrazo."""
    if sys.platform == 'win32':
        base = Path(os.environ.get('APPDATA') or Path.home() / 'AppData' / 'Roaming')
    else:
        base = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local' / 'share')
    return base / 'ingetrazo' / 'plugins'


def _metadatos_extension(ruta):
    # Leer constantes evita activar la extensión o importar el núcleo de otro anfitrión.
    if ruta.stat().st_size > 1024 * 1024:
        raise ValueError('Módulo demasiado grande para leer sus metadatos')
    from .lectura_acotada import leer_fichero

    arbol = ast.parse(leer_fichero(ruta, 1024 * 1024).decode('utf-8-sig'), filename=str(ruta))
    datos = {}
    for instruccion in arbol.body:
        if not isinstance(instruccion, ast.Assign):
            continue
        for destino in instruccion.targets:
            if isinstance(destino, ast.Name) and destino.id in ('SUFFIX', 'SUPPORTED', 'DATA_KEY'):
                try:
                    datos[destino.id] = ast.literal_eval(instruccion.value)
                except (ValueError, TypeError):
                    datos[destino.id] = None
    return datos


def extension_instalada(carpeta=None):
    carpeta = Path(carpeta) if carpeta is not None else carpeta_extension()
    resultado = {'directorio': str(carpeta), 'estado': 'no_localizada', 'copias': [], 'avisos': []}
    if not carpeta.is_dir():
        return resultado
    try:
        candidatos = list(carpeta.glob('*.py'))
        for hija in carpeta.iterdir():
            if hija.is_dir() and not hija.name.startswith(('.', '_')):
                candidatos.extend((hija / '__init__.py', hija / 'arquitectura_bim.py'))
        for ruta in sorted(set(candidatos)):
            if not ruta.is_file() or ruta.name.startswith('_') and ruta.name != '__init__.py':
                continue
            try:
                datos = _metadatos_extension(ruta)
            except (OSError, ValueError, SyntaxError, UnicodeError) as error:
                if ruta.name == 'arquitectura_bim.py':
                    resultado['avisos'].append(f'{ruta}: {type(error).__name__}: {error}')
                continue
            if datos.get('SUFFIX') != '.arqbim' or datos.get('DATA_KEY') != 'arquitectura_ingecad':
                continue
            contratos = datos.get('SUPPORTED')
            if not isinstance(contratos, (tuple, list)) or not contratos or not all(
                    type(valor) is int and valor > 0 for valor in contratos):
                contratos = None
            resultado['copias'].append({'ruta': str(ruta),
                                        'contratos': sorted(set(contratos)) if contratos else None})
    except OSError as error:
        resultado['avisos'].append(f'{type(error).__name__}: {error}')
    if resultado['copias']:
        resultado['estado'] = 'localizada'
    elif resultado['avisos']:
        resultado['estado'] = 'no_legible'
    return resultado


def tipo_elemento(datos):
    clase = datos.get('kind')
    if clase == 'wall':
        return 'Defensas' if datos.get('wall_category') == 'defensa' else 'Muros'
    if clase == 'opening':
        return 'Armarios' if datos.get('cabinet') else TIPOS_HUECO.get(datos.get('type'), 'Carpinterías')
    if clase == 'slab':
        return TIPOS_FORJADO.get(datos.get('slab_kind'), 'Forjados')
    return TIPOS.get(clase) if isinstance(clase, str) else None


def elementos(dibujo):
    from .level_layers import opening_level
    from .levels import load

    catalogo = load(dibujo)
    niveles = {nivel['id']: {'id': nivel['id'], 'nombre': nivel['name'],
                            'cota': nivel['elevation'], 'por_tipo': Counter()}
               for nivel in catalogo['levels']}
    por_nombre = {nivel['nombre']: identificador for identificador, nivel in niveles.items()}
    registros = [metadata(entidad) or {} for entidad in dibujo.modelspace()]
    muros = [datos for datos in registros if datos.get('kind') == 'wall']
    repeticiones = Counter(datos.get('id') for datos in muros)
    anfitriones = {datos['id']: datos for datos in muros
                   if datos.get('id') and repeticiones[datos['id']] == 1}
    total = Counter()
    for datos in registros:
        tipo = tipo_elemento(datos)
        if tipo is None:
            continue
        total[tipo] += 1
        nombre_nivel = datos.get('level')
        identificador = datos.get('level_id') or por_nombre.get(nombre_nivel)
        if datos.get('kind') == 'opening' and datos.get('wall_id') in anfitriones:
            # La cota del hueco decide su planta, incluso en un muro de varias plantas.
            nivel = opening_level(dibujo, datos, anfitriones[datos['wall_id']])
            identificador = nivel['id']
            nombre_nivel = nivel['name']
        clave = identificador
        if clave not in niveles:
            referencia = nombre_nivel or identificador
            nombre = f'Nivel no registrado ({referencia})' if referencia else 'Sin nivel'
            # Los nombres sin un nivel registrado no deben agruparse bajo el mismo None.
            clave = ('sin_catalogo', identificador, nombre_nivel)
            if clave not in niveles:
                niveles[clave] = {'id': identificador, 'nombre': nombre,
                                  'cota': None, 'por_tipo': Counter()}
        niveles[clave]['por_tipo'][tipo] += 1
    plantas = list(niveles.values())
    plantas.sort(key=lambda nivel: (nivel['cota'] is None, nivel['cota'] or 0, nivel['nombre']))
    for nivel in plantas:
        nivel['por_tipo'] = dict(sorted(nivel['por_tipo'].items()))
    return {'total': sum(total.values()), 'por_tipo': dict(sorted(total.items())), 'por_nivel': plantas}


def tipo_incidencia(texto):
    normalizado = texto.casefold()
    for categoria, comienzos in TIPOS_AVISO:
        if normalizado.startswith(comienzos):
            return categoria
    return 'General'


def revision(dibujo):
    from .quality import audit_architecture

    auditoria = audit_architecture(dibujo)
    incidencias = auditoria['incidencias']
    grupos = Counter(tipo_incidencia(incidencia) for incidencia in incidencias)
    return {'total': len(incidencias), 'por_tipo': dict(sorted(grupos.items())),
            'incidencias': incidencias}


def memorias(dibujo):
    from .memoria_plano import insercion_actual, planos, revision_planos

    estados = revision_planos(dibujo)
    return [{'id': datos['id'], 'posicion': insercion_actual(entidad, datos),
             'version': datos.get('version'), **estado}
            for (entidad, datos), estado in zip(planos(dibujo), estados, strict=True)]


def parametros(documento, perfil):
    from .parameters_arq import load_defaults

    datos = load_defaults(documento)
    return {'general': datos['general'],
            'usos': datos['usos'] if perfiles.incluye(perfil, perfiles.TERMICO) else None}


@con_indice
def recoger(documento, version_plugin):
    perfil = perfiles.perfil_activo()
    informe = {'versiones': versiones(version_plugin), 'perfil': perfiles.NOMBRES[perfil],
               'extension': extension_instalada() if perfiles.incluye(perfil, perfiles.BIM) else None,
               'dibujo_activo': documento is not None, 'errores': {}}
    from .incidencias_ejecucion import consultar
    informe['incidencias_ejecucion'] = consultar(getattr(documento, 'doc', documento))
    if documento is None:
        return informe
    dibujo = getattr(documento, 'doc', documento)
    lectores = {'elementos': lambda: elementos(dibujo), 'memorias': lambda: memorias(dibujo),
                'parametros': lambda: parametros(documento, perfil), 'revision': lambda: revision(dibujo)}
    for seccion, leer in lectores.items():
        try:
            informe[seccion] = leer()
        except ERRORES_ORDEN as error:
            # El diagnóstico debe informar también de un modelo que no se pueda auditar.
            informe['errores'][seccion] = f'{type(error).__name__}: {error}'
    return informe


def _numero(valor):
    return str(valor).replace('.', ',')


def texto(informe):
    lineas = ['ARQDIAG — Informe de ARQBIM-CTEX', f"Perfil: {informe['perfil']}", '', 'Versiones']
    lineas.extend(f'{nombre}: {version}' for nombre, version in informe['versiones'].items())
    extension = informe['extension']
    if extension is not None:
        lineas.extend(('', 'Extensión de IngeTrazo', f"Carpeta consultada: {extension['directorio']}"))
        if extension['estado'] == 'no_localizada':
            lineas.append('No localizada en esa carpeta; puede estar instalada en otra ruta.')
        elif extension['estado'] == 'no_legible':
            lineas.append('No se pudieron leer sus metadatos; no se ha activado la extensión.')
        for copia in extension['copias']:
            contratos = ', '.join(str(valor) for valor in copia['contratos']) if copia['contratos'] else 'no legibles'
            lineas.append(f"Localizada: {copia['ruta']} — contratos: {contratos}")
        lineas.extend(extension['avisos'])
    incidencias = informe.get('incidencias_ejecucion', [])
    if incidencias:
        lineas.extend(('', 'Incidencias recuperables de la sesión (no guardadas en el dibujo)'))
        for registro in incidencias:
            origen = registro['handle'] or registro['identificador'] or 'sin entidad'
            lineas.append(f"{registro['operacion']} [{origen}] {registro['tipo']}: "
                          f"{registro['mensaje']} ({registro['ubicacion']})")
    if not informe['dibujo_activo']:
        lineas.extend(('', 'No hay un dibujo activo.'))
        return '\n'.join(lineas)
    if 'elementos' in informe:
        datos = informe['elementos']
        lineas.extend(('', f"Elementos del dibujo: {datos['total']}"))
        lineas.extend(f'{tipo}: {cantidad}' for tipo, cantidad in datos['por_tipo'].items())
        for planta in datos['por_nivel']:
            cantidades = ', '.join(f'{tipo}: {cantidad}' for tipo, cantidad in planta['por_tipo'].items())
            lineas.append(f"Nivel {planta['nombre']}: {cantidades or 'sin elementos'}")
    if 'memorias' in informe:
        lineas.extend(('', f"Planos de MEMORIACARP: {len(informe['memorias'])}"))
        for plano in informe['memorias']:
            posicion = ', '.join(_numero(coordenada) for coordenada in plano['posicion'])
            estado = 'al día' if plano['actualizado'] else ' / '.join(plano['incidencias'])
            lineas.append(f"Plano {plano['id'][:8]} en ({posicion}): {estado}")
    if 'parametros' in informe:
        generales = informe['parametros']['general']
        lineas.extend(('', 'Parámetros activos', f"Escala: 1:{generales['escala']}",
                       f"Precisión: {generales['precision_medidas']}",
                       f"Cota mínima: {_numero(generales['cota_minima'])} m",
                       f"Norte: {_numero(generales['norte'])}°",
                       f"Armarios: {generales['armarios_superficie_util']} superficie útil",
                       'Normativa general: no hay un selector de norma en los parámetros.'))
        usos = informe['parametros']['usos']
        if usos is not None:
            lineas.extend((f"Uso DB-HE: {usos['uso_dbhe']}", f"Uso DB-SI: {usos['uso_dbsi']}",
                           f"Tipo de edificio CEE: {usos['tipo_edificio_cee']}"))
    if 'revision' in informe:
        auditoria = informe['revision']
        lineas.extend(('', f"ARQVALIDAR: {auditoria['total']} incidencias"))
        lineas.extend(f'{tipo}: {cantidad}' for tipo, cantidad in auditoria['por_tipo'].items())
    for seccion, error in informe['errores'].items():
        lineas.extend(('', f'No se pudo revisar {seccion}: {error}'))
    return '\n'.join(lineas)


def copiar(informe_texto):
    try:
        from PySide6.QtWidgets import QApplication
        aplicacion = QApplication.instance()
        if isinstance(aplicacion, QApplication):
            aplicacion.clipboard().setText(informe_texto)
            return True
    except ImportError:
        return False
    return False


def dialogo(ctx, informe_texto):
    from PySide6.QtWidgets import QDialog, QDialogButtonBox, QPlainTextEdit, QPushButton, QVBoxLayout

    cuadro = QDialog(dialog_parent(ctx))
    cuadro.setWindowTitle('ARQBIM-CTEX — Diagnóstico')
    cuadro.resize(760, 620)
    distribucion = QVBoxLayout(cuadro)
    contenido = QPlainTextEdit(informe_texto, cuadro)
    contenido.setObjectName('informe_arq')
    contenido.setReadOnly(True)
    distribucion.addWidget(contenido)
    botones = QDialogButtonBox(QDialogButtonBox.Close, cuadro)
    boton_copiar = QPushButton('Copiar informe', cuadro)
    boton_copiar.setObjectName('copiar_informe')
    botones.addButton(boton_copiar, QDialogButtonBox.ActionRole)
    boton_copiar.clicked.connect(lambda: copiar(informe_texto))
    botones.rejected.connect(cuadro.reject)
    distribucion.addWidget(botones)
    return cuadro


def ejecutar(ctx, version_plugin, argumentos=(), *, con_cuadro=False):
    informe = recoger(document_of(ctx), version_plugin)
    informe_texto = texto(informe)
    for linea in informe_texto.splitlines():
        ctx.echo(linea)
    copiar_pedido = any(str(argumento).casefold() == 'copiar' for argumento in argumentos)
    if copiar_pedido:
        mensaje = 'Informe copiado al portapapeles.' if copiar(informe_texto) else 'No hay un portapapeles Qt disponible.'
        ctx.echo(mensaje)
    elif con_cuadro:
        from .bim_dialogs import available
        if available(ctx):
            cuadro = dialogo(ctx, informe_texto)
            cuadro.exec()
            cuadro.deleteLater()
    return informe
