# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fichas controles; reutiliza los mismos valores y validaciones de las órdenes.
from __future__ import annotations

import math
from .incidencias_ejecucion import ERRORES_ORDEN, primero


ARMARIO = "cabinet"


def padre_dialogo(ctx):
    """The window a sheet hangs from: a tool's context reaches it through
    its services, a command's (PluginContext) is the host itself."""
    from .compat import dialog_parent

    return dialog_parent(ctx)

# Alias interno conservado para los módulos que aún usan este nombre.
_parent = padre_dialogo


def controles_qt():
    """Controles qt; comparte la implementación usada por las órdenes."""
    from PySide6.QtWidgets import (
        QDialog,
        QDialogButtonBox,
        QDoubleSpinBox,
        QFormLayout,
        QGroupBox,
        QVBoxLayout,
        QComboBox,
        QLineEdit,
        QLabel,
    )

    return (
        QDialog,
        QDialogButtonBox,
        QDoubleSpinBox,
        QFormLayout,
        QGroupBox,
        QVBoxLayout,
        QComboBox,
        QLineEdit,
        QLabel,
    )

# Alias interno conservado para los módulos que aún usan este nombre.
_widgets = controles_qt


def campo_longitud(value, *, positive=False):
    """Campo longitud; comparte la implementación usada por las órdenes."""
    _, _, QDoubleSpinBox, *_ = _widgets()
    w = QDoubleSpinBox()
    w.setRange(0.001 if positive else -100000.0, 100000.0)
    w.setDecimals(4)
    w.setSingleStep(0.05)
    w.setSuffix(" m")
    w.setValue(float(value))
    return w

# Alias interno conservado para los módulos que aún usan este nombre.
_spin = campo_longitud


def selector(items, current):
    """Selector; comparte la implementación usada por las órdenes."""
    QComboBox = _widgets()[6]
    widget = QComboBox()
    for label, data in items:
        widget.addItem(label, data)
    pos = widget.findData(current)
    if pos >= 0:
        widget.setCurrentIndex(pos)
    return widget

# Alias interno conservado para los módulos que aún usan este nombre.
_choice = selector


def crear_dialogo(ctx, title, help_text):
    """Crear dialogo; comparte la implementación usada por las órdenes."""
    QDialog, QDialogButtonBox, _, _, _, QVBoxLayout, _, _, QLabel = _widgets()
    dlg = QDialog(_parent(ctx))
    dlg.setWindowTitle(title)
    dlg.setMinimumWidth(405)
    layout = QVBoxLayout(dlg)
    text = QLabel(help_text)
    text.setWordWrap(True)
    layout.addWidget(text)
    buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, dlg)
    buttons.accepted.connect(dlg.accept)
    buttons.rejected.connect(dlg.reject)
    return dlg, layout, buttons

# Alias interno conservado para los módulos que aún usan este nombre.
_dialog = crear_dialogo


def tipos_de_contexto(ctx, types):
    """Tipos de contexto; comparte la implementación usada por las órdenes."""
    if types is not None:
        return types
    try:
        from .parameters_arq import load_defaults
        from .compat import document_of

        return load_defaults(document_of(ctx))["wall_types"]
    except ERRORES_ORDEN:
        return []

# Alias interno conservado para los módulos que aún usan este nombre.
_types_of = tipos_de_contexto


def tabla_capas(layers, editable=False):
    """A table of the layers of a wall type, from the drawn face inward."""
    from PySide6.QtWidgets import QTableWidget, QTableWidgetItem, QAbstractItemView, QHeaderView

    table = QTableWidget(0, 2)
    table.setHorizontalHeaderLabels(["Espesor (m)", "Material"])
    table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
    table.verticalHeader().setVisible(True)
    if not editable:
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    table.setMinimumHeight(110)

    def fill(rows):
        table.setRowCount(0)
        for th, mat in rows or []:
            r = table.rowCount()
            table.insertRow(r)
            table.setItem(r, 0, QTableWidgetItem(str(float(th)).replace(".", ",")))
            table.setItem(r, 1, QTableWidgetItem(str(mat)))

    table._fill = fill
    fill(layers)
    return table

# Alias interno conservado para los módulos que aún usan este nombre.
_layers_table = tabla_capas


def leer_capas(table):
    """Leer capas; comparte la implementación usada por las órdenes."""
    rows = []
    for r in range(table.rowCount()):
        th = table.item(r, 0)
        mat = table.item(r, 1)
        text = (th.text() if th else "").strip().replace(",", ".")
        if not text:
            continue
        try:
            v = float(text)
        except ValueError:
            raise ValueError(f"Capa {r + 1}: espesor no válido «{th.text()}»") from None
        if not math.isfinite(v) or not v > 0:
            raise ValueError(f"Capa {r + 1}: el espesor debe ser mayor que cero")
        rows.append([v, (mat.text() if mat else "").strip()])
    return rows

# Alias interno conservado para los módulos que aún usan este nombre.
_read_layers = leer_capas


def ocultar_identificacion_bim(formulario, controles):
    """Ocultar identificacion bim; comparte la implementación usada por las órdenes."""
    from .perfiles import BIM, incluye, perfil_activo

    if not incluye(perfil_activo(), BIM):
        # Los controles conservan su valor y siguen participando en la lectura de la ficha.
        for control in controles:
            control.hide()
            etiqueta = formulario.labelForField(control)
            if etiqueta is not None:
                etiqueta.hide()

# Alias interno conservado para los módulos que aún usan este nombre.
_ocultar_identificacion_bim = ocultar_identificacion_bim


def nivel_carpinteria(ctx, registro):
    """Nivel carpinteria; comparte la implementación usada por las órdenes."""
    from .architectural import metadata
    from .compat import document_of
    from .level_layers import opening_level
    from .levels import load

    documento = document_of(ctx)
    if documento is None:
        return registro.get("level") or "Planta baja"
    muro_id = registro.get("wall_id")
    if muro_id:
        muros = [
            datos
            for entidad in documento.doc.modelspace()
            if (datos := metadata(entidad) or {}).get("kind") == "wall"
            and datos.get("id") == muro_id
        ]
        if len(muros) == 1:
            return opening_level(documento.doc, registro, muros[0])["name"]
        return "Nivel pendiente: revise el muro asociado"
    catalogo = load(documento)
    return primero(
        (nivel["name"] for nivel in catalogo["levels"] if nivel["id"] == catalogo["active"]),
        "el nivel no figura en el catálogo de niveles",
    )

# Alias interno conservado para los módulos que aún usan este nombre.
_nivel_carpinteria = nivel_carpinteria


def campo_entero(value, lo, hi):
    """Campo entero; comparte la implementación usada por las órdenes."""
    from PySide6.QtWidgets import QSpinBox

    w = QSpinBox()
    w.setRange(lo, hi)
    w.setValue(int(value))
    return w

# Alias interno conservado para los módulos que aún usan este nombre.
_int_spin = campo_entero
