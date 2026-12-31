# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: prepara HTML y CSV con los datos del modelo de envolvente, sus fuentes y sus ausencias.
import csv
import io
import json
from html import escape
from pathlib import Path

from .indice_orden import con_indice

ESQUEMA = 'arqbim-ctex.ficha-energia/1'
CAMPOS = (
    'tipo', 'clase', 'id', 'referencia', 'planta', 'orientacion', 'descripcion',
    'superficie_m2', 'U_W_m2K', 'origen_U', 'longitud_m', 'psi_W_mK',
    'grupo_supuesto', 'perfil_sombras', 'motivo',
)


def _fila(partida, referencia, tipo):
    motivos = [partida.get('motivo'), referencia.get('motivo_localizacion'),
               referencia.get('motivo_sombras')]
    if referencia.get('planta') is None:
        motivos.append('Planta no proporcionada por el modelo de envolvente')
    if tipo == 'puente':
        motivos.append('La magnitud de esta fila es ψ, no U')
        if partida.get('supuesto'):
            motivos.append('Grupo del atlas supuesto por el modelo; pendiente de confirmar')
    elif partida.get('U') is None and not partida.get('motivo'):
        motivos.append('U no utilizada para este elemento' if partida.get('btr') == 0
                       else 'U no proporcionada por el modelo de envolvente')
    return {
        'tipo': tipo, 'clase': partida.get('tipo') or partida.get('familia'),
        'id': referencia.get('id'), 'referencia': referencia.get('referencia'),
        'planta': referencia.get('planta'), 'orientacion': referencia.get('orientacion'),
        'descripcion': partida['descripcion'], 'superficie_m2': partida.get('area'),
        'U_W_m2K': partida.get('U'), 'origen_U': referencia.get('origen_U'),
        'longitud_m': partida.get('longitud'), 'psi_W_mK': partida.get('psi'),
        'grupo_supuesto': partida.get('supuesto'),
        'perfil_sombras': referencia.get('perfil_sombras'),
        'motivo': '; '.join(str(motivo) for motivo in motivos if motivo),
    }


@con_indice
def construir(documento):
    from . import version_actual, datos_partida, expediente, he_global_modelo
    from .parameters_arq import load_defaults

    if int(documento.doc.header.get('$INSUNITS', 0)) != 6:
        raise ValueError('Fije las unidades del dibujo en metros con UNITS antes de preparar la ficha')
    valores = load_defaults(documento)
    general = valores['general']
    medicion = he_global_modelo.medir(documento.doc, trazabilidad=True)
    referencias = medicion['exportacion']
    filas = []
    for campo, tipo in (('opacos', 'opaco'), ('huecos', 'hueco'), ('encuentros', 'puente')):
        for partida, referencia in zip(medicion[campo], referencias[campo], strict=True):
            filas.append(_fila(partida, referencia, tipo))
    invierno = general.get('zona_cte') or None
    verano = general.get('severidad_verano')
    datos = {
        'esquema': ESQUEMA, 'generador': {'programa': 'ARQBIM-CTEX', 'version': version_actual()},
        'huella_modelo': expediente.huella(documento.doc),
        'clima': {'invierno': invierno, 'verano': verano,
                  'texto': datos_partida.zona_texto(general),
                  'motivo': 'Zona climática incompleta; revise PROYECTOARQ'
                  if invierno is None or verano is None else ''},
        'emplazamiento': datos_partida.emplazamiento(general),
        'pendientes': datos_partida.pendientes(valores) + medicion['pendientes'],
        'criterio': 'Superficies por las caras interiores, según el modelo de envolvente de HEGLOBAL',
        'filas': filas,
    }
    # Un resultado no finito es un error, nunca una cifra válida que enviar al técnico.
    json.dumps(datos, allow_nan=False)
    datos['huella_contenido'] = expediente.huella_contenido(datos)
    return datos


def _texto(valor):
    if valor is None:
        return ''
    if isinstance(valor, (list, tuple, dict)):
        return json.dumps(valor, ensure_ascii=False, allow_nan=False)
    return str(valor)


def contenido_csv(datos):
    columnas = ('esquema', 'huella_modelo', 'huella_contenido', 'clima_invierno',
                'clima_verano', 'motivo_clima', *CAMPOS)
    salida = io.StringIO(newline='')
    escritor = csv.DictWriter(salida, fieldnames=columnas, delimiter=';', lineterminator='\n')
    escritor.writeheader()
    for fila in datos['filas']:
        valores = {
            'esquema': datos['esquema'], 'huella_modelo': datos['huella_modelo'],
            'huella_contenido': datos['huella_contenido'],
            'clima_invierno': datos['clima']['invierno'], 'clima_verano': datos['clima']['verano'],
            'motivo_clima': datos['clima']['motivo'], **fila,
        }
        escritor.writerow({campo: _texto(valores.get(campo)) for campo in columnas})
    return salida.getvalue()


def contenido_html(datos):
    def celda(valor):
        return escape(_texto(valor)) if valor is not None else 'Sin dato'

    cabecera = ''.join('<th>' + escape(campo) + '</th>' for campo in CAMPOS)
    filas = ''.join('<tr>' + ''.join('<td>' + celda(fila.get(campo)) + '</td>'
                                   for campo in CAMPOS) + '</tr>' for fila in datos['filas'])
    pendientes = ''.join('<li>' + escape(texto) + '</li>' for texto in datos['pendientes'])
    return (
        '<!doctype html><html lang="es"><meta charset="utf-8">'
        '<title>Ficha de datos energéticos del modelo</title><style>'
        'body{font-family:sans-serif;margin:1.5rem;color:#222}table{border-collapse:collapse;'
        'font-size:.8rem}td,th{border:1px solid #bbb;padding:.4rem;vertical-align:top}'
        'th{background:#e8eef2}code{overflow-wrap:anywhere}'
        '@media print{body{margin:0}thead{display:table-header-group}'
        'tr{break-inside:avoid}table{font-size:7pt}}</style>'
        '<h1>Datos para procedimientos simplificados</h1>'
        '<p>Datos del modelo para su revisión e introducción por el técnico. '
        'La ficha no es un certificado energético.</p>'
        '<p>' + escape(datos['criterio']) + '</p>'
        '<p>Zona climática: ' + celda(datos['clima']['texto']) + '. '
        + escape(datos['clima']['motivo']) + '</p>'
        '<p>Modelo: <code>' + escape(datos['huella_modelo']) + '</code><br>'
        'Contenido de esta ficha: <code>' + escape(datos['huella_contenido']) + '</code></p>'
        '<p>Contrato: ' + escape(datos['esquema']) + '; versión '
        + escape(datos['generador']['version']) + '</p><ul>' + pendientes + '</ul>'
        '<table><thead><tr>' + cabecera + '</tr></thead><tbody>' + filas + '</tbody></table></html>'
    )


def escribir(datos, destino):
    from .escritura import abrir_atomico

    destino = Path(destino)
    if destino.suffix.lower() in ('.html', '.csv'):
        destino = destino.with_suffix('')
    rutas = {extension: destino.with_name(destino.name + '.' + extension)
             for extension in ('html', 'csv')}
    # Se prepara todo antes de reemplazar un fichero; ambos llevan las mismas huellas.
    contenidos = {'html': contenido_html(datos), 'csv': contenido_csv(datos)}
    for extension, ruta in rutas.items():
        with abrir_atomico(ruta, encoding='utf-8', newline='') as archivo:
            archivo.write(contenidos[extension])
    return rutas


def _exportar(ctx, ruta):
    from .compat import require_document
    from .incidencias_ejecucion import ERRORES_ORDEN

    try:
        datos = construir(require_document(ctx))
        rutas = escribir(datos, ruta)
    except ERRORES_ORDEN as error:
        ctx.echo('FICHAENERGIA: ' + str(error))
        return None
    ctx.echo('FICHAENERGIA: ' + str(rutas['html']) + ' y ' + str(rutas['csv']))
    return rutas


def orden_texto(ctx, *args):
    ruta = ' '.join(map(str, args)).strip()
    if not ruta:
        ctx.echo('-FICHAENERGIA: escriba la ruta de destino para HTML y CSV')
        return None
    return _exportar(ctx, ruta)


def orden(ctx, *args):
    if args:
        return orden_texto(ctx, *args)
    from .bim_dialogs import available
    from .compat import dialog_parent

    if not available(ctx):
        ctx.echo('FICHAENERGIA: indique una ruta o use -FICHAENERGIA')
        return None
    from PySide6.QtWidgets import QFileDialog

    documento = getattr(ctx, 'document', None)
    sugerida = Path(getattr(documento, 'path', None) or 'modelo').with_suffix('.energia.html')
    ruta, _filtro = QFileDialog.getSaveFileName(
        dialog_parent(ctx), 'Ficha de datos del modelo', str(sugerida),
        'Ficha HTML y CSV (*.html *.csv)',
    )
    return _exportar(ctx, ruta) if ruta else None
