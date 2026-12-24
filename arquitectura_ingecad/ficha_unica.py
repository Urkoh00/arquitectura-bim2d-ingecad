# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: FICHAARQ, una sola ficha para lo seleccionado: un elemento, varios iguales o una mezcla por grupos.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Ficha única de la selección.

* **Un elemento**: su ficha completa, la de siempre (``arq_properties.editar_propiedades``).
* **Varios de la misma clase y tipo** (muros, pilares, puertas o ventanas, recintos):
  la ficha del primero. Al aceptar, **solo lo que se ha cambiado** se aplica a
  todos; lo demás de cada uno se conserva. Un solo Deshacer.
* **Una mezcla**: un cuadro con los grupos de la selección (clase, tipo y número).
  Desde ahí se edita cada grupo, o se deja seleccionado solo ese grupo.

La variante ``-FICHAARQ`` hace lo mismo por la línea de órdenes, con las preguntas
de ``-PROPIEDADESARQ``.
"""
from __future__ import annotations

from copy import deepcopy

from .architectural import metadata

#: Clases que se editan juntas con la ficha de una de ellas.
VARIOS = ("wall", "column", "opening", "space")
NOMBRES = {"wall": "Muros", "column": "Pilares", "opening": "Carpinterías", "space": "Recintos",
           "slab": "Forjados", "roof": "Cubiertas", "stair": "Escaleras", "ramp": "Rampas", "furniture": "Muebles",
           "elevator": "Ascensores", "drain": "Bajantes", "virtual_partition": "Particiones virtuales",
           "roof_opening": "Ventanas de cubierta"}
#: Lo que identifica o sitúa a cada elemento: nunca se copia de uno a otros.
PROPIOS = frozenset(("id", "kind", "a", "b", "bulge", "center", "offset", "wall_id", "outer", "holes", "seed",
                     "points", "copied_from", "candados", "label_point", "number", "openings", "hole_ids"))


def clave(registro):
    """(clase, subtipo) con que se agrupa: dos elementos del mismo grupo comparten ficha."""
    kind = registro.get("kind")
    if kind == "opening":
        if registro.get("cabinet"):
            return "opening", "armario"
        return "opening", {"door": "puerta", "window": "ventana", "gap": "hueco"}.get(registro.get("type"), "")
    if kind in ("wall", "column"):
        return kind, registro.get("type_name") or ""
    return kind, ""


def etiqueta(grupo, cuantos):
    kind, subtipo = grupo
    nombre = NOMBRES.get(kind, kind)
    if kind == "opening" and subtipo:
        nombre = {"puerta": "Puertas", "ventana": "Ventanas", "hueco": "Huecos", "armario": "Armarios"}[subtipo]
    elif subtipo:
        nombre += " · " + subtipo
    return f"{nombre} ({cuantos})"


def grupos(ctx, seleccion):
    """[(clave, [entidades fuente])] de la selección, sin repetir elementos, en orden estable."""
    from .paleta_arq import fuentes

    salida = {}
    for entidad in fuentes(ctx, seleccion):
        registro = metadata(entidad) or {}
        if registro.get("kind"):
            salida.setdefault(clave(registro), []).append(entidad)
    return sorted(salida.items(), key=lambda par: (list(NOMBRES).index(par[0][0]) if par[0][0] in NOMBRES else 99,
                                                   par[0][1]))


def cambios(antes, despues):
    """Lo que la ficha cambió respecto al elemento que se mostró."""
    return {k: deepcopy(v) for k, v in despues.items()
            if not k.startswith("_") and k not in PROPIOS and antes.get(k) != v}


def aplicar_grupo(ctx, entidades, antes, despues):
    """Aplica a todas las ``entidades`` lo cambiado en la ficha. Devuelve cuántas cambian."""
    from .arq_properties import cambio_propiedades
    from .compat import require_document
    from .level_layers import require_unlocked
    from .paleta_arq import validar_conjunto
    from .transactions import SafeArchitecturalCommand, apply_architectural_change

    nuevos = cambios(antes, despues)
    if not nuevos:
        return 0
    documento = require_document(ctx)
    pasos = []
    for entidad in entidades:
        require_unlocked(documento, entidad)
        registro = metadata(entidad)
        if any(registro.get(k) != v for k, v in nuevos.items()):
            pasos.append(cambio_propiedades(ctx, entidad, {**deepcopy(registro), **nuevos}))
    if not pasos:
        return 0
    validar_conjunto(documento, pasos)
    kind = metadata(entidades[0])["kind"]
    apply_architectural_change(ctx, SafeArchitecturalCommand("ARQ ficha de varios elementos", pasos), kind=kind)
    return len(pasos)


def ficha_de_grupo(ctx, entidades):
    """Abre la ficha que corresponde y aplica el resultado. Devuelve True si atendió la petición."""
    from . import bim_dialogs
    from .arq_properties import editar_propiedades

    if len(entidades) == 1:
        return editar_propiedades(ctx, entidades[0])
    primera = entidades[0]
    registro = deepcopy(metadata(primera))
    if registro["kind"] not in VARIOS:
        ctx.echo(f"FICHAARQ: {NOMBRES.get(registro['kind'], registro['kind']).lower()} de uno en uno; "
                 "abra la ficha de cada elemento o use la paleta de propiedades")
        return True
    if registro["kind"] == "opening" and registro.get("cabinet"):
        ctx.echo("FICHAARQ: los armarios se editan de uno en uno")
        return True
    if registro["kind"] == "wall":
        despues = bim_dialogs.wall_properties(ctx, registro)
    elif registro["kind"] == "column":
        despues = bim_dialogs.column_properties(ctx, registro)
    elif registro["kind"] == "opening":
        from .arq_properties import con_muro

        despues = bim_dialogs.carpentry_properties(ctx, con_muro(primera, registro), editing=True)
    else:
        despues = bim_dialogs.space_properties(ctx, registro)
    if despues is None:
        return True
    try:
        hechos = aplicar_grupo(ctx, entidades, registro, despues)
    except ValueError as error:
        ctx.echo(f"FICHAARQ: {error}")
        return True
    ctx.echo(f"FICHAARQ: {hechos} de {len(entidades)} elementos cambiados" if hechos
             else "FICHAARQ: sin cambios")
    return True


def ficha(ctx, seleccion):
    """FICHAARQ sobre ``seleccion``. Devuelve False si no hay nada del plugin."""
    from . import bim_dialogs

    lista = grupos(ctx, seleccion)
    if not lista:
        return False
    if len(lista) == 1:
        return ficha_de_grupo(ctx, lista[0][1])
    if not bim_dialogs.available(ctx):
        ctx.echo("FICHAARQ: la ficha requiere una ventana; use -FICHAARQ")
        return True
    dialogo, elegir = formulario(ctx, lista)
    while dialogo.exec() == 1:
        accion, indice = elegir()
        entidades = lista[indice][1]
        if accion == "seleccionar":
            seleccionar(ctx, entidades)
            return True
        ficha_de_grupo(ctx, entidades)
        return True
    return True


def seleccionar(ctx, entidades):
    """Deja seleccionadas ``entidades``. Desde una orden se hace cuando termina, que vacía la selección."""
    if hasattr(ctx, "select"):
        ctx.select(entidades)
        return
    servicios = getattr(ctx, "services", None)
    if servicios is None or not hasattr(servicios, "select_entities"):
        return
    from PySide6.QtCore import QTimer

    lista = list(entidades)
    QTimer.singleShot(0, lambda: servicios.select_entities(lista))


def formulario(ctx, lista):
    """(diálogo, elegir) del cuadro de grupos; ``elegir()`` → ('editar'|'seleccionar', índice)."""
    from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QListWidget, QPushButton, QVBoxLayout

    from .bim_dialogs import padre_dialogo as _parent

    dialogo = QDialog(_parent(ctx))
    dialogo.setWindowTitle("ARQBIM-CTEX — Ficha de la selección (FICHAARQ)")
    capa = QVBoxLayout(dialogo)
    texto = QLabel("La selección mezcla varias clases de elementos. Elija un grupo: «Editar» abre su ficha, "
                   "y lo que cambie se aplica a todos los del grupo; «Solo este grupo» deja seleccionados "
                   "únicamente esos elementos.")
    texto.setWordWrap(True)
    capa.addWidget(texto)
    tabla = QListWidget()
    for grupo, entidades in lista:
        tabla.addItem(etiqueta(grupo, len(entidades)))
    tabla.setCurrentRow(0)
    capa.addWidget(tabla)
    botones = QHBoxLayout()
    editar, solo, cancelar = QPushButton("Editar…"), QPushButton("Solo este grupo"), QPushButton("Cancelar")
    for boton in (editar, solo, cancelar):
        botones.addWidget(boton)
    capa.addLayout(botones)
    eleccion = {"accion": "editar"}

    def pulsar(accion):
        eleccion["accion"] = accion
        dialogo.accept()

    editar.clicked.connect(lambda: pulsar("editar"))
    solo.clicked.connect(lambda: pulsar("seleccionar"))
    cancelar.clicked.connect(dialogo.reject)
    tabla.itemDoubleClicked.connect(lambda _item: pulsar("editar"))
    dialogo._arq = {"lista": tabla, "editar": editar, "solo": solo}
    return dialogo, lambda: (eleccion["accion"], max(0, tabla.currentRow()))
