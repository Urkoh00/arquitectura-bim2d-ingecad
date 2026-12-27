# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: procedencia, niveles y fases de creación sobre las órdenes existentes.
from copy import deepcopy
from dataclasses import dataclass, field
from hashlib import sha256

from core.commands import Command

from .architectural import guardar_datos_bim as _xdata, metadata, validate_wall
from .architectural_v10 import create_wall
from .geom.soldadura import TOLERANCIA
from .levels import load
from .plantagen_lectura import SECCIONES, TIPOS
from .transactions import SafeArchitecturalCommand

ORIGEN = 'plantagen'


def identidad(registro):
    return 'PG-' + registro['id']


@dataclass
class Informe:
    aplicado: bool = False
    creados: dict = field(default_factory=lambda: dict.fromkeys(SECCIONES, 0))
    omitidos: dict = field(default_factory=lambda: dict.fromkeys(SECCIONES, 0))
    avisos: list = field(default_factory=list)

    def omitir(self, seccion, registro, motivo):
        self.omitidos[seccion] += 1
        self.avisos.append(f"{seccion} {registro['id']}: {motivo}")


class ElementoConOrigen(Command):
    """La fábrica y su Deshacer siguen siendo los del elemento arquitectónico."""
    needs_regen = True

    def __init__(self, orden, propiedades):
        self.name = orden.name
        self.orden = orden
        self.propiedades = deepcopy(propiedades)
        self.arq_record = {**orden.arq_record, **propiedades}

    def do(self, document):
        self.orden.do(document)
        entidad = self.orden.entity
        registro = {**metadata(entidad), **self.propiedades}
        _xdata(document.doc.modelspace(), entidad, registro)

    def undo(self, document):
        self.orden.undo(document)
        self.removed_handles = getattr(self.orden, 'removed_handles', ())


class FaseImportacion(Command):
    needs_regen = True

    def __init__(self, contexto, seccion, preparar):
        self.name = 'ARQ importar ' + seccion
        self.contexto = contexto
        self.seccion = seccion
        self.preparar = preparar
        self.orden = None

    def do(self, document):
        if self.orden is None:
            ordenes = self.preparar(self.contexto)
            self.orden = SafeArchitecturalCommand(self.name, ordenes)
            self.contexto.informe.creados[self.seccion] = len(ordenes)
        self.orden.do(document)

    def undo(self, document):
        if self.orden is not None:
            self.orden.undo(document)
            self.removed_handles = getattr(self.orden, 'removed_handles', ())


class ExigirElementos(Command):
    name = 'ARQ comprobar importación'

    def __init__(self, informe):
        self.informe = informe

    def do(self, document):
        if not any(self.informe.creados.values()):
            raise ValueError('No se creó ningún elemento válido; se conserva la importación anterior')

    def undo(self, document):
        pass


class ContextoImportacion:
    def __init__(self, documento, lectura, informe):
        self.documento = documento
        self.datos = deepcopy(lectura)
        self.informe = informe
        self.anteriores = [e for e in documento.doc.modelspace()
                           if (metadata(e) or {}).get('origen') == ORIGEN]
        self.red = None
        self._excluir_colisiones()
        self.catalogo, self.niveles = self._niveles()
        self._proteger_manuales()

    def _excluir_colisiones(self):
        ajenos = {registro['id'] for e in self.documento.doc.modelspace()
                  if (registro := metadata(e) or {}).get('id') and registro.get('origen') != ORIGEN}
        for seccion in SECCIONES:
            conservados = []
            for registro in getattr(self.datos, seccion):
                if identidad(registro) in ajenos:
                    self.informe.omitir(seccion, registro,
                                        identidad(registro) + ' ya pertenece a un elemento manual')
                else:
                    conservados.append(registro)
            setattr(self.datos, seccion, conservados)
        muros = {r['id'] for r in self.datos.muros}
        for hueco in list(self.datos.huecos):
            if hueco['muro_id'] not in muros:
                self.informe.omitir('huecos', hueco, 'el muro se omitió por una colisión de identidad')
                self.datos.huecos.remove(hueco)

    def _niveles(self):
        catalogo = deepcopy(load(self.documento.doc))
        existentes = {nivel['name'].casefold(): nivel for nivel in catalogo['levels']}
        cabecera = self.datos.cabecera
        cotas = {cabecera['nivel_por_defecto']: cabecera['cota_nivel_m']}
        for registro in [*self.datos.recintos, *self.datos.muros, *self.datos.separaciones_virtuales]:
            cotas.setdefault(registro['nivel'], registro.get('cota', registro.get('cota_base', 0)))
        niveles = {}
        for nombre, cota in cotas.items():
            etiqueta = nombre.replace('_', ' ')
            etiqueta = etiqueta[:1].upper() + etiqueta[1:]
            nivel = existentes.get(etiqueta.casefold())
            if nivel is None:
                identificador = 'PG-NIVEL-' + sha256(nombre.encode('utf-8')).hexdigest()[:20]
                nivel = next((n for n in catalogo['levels'] if n['id'] == identificador), None)
                if nivel is not None and nivel.get('origen') != ORIGEN:
                    raise ValueError('La identidad del nivel importado pertenece a otro nivel')
                if nivel is None:
                    nivel = {'id': identificador, 'name': etiqueta, 'elevation': cota,
                             'origen': ORIGEN, 'nivel_origen': nombre}
                    catalogo['levels'].append(nivel)
                existentes[nivel['name'].casefold()] = nivel
            if abs(nivel['elevation'] - cota) > TOLERANCIA:
                self.informe.avisos.append(
                    f"Nivel {nivel['name']}: se conserva su elevación; las cotas importadas "
                    'se guardan mediante el desfase de cada elemento.')
            niveles[nombre] = nivel
        # El importador añade niveles, pero no desplaza los existentes ni cambia el activo.
        return catalogo, niveles

    def _proteger_manuales(self):
        propios = {(metadata(e) or {}).get('id') for e in self.anteriores
                   if (metadata(e) or {}).get('kind') == 'wall'}
        muros = {identidad(r): r for r in self.datos.muros}
        huecos = {}
        for entidad in self.documento.doc.modelspace():
            registro = metadata(entidad) or {}
            if (registro.get('kind') != 'opening' or registro.get('origen') == ORIGEN
                    or registro.get('wall_id') not in propios):
                continue
            anfitrion = registro['wall_id']
            if anfitrion not in muros:
                raise ValueError('La sustitución dejaría sin anfitrión una carpintería manual: '
                                 + anfitrion)
            huecos.setdefault(anfitrion, []).append(registro)
        for identificador, registros in huecos.items():
            datos = muros[identificador]
            puntos = datos['eje']
            candidato = {'id': identificador, 'a': [puntos['x1'], puntos['y1']],
                         'b': [puntos['x2'], puntos['y2']], 'thickness': datos['espesor'],
                         'height': datos['altura'], 'base': datos['cota_base'],
                         'openings': sorted(registros, key=lambda r: r['offset'])}
            try:
                validate_wall(candidato)
            except ValueError as error:
                raise ValueError('La sustitución no admite una carpintería manual: '
                                 + str(error)) from error

    def propiedades(self, registro, *, nivel=None, base=None):
        propiedades = {'id': identidad(registro), 'origen': ORIGEN,
                       'variante': self.datos.cabecera['variante']}
        nombre = nivel if nivel is not None else registro.get('nivel')
        if nombre is not None:
            destino = self.niveles[nombre]
            propiedades.update(level=destino['name'], level_id=destino['id'], nivel_origen=nombre)
            if base is not None:
                propiedades.update(base=base, level_offset=base - destino['elevation'])
        return propiedades


def preparar_muros(contexto):
    ordenes = []
    for datos in contexto.datos.muros:
        puntos = datos['eje']
        categoria, nombre = TIPOS[datos['tipo']]
        propiedades = contexto.propiedades(datos, base=datos['cota_base'])
        orden = create_wall((puntos['x1'], puntos['y1']), (puntos['x2'], puntos['y2']),
                            thickness=datos['espesor'], height=datos['altura'],
                            base=datos['cota_base'], reference=datos['referencia'], bulge=0,
                            wall_category=categoria, name=nombre, type_name=nombre,
                            material='Genérico', cara_exterior='auto',
                            level=propiedades['level'], level_id=propiedades['level_id'])
        propiedades['exterior_origen'] = datos['cara_exterior']
        ordenes.append(ElementoConOrigen(orden, propiedades))
    return ordenes

guardar_datos_bim = _xdata
