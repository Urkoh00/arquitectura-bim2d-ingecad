# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fichas recintos; reutiliza los mismos valores y validaciones de las órdenes.
from __future__ import annotations

from .fichas_controles import (selector as _choice, crear_dialogo as _dialog, padre_dialogo as _parent, campo_longitud as _spin, controles_qt as _widgets)


ROOM_USES = (
    "",
    "Estar",
    "Comedor",
    "Estar-comedor",
    "Cocina",
    "Dormitorio",
    "Baño",
    "Aseo",
    "Vestíbulo",
    "Pasillo",
    "Distribuidor",
    "Lavadero",
    "Tendedero",
    "Despensa",
    "Trastero",
    "Garaje",
    "Terraza",
    "Porche",
    "Despacho",
    "Escalera",
)


def space_form(ctx, record, by_use=None):
    """(dialog, read) of the space (IfcSpace) sheet.  The «Uso» field is
    shown when the drawing works with uses (general options)."""
    if by_use is None:
        from .parameters_arq import general_options

        by_use = general_options(getattr(ctx, "document", None))["usar_usos"]
    from PySide6.QtWidgets import QCheckBox, QLineEdit

    QDialog, _, _, QFormLayout, QGroupBox, *_ = _widgets()
    d = record or {}
    dlg, layout, buttons = _dialog(
        ctx,
        "ARQBIM-CTEX — Recinto",
        "Espacio BIM (IfcSpace). Contorno por caras interiores de muros o por polilínea; "
        "aquí se definen su nombre, uso y alturas.",
    )
    group = QGroupBox("Recinto", dlg)
    f = QFormLayout(group)
    name = QLineEdit(str(d.get("name") or ""))
    name.setPlaceholderText("Recinto n (automático)")
    number = QLineEdit(str(d.get("number") or ""))
    from PySide6.QtWidgets import QComboBox

    use = QComboBox()
    use.setEditable(True)
    use.addItems(ROOM_USES)
    use.setCurrentText(str(d.get("use") or ""))
    use.lineEdit().setPlaceholderText("Dormitorio, Baño, Pasillo, Cocina…")
    use.text = use.currentText  # read and set like the line edit it was
    use.setText = use.setCurrentText
    enclosure = _choice(
        [
            ("Interior", "interior"),
            ("Exterior cubierto (terraza, balcón, porche): computa el 50 %", "exterior_cubierto"),
            ("Exterior descubierto (patio): no computa", "exterior_descubierto"),
        ],
        d.get("enclosure") or "interior",
    )
    height = _spin(d.get("height", 3.00), positive=True)
    height_mode = _choice(
        [("Automática por envolvente", "auto"), ("Manual", "manual")],
        d.get("height_mode", "manual"),
    )
    ceiling = QCheckBox("Hay falso techo (la altura es la libre bajo él)")
    ceiling.setChecked(bool(d.get("ceiling")))
    level = QLineEdit(str(d.get("level") or "Planta baja"))
    ifc = QLineEdit("IfcSpace")
    ifc.setReadOnly(True)
    rows = [
        ("Nombre:", name),
        ("Número:", number),
        ("Uso:", use),
        ("Tipo:", enclosure),
        ("Cálculo de altura:", height_mode),
        ("Altura manual / reserva (m):", height),
        ("", ceiling),
        ("Nivel:", level),
        ("Clase IFC:", ifc),
    ]
    if not by_use:
        use.setVisible(False)
        rows = [r for r in rows if r[1] is not use]
    for label, w in rows:
        f.addRow(label, w)
    from PySide6.QtWidgets import QLabel

    f.addRow(
        "Límite superior:",
        QLabel(
            str(
                d.get("upper_limit")
                or (
                    "se calcula al crear el recinto"
                    if d.get("height_mode") == "auto"
                    else "falso techo"
                    if d.get("ceiling")
                    else "manual"
                )
            )
        ),
    )
    if "free_height" in d:
        f.addRow("Altura libre máxima (m):", QLabel(f"{d['free_height']:.3f}"))
    if "net_volume" in d:
        f.addRow("Volumen neto (m³):", QLabel(f"{d['net_volume']:.3f}"))
    layout.addWidget(group)
    # normative classification: one label per document of the code (CTE, ITC-BT-25)
    from PySide6.QtWidgets import QPushButton, QLabel
    from . import cte_usos as CU

    cte_group = QGroupBox("Clasificación normativa (CTE e ITC-BT-25)", dlg)
    cf = QFormLayout(cte_group)
    note = QLabel("Una etiqueta por documento. Clasifica el recinto; no comprueba el cumplimiento.")
    note.setWordWrap(True)
    cf.addRow(note)
    current = dict(d.get("cte") or {})
    cte = {}
    for key, title, labels in CU.CONJUNTOS:
        box = QComboBox()
        box.addItem("—", "")
        for lab in labels:
            box.addItem(lab, lab)
        box.setCurrentIndex(max(0, box.findData(current.get(key, ""))))
        box.setToolTip(title)
        box.setMinimumContentsLength(28)
        cf.addRow(CU.SHORT[key] + ":", box)
        cte[key] = box
    propose = QPushButton("Proponer según el uso (vivienda)")
    cf.addRow(propose)

    def proposed():
        for key, lab in CU.propose(use.text()).items():
            cte[key].setCurrentIndex(max(0, cte[key].findData(lab)))

    propose.clicked.connect(proposed)
    from .perfiles import TERMICO, incluye, perfil_activo

    if not by_use or not incluye(perfil_activo(), TERMICO):
        cte_group.setVisible(False)
    layout.addWidget(cte_group)
    layout.addWidget(buttons)

    def read():
        return {
            "name": name.text().strip(),
            "number": number.text().strip(),
            "use": use.text().strip(),
            "enclosure": enclosure.currentData(),
            "height": height.value(),
            "height_mode": height_mode.currentData(),
            "ceiling": ceiling.isChecked(),
            "level": level.text().strip() or "Planta baja",
            "cte": CU.validate({k: b.currentData() for k, b in cte.items()}),
        }

    dlg._arq = dict(
        name=name,
        number=number,
        use=use,
        enclosure=enclosure,
        height=height,
        ceiling=ceiling,
        cte=cte,
        propose=propose,
        height_mode=height_mode,
    )
    return dlg, read


def space_properties(ctx, record):
    QDialog = _widgets()[0]
    dlg, read = space_form(ctx, record)
    return read() if dlg.exec() == QDialog.Accepted else None


def problems_form(ctx, problems):
    """(dialog, list widget) of the export problems: each line says what is
    wrong; selecting it highlights its elements in the drawing.  The
    operator decides: export without them, or cancel and fix them."""
    from PySide6.QtWidgets import QListWidget, QListWidgetItem, QPushButton, QDialogButtonBox
    from . import integrity as IG

    QDialog, _, _, _, _, QVBoxLayout, _, _, QLabel = _widgets()
    dlg = QDialog(_parent(ctx))
    dlg.setWindowTitle("ARQBIM-CTEX — Comprobación antes de exportar")
    dlg.setMinimumWidth(620)
    layout = QVBoxLayout(dlg)
    head = QLabel(
        f"Se han encontrado {len(problems)} problemas ({IG.summary(problems)}). "
        "Seleccione uno para verlo resaltado en el dibujo. Puede exportar sin los "
        "elementos marcados o cancelar para corregirlos."
    )
    head.setWordWrap(True)
    layout.addWidget(head)
    lst = QListWidget(dlg)
    for p in problems:
        item = QListWidgetItem(p["text"])
        item.setToolTip(p["text"])
        lst.addItem(item)
    lst.currentRowChanged.connect(
        lambda row: IG.highlight(ctx, problems[row]["handles"]) if row >= 0 else None
    )
    layout.addWidget(lst)
    every = QPushButton("Resaltar todos")
    every.clicked.connect(lambda: IG.highlight(ctx, [h for p in problems for h in p["handles"]]))
    buttons = QDialogButtonBox(dlg)
    go = buttons.addButton("Exportar sin los elementos marcados", QDialogButtonBox.AcceptRole)
    buttons.addButton("Cancelar y corregir", QDialogButtonBox.RejectRole)
    buttons.addButton(every, QDialogButtonBox.ActionRole)
    buttons.accepted.connect(dlg.accept)
    buttons.rejected.connect(dlg.reject)
    layout.addWidget(buttons)
    dlg._arq = dict(list=lst, export=go)
    return dlg, lst


def problems_dialog(ctx, problems):
    """True: export without the marked elements; False: cancel."""
    QDialog = _widgets()[0]
    dlg, _lst = problems_form(ctx, problems)
    return dlg.exec() == QDialog.Accepted

selector = _choice

crear_dialogo = _dialog

padre_dialogo = _parent

campo_longitud = _spin

controles_qt = _widgets
