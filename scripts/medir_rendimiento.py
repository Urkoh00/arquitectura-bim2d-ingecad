# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: mide órdenes reales con un edificio sintético, cuenta barridos y conserva huellas sin cuantizar.
"""Ejemplo: python scripts/medir_rendimiento.py --plantas 6 --salida antes.json.

El caso grande no se ejecuta al pasar pytest. Cada repetición abre el mismo DXF
en un proceso independiente; preparar el edificio y abrirlo quedan fuera del
tiempo de la orden. El tiempo incluye la instrumentación, idéntica antes/después.
Fecha, versión del productor y UUID de ensayo se fijan para comparar contenido,
no las magnitudes del modelo. No se redondean coordenadas ni huellas.
"""
import argparse
from collections import Counter
from dataclasses import asdict, is_dataclass
from decimal import Decimal
import datetime
import hashlib
import inspect
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch
import uuid

RAIZ = Path(__file__).resolve().parents[1]
FECHA = datetime.datetime(2026, 12, 23, tzinfo=datetime.timezone.utc)
ORDENES = ('regenerar', 'cumplimiento', 'expediente', 'mediciones', 'ifc', 'igz', 'vistas', 'validar')


def construir(k, lado=5.0, puertas_por_recinto=1, usos=('Cocina',)):
    """El banco de amueblado existente mantiene su API y sus mismos resultados."""
    _rutas()
    from scripts.medir_amueblado import construir as construir_amueblado
    return construir_amueblado(k, lado, puertas_por_recinto, usos)


def __getattr__(nombre):
    if nombre in ('Contadores', 'mediana', 'medir', 'main'):
        _rutas()
        from scripts import medir_amueblado
        return getattr(medir_amueblado, nombre)
    raise AttributeError(nombre)


def _json_auxiliar(valor):
    if is_dataclass(valor):
        return asdict(valor)
    if isinstance(valor, Path):
        return str(valor)
    if isinstance(valor, Decimal):
        return {'decimal': str(valor)}
    if hasattr(valor, 'tolist'):
        return valor.tolist()
    if hasattr(valor, 'x') and hasattr(valor, 'y') and hasattr(valor, 'z'):
        return list(valor)
    if hasattr(valor, 'dxftype'):
        from ezdxf.lldxf.tagwriter import TagCollector
        return {'tipo_dxf': valor.dxftype(),
                'etiquetas': [(t.code, t.value) for t in TagCollector.dxftags(valor)]}
    raise TypeError('Dato no serializable: ' + type(valor).__name__)


def contenido(datos):
    return json.dumps(datos, ensure_ascii=False, sort_keys=True, separators=(',', ':'),
                      allow_nan=False, default=_json_auxiliar).encode('utf-8')


def huella(datos):
    return hashlib.sha256(contenido(datos)).hexdigest()


class ContarBarridos:
    """Cuenta invocaciones, iteraciones completas y cortas, y entidades visitadas."""
    def __init__(self, dibujo):
        self.dibujo = dibujo
        self.llamadas = 0
        self.barridos = 0
        self.completos = 0
        self.entidades_visitadas = 0
        self.origenes = Counter()

    def __enter__(self):
        from ezdxf.layouts import Modelspace
        original_modelspace = self.dibujo.modelspace
        original_iterar = Modelspace.__iter__

        def obtener(*argumentos, **opciones):
            self.llamadas += 1
            return original_modelspace(*argumentos, **opciones)

        def iterar(espacio):
            if espacio.doc is not self.dibujo:
                yield from original_iterar(espacio)
                return
            self.barridos += 1
            marco = inspect.currentframe().f_back
            ruta = Path(marco.f_code.co_filename)
            nombre = str(ruta.relative_to(RAIZ)) if ruta.is_relative_to(RAIZ) else ruta.name
            self.origenes[f'{nombre}:{marco.f_lineno}:{marco.f_code.co_name}'] += 1
            del marco
            for entidad in original_iterar(espacio):
                self.entidades_visitadas += 1
                yield entidad
            self.completos += 1

        self._modelo = patch.object(self.dibujo, 'modelspace', obtener)
        self._iterador = patch.object(Modelspace, '__iter__', iterar)
        self._modelo.start()
        self._iterador.start()
        return self

    def __exit__(self, *_error):
        self._iterador.stop()
        self._modelo.stop()

    def resumen(self):
        return {'llamadas_modelspace': self.llamadas, 'barridos': self.barridos,
                'barridos_completos': self.completos, 'entidades_visitadas': self.entidades_visitadas,
                'origenes': dict(self.origenes.most_common())}


def _rutas(modelador=False):
    variable = 'INGETRAZO_SRC' if modelador else 'INGECAD_SRC'
    defecto = RAIZ.parent / ('ingetrazo' if modelador else 'ingecad')
    anfitrion = Path(os.environ.get(variable, defecto)).resolve()
    sys.path[:0] = [str(anfitrion), str(RAIZ)]
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    os.environ.setdefault('ARQ_PERFIL', 'termico')
    return anfitrion


def foto_entidades(dibujo):
    from ezdxf.lldxf.tagwriter import TagCollector
    def etiquetas(entidad):
        return [(t.code, t.value) for t in TagCollector.dxftags(entidad)]
    return huella({'entidades': [etiquetas(e) for e in dibujo.modelspace()],
                   'bloques': {b.name: [etiquetas(e) for e in b]
                               for b in dibujo.blocks if not b.name.startswith(('*Model', '*Paper'))}})


def _igz(contrato, destino):
    ruta = destino / 'edificio.arqbim'
    ruta.write_bytes(contenido(contrato))
    salida = destino / 'igz_resultado.json'
    subprocess.run([sys.executable, "-X", "utf8", str(Path(__file__)), '--igz', str(ruta),
                    '--salida', str(salida)], check=True, timeout=600,
                   stdout=subprocess.DEVNULL)
    return json.loads(salida.read_text())


def _exportar_igz(entrada, salida):
    _rutas(modelador=True)
    sys.path.insert(0, str(RAIZ / 'arquitectura_ingetrazo'))
    contador = [0]

    def identificador():
        contador[0] += 1
        return uuid.uuid5(uuid.UUID('c5ce6a5a-838f-48d0-8641-6bcd527638b8'),
                          f'escena-{contador[0]}')

    # El hijo importa únicamente IngeTrazo: ambos anfitriones tienen un paquete core.
    with patch('uuid.uuid4', identificador):
        import arquitectura_bim
        ruta = entrada.with_suffix('.igz')
        datos, _escena, problemas = arquitectura_bim.to_igz(entrada, ruta)
    salida.write_text(json.dumps({'contenido_igz': hashlib.sha256(ruta.read_bytes()).hexdigest(),
                                  'contrato': huella(datos), 'problemas': problemas},
                                 ensure_ascii=False, indent=2) + '\n')


def ejecutar_orden(nombre, documento, contexto, destino):
    from arquitectura_ingecad import calculos_orden, exchange
    if nombre == 'regenerar':
        from arquitectura_ingecad.wall_network import RegenerateContoursCommand
        orden = RegenerateContoursCommand()
        contexto.execute(orden)
        return {'avisos': orden.issues, 'trazos': orden.new_count}
    if nombre == 'cumplimiento':
        return calculos_orden.evaluar_cumplimiento(documento)
    if nombre == 'expediente':
        return calculos_orden.construir_expediente(documento, ahora=FECHA)
    if nombre == 'mediciones':
        grupos, avisos = calculos_orden.medir(documento.doc)
        return {'grupos': [{'datos': vars(g), 'codigo': g.codigo, 'unidades': g.unidades,
                            'cantidades': {u: g.cantidad(u) for u in g.unidades},
                            'lineas': {u: g.lineas(u) for u in g.unidades}}
                           for g in grupos], 'avisos': avisos}
    if nombre in ('ifc', 'igz'):
        cuerpos = {}
        contrato = exchange.build(documento.doc, cuerpos=cuerpos)
        if nombre == 'igz':
            return {'contrato': huella(contrato), 'igz': _igz(contrato, destino)}
        from arquitectura_ingecad import ifc_directo
        texto, avisos = ifc_directo.texto(contrato, cuerpos, version='caracterizacion',
                                        fecha=FECHA, nombre='edificio.ifc')
        (destino / 'edificio.ifc').write_text(texto)
        return {'contrato': huella(contrato), 'ifc': hashlib.sha256(texto.encode()).hexdigest(),
                'avisos': avisos}
    if nombre == 'vistas':
        from arquitectura_ingecad import vistas_arq
        cambios = vistas_arq.actualizar(contexto)
        return [{'datos': cambio.datos, 'resumen': cambio.resumen} for cambio in cambios]
    if nombre == 'validar':
        from arquitectura_ingecad import quality
        return quality.audit_architecture(documento)
    raise ValueError('Orden no prevista: ' + nombre)


def trabajador(nombre, entrada, salida):
    _rutas()
    import arquitectura_ingecad
    from core.commands import History
    from core.document import Document
    from tests.escenario_grande import _Identidades
    arquitectura_ingecad._VERSION = 'caracterizacion_v14970'
    documento = Document.load(entrada)
    historial = History(documento)
    mensajes = []
    contexto = SimpleNamespace(document=documento, execute=historial.execute, echo=mensajes.append)
    destino = salida.parent / 'artefactos'
    destino.mkdir(exist_ok=True)
    if nombre == 'vistas':
        from arquitectura_ingecad import vistas_arq
        vistas_arq.generar(contexto, {'id': 'vista_sintetica', 'tipo': 'alzado',
            'nombre': 'Alzado de medida', 'p': [-1, -2], 'q': [23, -2], 'lado': [11, 5],
            'profundidad': None, 'insert': [40, 0]})
    antes = foto_entidades(documento.doc)
    with patch('uuid.uuid4', _Identidades()), ContarBarridos(documento.doc) as contador:
        inicio = time.perf_counter()
        resultado = ejecutar_orden(nombre, documento, contexto, destino)
        tiempo = time.perf_counter() - inicio
    despues = foto_entidades(documento.doc)
    datos = {'orden': nombre, 'estado': 'correcto', 'segundos': tiempo,
             **contador.resumen(), 'entidades_antes': antes, 'entidades_despues': despues,
             'resultado': huella(resultado), 'mensajes': mensajes}
    (destino / (nombre + '_contenido.json')).write_bytes(contenido(resultado))
    salida.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + '\n')


def principal():
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument('--plantas', type=int, default=6)
    argumentos.add_argument('--salida', type=Path, required=True)
    argumentos.add_argument('--operaciones', default=','.join(ORDENES))
    argumentos.add_argument('--repeticiones', type=int, default=3)
    argumentos.add_argument('--tiempo-maximo', type=float, default=600)
    argumentos.add_argument('--entrada', type=Path)
    argumentos.add_argument('--trabajador', choices=ORDENES)
    argumentos.add_argument('--igz', type=Path)
    opciones = argumentos.parse_args()
    if opciones.igz:
        _exportar_igz(opciones.igz, opciones.salida)
        return
    if opciones.trabajador:
        trabajador(opciones.trabajador, opciones.entrada, opciones.salida)
        return
    _rutas()
    from tests.escenario_grande import crear_edificio
    from arquitectura_ingecad import expediente
    from bundle_roundtrip import bundle
    bundle()
    opciones.salida = opciones.salida.resolve()
    opciones.salida.parent.mkdir(parents=True, exist_ok=True)
    entorno = opciones.salida.parent / f'caso_{opciones.plantas}_plantas'
    entorno.mkdir(exist_ok=True)
    entrada = opciones.entrada
    if entrada is None:
        inicio = time.perf_counter()
        edificio = crear_edificio(opciones.plantas, regenerar=True)
        entrada = entorno / 'edificio.dxf'
        edificio.documento.doc.saveas(entrada)
        preparacion = time.perf_counter() - inicio
        huella_modelo = expediente.huella(edificio.documento.doc)
    else:
        from core.document import Document
        preparacion = 0.0
        huella_modelo = expediente.huella(Document.load(entrada).doc)
    ordenes = opciones.operaciones.split(',')
    if set(ordenes) - set(ORDENES) or opciones.repeticiones < 1:
        raise ValueError('Órdenes o número de repeticiones no válidos')
    filas = []
    for nombre in ordenes:
        muestras = []
        for repeticion in range(opciones.repeticiones):
            salida = entorno / f'{nombre}_{repeticion}.json'
            comando = [sys.executable, "-X", "utf8", str(Path(__file__)), '--trabajador', nombre,
                       '--entrada', str(entrada.resolve()), '--salida', str(salida)]
            reloj = time.perf_counter()
            try:
                proceso = subprocess.run(comando, text=True, encoding="utf-8", capture_output=True,
                                         timeout=opciones.tiempo_maximo, check=False)
            except subprocess.TimeoutExpired:
                muestras.append({'estado': 'tiempo_agotado', 'segundos': time.perf_counter() - reloj})
                break
            if proceso.returncode:
                muestras.append({'estado': 'error', 'detalle': proceso.stderr[-5000:]})
                break
            muestras.append(json.loads(salida.read_text()))
        correctas = [m for m in muestras if m['estado'] == 'correcto']
        fila = {'orden': nombre, 'muestras': muestras}
        if len(correctas) == opciones.repeticiones:
            fila.update(segundos_mediana=statistics.median(m['segundos'] for m in correctas),
                        barridos=correctas[0]['barridos'], resultado=correctas[0]['resultado'],
                        entidades_despues=correctas[0]['entidades_despues'])
            fila['determinista'] = all((m['resultado'], m['entidades_despues']) ==
                                      (fila['resultado'], fila['entidades_despues']) for m in correctas)
        filas.append(fila)
        print(nombre, fila.get('segundos_mediana', muestras[-1]['estado']),
              fila.get('barridos', ''), flush=True)
        documento = {'esquema': 'arq.rendimiento/v1', 'plantas': opciones.plantas,
                     'huella_modelo': huella_modelo, 'preparacion_segundos': preparacion,
                     'python': platform.python_version(), 'plataforma': platform.platform(),
                     'instrumentacion': 'tiempo con contador; iteraciones cortas y completas por separado',
                     'entrada': str(entrada), 'ordenes': filas}
        opciones.salida.write_text(json.dumps(documento, ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    opciones_nuevas = {'--plantas', '--salida', '--operaciones', '--entrada', '--trabajador', '--igz'}
    if any(argumento.partition('=')[0] in opciones_nuevas for argumento in sys.argv[1:]):
        principal()
    else:
        _rutas()
        from scripts.medir_amueblado import main
        main()
