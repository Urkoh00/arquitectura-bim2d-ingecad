# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ejemplos sintéticos para AYUDAARQ, construidos con las órdenes del plugin.
"""Cada ejemplo tiene su propio documento e historial; no recibe el dibujo abierto.

Las coordenadas son entradas didácticas. Los contornos, símbolos, cantidades y
ediciones los calculan las mismas funciones que usan las herramientas.
"""
from dataclasses import dataclass
from types import SimpleNamespace

from .architectural import metadata


ORDENES = (
    'MURO', 'MUROCURVO', 'MUROPARALELO', 'ESTIRAMURO', 'PIVOTAMURO', 'DIVIDEMURO',
    'BORRATRAMO', 'PARTEMURO', 'UNIRMURO', 'CURVAMURO', 'PILAR', 'PILARESENEJES',
    'EJES', 'CARPINTERIA', 'MOVERCARP', 'ARMARIOBIM', 'RECINTO', 'FORJADO',
    'HUECOFORJADO', 'DEFENSA', 'PARTICIONVIRTUAL', 'COTAMUROS', 'LINEASAMURO',
    'MEMORIACARP', 'SUPERFICIES',
)


@dataclass(frozen=True)
class Texto:
    punto: tuple
    texto: str
    altura: float
    ancho: float
    rotacion: float
    anclaje: int
    limites: tuple


@dataclass(frozen=True)
class Esquema:
    orden: str
    trazos: tuple
    textos: tuple
    anteriores: tuple
    clics: tuple
    opciones: tuple
    resultado: str
    registros: tuple


def _geometria(entidades, dibujo):
    """Aplana curvas para pintar; conserva el resultado DXF y sus textos reales."""
    from ezdxf.path import make_path
    from ezdxf import bbox

    trazos = []
    textos = []
    for entidad in entidades:
        capa = dibujo.layers.get(entidad.dxf.layer)
        if capa.is_off() or capa.is_frozen() or entidad.dxf.get('invisible', 0):
            continue
        tipo = entidad.dxftype()
        if tipo in ('INSERT', 'DIMENSION'):
            lineas_hijas, textos_hijos = _geometria(entidad.virtual_entities(), dibujo)
            trazos.extend(lineas_hijas)
            textos.extend(textos_hijos)
        elif tipo in ('TEXT', 'MTEXT'):
            punto = entidad.dxf.insert if tipo == 'MTEXT' else entidad.get_placement()[1]
            texto = entidad.plain_text() if tipo == 'MTEXT' else entidad.dxf.text
            altura = entidad.dxf.char_height if tipo == 'MTEXT' else entidad.dxf.height
            ancho = entidad.dxf.width if tipo == 'MTEXT' else 0.0
            rotacion = entidad.get_rotation() if tipo == 'MTEXT' else entidad.dxf.rotation
            if tipo == 'MTEXT':
                anclaje = entidad.dxf.attachment_point
            else:
                horizontal = min(entidad.dxf.halign, 2)
                vertical = {0: 3, 1: 3, 2: 2, 3: 1}[entidad.dxf.valign]
                anclaje = (vertical - 1) * 3 + horizontal + 1
            caja = bbox.extents([entidad], fast=True)
            limites = ((caja.extmin.x, caja.extmin.y), (caja.extmax.x, caja.extmax.y))
            textos.append(Texto((punto.x, punto.y), texto, altura, ancho,
                                rotacion, anclaje, limites))
        elif tipo == 'HATCH':
            # Los huecos permanecen huecos: se pintan sus bordes, sin una caja envolvente.
            for borde in entidad.paths:
                if hasattr(borde, 'vertices'):
                    puntos = tuple((float(p[0]), float(p[1])) for p in borde.vertices)
                    if puntos:
                        trazos.append((*puntos, puntos[0]))
        elif tipo == 'SOLID':
            puntos = tuple((p.x, p.y) for p in entidad.wcs_vertices())
            if puntos:
                trazos.append((*puntos, puntos[0]))
        elif tipo in ('LINE', 'LWPOLYLINE', 'POLYLINE', 'ARC', 'CIRCLE', 'ELLIPSE', 'SPLINE'):
            camino = make_path(entidad)
            puntos = tuple((p.x, p.y) for p in camino.flattening(0.003))
            if len(puntos) > 1:
                trazos.append(puntos)
    return tuple(trazos), tuple(textos)


class _Ejemplo:
    def __init__(self):
        from core.commands import History
        from core.document import Document
        from tools.base import ToolContext
        from .parameters_arq import load_defaults

        self.documento = Document.new()
        self.documento.doc.header['$INSUNITS'] = 6
        self.historial = History(self.documento)
        self.valores = load_defaults(self.documento)
        self.designada = None
        self.mensajes = []
        servicios = SimpleNamespace(window=SimpleNamespace(document=self.documento),
                                    pick_entity=lambda punto: self.designada)
        self.contexto = ToolContext(execute=self.historial.execute, prompt=self.mensajes.append,
                                   echo=self.mensajes.append, finish=lambda: None, services=servicios)
        self.anteriores = ()
        self.clics = []
        self.opciones = []
        self.resultado = ''

    @property
    def dibujo(self):
        return self.documento.doc

    def aplicar(self, orden, tipo='wall'):
        from .transactions import apply_architectural_change

        apply_architectural_change(self.contexto, orden, kind=tipo)
        return getattr(orden, 'entity', None)

    def muro(self, inicio=(0, 0), fin=(4, 0), **valores):
        from .architectural_v10 import create_wall

        return self.aplicar(create_wall(inicio, fin, **{'thickness': 0.2, **valores}))

    def guardar_antes(self):
        self.anteriores = _geometria(self.dibujo.modelspace(), self.dibujo)[0]

    def acotar(self, inicio, fin, desplazamiento):
        from . import cotas

        cotas.ensure_style(self.dibujo)
        tramos = cotas.chain([inicio, fin], inicio, fin, desplazamiento)
        for orden in cotas.dimension_commands(tramos, self.documento):
            self.historial.execute(orden)

    def descripcion(self, clics, opciones, resultado):
        self.clics = clics
        self.opciones = opciones
        self.resultado = resultado

    def habitacion(self):
        from .geom.bands import solve_records
        from .geom.spaces import space_at
        from .wall_tools import create_space

        vertices = [(0, 0), (4, 0), (4, 3), (0, 3)]
        for inicio, fin in zip(vertices, vertices[1:] + vertices[:1]):
            self.muro(inicio, fin)
        registros = [(m['id'], m) for e in self.dibujo.modelspace()
                     if (m := metadata(e) or {}).get('kind') == 'wall']
        recinto, motivo = space_at(solve_records(registros, []), (2, 1.5))
        if recinto is None:
            raise ValueError(motivo)
        orden, _ = create_space((2, 1.5), recinto, name='Estancia', number='01', height=2.7)
        self.aplicar(orden, 'space')
        return recinto

    def resolver(self, nombre):
        if nombre in ('MURO', 'MUROCURVO', 'DEFENSA'):
            curvo = nombre == 'MUROCURVO'
            valores = {'bulge': -0.35} if curvo else {}
            if nombre == 'DEFENSA':
                valores.update(wall_category='defensa', height=1.1,
                               defense_type='barandilla', void_ratio=0.8)
            self.muro(**valores)
            self.acotar((0, 0), (4, 0), -0.6)
            clics = [((0, 0), 'Inicio'), ((4, 0), 'Final')]
            if curvo:
                clics.append(((2, 0.7), 'Punto de paso'))
            self.descripcion(clics, ['Espesor 0,20 m', 'Referencia: eje'],
                             'Arco y caras concéntricas' if curvo else 'Tramo de 4,00 m')
        elif nombre in ('MUROPARALELO', 'DIVIDEMURO'):
            from .geom import drafting

            self.muro()
            self.guardar_antes()
            if nombre == 'MUROPARALELO':
                inicio, fin, referencia = drafting.parallel_wall(
                    (0, 0.1), (4, 0.1), 1.2, (2, 2), 0.2)
                self.muro(inicio, fin, reference=referencia)
                self.descripcion([((1, 0.1), 'Cara de referencia'), ((2, 2), 'Lado')],
                                 ['Distancia: 1,20 m', 'Espesor: 0,20 m'],
                                 'Muro paralelo a la referencia elegida')
            else:
                for inicio, fin, referencia in drafting.divide_walls(
                        (0, 0), (4, 0), 3, 0.2, length=2):
                    self.muro(inicio, fin, reference=referencia)
                self.descripcion([((0, 0), 'Inicio del reparto'), ((4, 0), 'Final del reparto')],
                                 ['Partes: 3', 'Longitud: 2,00 m'], 'Tres luces iguales')
        elif nombre in ('ESTIRAMURO', 'PIVOTAMURO', 'CURVAMURO'):
            from .transactions import SafeArchitecturalCommand as CompositeCommand
            from .geom import drafting
            from .wall_tools import reshape_wall

            muro = self.muro()
            self.guardar_antes()
            final = (5, 0) if nombre == 'ESTIRAMURO' else (4, 2)
            if nombre == 'CURVAMURO':
                from .curve_tools import CurvaMuroTool

                herramienta = CurvaMuroTool(self.contexto)
                herramienta.start()
                self.designada = muro
                herramienta.on_point((2, 0))
                herramienta.on_point((2, 1))
                final = (2, 1)
            else:
                extremos = drafting.move_end((0, 0), (4, 0), 1, final)
                self.aplicar(CompositeCommand(nombre, reshape_wall(muro, *extremos, 1)))
            self.descripcion([((3.8, 0), 'Designar extremo del muro'), (final, 'Destino / paso')],
                             ['Se conserva el otro extremo', 'Trazo gris: antes'],
                             'Mismo muro, geometría actualizada')
        elif nombre in ('BORRATRAMO', 'PARTEMURO', 'UNIRMURO'):
            from .wall_tools import BorraTramoTool, ParteMuroTool, UnirMuroTool

            muro = self.muro()
            segundo = None
            if nombre == 'BORRATRAMO':
                self.muro((1, -1), (1, 1))
                self.muro((3, -1), (3, 1))
            elif nombre == 'UNIRMURO':
                segundo = self.muro((5, 0), (7, 0))
            self.guardar_antes()
            clases = {'BORRATRAMO': BorraTramoTool, 'PARTEMURO': ParteMuroTool,
                      'UNIRMURO': UnirMuroTool}
            herramienta = clases[nombre](self.contexto)
            herramienta.start()
            self.designada = muro
            puntos = [(2, 0)]
            herramienta.on_point(puntos[0])
            if nombre == 'PARTEMURO':
                puntos.extend([(1.5, 0), (2.5, 0)])
                for punto in puntos[1:]:
                    herramienta.on_point(punto)
            elif segundo is not None:
                self.designada = segundo
                puntos.append((6, 0))
                herramienta.on_point(puntos[-1])
            self.descripcion([(p, 'Designar' if i == 0 else 'Segundo punto')
                              for i, p in enumerate(puntos)], ['Trazo gris: antes'],
                             'Un solo muro' if nombre == 'UNIRMURO' else 'Tramo central abierto')
        elif nombre in ('PILAR', 'EJES', 'PILARESENEJES'):
            from . import columns, grids

            valores = {**self.valores['column'], 'cover': 0}
            if nombre == 'PILAR':
                self.aplicar(columns.column_command((0, 0), valores), 'column')
                self.acotar((-0.15, -0.15), (0.15, -0.15), -0.25)
                self.descripcion([((0, 0), 'Centro del pilar')],
                                 ['Sección: 0,30 × 0,30 m', 'Enganche: centro'], 'Pilar rectangular')
            else:
                self.historial.execute(grids.create_grid((0, 0), {'x': '2x3', 'y': '1x3'}))
                if nombre == 'PILARESENEJES':
                    grids.place_columns(self.contexto, valores)
                self.descripcion([((0, 0), 'Origen de la rejilla')],
                                 ['X: 2 × 3,00 m', 'Y: 1 × 3,00 m'],
                                 'Seis pilares vinculados a los ejes' if nombre == 'PILARESENEJES'
                                 else 'Rejilla con intervalos y rótulos')
        elif nombre in ('CARPINTERIA', 'MOVERCARP', 'ARMARIOBIM', 'MEMORIACARP'):
            self.carpinteria(nombre)
        elif nombre in ('RECINTO', 'PARTICIONVIRTUAL', 'SUPERFICIES', 'COTAMUROS'):
            self.recintos(nombre)
        elif nombre in ('FORJADO', 'HUECOFORJADO'):
            from . import slabs

            exterior = [(0, 0), (4, 0), (4, 3), (0, 3)]
            orden = slabs.apply_new(self.contexto, exterior)
            self.acotar((0, 0), (4, 0), -0.6)
            clics = [(p, 'Vértice del contorno') for p in exterior]
            if nombre == 'HUECOFORJADO':
                self.guardar_antes()
                registro = slabs.read(orden.entity)
                hueco = [(1, 1), (2, 1), (2, 2), (1, 2)]
                self.aplicar(slabs.EditSlab(orden.entity, {**registro, 'holes': [hueco]}))
                clics = [((0.5, 0.5), 'Designar forjado'), *[(p, 'Vértice del hueco') for p in hueco]]
            self.descripcion(clics, ['Intro: cerrar el contorno', 'Canto: 0,20 m'],
                             'Forjado con hueco de 1,00 m²' if nombre == 'HUECOFORJADO'
                             else 'Forjado de 4,00 × 3,00 m')
        elif nombre == 'LINEASAMURO':
            from .convert_tools import detect

            espacio = self.dibujo.modelspace()
            for y in (0, 0.2):
                espacio.add_line((0, y), (4, y))
            self.guardar_antes()
            muros, _, _, _ = detect(self.dibujo, (-1, -1), (5, 1))
            for inicio, fin, espesor in muros:
                self.muro(inicio, fin, thickness=espesor)
            self.descripcion([((-1, -1), 'Primera esquina'), ((5, 1), 'Esquina opuesta')],
                             ['Espesores: 0,07–0,50 m', 'Confirmar la previsualización'],
                             f'{len(muros)} muro reconocido; espesor real 0,20 m')

    def carpinteria(self, nombre):
        from .architectural_v10 import create_opening, edit_opening

        muro = self.muro()
        if nombre == 'ARMARIOBIM':
            from .cabinets import create

            self.aplicar(create(muro, 1, 1.2, 0.6, 2.1, mode='adosado'), 'opening')
            self.acotar((1, 0.1), (2.2, 0.1), -0.7)
            self.descripcion([((1, 0.1), 'Cara de acceso y jamba')],
                             ['Adosado', 'Ancho 1,20 m; fondo 0,60 m', 'Dos hojas correderas'],
                             'Armario delante del muro, sin vaciarlo')
            return
        puerta = self.aplicar(create_opening(muro, 0.7, 0.9, 0, 2.1, kind='door'), 'opening')
        if nombre == 'MOVERCARP':
            self.guardar_antes()
            self.aplicar(edit_opening(puerta, offset=2.2), 'opening')
            self.descripcion([((1, 0), 'Designar la puerta'), ((2.2, 0), 'Nueva jamba')],
                             ['F6: cambia la cota activa', 'Distancia: 2,20 m'],
                             'La misma puerta se desplaza por el muro')
        elif nombre == 'MEMORIACARP':
            from . import memoria_plano, memoria_modelo

            _, preparar = memoria_modelo.preparar(self.dibujo)
            self.historial.execute(preparar)
            configuracion = memoria_plano.configuracion_inicial(self.documento)
            self.historial.execute(memoria_plano.PlanoMemoria(configuracion, (0, -1)))
            self.descripcion([((0, -1), 'Inserción del plano')],
                             ['Fichas, cotas y tabla', 'Actualizar tras editar el modelo'],
                             'Plano derivado de la puerta del ejemplo')
        else:
            self.acotar((0.7, 0.1), (1.6, 0.1), -0.6)
            self.descripcion([((0.7, 0.1), 'Cara y jamba'), ((1.3, 1), 'Sentido de apertura')],
                             ['Puerta de una hoja', 'Hueco: 0,90 m; altura: 2,10 m'],
                             'Vano, cerco y hoja generados juntos')

    def recintos(self, nombre):
        from . import cotas, particiones_virtuales, superficies

        recinto = self.habitacion()
        clics = [((2, 1.5), 'Clic dentro del recinto')]
        opciones = ['Límite: caras interiores de los muros']
        resultado = f"Superficie interior: {recinto['area']:.2f} m²".replace('.', ',')
        if nombre == 'PARTICIONVIRTUAL':
            self.aplicar(particiones_virtuales.create([(2, 0), (2, 3)]), 'virtual_partition')
            clics = [((2, 0), 'Inicio en un muro'), ((2, 3), 'Final en el muro opuesto')]
            opciones = ['Sin espesor ni volumen', 'RECINTO: un clic a cada lado']
            resultado = 'Límite virtual que reparte la estancia'
        elif nombre == 'SUPERFICIES':
            filas, totales = superficies.table(self.dibujo)
            lineas, textos = superficies.layout(filas, totales, (0, -1))
            self.historial.execute(superficies.AreaTableCommand(lineas, textos))
            clics = [((0, -1), 'Inserción del cuadro')]
            opciones = ['Cuadro calculado desde los recintos']
        elif nombre == 'COTAMUROS':
            inicio, fin = (-0.5, 1.5), (4.5, 1.5)
            aristas = cotas.outline_edges(self.dibujo)
            puntos = cotas.crossings(aristas, inicio, fin)
            cotas.ensure_style(self.dibujo)
            for orden in cotas.dimension_commands(cotas.chain(puntos, inicio, fin, -1), self.documento):
                self.historial.execute(orden)
            clics = [(inicio, 'Inicio de la línea de corte'), (fin, 'Final de la línea de corte')]
            opciones = ['Se acota cada cara atravesada', 'Cota mínima: PARAMETROSARQ']
            resultado = 'Cadena de cotas entre caras de los muros'
        self.descripcion(clics, opciones, resultado)


def generar(orden):
    nombre = str(orden).lstrip('-').upper()
    if nombre == 'REJILLA':
        nombre = 'EJES'
    if nombre not in ORDENES:
        return None
    ejemplo = _Ejemplo()
    ejemplo.resolver(nombre)
    trazos, textos = _geometria(ejemplo.dibujo.modelspace(), ejemplo.dibujo)
    registros = tuple(metadata(e) for e in ejemplo.dibujo.modelspace() if metadata(e))
    return Esquema(nombre, trazos, textos, ejemplo.anteriores, tuple(ejemplo.clics),
                   tuple(ejemplo.opciones), ejemplo.resultado, registros)
