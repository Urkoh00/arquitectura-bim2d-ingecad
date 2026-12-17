# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: agarres públicos de muros rectos, con previsualización y cambio arquitectónico único.
from __future__ import annotations

import math
from types import SimpleNamespace

from core.commands import Command

from .architectural import metadata
from .architectural_v10 import wall_corners
from .geom.soldadura import TOLERANCIA
from .grids import GridGrips
from .level_layers import require_unlocked, target_available
from .transactions import ArchitecturalRegeneration, SafeArchitecturalCommand
from .wall_operaciones import reshape_wall

INICIO = 'arq_muro_inicio'
FIN = 'arq_muro_fin'
CENTRO = 'center'


def disponible(entidad):
    """El eje oculto hereda la protección de sus capas de representación."""
    datos = metadata(entidad) or {}
    if not target_available(entidad.doc, datos):
        return False
    try:
        require_unlocked(SimpleNamespace(doc=entidad.doc), entidad)
    except ValueError:
        return False
    return True


def extremos(datos, indice, punto):
    """El punto central traslada; los extremos mantienen fijo el opuesto."""
    destino = tuple(float(valor) for valor in punto[:2])
    if len(destino) != 2 or not all(math.isfinite(valor) for valor in destino):
        raise ValueError('El agarre necesita un punto finito')
    inicial = tuple(datos['a'])
    final = tuple(datos['b'])
    if indice == 0:
        inicial = destino
    elif indice == 1:
        final = destino
    elif indice == 2:
        centro = tuple((a + b) / 2 for a, b in zip(inicial, final))
        desplazamiento = tuple(p - c for p, c in zip(destino, centro))
        inicial = tuple(a + d for a, d in zip(inicial, desplazamiento))
        final = tuple(b + d for b, d in zip(final, desplazamiento))
    else:
        raise ValueError('Agarre de muro desconocido')
    if math.dist(inicial, final) <= 1e-8:
        raise ValueError('El muro debe conservar una longitud positiva')
    return inicial, final


def comandos_extremos(entidad, inicial, final, extremo_movido):
    """Conserva las esquinas coincidentes; valida cada vano antes de ejecutar."""
    if not disponible(entidad):
        raise ValueError('El muro pertenece a una capa o planta no editable')
    datos = metadata(entidad)
    comandos = reshape_wall(entidad, inicial, final, extremo_movido)
    movimientos = [(tuple(datos['a']), inicial), (tuple(datos['b']), final)]
    movimientos = [(antes, despues) for antes, despues in movimientos
                   if math.dist(antes, despues) > TOLERANCIA]
    if not movimientos:
        return comandos
    for vecino in entidad.doc.modelspace():
        registro = metadata(vecino) or {}
        if vecino is entidad or registro.get('kind') != 'wall':
            continue
        if registro.get('level_id') != datos.get('level_id'):
            continue
        if abs(registro.get('base', 0) - datos.get('base', 0)) > TOLERANCIA:
            continue
        extremos_vecino = [tuple(registro['a']), tuple(registro['b'])]
        movidos = []
        for indice, extremo in enumerate(extremos_vecino):
            for antes, despues in movimientos:
                if math.dist(extremo, antes) <= TOLERANCIA:
                    extremos_vecino[indice] = despues
                    movidos.append(indice)
                    break
        if not movidos:
            continue
        if registro.get('bulge'):
            raise ValueError('La esquina está unida a un muro curvo; ese encuentro requiere edición específica')
        if not disponible(vecino):
            raise ValueError('Una esquina está unida a un muro bloqueado o no editable')
        comandos.extend(reshape_wall(vecino, *extremos_vecino, movidos[0]))
    return comandos


class CambioAgarreMuro(Command):
    """Se construye después de que IngeCAD retire su previsualización nativa."""

    name = 'ARQ agarre de muro'
    needs_regen = True

    def __init__(self, contexto, entidad, indice, punto):
        self.contexto = contexto
        self.entidad = entidad
        self.indice = indice
        self.punto = tuple(punto[:2])
        self.cambio = None

    def do(self, documento):
        if self.cambio is None:
            try:
                datos = metadata(self.entidad)
                inicial, final = extremos(datos, self.indice, self.punto)
                operaciones = comandos_extremos(
                    self.entidad, inicial, final, 0 if self.indice == 0 else 1
                )
                self.cambio = SafeArchitecturalCommand(
                    self.name, [*operaciones, ArchitecturalRegeneration()]
                )
            except ValueError as error:
                # Devolver None desde drop cedería al estiramiento CAD genérico.
                # El rechazo consume el agarre y conserva el eje que restauró IngeCAD.
                self.contexto.echo(f'Muro sin modificar: {error}')
                return
        self.cambio.do(documento)

    def undo(self, documento):
        if self.cambio is not None:
            self.cambio.undo(documento)


class AgarresArquitectura:
    """Un despacho conserva los ejes estructurales y los agarres ajenos al plugin."""

    def __init__(self):
        self.ejes = GridGrips()
        from .vistas_guias import AgarresVista
        self.vistas = AgarresVista()
        from .cubiertas_huecos_tools import AgarrePieza
        self.tejado = AgarrePieza()
        from .escaleras_agarres import AgarresRecorrido
        self.escaleras = AgarresRecorrido()

    def propietarios(self, entidad):
        datos = metadata(entidad) or {}
        return [fuente for identificador in datos.get('grip_sources', [])
                if (fuente := entidad.doc.entitydb.get(identificador)) is not None
                and fuente.is_alive and (metadata(fuente) or {}).get('kind') == 'wall'
                and not (metadata(fuente) or {}).get('bulge')
                and disponible(fuente)]

    def fuente(self, entidad, indice):
        datos = metadata(entidad) or {}
        if datos.get('kind') == 'wall' and not datos.get('bulge'):
            return entidad, indice
        if datos.get('kind') == 'junction_edge':
            propietarios = self.propietarios(entidad)
            if 0 <= indice < 3 * len(propietarios):
                return propietarios[indice // 3], indice % 3
        return None, indice

    def grips(self, entidad):
        if entidad.dxftype() == 'INSERT':
            return self.escaleras.grips(entidad)
        vista = self.vistas.grips(entidad)
        if vista is not None:
            return vista
        pieza = self.tejado.grips(entidad)
        if pieza is not None:
            return pieza
        datos = metadata(entidad) or {}
        tipo = datos.get('kind')
        if tipo == 'grid_axis':
            return self.ejes.grips(entidad)
        if tipo == 'junction_edge':
            resultado = []
            for fuente in self.propietarios(entidad):
                registro = metadata(fuente)
                inicial = registro['a']
                final = registro['b']
                resultado.extend([
                    (*inicial, INICIO),
                    (*final, FIN),
                    ((inicial[0] + final[0]) / 2,
                     (inicial[1] + final[1]) / 2, CENTRO),
                ])
            return resultado
        if tipo == 'wall' and not datos.get('bulge'):
            # El grupo puede incluir el eje además de su portador: no duplicarlos.
            return []
        return None

    def move(self, entidad, indice, papel, punto):
        if entidad.dxftype() == 'INSERT':
            return self.escaleras.move(entidad, indice, punto)
        if (metadata(entidad) or {}).get('role') in ('guia', 'guia_camara'):
            return self.vistas.move(entidad, indice, papel, punto)
        if papel == self.tejado.PAPEL:
            return self.tejado.move(entidad, punto)
        datos = metadata(entidad) or {}
        if datos.get('kind') == 'grid_axis':
            return self.ejes.move(entidad, indice, papel, punto)
        fuente, indice = self.fuente(entidad, indice)
        if fuente is None:
            return False
        datos = metadata(fuente)
        try:
            inicial, final = extremos(datos, indice, punto)
            contorno = wall_corners(
                inicial, final, datos['thickness'], datos.get('reference', 'eje')
            )
        except ValueError:
            return True
        # Solo el portador capturado por SnapshotCommand cambia durante el gesto.
        # Esc y drop restauran puntos, capa y cierre antes de editar el modelo.
        if entidad.dxftype() == 'LINE':
            # El portador solo admite un segmento: anticipa la referencia del muro.
            entidad.dxf.start = (*inicial, 0)
            entidad.dxf.end = (*final, 0)
        else:
            entidad.set_points(contorno, format='xy')
            entidad.closed = True
        entidad.dxf.layer = '0'
        entidad.dxf.color = 2
        entidad.dxf.invisible = 0
        return True

    def drop(self, contexto, entidad, indice, papel, punto):
        if entidad.dxftype() == 'INSERT':
            return self.escaleras.drop(contexto, entidad, indice, punto)
        if (metadata(entidad) or {}).get('role') in ('guia', 'guia_camara'):
            return self.vistas.drop(contexto, entidad, indice, papel, punto)
        if papel == self.tejado.PAPEL:
            return self.tejado.drop(contexto, entidad, punto)
        datos = metadata(entidad) or {}
        if datos.get('kind') == 'grid_axis':
            return self.ejes.drop(contexto, entidad, indice, papel, punto)
        fuente, indice = self.fuente(entidad, indice)
        if fuente is None:
            return None
        return CambioAgarreMuro(contexto, fuente, indice, punto)
