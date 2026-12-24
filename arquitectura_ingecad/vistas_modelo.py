# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: editar una fuente desde su vista actualiza esa representación en el mismo Deshacer.
from copy import deepcopy

from core.commands import Command

from .architectural import metadata
from .compat import require_document
from .transactions import SafeArchitecturalCommand
from .vistas_edicion import comprobar_edicion, datos_actuales
from .vistas_origen import candidatas, descripcion


class ActualizarVistaEditada(Command):
    name = 'ARQ actualizar vista editada'
    needs_regen = True

    def __init__(self, ancla):
        self.ancla = ancla
        self.cambio = None

    def do(self, documento):
        from .vistas_arq import VistaArq

        if self.cambio is None:
            comprobar_edicion(documento.doc, self.ancla)
            # Se prepara después de cambiar la fuente y regenerar la planta.
            # Construirla antes reutilizaría las caras anteriores del modelo.
            self.cambio = VistaArq(datos_actuales(self.ancla), self.ancla)
        self.cambio.do(documento)

    def undo(self, documento):
        if self.cambio is not None:
            self.cambio.undo(documento)


class ContextoDesdeVista:
    def __init__(self, contexto, ancla, fuentes):
        self.original = contexto
        self.ancla = ancla
        self.identidades = {metadata(entidad)['id'] for entidad in fuentes}
        self.fuentes = list(fuentes)
        self.registros = [deepcopy(metadata(entidad)) for entidad in fuentes]

    def __getattr__(self, nombre):
        return getattr(self.original, nombre)

    def execute(self, cambio):
        from .vistas_estado import estado

        dibujo = require_document(self.original).doc
        comprobar_edicion(dibujo, self.ancla)
        for entidad, registro in zip(self.fuentes, self.registros):
            if (not entidad.is_alive or entidad.doc is not dibujo
                    or entidad.dxf.owner != dibujo.modelspace().block_record_handle
                    or metadata(entidad) != registro):
                raise ValueError('El elemento ha cambiado; vuelva a abrir su ficha desde la vista')
        if estado(dibujo, metadata(self.ancla))['estado'] != 'al día':
            raise ValueError('La vista ha cambiado; actualícela antes de editar el modelo')
        self.original.execute(SafeArchitecturalCommand(
            'ARQ editar modelo desde vista', [cambio, ActualizarVistaEditada(self.ancla)]))
        self.registros = [deepcopy(metadata(entidad)) for entidad in self.fuentes]
        from core.plugins import PluginContext
        if isinstance(self.original, PluginContext):
            visibles = [e for e in dibujo.modelspace()
                        if (m := metadata(e) or {}).get('view_id') == metadata(self.ancla)['id']
                        and self.identidades.intersection(m.get('source_ids', []))]
            representantes = []
            for identidad in sorted(self.identidades):
                unica = next((e for e in visibles if metadata(e).get('source_ids') == [identidad]), None)
                if unica is not None:
                    representantes.append(unica)
            if not representantes:
                representantes = [e for e in dibujo.modelspace()
                                  if (m := metadata(e) or {}).get('view_id') == metadata(self.ancla)['id']
                                  and m.get('role') == 'titulo']
            self.original.select(representantes)


def contexto_para(contexto, detalle, identidad=None):
    ancla, fuentes = candidatas(contexto, detalle)
    if identidad is not None:
        fuentes = [entidad for entidad in fuentes if metadata(entidad)['id'] == identidad]
    if len(fuentes) != 1:
        raise ValueError('Elija expresamente uno de los propietarios de la representación')
    return ContextoDesdeVista(contexto, ancla, fuentes), fuentes[0]


def elegir(contexto, fuentes):
    """No se elige una fuente por orden de dibujo ni por cercanía aparente."""
    if len(fuentes) == 1:
        return metadata(fuentes[0])['id']
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QDialogButtonBox, QListWidget, QListWidgetItem
    from .bim_dialogs import crear_dialogo as _dialog

    cuadro, disposicion, botones = _dialog(
        contexto, 'ARQBIM-CTEX — Elegir elemento original',
        'La línea pertenece a varios elementos. Seleccione cuál desea editar; Cancelar no cambia el modelo.')
    lista = QListWidget()
    for entidad in fuentes:
        datos = metadata(entidad)
        item = QListWidgetItem(descripcion(entidad))
        item.setData(Qt.UserRole, datos['id'])
        lista.addItem(item)
    disposicion.addWidget(lista)
    disposicion.addWidget(botones)
    botones.button(QDialogButtonBox.Ok).setEnabled(False)
    lista.currentItemChanged.connect(lambda actual, _previo: botones.button(QDialogButtonBox.Ok).setEnabled(actual is not None))
    cuadro.resize(760, 340)
    if cuadro.exec() != 1:
        return None
    return lista.currentItem().data(Qt.UserRole)


def editar(contexto, detalle, identidad=None):
    from .arq_properties import editar_propiedades

    try:
        ancla, fuentes = candidatas(contexto, detalle)
        if identidad is None:
            identidad = elegir(contexto, fuentes)
        if identidad is None:
            return True
        elegidas = [entidad for entidad in fuentes if metadata(entidad)['id'] == identidad]
        if len(elegidas) != 1:
            raise ValueError('La elección no corresponde a una de las fuentes de la representación')
        entidad = elegidas[0]
        proxy = ContextoDesdeVista(contexto, ancla, elegidas)
        return editar_propiedades(proxy, entidad)
    except (ValueError, RuntimeError) as error:
        contexto.echo('Edición desde vista sin cambios: ' + str(error))
        return True


def seleccion(contexto, entidades):
    """Una selección concreta admite la misma paleta que sus fuentes en planta."""
    anclas = {}
    fuentes = {}
    for entidad in entidades:
        ancla, candidatas_pieza = candidatas(contexto, entidad)
        if len(candidatas_pieza) != 1:
            raise ValueError('Línea compartida: use doble clic para elegir el elemento original')
        anclas[metadata(ancla)['id']] = ancla
        original = candidatas_pieza[0]
        fuentes[metadata(original)['id']] = original
    if len(anclas) != 1:
        raise ValueError('Seleccione elementos de una sola vista para editar desde la paleta')
    return ContextoDesdeVista(contexto, next(iter(anclas.values())), list(fuentes.values())), list(fuentes.values())
