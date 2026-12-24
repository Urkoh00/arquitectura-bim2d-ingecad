# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fichas hueco simple; reutiliza los mismos valores y validaciones de las órdenes.
from __future__ import annotations

from .fichas_controles import (selector as _choice, crear_dialogo as _dialog, campo_longitud as _spin, controles_qt as _widgets)


def opening_properties(ctx, kind, record=None, wall_length=None, wall_height=None):
    QDialog, _, _, QFormLayout, QGroupBox, _, _, QLineEdit, _ = _widgets()
    d = record or {}
    door = kind in ("puerta", "door")
    label = "Puerta" if door else "Ventana"
    dlg, layout, buttons = _dialog(
        ctx,
        "ARQBIM-CTEX — " + label,
        "La carpintería queda vinculada al muro seleccionado. Posición y dimensiones en metros.",
    )
    section = QGroupBox("Geometría del hueco", dlg)
    form = QFormLayout(section)
    offset = _spin(d.get("offset", 0.50))
    width = _spin(d.get("width", 0.90 if door else 1.20), positive=True)
    sill = _spin(d.get("sill", 0.0 if door else 1.00))
    ht = _spin(d.get("height", 2.10 if door else 1.20), positive=True)
    for caption, widget in [
        ("Distancia desde inicio:", offset),
        ("Anchura:", width),
        ("Antepecho:", sill),
        ("Altura:", ht),
    ]:
        form.addRow(caption, widget)
    layout.addWidget(section)
    identity = QGroupBox("Identificación BIM", dlg)
    form2 = QFormLayout(identity)
    name = QLineEdit(str(d.get("name", label)))
    typ = QLineEdit(str(d.get("type_name", "Carpintería genérica")))
    material = QLineEdit(str(d.get("material", "Sin definir")))
    form2.addRow("Nombre:", name)
    form2.addRow("Tipo:", typ)
    form2.addRow("Material:", material)
    if door:
        operation = _choice(
            [("Batiente", "SWINGING"), ("Corredera", "SLIDING"), ("Sin definir", "NOTDEFINED")],
            d.get("operation", "NOTDEFINED"),
        )
    else:
        operation = _choice(
            [
                ("Abatible", "SIDEHUNG"),
                ("Corredera", "SLIDING"),
                ("Fija", "FIXED"),
                ("Sin definir", "NOTDEFINED"),
            ],
            d.get("operation", "NOTDEFINED"),
        )
    form2.addRow("Apertura:", operation)
    form2.addRow("Clase IFC:", QLineEdit("IfcDoor" if door else "IfcWindow"))
    form2.itemAt(form2.count() - 1).widget().setReadOnly(True)
    layout.addWidget(identity)
    layout.addWidget(buttons)
    while dlg.exec() == QDialog.Accepted:
        vals = {
            "offset": offset.value(),
            "width": width.value(),
            "sill": sill.value(),
            "height": ht.value(),
            "name": name.text().strip() or label,
            "type_name": typ.text().strip(),
            "material": material.text().strip(),
            "operation": operation.currentData(),
            "ifc_class": "IfcDoor" if door else "IfcWindow",
        }
        from PySide6.QtWidgets import QMessageBox

        if (
            vals["offset"] < 0
            or vals["sill"] < 0
            or (wall_length is not None and vals["offset"] + vals["width"] > wall_length + 1e-8)
            or (wall_height is not None and vals["sill"] + vals["height"] > wall_height + 1e-8)
        ):
            QMessageBox.warning(
                dlg,
                "Dimensiones del hueco",
                "El hueco no cabe dentro de la longitud y altura del muro.",
            )
            continue
        return vals
    return None

selector = _choice

crear_dialogo = _dialog

campo_longitud = _spin

controles_qt = _widgets
