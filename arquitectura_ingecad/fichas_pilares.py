# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fichas pilares; reutiliza los mismos valores y validaciones de las órdenes.
from __future__ import annotations

from .fichas_controles import (selector as _choice, crear_dialogo as _dialog, ocultar_identificacion_bim as _ocultar_identificacion_bim, campo_longitud as _spin, controles_qt as _widgets)


ANCHORS = (
    (7, "↖", "Esquina superior izquierda"),
    (8, "↑", "Mitad de la cara superior"),
    (9, "↗", "Esquina superior derecha"),
    (4, "←", "Mitad de la cara izquierda"),
    (5, "·", "Centro"),
    (6, "→", "Mitad de la cara derecha"),
    (1, "↙", "Esquina inferior izquierda"),
    (2, "↓", "Mitad de la cara inferior"),
    (3, "↘", "Esquina inferior derecha"),
)


def anchor_picker(current=5):
    """3 x 3 buttons, as the numeric keypad: the point of the column that
    goes where the user clicks (corners, middles of the faces, centre)."""
    from PySide6.QtWidgets import QWidget, QGridLayout, QToolButton, QButtonGroup

    box = QWidget()
    grid = QGridLayout(box)
    grid.setSpacing(2)
    group = QButtonGroup(box)
    group.setExclusive(True)
    for i, (key, mark, tip) in enumerate(ANCHORS):
        b = QToolButton()
        b.setText(mark)
        b.setToolTip(f"{tip} (tecla {key})")
        b.setCheckable(True)
        b.setFixedSize(30, 30)
        b.setChecked(key == int(current or 5))
        group.addButton(b, key)
        grid.addWidget(b, i // 3, i % 3)
    box._group = group
    return box


def column_form(ctx, record=None, anchor=None):
    """The column sheet -> (dialog, read): read() gives the values, with
    ``anchor`` the insertion point (1..9, as the numeric keypad) when one
    is given: placing a new column; editing one has nothing to insert."""
    QDialog, _, _, QFormLayout, QGroupBox, _, _, QLineEdit, QLabel = _widgets()
    from .recubrimientos_pilar import normalizar, MODOS_AISLAMIENTO
    from .parameters_arq import load_defaults

    d = normalizar(record or {})
    from .compat import document_of
    from .parameters_arq import DEFAULTS

    documento = document_of(ctx)
    tipos = (
        load_defaults(documento)["wall_types"] if documento is not None else DEFAULTS["wall_types"]
    )
    dlg, layout, buttons = _dialog(
        ctx,
        "ARQBIM-CTEX — Pilar",
        "Defina la sección, el punto de inserción y las propiedades BIM del pilar. "
        "La posición se marca con el ratón, con las referencias a objetos de IngeCAD.",
    )
    geo = QGroupBox("Sección", dlg)
    form = QFormLayout(geo)
    shape = _choice(
        [
            ("Rectangular", "rect"),
            ("Circular", "circ"),
            ("Hexagonal regular", "hex"),
            ("Octogonal regular", "oct"),
            ("Perfil metálico", "steel"),
        ],
        d.get("shape", "rect"),
    )
    w = _spin(d.get("width", 0.30), positive=True)
    h = _spin(d.get("depth", 0.30), positive=True)
    radius = _spin(d.get("radius", 0.15), positive=True)
    profile = QLineEdit(str(d.get("profile") or "HEB 160"))
    profile.setToolTip("IPE 200, HEB 160, UPN 120, 2UPN 160 cajon, 2UPN 160 empresillado 0,10...")
    rotation = _spin(d.get("rotation", 0))
    rotation.setSuffix(" °")
    rotation.setRange(-360.0, 360.0)
    rotation.setSingleStep(15.0)
    cover = _spin(d.get("cover", 0))
    cover.setRange(0.0, 1.0)
    cover.setSingleStep(0.01)
    cover.setToolTip(
        "Recubrimiento o forro alrededor de la sección (0 = sin recubrimiento). "
        "Donde el pilar está dentro de un muro, el muro ocupa ese espacio."
    )
    tipo_recubrimiento = _choice(
        [("Espesor manual", "")]
        + [
            (tipo["name"], tipo["name"])
            for tipo in tipos
            if tipo.get("wall_category") == "particion"
        ],
        d["cover_type"],
    )
    material_recubrimiento = QLineEdit(d["cover_material"])
    modo_aislamiento = _choice(list(MODOS_AISLAMIENTO), d["insulation_mode"])
    espesor_aislamiento = _spin(d["insulation_thickness"], positive=True)
    material_aislamiento = QLineEdit(d["insulation_material"])
    estado_aislamiento = QLabel(
        "Se resuelve al regenerar; solo en caras libres y bajo la partición."
    )
    if "insulation_resolved_thickness" in d:
        estado_aislamiento.setText(
            f"Aislamiento resuelto máximo: {d['insulation_resolved_thickness']:g} m"
        )
    height = _spin(d.get("height", 3.00), positive=True)
    z = _spin(d.get("base", 0))
    for name, widget in [
        ("Sección:", shape),
        ("Anchura (X):", w),
        ("Fondo (Y):", h),
        ("Radio circunscrito:", radius),
        ("Perfil:", profile),
        ("Giro de sección:", rotation),
        ("Partición de recubrimiento:", tipo_recubrimiento),
        ("Espesor de partición:", cover),
        ("Material de partición:", material_recubrimiento),
        ("Aislamiento:", modo_aislamiento),
        ("Espesor de aislamiento:", espesor_aislamiento),
        ("Material del aislamiento:", material_aislamiento),
        ("", estado_aislamiento),
        ("Altura:", height),
        ("Cota base:", z),
    ]:
        form.addRow(name, widget)
    from .altura_ficha import instalar

    controles_altura, leer_altura = instalar(ctx, d, form, height, z, buttons)

    def update(*_):
        kind = shape.currentData()
        regular = kind in ("circ", "hex", "oct")
        w.setEnabled(kind == "rect")
        h.setEnabled(kind == "rect")
        radius.setEnabled(regular)
        profile.setEnabled(kind == "steel")
        manual = not tipo_recubrimiento.currentData()
        cover.setEnabled(manual)
        material_recubrimiento.setEnabled(manual)
        con = modo_aislamiento.currentData() == "con"
        espesor_aislamiento.setEnabled(con)
        material_aislamiento.setEnabled(con)

    shape.currentIndexChanged.connect(update)
    update()
    tipo_recubrimiento.currentIndexChanged.connect(update)
    modo_aislamiento.currentIndexChanged.connect(update)
    from .perfiles import TERMICO, incluye, perfil_activo

    if not incluye(perfil_activo(), TERMICO):
        for control in (
            modo_aislamiento,
            espesor_aislamiento,
            material_aislamiento,
            estado_aislamiento,
        ):
            control.hide()
            etiqueta = form.labelForField(control)
            if etiqueta is not None:
                etiqueta.hide()
    layout.addWidget(geo)
    where = QGroupBox("Punto de inserción", dlg)
    wform = QFormLayout(where)
    picker = anchor_picker(anchor or 5)
    hint = QLabel(
        "El punto del pilar que se coloca donde hace clic:\nesquinas, mitad de las caras o centro."
    )
    hint.setWordWrap(True)
    wform.addRow(picker, hint)
    layout.addWidget(where)
    where.setVisible(anchor is not None)
    identity = QGroupBox("Identificación BIM", dlg)
    props = QFormLayout(identity)
    name = QLineEdit(str(d.get("name", "Pilar")))
    typ = QLineEdit(str(d.get("type_name", "Pilar genérico")))
    material = QLineEdit(str(d.get("material", "Hormigón armado")))
    level = QLineEdit(str(d.get("level", "Planta baja")))
    for k, v in [
        ("Nombre:", name),
        ("Tipo:", typ),
        ("Material principal:", material),
        ("Nivel:", level),
    ]:
        props.addRow(k, v)
    cls = QLineEdit("IfcColumn")
    cls.setReadOnly(True)
    props.addRow("Clase IFC:", cls)
    _ocultar_identificacion_bim(props, (name, material, cls))
    link = d.get("grid_link") or {}
    props.addRow("Ubicación en rejilla:", QLabel(link.get("mark") or "Sin vínculo"))
    if link:
        props.addRow(
            "Desfase (m):", QLabel(", ".join(f"{float(v):.3f}" for v in link.get("offset", [0, 0])))
        )
    layout.addWidget(identity)
    layout.addWidget(buttons)

    def read():
        from .linea_fichas import normalizar_pilar

        out = dict(
            shape=shape.currentData(),
            width=w.value(),
            depth=h.value(),
            radius=radius.value(),
            rotation=rotation.value(),
            cover=cover.value(),
            height=height.value(),
            base=z.value(),
            name=name.text().strip() or "Pilar",
            type_name=typ.text().strip() or "Pilar genérico",
            material=material.text().strip(),
            level=level.text().strip(),
            ifc_class="IfcColumn",
        )
        if anchor is not None:
            out["anchor"] = picker._group.checkedId() if picker._group.checkedId() > 0 else 5
        if out["shape"] == "steel":
            out["profile"] = profile.text()
        out.update(
            cover_type=tipo_recubrimiento.currentData(),
            cover_material=material_recubrimiento.text().strip(),
            insulation_mode=modo_aislamiento.currentData(),
            insulation_thickness=espesor_aislamiento.value(),
            insulation_material=material_aislamiento.text().strip(),
        )
        out.update(leer_altura())
        return normalizar_pilar(out, tipos, ctx=ctx)

    dlg._arq = {
        "shape": shape,
        "width": w,
        "depth": h,
        "profile": profile,
        "cover": cover,
        "anchor": picker,
    }
    dlg._arq.update(
        cover_type=tipo_recubrimiento,
        cover_material=material_recubrimiento,
        insulation_mode=modo_aislamiento,
        insulation_thickness=espesor_aislamiento,
        insulation_material=material_aislamiento,
    )
    dlg._arq.update(controles_altura)
    return dlg, read


def column_properties(ctx, record=None, anchor=None):
    """Native IngeCAD-style BIM column dialog: 2D geometry + future IFC data."""
    QDialog = _widgets()[0]
    dlg, read = column_form(ctx, record, anchor)
    while True:
        if dlg.exec() != QDialog.Accepted:
            return None
        try:
            return read()
        except ValueError as exc:
            from PySide6.QtWidgets import QMessageBox

            QMessageBox.warning(dlg, "Pilar", str(exc))

selector = _choice

crear_dialogo = _dialog

ocultar_identificacion_bim = _ocultar_identificacion_bim

campo_longitud = _spin

controles_qt = _widgets
