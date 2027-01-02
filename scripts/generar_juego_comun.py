# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: genera datos inventados IFC y arqexp con identidad, fecha y versión de ensayo fijas.
from __future__ import annotations

import argparse
import datetime
import gzip
import hashlib
import json
import os
import sys
import tempfile
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[1]
VERSION = '1.49.78-dev'
FECHA = datetime.datetime(2027, 1, 1, 0, 0, tzinfo=datetime.UTC)
MIB = 1024 * 1024

LEEME = '''# Juego común IFC y arqexp, versión 1

Datos enteramente inventados, GPL-3.0-or-later. Los mantiene ARQBIM-CTEX,
dueño del modelo, del IFC directo y del expediente. No hay proyectos reales.

## Uso en MEDICIONES-CTEX y MEMORIAS-CTEX

1. Copie toda esta carpeta como datos de prueba, sin cambiar sus bytes.
2. Conserve los bytes en Git: `ruta/al/juego_comun/** -text`.
3. Recorra los `ESPERADO.json` con su lector y validador propios.
4. Si hay una discrepancia, corrija el lector o solicite revisar el caso al dueño.
   No regenere los datos para que pase una prueba. No copie el generador ni
   importe código de otro programa.

Cada caso dice qué comprueba, si se lee o se rechaza y el SHA-256 de sus
ficheros. Las rutas se resuelven desde su ESPERADO.json; algunos casos reutilizan
los datos de otro para que el conjunto ocupe menos de 1 MiB. Copie la carpeta entera.

## Casos

| Caso | Qué comprueba |
| --- | --- |
| 01_vivienda | Vivienda reproducible con ARQ_Partidas y expediente |
| 02_edificio_dbhr | Edificio de dos plantas, cuatro viviendas, unidades y estados DB-HR |
| 03_unidades_m | Caja de 6 por 4 m, muro de 0,25 m y recinto interior de 21,5625 m² |
| 04_unidades_mm | La misma caja, dibujada en mm y convertida a metros por el productor |
| 05_ausencias_y_cero | Tabla de alturas desconocida con motivo frente a cota cero declarada |
| 06_sin_funcion | IFC válido con una función de partida retirada deliberadamente: no se mide esa asignación |
| 07_estados_no_cumplidos | PENDIENTE y NO COMPROBADO no se presentan como cumplimiento |
| 08_claves_repetidas | JSON con clave duplicada: rechazar |
| 09_nan | JSON con NaN: rechazar |
| 10_truncado | JSON truncado: rechazar |
| 11_tamano_excedido | gzip pequeño cuya salida supera 1 MiB: rechazo acotado antes de analizar JSON |

Los IFC están en metros. Las unidades de origen se declaran en los casos 03 y
04. Se comparan identidades, cantidades y superficies; no se exige que las
huellas de dos dibujos expresados de forma distinta sean iguales. En cada caso
la HuellaModelo del IFC sí debe ser exactamente la del expediente correspondiente.

`elementos` contiene cantidades geométricas por GlobalId y asignaciones por
función. No contiene cantidades de presupuesto: las calcula MEDICIONES-CTEX.
Un dato ausente es null con su motivo; cero es un dato y se conserva. Si falta
la función, no se deduce de la clase IFC, de la superficie ni del código.
En el caso 06 el defecto es deliberado y no procede de una exportación normal.

`superficies` y `estados` son los datos del dueño; no se sustituyen por otro
cálculo. Las cantidades se comprueban además con los validadores y pruebas
analíticas del exportador. La caja de unidades tiene un resultado analítico:
(6 - 0,25) × (4 - 0,25) = 21,5625 m² útiles interiores.

Los errores `contiene` indican el mensaje del lector de ARQBIM; otro lector
puede redactarlo de otra forma, pero debe rechazar por el mismo motivo y sin
interrumpir el programa. El gzip se lee con tope de salida de 1 MiB, sin
descomprimirlo entero previamente.

## Regeneración por el dueño

`python scripts/generar_juego_comun.py --ingecad /ruta/a/ingecad --salida /tmp/juego`

El generador fija semilla, fecha y versión de ensayo 1.49.78-dev; esta última
es un dato de entrada del banco, para que cambiar la versión del programa no
reescriba las referencias. Usa las fábricas del modelo y sus exportadores.
Las pruebas regeneran en otra carpeta y comparan todos los bytes. Nunca
regeneran esta carpeta. No se modifican las referencias de las versiones previas.
'''


def escribir_json(ruta, datos):
    ruta.write_text(json.dumps(datos, ensure_ascii=False, sort_keys=True, indent=1) + '\n',
                    encoding='utf-8', newline='\n')


def referencia(ruta, desde):
    return {'fichero': Path(os.path.relpath(ruta, desde)).as_posix(),
            'sha256': hashlib.sha256(ruta.read_bytes()).hexdigest()}


def datos_elementos(contrato):
    elementos = {}
    for elemento in contrato['elements']:
        propiedades = elemento['psets'].get('ARQ_Partidas', {})
        partidas = []
        for clave in sorted(propiedades):
            if not clave.endswith('_Codigo'):
                continue
            prefijo = clave.removesuffix('_Codigo')
            funcion = propiedades.get(prefijo + '_Funcion')
            partida = {'prefijo': prefijo, 'codigo': propiedades[clave],
                       'unidad': propiedades[prefijo + '_Unidad'], 'funcion': funcion,
                       'medible': bool(funcion)}
            if not funcion:
                partida['motivo'] = 'La asignación no declara su función de medición.'
            partidas.append(partida)
        elementos[elemento['guid']] = {'clase': elemento['ifc_class'],
                                      'cantidades': elemento.get('quantities', {}),
                                      'partidas': partidas}
    return elementos


def publicar_modelo(carpeta, documento, que, *, sin_funcion=False):
    from arquitectura_ingecad import exchange, expediente, ifc_directo, partidas_ifc

    carpeta.mkdir()
    cuerpos = {}
    contrato = exchange.build(documento.doc, cuerpos=cuerpos)
    partidas_ifc.incorporar(documento.doc, contrato)
    if sin_funcion:
        for elemento in contrato['elements']:
            propiedades = elemento['psets'].get('ARQ_Partidas', {})
            if 'Part01_Funcion' in propiedades:
                del propiedades['Part01_Funcion']
                break
        else:
            raise ValueError('El caso sin función necesita una asignación real previa.')
    datos = expediente.construir(documento, ahora=FECHA)
    errores = expediente.validar(datos)
    if errores:
        raise ValueError(str(errores))
    ruta_arqexp = carpeta / 'modelo.arqexp'
    escribir_json(ruta_arqexp, datos)
    texto, _avisos = ifc_directo.texto(contrato, cuerpos, version=VERSION, fecha=FECHA,
                                     huella_modelo=expediente.huella(documento.doc))
    ruta_ifc = carpeta / 'modelo.ifc'
    ruta_ifc.write_text(texto, encoding='utf-8', newline='\n')
    esperado = {'juego': 'ctex.juego-modelo', 'version': 1, 'que': que, 'resultado': 'leer',
                'arqexp': referencia(ruta_arqexp, carpeta), 'ifc': referencia(ruta_ifc, carpeta),
                'huella_modelo': datos['huella_modelo'], 'huella_contenido': datos['huella_contenido'],
                'elementos': datos_elementos(contrato), 'superficies': datos['superficies'],
                'estados': {fila['clave']: fila['estado'] for fila in datos['comprobaciones']}}
    return esperado, datos


def caja_de_unidades():
    from arquitectura_ingecad import parameters_arq
    from tests.escenario_auditoria4 import Sesion

    with Sesion() as sesion:
        puntos = [(0, 0), (6, 0), (6, 4), (0, 4)]
        for inicio, fin in zip(puntos, puntos[1:] + puntos[:1]):
            sesion.muro(inicio, fin, espesor=0.25, altura=3)
        sesion.recinto((3, 2), 'Caja de unidades')
        valores = parameters_arq.load_defaults(sesion.d)
        parameters_arq.SetArchitecturalDefaults(valores).do(sesion.d)
        return sesion.d


def expresar_en_mm(dibujo):
    from ezdxf.math import Matrix44

    from arquitectura_ingecad import (
        architectural,
        levels,
        parameters_arq,
        unidades_exportacion,
    )

    copia = deepcopy(dibujo)
    fuentes = [(entidad, architectural.metadata(entidad)) for entidad in copia.modelspace()]
    for entidad, registro in fuentes:
        entidad.transform(Matrix44.scale(1000))
        if registro:
            datos = unidades_exportacion.escalar_datos(registro, 1000)
            architectural.guardar_datos_bim(copia.modelspace(), entidad, datos)
    for clave in (levels.KEY, parameters_arq.KEY):
        registro = copia.rootdict.get(clave)
        if registro is not None:
            datos = json.loads(''.join(str(t.value) for t in registro.tags if t.code in (1, 3)))
            texto = json.dumps(unidades_exportacion.escalar_datos(datos, 1000),
                               ensure_ascii=True, separators=(',', ':'))
            registro.reset([(1, texto[i:i + 240]) for i in range(0, len(texto), 240)])
    copia.header['$INSUNITS'] = 4
    return copia


def generar(salida, temporal):
    from core.document import Document

    import arquitectura_ingecad
    from arquitectura_ingecad import unidades_exportacion
    from scripts.generar_ejemplos_arqexp import (
        SEMILLA,
        _biblioteca,
        _Identidades,
        edificio_dbhr,
        vivienda_sencilla,
    )
    from tests.test_v14974_partidas_ifc import asignar_partidas

    os.environ['ARQ_BIBLIOTECA_TERMICA'] = str(_biblioteca(temporal))
    with patch.object(arquitectura_ingecad, '_VERSION', VERSION):
        documentos = {}
        for nombre, constructor, dxf in (
            ('01_vivienda', vivienda_sencilla, 'vivienda_sencilla.dxf'),
            ('02_edificio_dbhr', edificio_dbhr, 'edificio_dbhr.dxf'),
        ):
            with _Identidades(SEMILLA):
                constructor(temporal)
            documento = Document.load(temporal / dxf)
            asignar_partidas(documento)
            documentos[nombre] = documento
            carpeta = salida / nombre
            esperado, _datos = publicar_modelo(carpeta, documento, nombre)
            escribir_json(carpeta / 'ESPERADO.json', esperado)
        with _Identidades(78149):
            documento = caja_de_unidades()
        asignar_partidas(documento)
        for nombre, unidades, dibujo in (
            ('03_unidades_m', 'm', documento.doc),
            ('04_unidades_mm', 'mm', unidades_exportacion.copia_en_metros(
                expresar_en_mm(documento.doc))),
        ):
            carpeta = salida / nombre
            esperado, _datos = publicar_modelo(carpeta, SimpleNamespace(doc=dibujo, dirty=False, path=None),
                                              'Misma geometría expresada en ' + unidades)
            esperado['unidades_origen'] = unidades
            escribir_json(carpeta / 'ESPERADO.json', esperado)
        carpeta = salida / '06_sin_funcion'
        esperado, _datos = publicar_modelo(carpeta, documentos['01_vivienda'],
                                          'Una asignación sin función no se mide', sin_funcion=True)
        escribir_json(carpeta / 'ESPERADO.json', esperado)
    base = salida / '01_vivienda/modelo.arqexp'
    datos = json.loads(base.read_text(encoding='utf-8'))
    carpeta = salida / '05_ausencias_y_cero'
    carpeta.mkdir()
    esperado = {'juego': 'ctex.juego-modelo', 'version': 1, 'resultado': 'leer',
                'que': 'Un nulo con motivo y una cota cero explícita no son intercambiables',
                'arqexp': referencia(base, carpeta),
                'ausencias': [{'ruta': '/datos_calculo/altura_evacuacion/por_planta',
                               'ruta_motivo': '/datos_calculo/altura_evacuacion/motivo_por_planta',
                               'motivo': datos['datos_calculo']['altura_evacuacion']['motivo_por_planta']}],
                'ceros_declarados': [{'ruta': '/niveles/levels/0/elevation', 'origen': 'modelo'}]}
    escribir_json(carpeta / 'ESPERADO.json', esperado)
    carpeta = salida / '07_estados_no_cumplidos'
    carpeta.mkdir()
    escribir_json(carpeta / 'ESPERADO.json', {
        'juego': 'ctex.juego-modelo', 'version': 1, 'resultado': 'leer',
        'que': 'Nunca redactar PENDIENTE ni NO COMPROBADO como cumplimiento',
        'arqexp': referencia(base, carpeta), 'puede_declararse_cumple': False,
        'estados': {fila['clave']: fila['estado'] for fila in datos['comprobaciones']},
    })
    errores = (
        ('08_claves_repetidas', b'{"esquema":"uno","esquema":"dos"}', 'clave duplicada'),
        ('09_nan', b'{"dato":NaN}', 'no finito'),
        ('10_truncado', b'{"esquema":', 'Expecting value'),
    )
    for nombre, contenido, mensaje in errores:
        carpeta = salida / nombre
        carpeta.mkdir()
        ruta = carpeta / 'dañado.arqexp'
        ruta.write_bytes(contenido)
        escribir_json(carpeta / 'ESPERADO.json', {
            'juego': 'ctex.juego-modelo', 'version': 1, 'resultado': 'rechazar',
            'que': nombre, 'formato': 'arqexp', **referencia(ruta, carpeta),
            'error': {'contiene': mensaje},
        })
    carpeta = salida / '11_tamano_excedido'
    carpeta.mkdir()
    ruta = carpeta / 'demasiado_grande.arqexp.gz'
    # GzipFile fija OS=255 en todas las plataformas y no incorpora la ruta.
    with ruta.open('wb') as fichero, gzip.GzipFile(
            filename='', mode='wb', fileobj=fichero, mtime=0) as comprimido:
        comprimido.write(b' ' * (MIB + 1))
    escribir_json(carpeta / 'ESPERADO.json', {
        'juego': 'ctex.juego-modelo', 'version': 1, 'resultado': 'rechazar',
        'que': 'La salida descomprimida supera el tope', 'formato': 'arqexp+gzip',
        **referencia(ruta, carpeta), 'maximo_descomprimido': MIB,
        'error': {'contiene': 'supera el tope'},
    })
    (salida / 'LEEME.md').write_text(LEEME, encoding='utf-8', newline='\n')


def main():
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument('--ingecad', required=True, type=Path)
    argumentos.add_argument('--salida', required=True, type=Path)
    opciones = argumentos.parse_args()
    salida = opciones.salida.resolve()
    if salida.exists() and any(salida.iterdir()):
        raise SystemExit('La salida debe estar vacía; no se sobrescribe el juego publicado.')
    salida.mkdir(parents=True, exist_ok=True)
    sys.path[:0] = [str(RAIZ), str(opciones.ingecad.resolve())]
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    os.environ['ARQ_PERFIL'] = 'termico'
    with tempfile.TemporaryDirectory(prefix='arq_juego_modelo_') as carpeta:
        generar(salida, Path(carpeta))
    tamano = sum(p.stat().st_size for p in salida.rglob('*') if p.is_file())
    if tamano >= MIB:
        raise SystemExit(f'El juego ocupa {tamano} bytes: debe ser menor que 1 MiB.')
    print(f'Juego generado: {tamano} bytes, once casos.')


if __name__ == '__main__':
    main()
