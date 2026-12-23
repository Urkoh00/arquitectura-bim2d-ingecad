# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Fichas de propiedades (ventanas Qt): muro, carpintería, recinto, pilar… Usan la paleta de
#   IngeCAD, sin tema propio.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Native PySide6 BIM property sheets. No custom theme: inherit IngeCAD's Qt palette.

Imports are intentionally delayed: CLI/headless tools keep working without Qt.
"""

from __future__ import annotations
import math
from .incidencias_ejecucion import ERRORES_ORDEN
from .incidencias_ejecucion import primero


#: Tipo de la ficha de carpintería que entrega la orden a ARMARIOBIM.
ARMARIO = "cabinet"


def _parent(ctx):
    """The window a sheet hangs from: a tool's context reaches it through
    its services, a command's (PluginContext) is the host itself."""
    from .compat import dialog_parent

    return dialog_parent(ctx)


def _widgets():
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


def _spin(value, *, positive=False):
    _, _, QDoubleSpinBox, *_ = _widgets()
    w = QDoubleSpinBox()
    w.setRange(0.001 if positive else -100000.0, 100000.0)
    w.setDecimals(4)
    w.setSingleStep(0.05)
    w.setSuffix(" m")
    w.setValue(float(value))
    return w


def _choice(items, current):
    QComboBox = _widgets()[6]
    widget = QComboBox()
    for label, data in items:
        widget.addItem(label, data)
    pos = widget.findData(current)
    if pos >= 0:
        widget.setCurrentIndex(pos)
    return widget


def _dialog(ctx, title, help_text):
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


def _types_of(ctx, types):
    if types is not None:
        return types
    try:
        from .parameters_arq import load_defaults
        from .compat import document_of

        return load_defaults(document_of(ctx))["wall_types"]
    except ERRORES_ORDEN:
        return []


def _layers_table(layers, editable=False):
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


def _read_layers(table):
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


def _ocultar_identificacion_bim(formulario, controles):
    from .perfiles import BIM, incluye, perfil_activo

    if not incluye(perfil_activo(), BIM):
        # Los controles conservan su valor y siguen participando en la lectura de la ficha.
        for control in controles:
            control.hide()
            etiqueta = formulario.labelForField(control)
            if etiqueta is not None:
                etiqueta.hide()


def _nivel_carpinteria(ctx, registro):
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


def wall_form(ctx, record=None, types=None):
    """(dialog, read) of the wall sheet. The «Tipo de muro» list holds the
    drawing's catalogue: a type sets the thickness, the material and the
    layers (shown below); «Genérico» leaves them free."""
    QDialog, _, _, QFormLayout, QGroupBox, _, QComboBox, QLineEdit, QLabel = _widgets()
    from .parameters_arq import sort_types, normalise_type, _num

    d = record or {}
    types = [normalise_type(t) for t in _types_of(ctx, types)]
    if (
        d.get("type_name")
        and d.get("layers")
        and not any(t["name"] == d["type_name"] for t in types)
    ):
        types.append(normalise_type({**d, "name": d["type_name"]}))
    dlg, layout, buttons = _dialog(
        ctx,
        "ARQBIM-CTEX — Muro",
        "Elija un tipo de muro del catálogo del dibujo (TIPOSMURO) o defina uno genérico. "
        "Los datos se guardan en el DXF y viajan al modelo BIM.",
    )
    tgroup = QGroupBox("Tipo de muro", dlg)
    tform = QFormLayout(tgroup)
    kind = QComboBox()
    kind.addItem("Genérico (espesor libre)", None)
    for t in sort_types(types):
        kind.addItem(f"{_num(t['thickness'])} m — {t['name']}", t["name"])
    current = d.get("type_name")
    pos = kind.findData(current) if current else -1
    kind.setCurrentIndex(pos if pos >= 0 else 0)
    table = _layers_table(d.get("layers") or [])
    total = QLabel("")
    tform.addRow("Tipo:", kind)
    tform.addRow(table)
    total.setMinimumWidth(180)
    tform.addRow("Espesor total del tipo:", total)
    layout.addWidget(tgroup)
    group = QGroupBox("Geometría y colocación", dlg)
    form = QFormLayout(group)
    thickness = _spin(d.get("thickness", 0.15), positive=True)
    height = _spin(d.get("height", 3.00), positive=True)
    base = _spin(d.get("base", 0.0))
    reference = _choice(
        [("Eje", "eje"), ("Cara izquierda", "izquierda"), ("Cara derecha", "derecha")],
        d.get("reference", "eje"),
    )
    cara_exterior = _choice(
        [
            ("Automática según el contorno", "auto"),
            ("Izquierda del sentido de dibujo", "izquierda"),
            ("Derecha del sentido de dibujo", "derecha"),
        ],
        d.get("cara_exterior", "auto"),
    )
    from .wall_categories import CATEGORIES, category

    wall_category = _choice(CATEGORIES, category(d))
    form.addRow("Categoría:", wall_category)
    for label, widget in [
        ("Espesor:", thickness),
        ("Altura:", height),
        ("Cota base:", base),
        ("Referencia de dibujo:", reference),
    ]:
        form.addRow(label, widget)
    form.addRow("Cara exterior:", cara_exterior)
    from .perfiles import TERMICO, incluye, perfil_activo

    if not incluye(perfil_activo(), TERMICO):
        # el dato se conserva tal cual; solo no se ofrece fuera del perfil térmico
        cara_exterior.setVisible(False)
        form.labelForField(cara_exterior).setVisible(False)
    from .levels import load as load_levels
    from .compat import require_document

    try:
        catalog = load_levels(require_document(ctx))
    except (ValueError, AttributeError, RuntimeError):
        catalog = {"levels": [], "active": None}
    from .altura_ficha import instalar

    controles_altura, leer_altura = instalar(ctx, d, form, height, base, buttons, cubierta=True)
    height_constraint = controles_altura["height_constraint"]
    base_level = controles_altura["base_level"]
    top_level = controles_altura["top_level"]
    base_offset = controles_altura["base_offset"]
    top_offset = controles_altura["top_offset"]
    resulting_height = controles_altura["resulting_height"]
    roof = controles_altura["roof"]
    from PySide6.QtWidgets import QCheckBox

    manual = QCheckBox("Modificar espesor respecto al tipo elegido")
    mismatch = QLabel()
    mismatch.setWordWrap(True)
    mismatch.setMinimumHeight(3 * mismatch.fontMetrics().height())
    resolution = _choice(
        [
            ("Reajustar el muro al espesor del tipo", "restore"),
            ("Reajustar capas como variante local del tipo", "variant"),
            ("Desvincular este muro del tipo", "detach"),
        ],
        "restore",
    )
    form.addRow(manual)
    form.addRow("Discrepancia:", mismatch)
    form.addRow("Resolver antes de aceptar:", resolution)
    layout.addWidget(group)
    group2 = QGroupBox("Identificación BIM", dlg)
    frm2 = QFormLayout(group2)
    name = QLineEdit(str(d.get("name", "Muro")))
    material = QLineEdit(str(d.get("material", "Sin definir")))
    level = QLineEdit(str(d.get("level", "Planta baja")))
    level.setReadOnly(bool(catalog["levels"]))
    frm2.addRow("Nombre:", name)
    frm2.addRow("Material principal:", material)
    frm2.addRow("Nivel:", level)
    clase_ifc = QLineEdit("IfcWall")
    clase_ifc.setReadOnly(True)
    frm2.addRow("Clase IFC:", clase_ifc)
    _ocultar_identificacion_bim(frm2, (name, material, clase_ifc))
    layout.addWidget(group2)
    layout.addWidget(buttons)
    by_name = {t["name"]: t for t in types}

    def chosen():
        return by_name.get(kind.currentData())

    def discrepancy(*_):
        t = chosen()
        different = bool(t and abs(thickness.value() - t["thickness"]) > 5e-7)
        mismatch.setText(
            "El espesor del muro no coincide con el tipo: elija cómo resolverlo."
            if different
            else "Espesor coherente con el tipo."
            if t
            else "Muro sin vínculo al catálogo."
        )
        resolution.setEnabled(different)
        manual.setEnabled(t is not None)
        thickness.setEnabled(t is None or manual.isChecked())

    manual.toggled.connect(discrepancy)
    thickness.valueChanged.connect(discrepancy)

    def update(*_):
        t = chosen()
        if t is None:
            table._fill(d.get("layers") if not d.get("type_name") in by_name else [])
            thickness.setEnabled(True)
            total.setText("el del campo Espesor")
        else:
            wall_category.setCurrentIndex(wall_category.findData(t["wall_category"]))
            table._fill(t["layers"])
            thickness.setValue(t["thickness"])
            thickness.setEnabled(False)
            if t.get("material"):
                material.setText(t["material"])
            if name.text().strip() in ("", "Muro") or name.text().strip() in by_name:
                name.setText(t["name"])
            total.setText(
                f"{_num(t['thickness'])} m ({len(t['layers'])} capa"
                + ("s" if len(t["layers"]) != 1 else "")
                + ")"
            )
        discrepancy()

    kind.currentIndexChanged.connect(update)
    update()
    wall_category.setCurrentIndex(wall_category.findData(category(d)))
    if (
        chosen() is not None
        and abs(float(d.get("thickness", chosen()["thickness"])) - chosen()["thickness"]) > 5e-7
    ):
        manual.setChecked(True)
        thickness.setValue(float(d["thickness"]))
        discrepancy()

    def read():
        from .linea_fichas import normalizar_muro

        out = {
            "thickness": thickness.value(),
            "height": height.value(),
            "base": base.value(),
            "cara_exterior": cara_exterior.currentData(),
            "reference": reference.currentData(),
            "name": name.text().strip() or "Muro",
            "material": material.text().strip(),
            "level": level.text().strip(),
            "ifc_class": "IfcWall",
            "wall_category": wall_category.currentData(),
            "height_constraint": height_constraint.currentData(),
            "_muro_fuente": d,
            "roof_id": roof.currentData(),
            "level_id": base_level.currentData(),
            "top_level_id": top_level.currentData(),
            "base_offset": base_offset.value(),
            "top_offset": top_offset.value(),
            "type_name": current,
            "layers": d.get("layers") or [],
            "_tipo_elegido": kind.currentData(),
            "_resolucion": resolution.currentData(),
        }
        out.update(leer_altura())
        if "orden_capas" in d:
            out["orden_capas"] = d["orden_capas"]
        return normalizar_muro(ctx, out, types, catalog)

    dlg._arq = {
        "roof": roof,
        "cara_exterior": cara_exterior,
        "height_constraint": height_constraint,
        "base_level": base_level,
        "top_level": top_level,
        "base_offset": base_offset,
        "top_offset": top_offset,
        "resulting_height": resulting_height,
        "height": height,
        "wall_category": wall_category,
        "type": kind,
        "thickness": thickness,
        "layers": table,
        "name": name,
        "material": material,
        "total": total,
        "manual_thickness": manual,
        "mismatch": mismatch,
        "resolution": resolution,
    }
    dlg._arq.update(controles_altura)
    return dlg, read


def wall_properties(ctx, record=None, types=None):
    """Return validated parameters, or None on Cancel; does not mutate the drawing."""
    QDialog = _widgets()[0]
    dlg, read = wall_form(ctx, record, types)
    if dlg.exec() != QDialog.Accepted:
        return None
    return read()


def wall_types_form(ctx, types):
    """(dialog, read) of TIPOSMURO: the catalogue of wall types of the
    drawing, each a list of layers from the drawn face inward; its
    thickness is their sum. read() -> the new list of types."""
    from PySide6.QtWidgets import (
        QDialog,
        QDialogButtonBox,
        QVBoxLayout,
        QHBoxLayout,
        QListWidget,
        QListWidgetItem,
        QPushButton,
        QLineEdit,
        QLabel,
        QFormLayout,
        QGroupBox,
        QMessageBox,
    )
    from PySide6.QtCore import Qt
    from .parameters_arq import normalise_type, sort_types, _num

    data = [normalise_type(t) for t in types]
    dlg = QDialog(_parent(ctx))
    dlg.setWindowTitle("ARQBIM-CTEX — Tipos de muro (TIPOSMURO)")
    dlg.resize(720, 460)
    main = QVBoxLayout(dlg)
    info = QLabel(
        "Tipos nuevos de envolvente: capas de exterior a interior. Particiones: desde la cara "
        "dibujada. Los tipos anteriores sin orden requieren revisión; el espesor es la suma. MURO ofrece "
        "los tipos con el espesor que se escriba."
    )
    info.setWordWrap(True)
    main.addWidget(info)
    row = QHBoxLayout()
    main.addLayout(row)
    left = QVBoxLayout()
    row.addLayout(left, 2)
    headers = QHBoxLayout()
    headers.addWidget(QLabel("Tipo"), 1)
    headers.addWidget(QLabel("Espesor total (m)"))
    left.addLayout(headers)
    lst = QListWidget()
    left.addWidget(lst)
    lbuttons = QHBoxLayout()
    left.addLayout(lbuttons)
    b_new = QPushButton("Nuevo")
    b_copy = QPushButton("Duplicar")
    b_del = QPushButton("Eliminar")
    for b in (b_new, b_copy, b_del):
        lbuttons.addWidget(b)
    edit = QGroupBox("Tipo seleccionado")
    row.addWidget(edit, 3)
    eform = QFormLayout(edit)
    name = QLineEdit()
    from .wall_categories import CATEGORIES

    wall_category = _choice(CATEGORIES, "fachada")
    eform.addRow("Categoría:", wall_category)
    orden_capas = _choice(
        [
            ("Anterior: pendiente de revisión", None),
            ("De exterior a interior", "exterior-interior"),
            ("Desde la cara dibujada (particiones)", "cara-dibujada"),
        ],
        None,
    )
    eform.addRow("Orden de las capas:", orden_capas)
    from .perfiles import TERMICO, incluye, perfil_activo

    if not incluye(perfil_activo(), TERMICO):
        orden_capas.setVisible(False)
        eform.labelForField(orden_capas).setVisible(False)

    table = _layers_table([], editable=True)
    total = QLabel("")
    he_label = QLabel("")
    he_label.setWordWrap(True)
    cbuttons = QHBoxLayout()
    b_add = QPushButton("Añadir capa")
    b_rm = QPushButton("Quitar capa")
    b_up = QPushButton("Subir")
    b_down = QPushButton("Bajar")
    for b in (b_add, b_rm, b_up, b_down):
        cbuttons.addWidget(b)
    eform.addRow("Nombre:", name)
    eform.addRow(table)
    eform.addRow(cbuttons)
    eform.addRow("Espesor total:", total)
    eform.addRow("CTE DB-HE 1:", he_label)
    if not incluye(perfil_activo(), TERMICO):
        he_label.setVisible(False)
        eform.labelForField(he_label).setVisible(False)
    buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    main.addWidget(buttons)
    state = {"row": -1, "busy": False}

    def label(t):
        return t["name"]

    def decorate(item, t):
        from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel

        w = QWidget()
        w.setAutoFillBackground(True)
        line = QHBoxLayout(w)
        line.setContentsMargins(3, 2, 3, 2)
        title = QLabel(t["name"])
        title.setWordWrap(True)
        width = QLabel(_num(t["thickness"]) + " m")
        width.setMinimumWidth(80)
        width.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        line.addWidget(title, 1)
        line.addWidget(width)
        lst.setItemWidget(item, w)
        item.setSizeHint(w.sizeHint())

    def select(i):
        """Select row i in the list and show it, without storing anything."""
        state["busy"] = True
        lst.setCurrentRow(i)
        state["busy"] = False
        show(i)

    def store():
        """Put the editor back into the type shown (raises on bad data)."""
        i = state["row"]
        if not 0 <= i < len(data):
            return
        layers = _read_layers(table)
        nm = name.text().strip()
        if not nm:
            raise ValueError("El tipo necesita un nombre")
        if not layers:
            raise ValueError(f"El tipo «{nm}» necesita al menos una capa")
        if any(t["name"].lower() == nm.lower() for k, t in enumerate(data) if k != i):
            raise ValueError(f"Ya existe un tipo «{nm}»")
        valores = {
            **data[i],
            "name": nm,
            "layers": layers,
            "wall_category": wall_category.currentData(),
        }
        orden = orden_capas.currentData()
        if orden is None:
            valores.pop("orden_capas", None)
        else:
            valores["orden_capas"] = orden
        data[i] = normalise_type(valores)
        item = lst.item(i)
        if item is not None:
            item.setText(label(data[i]))
            decorate(item, data[i])

    def show(i):
        state["row"] = i
        t = data[i] if 0 <= i < len(data) else None
        state["busy"] = True
        name.setText(t["name"] if t else "")
        wall_category.setCurrentIndex(
            wall_category.findData(t["wall_category"] if t else "fachada")
        )
        table._fill(t["layers"] if t else [])
        orden_capas.setCurrentIndex(
            max(0, orden_capas.findData(t.get("orden_capas") if t else None))
        )
        state["busy"] = False
        update_total()

    def update_total(*_):
        try:
            layers = _read_layers(table)
            total.setText(f"{_num(sum(l[0] for l in layers))} m" if layers else "—")
            i = state["row"]
            if not state["busy"] and 0 <= i < len(data) and layers:
                item = lst.item(i)
                if item is not None:
                    decorate(
                        item,
                        normalise_type({"name": name.text() or data[i]["name"], "layers": layers}),
                    )
        except ValueError as exc:
            total.setText(str(exc))
            layers = []
        _update_he(layers)

    def _update_he(layers):
        if not he_label.isVisible():
            return
        from . import biblioteca_termica as _bt, higrotermia as _hg

        if not layers:
            he_label.setText("DB-HE 1: defina las capas para comprobar.")
            return
        bib = _bt.cargar()
        if bib is None:
            he_label.setText("DB-HE 1: importe la biblioteca térmica (BIBLIOTECAHE importar).")
            return
        tipo = {
            "wall_category": wall_category.currentData() or "fachada",
            "layers": layers,
            "orden_capas": orden_capas.currentData(),
        }
        from .compat import document_of
        from . import parameters_arq as _pa

        doc = document_of(ctx)
        zona = _pa.zona_cte(doc) if doc is not None else ""
        try:
            from .clima_mensual import del_proyecto

            clima = del_proyecto(_pa.general_options(doc.doc)) if doc is not None else None
            he_label.setText(
                _hg.resumen_tipo(_hg.comprobar_tipo(tipo, bib, zona=zona, clima=clima))
            )
        except (ValueError, KeyError) as exc:
            he_label.setText(f"DB-HE 1: {exc}")

    def on_row(i):
        if state["busy"] or i == state["row"]:
            return
        try:
            store()
        except ValueError as exc:
            QMessageBox.warning(dlg, "Tipo de muro", str(exc))
            back = state["row"]
            state["busy"] = True
            lst.setCurrentRow(back)
            state["busy"] = False
            return
        show(i)

    def new(copy_of=None):
        try:
            store()
        except ValueError as exc:
            QMessageBox.warning(dlg, "Tipo de muro", str(exc))
            return
        from .parameters_arq import nuevo_tipo

        t = nuevo_tipo(data, copy_of)
        data.append(t)
        item = QListWidgetItem(label(t), lst)
        decorate(item, t)
        select(len(data) - 1)

    def delete():
        i = state["row"]
        if 0 <= i < len(data):
            data.pop(i)
            state["busy"] = True
            lst.takeItem(i)
            state["busy"] = False
            state["row"] = -1
            select(min(i, len(data) - 1) if data else -1)

    def add_layer():
        from PySide6.QtWidgets import QTableWidgetItem

        r = table.currentRow() + 1 if table.currentRow() >= 0 else table.rowCount()
        table.insertRow(r)
        table.setItem(r, 0, QTableWidgetItem("0,010"))
        table.setItem(r, 1, QTableWidgetItem(""))
        update_total()

    def remove_layer():
        r = table.currentRow()
        if r >= 0:
            table.removeRow(r)
            update_total()

    def move(step):
        r = table.currentRow()
        t = r + step
        if r < 0 or not 0 <= t < table.rowCount():
            return
        rows = [
            [table.item(k, c).text() if table.item(k, c) else "" for c in (0, 1)]
            for k in range(table.rowCount())
        ]
        rows[r], rows[t] = rows[t], rows[r]
        from PySide6.QtWidgets import QTableWidgetItem

        for k, (a, b) in enumerate(rows):
            table.setItem(k, 0, QTableWidgetItem(a))
            table.setItem(k, 1, QTableWidgetItem(b))
        table.setCurrentCell(t, 0)

    def cambiar_categoria(*_):
        if state["busy"] or orden_capas.currentData() is None:
            return
        orden = (
            "cara-dibujada" if wall_category.currentData() == "particion" else "exterior-interior"
        )
        orden_capas.setCurrentIndex(orden_capas.findData(orden))

    wall_category.currentIndexChanged.connect(cambiar_categoria)
    wall_category.currentIndexChanged.connect(update_total)
    orden_capas.currentIndexChanged.connect(update_total)
    lst.currentRowChanged.connect(on_row)
    table.itemChanged.connect(update_total)
    b_new.clicked.connect(lambda: new())
    b_copy.clicked.connect(
        lambda: new(data[state["row"]]) if 0 <= state["row"] < len(data) else None
    )
    b_del.clicked.connect(delete)
    b_add.clicked.connect(add_layer)
    b_rm.clicked.connect(remove_layer)
    b_up.clicked.connect(lambda: move(-1))
    b_down.clicked.connect(lambda: move(1))

    def accept():
        try:
            store()
        except ValueError as exc:
            QMessageBox.warning(dlg, "Tipo de muro", str(exc))
            return
        dlg.accept()

    buttons.accepted.connect(accept)
    buttons.rejected.connect(dlg.reject)
    data.sort(key=lambda t: (t["thickness"], t["name"].lower()))
    for t in data:
        item = QListWidgetItem(label(t), lst)
        decorate(item, t)
    select(0 if data else -1)

    def read():
        store()
        return [dict(t) for t in sort_types(data)]

    dlg._arq = {
        "orden_capas": orden_capas,
        "wall_category": wall_category,
        "list": lst,
        "name": name,
        "layers": table,
        "new": new,
        "delete": delete,
        "add_layer": add_layer,
        "total": total,
    }
    return dlg, read


def wall_types_dialog(ctx, types):
    QDialog = _widgets()[0]
    dlg, read = wall_types_form(ctx, types)
    if dlg.exec() != QDialog.Accepted:
        return None
    return read()


# uses of the building according to the CTE (user, 10-11-2026)
USOS_DBSI = (
    "Residencial Vivienda",
    "Administrativo",
    "Comercial",
    "Residencial Público",
    "Docente",
    "Hospitalario",
    "Pública Concurrencia",
    "Aparcamiento",
)
CEE_NAMES = {
    "ViviendaUnifamiliar": "Vivienda unifamiliar",
    "BloqueDeViviendaCompleto": "Bloque de viviendas completo",
    "ViviendaIndividualEnBloque": "Vivienda individual en bloque",
    "EdificioUsoTerciario": "Edificio de uso terciario",
    "LocalUsoTerciario": "Local de uso terciario",
}


def _grupos_usos(dlg, layout, usos):
    """Los tres grupos de usos (certificado, DB-HE, DB-SI) en ``layout``; devuelve (leer, controles)."""
    _QDialog, _, _, QFormLayout, QGroupBox, _, QComboBox, _, QLabel = _widgets()
    from .parameters_arq import TIPOS_EDIFICIO_CEE

    u = dict(usos or {})
    g1 = QGroupBox("Certificado de eficiencia energética", dlg)
    f1 = QFormLayout(g1)
    cee = _choice(
        [(CEE_NAMES.get(t, t), t) for t in TIPOS_EDIFICIO_CEE],
        u.get("tipo_edificio_cee", "ViviendaUnifamiliar"),
    )
    f1.addRow("Tipo de edificio:", cee)
    layout.addWidget(g1)
    g2 = QGroupBox("DB-HE (ahorro de energía)", dlg)
    f2 = QFormLayout(g2)
    dbhe = _choice(
        [("Residencial privado", "residencial privado"), ("Otros usos", "otros usos")],
        u.get("uso_dbhe", "residencial privado"),
    )
    carga = _choice(
        [("Baja", "baja"), ("Media", "media"), ("Alta", "alta")], u.get("carga_dbhe") or "media"
    )
    horario = _choice(
        [("8 h", "8"), ("12 h", "12"), ("16 h", "16"), ("24 h", "24")],
        str(u.get("horario_dbhe") or "12"),
    )
    f2.addRow("Uso:", dbhe)
    f2.addRow("Carga interna:", carga)
    f2.addRow("Horario de uso:", horario)

    def upd(*_):
        other = dbhe.currentData() == "otros usos"
        carga.setEnabled(other)
        horario.setEnabled(other)

    dbhe.currentIndexChanged.connect(upd)
    upd()
    layout.addWidget(g2)
    g3 = QGroupBox("DB-SI y DB-SUA (seguridad)", dlg)
    f3 = QFormLayout(g3)
    dbsi = QComboBox()
    dbsi.setEditable(True)
    for name in USOS_DBSI:
        dbsi.addItem(name)
    dbsi.setCurrentText(str(u.get("uso_dbsi") or "Residencial Vivienda"))
    f3.addRow("Uso:", dbsi)
    note = QLabel("Puede escribir otro uso si el proyecto lo requiere.")
    note.setWordWrap(True)
    f3.addRow(note)
    layout.addWidget(g3)

    def read():
        other = dbhe.currentData() == "otros usos"
        return {
            "tipo_edificio_cee": cee.currentData(),
            "uso_dbhe": dbhe.currentData(),
            "carga_dbhe": carga.currentData() if other else "",
            "horario_dbhe": horario.currentData() if other else "",
            "uso_dbsi": dbsi.currentText().strip() or "Residencial Vivienda",
        }

    return read, {"cee": cee, "dbhe": dbhe, "carga": carga, "horario": horario, "dbsi": dbsi}


def usos_form(ctx, usos):
    """(dialog, read) of USOSARQ: the three classifications of the building,
    each on its own (they are never deduced from one another)."""
    dlg, layout, buttons = _dialog(
        ctx,
        "ARQBIM-CTEX — Usos del edificio (USOSARQ)",
        "Tres clasificaciones independientes del Código Técnico y del certificado energético. "
        "Se guardan en el dibujo y se exportan al proyecto IFC y a cada espacio.",
    )
    read, controles = _grupos_usos(dlg, layout, usos)
    layout.addWidget(buttons)
    dlg._arq = controles
    return dlg, read


def usos_dialog(ctx, usos):
    QDialog = _widgets()[0]
    dlg, read = usos_form(ctx, usos)
    if dlg.exec() != QDialog.Accepted:
        return None
    return read()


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


def available(ctx):
    """True only for a real Qt application, never for a headless test harness."""
    if getattr(ctx, "sin_dialogos", False):
        return False
    try:
        from PySide6.QtWidgets import QApplication

        return QApplication.instance() is not None and _parent(ctx) is not None
    except ImportError:
        return False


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


def architectural_defaults_dialog(ctx, current):
    """One native Qt sheet for drawing-scoped defaults. No custom stylesheet."""
    from PySide6.QtWidgets import (
        QDialog,
        QDialogButtonBox,
        QTabWidget,
        QWidget,
        QFormLayout,
        QVBoxLayout,
        QLineEdit,
        QLabel,
        QComboBox,
    )
    from copy import deepcopy

    data = deepcopy(current)
    dlg = QDialog(_parent(ctx))
    dlg.setWindowTitle("ARQBIM-CTEX — Parámetros iniciales (PARAMETROSARQ)")
    dlg.resize(450, 510)
    main = QVBoxLayout(dlg)
    info = QLabel(
        "Valores iniciales para elementos nuevos. Las clases de materiales se guardan en el DXF "
        "y recalculan el aislamiento automático de los pilares existentes."
    )
    info.setWordWrap(True)
    main.addWidget(info)
    tabs = QTabWidget(dlg)
    main.addWidget(tabs)
    numeric = {
        "thickness",
        "height",
        "base",
        "width",
        "depth",
        "radius",
        "rotation",
        "sill",
        "cover",
        "insulation_thickness",
        "top_offset",
        "base_offset",
        "slope",
        "overhang",
        "flat_thickness",
        "flat_overhang",
    }
    labels = {
        "thickness": "Espesor (m)",
        "height": "Altura (m)",
        "base": "Cota base (m)",
        "reference": "Referencia",
        "name": "Nombre",
        "type_name": "Tipo",
        "material": "Material",
        "level": "Nivel",
        "shape": "Sección",
        "width": "Anchura (m)",
        "depth": "Fondo (m)",
        "radius": "Radio circunscrito (m)",
        "rotation": "Giro (°)",
        "sill": "Antepecho (m)",
        "cover": "Partición de recubrimiento (m)",
        "cover_type": "Tipo de partición (vacío = manual)",
        "cover_material": "Material de partición",
        "insulation_mode": "Aislamiento",
        "insulation_thickness": "Espesor de aislamiento (m)",
        "insulation_material": "Material del aislamiento",
        "top_offset": "Cara superior sobre el nivel (m)",
        "slab_kind": "Clase",
        "roof_mode": "Cubierta por defecto",
        "base_offset": "Cota de aleros sobre el nivel (m)",
        "slope": "Pendiente inclinada (m/m; 0,30 = 30 %)",
        "overhang": "Vuelo inclinada (m)",
        "flat_thickness": "Espesor plana (m)",
        "flat_overhang": "Vuelo plana (m)",
    }
    editors = {}
    for kind, title in [
        ("wall", "Muros"),
        ("column", "Pilares"),
        ("door", "Puertas"),
        ("window", "Ventanas"),
        ("slab", "Forjados"),
        ("roof", "Cubiertas"),
    ]:
        widget = QWidget()
        form = QFormLayout(widget)
        for key, value in data[kind].items():
            from .perfiles import TERMICO, incluye, perfil_activo

            if key.startswith("insulation_") and not incluye(perfil_activo(), TERMICO):
                continue
            if key in numeric:
                editor = _spin(
                    value,
                    positive=key
                    not in (
                        "base",
                        "sill",
                        "rotation",
                        "cover",
                        "top_offset",
                        "base_offset",
                        "overhang",
                        "flat_overhang",
                    ),
                )
                if key in ("top_offset", "base_offset"):
                    editor.setRange(-1e6, 1e6)
                elif key in ("overhang", "flat_overhang"):
                    editor.setMinimum(0.0)
                if key == "rotation":
                    editor.setSuffix(" °")
                    editor.setRange(-360, 360)
                    editor.setSingleStep(15)
            elif key == "reference":
                editor = _choice(
                    [("Eje", "eje"), ("Izquierda", "izquierda"), ("Derecha", "derecha")], value
                )
            elif key == "slab_kind":
                from .slabs import KINDS

                editor = _choice(
                    [(etiqueta, clave) for clave, (etiqueta, *_r) in KINDS.items()], value
                )
            elif key == "roof_mode":
                from .parameters_arq import MODOS_CUBIERTA

                editor = _choice(list(MODOS_CUBIERTA), value)
            elif key == "shape":
                editor = _choice(
                    [
                        ("Rectangular", "rect"),
                        ("Circular", "circ"),
                        ("Hexagonal regular", "hex"),
                        ("Octogonal regular", "oct"),
                    ],
                    value,
                )
            elif key == "insulation_mode":
                from .recubrimientos_pilar import MODOS_AISLAMIENTO

                editor = _choice(list(MODOS_AISLAMIENTO), value)
            else:
                editor = QLineEdit(str(value))
            form.addRow(labels.get(key, key), editor)
            editors[(kind, key)] = editor
        tabs.addTab(widget, title)
    # General: the way of working with this drawing (user, 9-11-2026)
    from PySide6.QtWidgets import QCheckBox

    general = QWidget()
    gform = QFormLayout(general)
    usos = QCheckBox("Trabajar con usos de recinto")
    usos.setChecked(bool(data.get("general", {}).get("usar_usos", False)))
    usos.setToolTip(
        "Sí: la ficha de recinto pide el uso y el uso decide la clasificación "
        "(altura habitable de baños, pasillos...). No: decide el nombre."
    )
    minimo = _spin(data.get("general", {}).get("cota_minima", 0.05))
    minimo.setRange(0.0, 10.0)
    minimo.setToolTip("COTAMUROS no acota distancias menores (0 = todas)")
    # norte del proyecto: lo necesitan los programas de cálculo energético
    norte = _spin(data.get("general", {}).get("norte", 0.0))
    norte.setRange(-360.0, 360.0)
    norte.setToolTip(
        "Dirección del norte geográfico, en grados en sentido horario desde el eje +Y "
        "del dibujo (0 = norte arriba). Se transmite a IngeTrazo y al IFC."
    )
    armarios = QComboBox()
    armarios.addItem("Computan (Decreto 10/2019 de Extremadura; Baleares)", "computan")
    armarios.addItem("Descuentan (división interior fija)", "descuentan")
    armarios.setCurrentIndex(
        max(
            0,
            armarios.findData(data.get("general", {}).get("armarios_superficie_util", "computan")),
        )
    )
    armarios.setToolTip(
        "Si la planta de los armarios adosados cuenta como superficie útil del recinto. "
        "El espacio IFC llega siempre hasta los muros, como piden los programas de cálculo."
    )
    from . import perfiles

    modo = _choice([(perfiles.NOMBRES[p], p) for p in perfiles.ORDEN], perfiles.preferencia())
    modo.setObjectName("arq_modo_funcionamiento")
    gform.addRow("Modo en uso", QLabel(perfiles.NOMBRES[perfiles.perfil_activo()]))
    gform.addRow("Modo de funcionamiento", modo)
    gform.addRow(QLabel("Se aplica al reiniciar IngeCAD. Conserva todos los datos del modelo."))
    gform.addRow("", usos)
    gform.addRow("Cota mínima (m)", minimo)
    gform.addRow("Norte (°, horario desde +Y)", norte)
    gform.addRow("Armarios en la superficie útil", armarios)
    escala = _choice(
        [("1:20", 20), ("1:25", 25), ("1:50", 50)], data.get("general", {}).get("escala", 50)
    )
    gform.addRow("Escala de documentación", escala)
    editors[("general", "escala")] = escala
    # secciones y alzados (v1.48.3)
    from .vistas_arq import RELLENOS, GAMA, GROSORES

    gd = data.get("general", {})
    if incluye(perfil_activo(), TERMICO):
        from .he_fichas import campos_proyecto

        for campo in campos_proyecto():
            valor = gd.get(campo.clave)
            if campo.tipo == "opcion":
                control = _choice(campo.opciones, valor)
            else:
                control = QLineEdit("" if valor is None else str(valor))
                control.setPlaceholderText("Sin fijar")
            gform.addRow(campo.titulo, control)
            editors[("general", campo.clave)] = control
    relleno = _choice([(n, v) for v, n in RELLENOS.items()], gd.get("vista_relleno", "color"))
    color = _choice(list(GAMA), gd.get("vista_color", 9))
    gform.addRow("Relleno de lo cortado (secciones)", relleno)
    gform.addRow("Gris del relleno", color)
    editors[("general", "vista_relleno")] = relleno
    editors[("general", "vista_color")] = color
    for clave, titulo, defecto in (
        ("grosor_corte", "Grosor de lo cortado (mm)", 0.50),
        ("grosor_tierra", "Grosor de la línea de tierra (mm)", 0.70),
        ("grosor_visto", "Grosor de lo visto (mm)", 0.18),
    ):
        control = _choice(
            [(f"{x:g}".replace(".", ","), x) for x in GROSORES], gd.get(clave, defecto)
        )
        gform.addRow(titulo, control)
        editors[("general", clave)] = control
    precision = _choice(
        [("Centímetros", "cm"), ("Milímetros", "mm")],
        data.get("general", {}).get("precision_medidas", "cm"),
    )
    gform.addRow("Precisión de las medidas", precision)
    editors[("general", "precision_medidas")] = precision
    tabs.insertTab(0, general, "General")
    tabs.setCurrentIndex(0)
    from .materiales_constructivos import nombres, ETIQUETAS

    materiales = QWidget()
    formulario_materiales = QFormLayout(materiales)
    formulario_materiales.addRow(
        QLabel("Clases explícitas de los materiales de TIPOSMURO; se guardan en el dibujo.")
    )
    clases = data["general"].get("materiales_constructivos", {})
    for nombre_material in nombres(data):
        control = _choice(list(ETIQUETAS), clases.get(nombre_material, ""))
        formulario_materiales.addRow(nombre_material, control)
        editors[("materiales", nombre_material)] = control
    if incluye(perfil_activo(), TERMICO):
        tabs.addTab(materiales, "Materiales constructivos")
    else:
        materiales.hide()
    editors[("general", "usar_usos")] = usos
    editors[("general", "cota_minima")] = minimo
    editors[("general", "norte")] = norte
    editors[("general", "armarios_superficie_util")] = armarios
    main.addWidget(QLabel("Nota: puertas y ventanas permanecen en fase experimental."))
    buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    buttons.accepted.connect(dlg.accept)
    buttons.rejected.connect(dlg.reject)
    main.addWidget(buttons)
    dlg._arq = editors
    if dlg.exec() != QDialog.Accepted:
        return None
    valores = read_defaults_dialog(data, editors, numeric)
    valores["_modo_funcionamiento"] = modo.currentData()
    return valores


def read_defaults_dialog(
    data,
    editors,
    numeric=("thickness", "height", "base", "width", "depth", "radius", "rotation", "sill"),
):
    from .configuracion_ficha import leer

    return leer(data, editors, numeric)


# --- carpentry (doors, windows, plain holes) ---------------------------------


def _int_spin(value, lo, hi):
    from PySide6.QtWidgets import QSpinBox

    w = QSpinBox()
    w.setRange(lo, hi)
    w.setValue(int(value))
    return w


# --- carpentry ------------------------------------------------------------------

CARPENTRY_MATERIALS = (
    "Madera",
    "Aluminio",
    "PVC",
    "Acero",
    "Vidrio",
    "Vidrio laminar",
    "Piedra",
    "Mármol",
    "Hormigón polímero",
)
PREVIEW_COLORS = {
    "frame": (138, 90, 51),
    "leaf": (176, 122, 72),
    "glass": (158, 195, 230),
    "sill": (216, 210, 196),
    "handle": (140, 146, 153),
    "trim": (138, 90, 51),
    "shutter": (150, 100, 58),
    "slat": (186, 138, 90),
    "post": (150, 155, 160),
    "fin": (200, 198, 192),
    "canvas": (214, 120, 80),
    "guide": (150, 155, 160),
    "box": (190, 192, 195),
}

PREVIEW_PARTS = (
    ("sill", "alféizar"),
    ("frame", "marco"),
    ("leaf", "hojas"),
    ("glass", "vidrio"),
    ("trim", "tapajuntas"),
    ("handle", "manilla"),
    ("guide", "guías"),
    ("slat", "lamas o tablero"),
    ("shutter", "contraventana"),
    ("box", "cajón"),
    ("post", "montantes"),
    ("fin", "aletas"),
    ("canvas", "lona"),
)


def _papeles_carpinteria(piezas):
    papeles = {pieza["role"] for pieza in piezas}
    desconocidos = papeles - {papel for papel, _nombre in PREVIEW_PARTS}
    if desconocidos:
        raise ValueError("Papel de pieza no reconocido: " + ", ".join(sorted(desconocidos)))
    return papeles


MATERIAL_COLORS = (
    ("vidrio", (158, 195, 230)),
    ("madera", (176, 122, 72)),
    ("alumin", (178, 183, 189)),
    ("acero", (140, 146, 153)),
    ("pvc", (240, 240, 236)),
    ("piedra", (216, 210, 196)),
    ("mármol", (232, 229, 222)),
    ("marmol", (232, 229, 222)),
    ("hormig", (200, 198, 192)),
)


def _material_color(material, role):
    """The colour a piece is drawn with: by its material's name (as in
    IngeTrazo), or by its role when the material says nothing."""
    low = str(material or "").lower()
    for key, rgb in MATERIAL_COLORS:
        if key in low:
            return rgb
    return PREVIEW_COLORS[role]


def carpentry_preview(get_record, wall_thickness=0.25):
    """A small drawing of the carpentry being defined, from the SAME code
    that draws it in the plan (``openings.plan_symbol``) and builds its
    pieces in 3D (``openings.carpentry_parts``): elevation above, plan
    below, on a sample wall. ``get_record()`` gives the sheet's values."""
    from PySide6.QtCore import QPointF, QRectF, Qt
    from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QPolygonF
    from PySide6.QtWidgets import QWidget
    from . import openings as OP
    from . import protecciones as PT
    from .geom import junctions as J

    class Preview(QWidget):
        def __init__(self):
            super().__init__()
            self.setMinimumSize(300, 340)
            self.error = ""

        def sample(self):
            rec = get_record()
            # Una hoja abierta sale del hueco: la muestra de muro se alarga por los dos lados.
            margin = 0.4 + max(*PT.alcance(rec), *OP.SF.alcance(rec))
            rec = OP.normalise({**rec, "offset": margin})
            width = float(rec.get("width") or 0.9)
            spec = J.walls_from_records(
                [
                    (
                        "muestra",
                        {
                            "id": "muestra",
                            "kind": "wall",
                            "a": [0.0, 0.0],
                            "b": [width + 2 * margin, 0.0],
                            "thickness": wall_thickness,
                            "height": 3.0,
                            "reference": "eje",
                            "bulge": 0.2 if rec.get("curve_mode") == "curva" else 0.0,
                        },
                    )
                ]
            )[0]
            return spec, rec, width

        def paintEvent(self, _event):
            qp = QPainter(self)
            qp.setRenderHint(QPainter.Antialiasing)
            qp.fillRect(self.rect(), QColor(250, 250, 248))
            try:
                spec, rec, width = self.sample()
                pieces = OP.carpentry_parts(spec, rec, 0.0) + PT.piezas(spec, rec, 0.0)
                for elemento in OP.SF.presentes(rec):
                    pieces += [p.get("unrolled", p) for p in OP.SF.piezas(spec, rec, 0.0, elemento)]
                if OP.DB.tiene(rec):
                    pieces += OP.carpentry_parts(spec, OP.DB.segunda(rec), 0.0)
                _papeles_carpinteria(pieces)
                plan = OP.plan_symbol(spec, rec)
                self.error = ""
            except ERRORES_ORDEN as exc:  # the sheet keeps working
                self.error = str(exc)
                qp.drawText(
                    self.rect(), Qt.AlignCenter | Qt.TextWordWrap, "Sin vista previa: " + self.error
                )
                return
            W, H = self.width(), self.height()
            z1 = float(rec["sill"]) + float(rec["height"])
            top = max(z1 + (0.6 if PT.tipo(rec) != "ninguna" else 0.2), 2.4)
            span = width + 2 * float(rec["offset"])
            # One metric scale for both views; each has a reserved vertical band.
            import math

            points = [(0, spec.lo), (span, spec.hi)]
            points += spec.run(spec.lo, spec.point(0, spec.lo), spec.point(span, spec.lo))
            points += spec.run(spec.hi, spec.point(0, spec.hi), spec.point(span, spec.hi))
            for item in plan:
                if item[0] == "line":
                    points.extend(item[1:3])
                elif item[0] == "poly":
                    points.extend(item[1])
                elif item[0] == "arc":
                    c, radius, a0, a1 = item[1:5]
                    sweep = (a1 - a0) % 360
                    points.extend(
                        (
                            c[0] + radius * math.cos(math.radians(a0 + sweep * i / 72)),
                            c[1] + radius * math.sin(math.radians(a0 + sweep * i / 72)),
                        )
                        for i in range(73)
                    )
            xmin, xmax = min(p[0] for p in points), max(p[0] for p in points)
            ymin, ymax = min(p[1] for p in points), max(p[1] for p in points)
            from .escala_dibujo import escala as _escala

            k = _escala(W - 24, H - 112, max(span, xmax - xmin), max(0.01, top + ymax - ymin))
            if k is None:
                return
            ox = (W - (xmax - xmin) * k) / 2 - xmin * k
            elev_h = 42 + top * k
            plan_top = elev_h + 4
            kp = k
            px = ox
            py = plan_top + 22 + ymax * k
            self.metrics = {
                "elevation_scale": k,
                "plan_scale": kp,
                "elevation_bottom": elev_h - 18,
                "plan_top": plan_top + 22,
                "plan_bottom": py - ymin * k,
                "footer_top": H - 38,
            }

            def E(s_, z):
                if rec["side"] < 0:
                    s_ = span - s_
                return QPointF(ox + s_ * k, elev_h - 18 - z * k)

            # the wall in elevation, with its hole
            wall = QPolygonF([E(0, 0), E(span, 0), E(span, top), E(0, top)])
            qp.setPen(QPen(QColor(150, 150, 150), 1))
            qp.setBrush(QBrush(QColor(226, 223, 216)))
            qp.drawPolygon(wall)
            s0, s1 = float(rec["offset"]), float(rec["offset"]) + width
            z0 = float(rec["sill"])
            qp.setBrush(QBrush(QColor(250, 250, 248)))
            qp.drawPolygon(QPolygonF([E(s0, z0), E(s1, z0), E(s1, z1), E(s0, z1)]))
            # its pieces, seen from the face it opens to
            order = {papel: indice for indice, (papel, _nombre) in enumerate(PREVIEW_PARTS)}
            for part in sorted(pieces, key=lambda p: order[p["role"]]):
                part = part.get("unrolled", part)
                c = QColor(*_material_color(part["material"], part["role"]))
                if part["role"] == "glass":
                    c.setAlpha(170)
                qp.setBrush(QBrush(c))
                qp.setPen(QPen(QColor(70, 60, 50), 0.8))
                if "prism" in part:
                    outline, holes, *_ = part["prism"]
                    path = QPolygonF([E(*v) for v in outline])
                    from PySide6.QtGui import QPainterPath

                    pp = QPainterPath()
                    pp.addPolygon(path)
                    pp.closeSubpath()
                    for h in holes:
                        hp = QPainterPath()
                        hp.addPolygon(QPolygonF([E(*v) for v in h]))
                        hp.closeSubpath()
                        pp = pp.subtracted(hp)
                    qp.drawPath(pp)
                else:
                    a, b, _p, _q, lo, hi = part["box"]
                    qp.drawPolygon(QPolygonF([E(a, lo), E(b, lo), E(b, hi), E(a, hi)]))
                    for z in part.get("rayado", ()):
                        qp.drawLine(E(a, z), E(b, z))
            # La ficha reutiliza el símbolo puro que podrán usar los alzados de memoria.
            qp.setPen(QPen(QColor(90, 90, 90), 0.8, Qt.DashLine))
            for trazo in OP.simbolos_apertura_alzado(rec):
                qp.drawPolyline(QPolygonF([E(*punto) for punto in trazo]))
            # sizes
            qp.setPen(QPen(QColor(40, 40, 40)))
            qp.setFont(QFont(qp.font().family(), 8))

            def m(v):
                return f"{v:.3f}".replace(".", ",")

            qp.drawText(QRectF(4, 2, W - 8, 16), Qt.AlignLeft, "Alzado (vista desde el exterior)")
            qp.drawText(
                QRectF(8, H - 36, W - 16, 32),
                Qt.AlignLeft | Qt.TextWordWrap,
                f"Ancho {m(width)} m · Alto {m(z1 - z0)} m · Antepecho {m(z0)} m",
            )

            def Q(p):
                return QPointF(px + p[0] * kp, py - p[1] * kp)

            qp.drawText(QRectF(4, plan_top, W, 14), Qt.AlignLeft, "Planta (como en el dibujo)")
            lo, hi = spec.lo, spec.hi
            qp.setPen(QPen(QColor(90, 90, 90), 1))
            qp.setBrush(QBrush(QColor(226, 223, 216)))
            for a, b in ((0, s0), (s1, span)):
                pts = spec.run(lo, spec.point(a, lo), spec.point(b, lo)) + spec.run(
                    hi, spec.point(b, hi), spec.point(a, hi)
                )
                qp.drawPolygon(QPolygonF([Q(point) for point in pts]))
            qp.setBrush(Qt.NoBrush)
            qp.setPen(QPen(QColor(120, 70, 40), 1))
            for item in plan:
                if item[0] == "line":
                    qp.drawLine(Q(item[1]), Q(item[2]))
                elif item[0] == "poly":
                    poly = QPolygonF([Q(p) for p in item[1]])
                    qp.drawPolygon(poly) if item[2] else qp.drawPolyline(poly)
                elif item[0] == "arc":
                    import math

                    c, r, a0, a1 = item[1], item[2], item[3], item[4]
                    steps = 24
                    sweep = (a1 - a0) % 360.0
                    pts = [
                        Q(
                            (
                                c[0] + r * math.cos(math.radians(a0 + sweep * t / steps)),
                                c[1] + r * math.sin(math.radians(a0 + sweep * t / steps)),
                            )
                        )
                        for t in range(steps + 1)
                    ]
                    qp.drawPolyline(QPolygonF(pts))
            qp.end()

    return Preview()


# Los colaboradores reciben las capturas al llamar: los cambios de widgets y frentes siguen siendo actuales.
def _carpinteria_elegir(valores, *, laminas, leaves):
    for clave, valor in valores.items():
        control = laminas[clave]
        if control is leaves:
            control.setValue(valor)
        else:
            control.setCurrentIndex(control.findData(valor))


def _carpinteria_leer_doble(activa, *, db):
    if not activa or not db["doble"].isChecked():
        return {"doble": False}
    return {
        "doble": True,
        "doble_operation": db["doble_operation"].currentData(),
        "doble_leaves": db["doble_leaves"].value(),
        "doble_frame_width": db["doble_frame_width"].value(),
        "doble_frame_depth": db["doble_frame_depth"].value(),
        "doble_material": db["doble_material"].text().strip(),
        "doble_glass_material": db["doble_glass_material"].text().strip(),
        "doble_uh": db["doble_uh"].value() or None,
        "doble_rs": db["doble_rs"].value() or None,
    }


def _carpinteria_poner_doble(valores, *, db, OP):
    db["doble"].setChecked(bool(valores.get("doble")))
    db["doble_operation"].setCurrentIndex(
        db["doble_operation"].findData(valores.get("doble_operation", "SLIDING"))
    )
    db["doble_leaves"].setValue(int(valores.get("doble_leaves") or 2))
    for clave in ("doble_frame_width", "doble_frame_depth", "doble_uh", "doble_rs"):
        db[clave].setValue(float(valores.get(clave) or OP.DB.DEFECTOS[clave] or 0.0))
    for clave in ("doble_material", "doble_glass_material"):
        db[clave].setText(str(valores.get(clave) or OP.DB.DEFECTOS[clave]))


def _carpinteria_leer_sombras(activas, *, sf, QLineEdit):
    if not activas:
        return {"lamas": "ninguna", "aleta_inicio": 0.0, "aleta_final": 0.0, "toldo": False}
    salida = {"lamas": sf["lamas"].currentData(), "toldo": sf["toldo"].isChecked()}
    for clave, control in sf.items():
        if clave in salida:
            continue
        salida[clave] = (
            control.text().strip() if isinstance(control, QLineEdit) else control.value()
        )
    return salida


def _carpinteria_poner_sombras(valores, *, sf, QLineEdit):
    for clave, control in sf.items():
        if clave not in valores:
            continue
        if clave == "lamas":
            control.setCurrentIndex(control.findData(valores[clave]))
        elif clave == "toldo":
            control.setChecked(bool(valores[clave]))
        elif isinstance(control, QLineEdit):
            control.setText(str(valores[clave]))
        else:
            control.setValue(float(valores[clave]))


def _carpinteria_material(key, role, *, QComboBox, record, OP, d):
    box = QComboBox()
    box.setEditable(True)
    box.addItems(CARPENTRY_MATERIALS)
    box.setCurrentText(str(record.get(key) or OP.part_material(d, role)))
    return box


def _carpinteria_mostrar(widget, on, form):
    widget.setVisible(on)
    lab = form.labelForField(widget)
    if lab is not None:
        lab.setVisible(on)


def _carpinteria_llenar_aperturas(*, typ, operation, d, OP):
    kind = typ.currentData()
    current = operation.currentData() or d.get("operation")
    operation.blockSignals(True)
    operation.clear()
    for op in OP.OPERATIONS[kind]:
        if op:
            operation.addItem(OP.OPERATION_NAMES.get(op, op).capitalize(), op)
    pos = operation.findData(current)
    operation.setCurrentIndex(pos if pos >= 0 else 0)
    operation.blockSignals(False)


def _carpinteria_evaluar(v, *, OP, _sample_spec, PT):
    """Blocking problems of the values (a message each)."""
    out = [p[0].upper() + p[1:] + "." for p in OP.dimension_problems(v)]
    if v["type"] != "gap":
        fw = float(v.get("frame_width") or 0.0)
        if 2 * fw >= float(v["width"]) - 1e-6:
            out.append("El cerco es más ancho que el hueco.")
        if fw >= float(v["height"]) / 2:
            out.append("El cerco es más alto que la mitad del hueco.")
    if v["type"] == "door" and v.get("leaves") == 2 and float(v.get("leaf2") or 0) <= 0:
        out.append("Falta la segunda hoja.")
    if v["type"] != "gap":
        try:
            from .curved_carpentry import validate

            validate(v)
            piezas = (
                OP.carpentry_parts(_sample_spec(v), {**v, "offset": 0.4}, 0.0) if not out else []
            )
            if not out:
                piezas = piezas + PT.piezas(_sample_spec(v), {**v, "offset": 0.4}, 0.0)
            _papeles_carpinteria(piezas)
        except (ValueError, KeyError, TypeError) as exc:
            out.append(str(exc))
            piezas = []
    else:
        piezas = []
    return out, piezas


def _carpinteria_problemas(v, *, evaluar):
    return evaluar(v)[0]


def _carpinteria_invalidar(mensaje, *, status, panel_he, buttons, preview):
    status.setText(mensaje)
    if panel_he is not None:
        panel_he[4]["resultado"].setText("PENDIENTE · " + mensaje)
    buttons.button(buttons.StandardButton.Ok).setEnabled(False)
    preview.update()


def _carpinteria_actualizar(
    *_,
    typ,
    regla_tapajuntas,
    tapajuntas_ancho,
    facet,
    curve_mode,
    show,
    operation,
    editing,
    hinge,
    leaves,
    principal,
    angulo_apertura,
    altura_manilla,
    hojas_manillas,
    cantidad_manillas,
    m_manilla,
    mf,
    preset,
    leaf,
    leaf2,
    width,
    hole,
    sill_kind,
    ff,
    frame_w,
    frame_d,
    face,
    setback,
    setback_from,
    frame_box,
    mats,
    grupo_fijos,
    grupo_sf,
    grupo_db,
    db,
    sf,
    m_glass,
    fijos,
    m_sill,
    ifc,
    OP,
    pt_tipo,
    caja_dibujos,
    caja_protecciones,
    grupo_pt,
    pt_apertura,
    pt_hojas,
    pt_estado,
    fp,
    pt_bajada,
    pt_cajon,
    pt_alto,
    pt_material,
    laminas,
    mostrar_aperturas,
    LA,
    mostrar_protecciones,
    panel_he,
    ultima,
    PT,
    read,
    invalidar,
    evaluar,
    _sample_spec,
    status,
    record,
    buttons,
    preview,
):
    kind = typ.currentData()
    door, window = kind == "door", kind == "window"
    regla_tapajuntas.setVisible(kind != "gap" and tapajuntas_ancho.value() > 0)
    # En una geometría plana este dato se conserva, pero no interviene.
    facet.setEnabled(curve_mode.currentData() == "curva")
    show(operation, kind != "gap")
    if not editing:
        show(hinge, window and operation.currentData() == "TILTANDTURN")
    show(leaves, kind != "gap")
    principal.setEnabled(kind != "gap" and leaves.value() == 2)
    con_manilla = kind != "gap" and operation.currentData() != "FIXED"
    show(
        angulo_apertura,
        con_manilla and operation.currentData() in ("SWINGING", "SIDEHUNG", "TILTANDTURN"),
    )
    show(altura_manilla, con_manilla)
    show(hojas_manillas, door and operation.currentData() == "SWINGING" and leaves.value() == 2)
    show(cantidad_manillas, window and operation.currentData() not in ("FIXED", "SLIDING"))
    show(m_manilla, con_manilla, mf)
    leaves.setMaximum(2 if door else 6)
    for w in (preset, leaf, leaf2):
        show(w, door)
    show(leaf2, door and leaves.value() == 2)
    show(width, not door or curve_mode.currentData() == "curva")
    show(hole, door)
    show(sill_kind, window, ff)
    for w in (frame_w, frame_d, face):
        show(w, kind != "gap", ff)
    show(setback, kind != "gap" and face.currentData() == "distancia", ff)
    show(setback_from, kind != "gap" and face.currentData() == "distancia", ff)
    frame_box.setVisible(kind != "gap")
    mats.setVisible(kind != "gap")
    plana = kind != "gap" and curve_mode.currentData() != "curva"
    grupo_fijos.setVisible(plana)
    grupo_sf.setVisible(plana)
    grupo_db.setVisible(plana)
    for clave, control in db.items():
        if clave != "doble":
            control.setEnabled(db["doble"].isChecked())
    con_lamas = sf["lamas"].currentData() != "ninguna"
    for clave in (
        "lamas_angulo",
        "lamas_ancho",
        "lamas_paso",
        "lamas_separacion",
        "lamas_material",
    ):
        sf[clave].setEnabled(con_lamas)
    for clave in ("aletas_espesor", "aletas_material"):
        sf[clave].setEnabled(bool(sf["aleta_inicio"].value() or sf["aleta_final"].value()))
    for clave in ("toldo_salida", "toldo_angulo", "toldo_material"):
        sf[clave].setEnabled(sf["toldo"].isChecked())
    show(m_glass, window or plana and any(w.value() for w in fijos.values()), mf)
    show(m_sill, window and sill_kind.currentData() != "ventanal", mf)
    ifc.setText(OP.IFC[kind] if kind != "gap" else "IfcOpeningElement")
    clase = pt_tipo.currentData()
    contraventana, persiana = clase in ("contraventana", "mallorquina"), clase == "persiana"
    caja_dibujos.setVisible(kind != "gap")
    caja_protecciones.setVisible(kind != "gap")
    grupo_pt.setVisible(kind != "gap")
    for w in (pt_apertura, pt_hojas, pt_estado):
        show(w, contraventana, fp)
    for w in (pt_bajada, pt_cajon):
        show(w, persiana, fp)
    show(pt_alto, persiana and pt_cajon.currentData() != "dintel", fp)
    show(pt_material, clase != "ninguna", fp)
    pt_hojas.setMaximum(2 if pt_apertura.currentData() == "corredera" else 4)
    elegido = {
        clave: control.value() if control is leaves else control.currentData()
        for clave, control in laminas.items()
    }
    mostrar_aperturas(kind, LA.APERTURAS[kind], elegido)
    if kind != "gap":
        mostrar_protecciones("window", LA.PROTECCIONES, elegido)
    if panel_he is not None:
        termica = panel_he[4]["he_proteccion"]
        dibujada = kind != "gap" and clase != "ninguna"
        if (
            dibujada or ultima["proteccion"] != "ninguna"
        ):  # al quitarla, se quita también su dato térmico
            bloqueada = termica.blockSignals(True)
            termica.setCurrentIndex(termica.findData(PT.TERMICA.get(clase, "ninguna")))
            termica.blockSignals(bloqueada)
        termica.setEnabled(not dibujada)
    ultima["proteccion"] = clase
    try:
        v = read()
    except ValueError as exc:
        invalidar(str(exc) + ".")
        return
    if door:
        hole.setText(f"{v['width']:.3f} m de ancho (hojas, cerco y fijos)".replace(".", ","))
    errores, pieces = evaluar(v)
    notes = list(errores)
    if door and v.get("curve_mode") == "curva":
        notes.append(
            "Paso libre en carpintería curva: comprobación específica pendiente; no certifica accesibilidad."
        )
    elif door and not errores:
        notes.append(OP.sua_text(v))
    if kind == "gap":
        notes.append("Hueco sin carpintería: en 3D, el vano abierto en el muro.")
    else:
        roles = _papeles_carpinteria(pieces)
        names = [nombre for papel, nombre in PREVIEW_PARTS if papel in roles]
        if names:
            notes.append("En 3D: " + ", ".join(names) + ".")
        if not errores and "trim" in roles:
            caras = OP.caras_tapajuntas(_sample_spec(v), OP.normalise(v))
            notes.append("Tapajuntas construidos: " + ", ".join(caras) + ".")
    status.setText("\n".join(n for n in notes if n))
    if panel_he is not None:
        if errores:
            panel_he[4]["resultado"].setText("PENDIENTE · " + "; ".join(errores))
        else:
            panel_he[2]({**record, **v})
    ok = buttons.button(buttons.StandardButton.Ok) if hasattr(buttons, "StandardButton") else None
    if ok is not None:
        ok.setEnabled(not errores)
    preview.update()


def _carpinteria_especificacion_muestra(v, *, record):
    from .geom import junctions as J

    w = float(v.get("width") or 0.9)
    return J.walls_from_records(
        [
            (
                "muestra",
                {
                    "id": "muestra",
                    "kind": "wall",
                    "a": [0.0, 0.0],
                    "b": [w + 0.8, 0.0],
                    "thickness": float(record.get("_wall_thickness") or 0.25),
                    "height": 3.0,
                    "reference": "eje",
                    "bulge": 0.2 if v.get("curve_mode") == "curva" else 0.0,
                },
            )
        ]
    )[0]


def _carpinteria_aplicar_medida(*_, preset, leaf):
    val = preset.currentData()
    if val is not None:
        leaf.setValue(val)


def _carpinteria_leer(
    *,
    typ,
    operation,
    height,
    curve_mode,
    width_reference,
    facet,
    sill,
    face,
    setback,
    setback_from,
    frame_w,
    frame_d,
    name,
    mark,
    type_name,
    material,
    leaves,
    principal,
    altura_manilla,
    angulo_apertura,
    hojas_manillas,
    cantidad_manillas,
    m_manilla,
    leaf,
    leaf2,
    width,
    sill_kind,
    m_frame,
    m_leaf,
    m_glass,
    m_sill,
    tapajuntas_umbral,
    tapajuntas_ancho,
    tapajuntas_espesor,
    tapajuntas_caras,
    fijos,
    leer_sombras,
    leer_doble,
    hinge,
    place,
    offset,
    side,
    panel_he,
    validar_he,
    d,
    pt_tipo,
    pt_apertura,
    pt_hojas,
    pt_bajada,
    pt_estado,
    pt_cajon,
    pt_alto,
    pt_material,
    PT,
    valores_pt,
):
    from .linea_fichas import normalizar_carpinteria

    values = dict(
        type=typ.currentData(),
        operation=operation.currentData() or "",
        height=height.value(),
        curve_mode=curve_mode.currentData(),
        width_reference=width_reference.currentData(),
        facet_sagitta=facet.value(),
        sill=sill.value(),
        face=face.currentData(),
        setback=setback.value(),
        setback_from=setback_from.currentData(),
        frame_width=frame_w.value(),
        frame_depth=frame_d.value(),
        name=name.text().strip(),
        mark=mark.text().strip(),
        type_name=type_name.text().strip(),
        material=material.text().strip(),
        leaves=leaves.value(),
        main_leaf=principal.currentData(),
        handle_height=altura_manilla.value(),
        angle=angulo_apertura.value(),
        handles_mode=hojas_manillas.currentData(),
        handles=cantidad_manillas.value(),
        handle_material=m_manilla.currentText().strip(),
        leaf=leaf.value(),
        leaf2=leaf2.value(),
        width=width.value(),
        sill_kind=sill_kind.currentData(),
        frame_material=m_frame.currentText().strip(),
        leaf_material=m_leaf.currentText().strip(),
        glass_material=m_glass.currentText().strip(),
        sill_material=m_sill.currentText().strip(),
    )
    values.update(
        tapajuntas_umbral=tapajuntas_umbral.value(),
        tapajuntas_ancho=tapajuntas_ancho.value(),
        tapajuntas_espesor=tapajuntas_espesor.value(),
        tapajuntas_caras=tapajuntas_caras.currentData(),
    )
    # El grupo se oculta en un vano y en una carpintería curva: ahí no hay fijos.
    con_fijos = values["type"] != "gap" and values["curve_mode"] != "curva"
    values.update(
        {clave: control.value() if con_fijos else 0.0 for clave, control in fijos.items()}
    )
    values.update(leer_sombras(con_fijos))
    values.update(leer_doble(con_fijos))
    if values["type"] == "window" and values["operation"] == "TILTANDTURN":
        values["hinge"] = hinge.currentData()
    if place is not None:
        values.update(offset=offset.value(), side=side.currentData(), hinge=hinge.currentData())
    values.update(panel_he[1]() if panel_he is not None else validar_he(d))
    clase = pt_tipo.currentData()
    values["proteccion"] = clase if values["type"] != "gap" else "ninguna"
    if values["proteccion"] != "ninguna":
        values.update(
            proteccion_apertura=pt_apertura.currentData(),
            proteccion_hojas=pt_hojas.value(),
            proteccion_cierre=pt_bajada.value() / 100
            if clase == "persiana"
            else pt_estado.currentData(),
            proteccion_cajon=pt_cajon.currentData(),
            proteccion_alto_cajon=pt_alto.value(),
            proteccion_material=pt_material.currentText().strip(),
        )
        values["he_proteccion"] = PT.TERMICA[clase]
    elif valores_pt["proteccion"] != "ninguna" and panel_he is None:
        values["he_proteccion"] = "ninguna"
    return normalizar_carpinteria(values, validar=False)


def _carpinteria_proteccion_cambia(*_, material_pt, pt_tipo, pt_material, PT, refresh):
    antes, ahora = material_pt["clase"], pt_tipo.currentData()
    if pt_material.currentText().strip() in ("", PT.MATERIALES.get(antes, "")):
        pt_material.setCurrentText(PT.MATERIALES.get(ahora, ""))
    material_pt["clase"] = ahora
    refresh()


def _carpinteria_cambiar_clase(
    *_,
    last,
    typ,
    armario,
    dlg,
    editing,
    ctx,
    OP,
    width,
    height,
    sill,
    m_frame,
    m_leaf,
    m_glass,
    m_sill,
    fill_operations,
    refresh,
):
    # a material still at the old kind's usual value takes the new one's
    old, new = last["kind"], typ.currentData()
    if new == ARMARIO:
        # Se cierra la ficha y la orden pasa a ARMARIOBIM, que tiene la suya.
        armario["elegido"] = True
        dlg.accept()
        return
    if not editing and new == "window":
        from .parameters_arq import load_defaults
        from .compat import document_of

        # Al cambiar de familia se ofrecen los valores del dibujo, como en la variante textual.
        # La misma ficha también sirve como muestra independiente, sin dibujo activo.
        documento = document_of(ctx)
        ventana = OP.DEFAULTS["window"] if documento is None else load_defaults(documento)["window"]
        for clave, control in (("width", width), ("height", height), ("sill", sill)):
            control.setValue(ventana[clave])
    for box, role in ((m_frame, "frame"), (m_leaf, "leaf"), (m_glass, "glass"), (m_sill, "sill")):
        if box.currentText().strip() in ("", OP.MATERIALS.get(old, {}).get(role, "")):
            box.setCurrentText(OP.MATERIALS.get(new, {}).get(role, ""))
    last["kind"] = new
    fill_operations()
    refresh()


def _carpinteria_cambiar_referencia(
    *_,
    record,
    curve_mode,
    width_reference,
    width,
    typ,
    ref_state,
    OP,
    leaf,
    leaves,
    leaf2,
    frame_w,
    fijos,
    place,
    side,
    d,
):
    spec = record.get("_wall_spec")
    now = {"curve_mode": curve_mode.currentData(), "width_reference": width_reference.currentData()}
    if spec is not None:
        ancho_actual = width.value()
        if typ.currentData() == "door" and ref_state["curve_mode"] != "curva":
            # La puerta plana se mide por sus hojas y cerco; el ancho oculto
            # conserva el valor inicial aunque el usuario haya editado las hojas.
            ancho_actual = (
                OP.door_width(leaf.value(), leaves.value(), leaf2.value(), frame_w.value())
                + fijos["fijo_inicio"].value()
                + fijos["fijo_final"].value()
            )
        # En edición manda la cara elegida ahora, no la guardada al abrir.
        cara_actual = side.currentData() if place is not None else int(d.get("side", 1))
        ancho_eje = OP.span_of(spec, ancho_actual, ref_state, cara_actual)
        ancho_convertido = OP.measure_of(spec, ancho_eje, now, cara_actual)
        bloqueado = width.blockSignals(True)
        width.setValue(ancho_convertido)
        width.blockSignals(bloqueado)
    ref_state.update(now)


def _carpinteria_elegir_tipo(
    *_,
    catalog_choice,
    OP,
    typ,
    height,
    sill,
    leaves,
    leaf,
    leaf2,
    width,
    frame_w,
    frame_d,
    setback,
    altura_manilla,
    angulo_apertura,
    cantidad_manillas,
    tapajuntas_ancho,
    tapajuntas_espesor,
    tapajuntas_umbral,
    operation,
    principal,
    hojas_manillas,
    face,
    sill_kind,
    setback_from,
    curve_mode,
    width_reference,
    tapajuntas_caras,
    m_frame,
    m_leaf,
    m_glass,
    m_sill,
    m_manilla,
    pt_material,
    pt_tipo,
    pt_apertura,
    pt_cajon,
    fijos,
    poner_sombras,
    poner_doble,
    pt_hojas,
    pt_alto,
    panel_he,
    d,
    validar_he,
    type_name,
    material,
    refresh,
):
    item = catalog_choice.currentData()
    if not item:
        return
    valores = dict(item["values"])
    valores.update(OP.parametros_tapajuntas(valores))
    valores["tapajuntas_caras"] = (
        "ninguna" if valores.get("tapajuntas_caras") == "ninguna" else "ambas"
    )
    typ.setCurrentIndex(typ.findData(item["type"]))
    medidas = (
        ("height", height),
        ("sill", sill),
        ("leaves", leaves),
        ("leaf", leaf),
        ("leaf2", leaf2),
        ("width", width),
        ("frame_width", frame_w),
        ("frame_depth", frame_d),
        ("setback", setback),
        ("handle_height", altura_manilla),
        ("angle", angulo_apertura),
        ("handles", cantidad_manillas),
        ("tapajuntas_ancho", tapajuntas_ancho),
        ("tapajuntas_espesor", tapajuntas_espesor),
        ("tapajuntas_umbral", tapajuntas_umbral),
    )
    opciones = (
        ("operation", operation),
        ("main_leaf", principal),
        ("handles_mode", hojas_manillas),
        ("face", face),
        ("sill_kind", sill_kind),
        ("setback_from", setback_from),
        ("curve_mode", curve_mode),
        ("width_reference", width_reference),
        ("tapajuntas_caras", tapajuntas_caras),
    )
    materiales = (
        ("frame_material", m_frame),
        ("leaf_material", m_leaf),
        ("glass_material", m_glass),
        ("sill_material", m_sill),
        ("handle_material", m_manilla),
        ("proteccion_material", pt_material),
    )
    opciones += (
        ("proteccion", pt_tipo),
        ("proteccion_apertura", pt_apertura),
        ("proteccion_cajon", pt_cajon),
    )
    medidas += tuple(fijos.items())
    poner_sombras({**OP.SF.DEFECTOS, **valores})
    poner_doble({**OP.DB.DEFECTOS, **valores})
    for clave in fijos:
        valores.setdefault(clave, 0.0)
    medidas += (("proteccion_hojas", pt_hojas), ("proteccion_alto_cajon", pt_alto))
    valores.setdefault("proteccion", "ninguna")
    for clave, control in medidas:
        if clave in valores:
            control.setValue(valores[clave])
    for clave, control in opciones:
        if clave in valores:
            control.setCurrentIndex(control.findData(valores[clave]))
    for clave, control in materiales:
        if clave in valores:
            control.setCurrentText(valores[clave])
    if panel_he is not None:
        panel_he[3](valores)
    else:
        d.update(validar_he(valores))
    type_name.setText(item["name"])
    material.setText(valores.get("material", ""))
    refresh()


def _carpinteria_aceptar(*, problems, read, invalidar, dlg):
    try:
        errores = problems(read())
    except (ValueError, KeyError, TypeError) as error:
        errores = [str(error)]
    if errores:
        invalidar("; ".join(errores))
        return
    dlg.accept()


def _carpinteria_resultado(*, armario, read):
    return {"type": ARMARIO} if armario["elegido"] else read()


def _carpinteria_campos_sombras(
    *, OP, QCheckBox, QFormLayout, QGroupBox, QLineEdit, QSpinBox, d, dlg, left
):
    valores_sf = {**OP.SF.DEFECTOS, **{k: d[k] for k in OP.SF.CLAVES if k in d}}
    grupo_sf = QGroupBox("Lamas fijas, aletas y toldo", dlg)
    fs = QFormLayout(grupo_sf)
    sf = {
        "lamas": _choice(
            [
                ("Ninguna", "ninguna"),
                ("Horizontales", "horizontales"),
                ("Verticales", "verticales"),
            ],
            valores_sf["lamas"],
        )
    }
    for clave in ("lamas_angulo", "toldo_angulo"):
        sf[clave] = _spin(valores_sf[clave])
        sf[clave].setSuffix(" °")
        sf[clave].setRange(-89.0 if clave == "lamas_angulo" else 0.0, 89.0)
    sf["lamas_angulo"].setToolTip(
        "Horizontales: β, inclinación hacia abajo por fuera. "
        "Verticales: σ desde la normal a la fachada, positivo en sentido horario."
    )
    for clave in (
        "lamas_ancho",
        "lamas_paso",
        "lamas_separacion",
        "aleta_inicio",
        "aleta_final",
        "aletas_espesor",
        "toldo_salida",
    ):
        sf[clave] = _spin(valores_sf[clave])
    for clave in ("aleta_inicio", "aleta_final"):
        sf[clave].setSpecialValueText("Sin aleta")
    for clave in ("lamas_material", "aletas_material", "toldo_material"):
        sf[clave] = QLineEdit(valores_sf[clave])
    sf["toldo"] = QCheckBox("Toldo sobre el hueco")
    sf["toldo"].setChecked(bool(valores_sf["toldo"]))
    for clave, label in (
        ("lamas", "Lamas fijas:"),
        ("lamas_angulo", "Ángulo de las lamas:"),
        ("lamas_ancho", "Ancho de lama:"),
        ("lamas_paso", "Paso entre lamas:"),
        ("lamas_separacion", "Separación a la fachada:"),
        ("lamas_material", "Material de las lamas:"),
        ("aleta_inicio", "Aleta del lado del inicio:"),
        ("aleta_final", "Aleta del lado del final:"),
        ("aletas_espesor", "Espesor de las aletas:"),
        ("aletas_material", "Material de las aletas:"),
        ("toldo", ""),
        ("toldo_salida", "Salida del toldo:"),
        ("toldo_angulo", "Inclinación del toldo:"),
        ("toldo_material", "Material del toldo:"),
    ):
        fs.addRow(label, sf[clave])
    left.addWidget(grupo_sf)
    valores_db = {**OP.DB.DEFECTOS, **{k: d[k] for k in OP.DB.CLAVES if k in d}}
    grupo_db = QGroupBox("Doble carpintería (otra por fuera, en el mismo hueco)", dlg)
    fd = QFormLayout(grupo_db)
    db = {
        "doble": QCheckBox("Añadir la segunda carpintería, enrasada con la cara exterior"),
        "doble_operation": _choice(
            [("Corredera", "SLIDING"), ("Abatible", "SIDEHUNG"), ("Fija", "FIXED")],
            valores_db["doble_operation"],
        ),
        "doble_leaves": QSpinBox(),
        "doble_frame_width": _spin(valores_db["doble_frame_width"]),
        "doble_frame_depth": _spin(valores_db["doble_frame_depth"]),
        "doble_material": QLineEdit(valores_db["doble_material"]),
        "doble_glass_material": QLineEdit(valores_db["doble_glass_material"]),
        "doble_uh": _spin(valores_db["doble_uh"] or 0.0),
        "doble_rs": _spin(valores_db["doble_rs"] or 0.0),
    }
    db["doble"].setChecked(bool(valores_db["doble"]))
    db["doble_leaves"].setRange(1, 4)
    db["doble_leaves"].setValue(int(valores_db["doble_leaves"]))
    for clave, sufijo in (("doble_uh", " W/m²K"), ("doble_rs", " m²K/W")):
        db[clave].setSuffix(sufijo)
        db[clave].setRange(0.0, 10.0)
        db[clave].setSpecialValueText("Sin declarar")
    for clave, label in (
        ("doble", ""),
        ("doble_operation", "Apertura de la segunda:"),
        ("doble_leaves", "Hojas:"),
        ("doble_frame_width", "Cerco:"),
        ("doble_frame_depth", "Fondo del cerco:"),
        ("doble_material", "Material:"),
        ("doble_glass_material", "Vidrio:"),
        ("doble_uh", "U de la segunda:"),
        ("doble_rs", "Rs de la cámara entre las dos:"),
    ):
        fd.addRow(label, db[clave])
    left.addWidget(grupo_db)
    return grupo_sf, sf, grupo_db, db


def _carpinteria_campos_medidas(*, QFormLayout, QGroupBox, QLabel, d, dlg, editing, left, record):
    model = QGroupBox("Modelo y medidas", dlg)
    f = QFormLayout(model)
    tipos = [("Puerta", "door"), ("Ventana", "window"), ("Hueco (sin carpintería)", "gap")]
    if not editing:
        # El armario es otra familia de carpintería: su ficha es la de ARMARIOBIM.
        tipos.append(("Armario (frente en partición, adosado o nicho)", ARMARIO))
    typ = _choice(tipos, d["type"])
    operation = _choice([], None)
    hinge = _choice(
        [("En la jamba del inicio", 0), ("En la jamba del final", 1)], d.get("hinge", 0)
    )
    leaves = _int_spin(d.get("leaves") or 1, 1, 6)
    preset = _choice(
        [
            ("625 mm (UNE 56803)", 0.625),
            ("725 mm (UNE 56803)", 0.725),
            ("825 mm (UNE 56803)", 0.825),
            ("925 mm (comercial)", 0.925),
            ("Otra medida", None),
        ],
        None,
    )
    leaf = _spin(d.get("leaf") or 0.825, positive=True)
    leaf2 = _spin(d.get("leaf2") or 0.0)
    width = _spin(
        float(record.get("_display_width", record.get("chord") or d["width"])), positive=True
    )
    height = _spin(d["height"], positive=True)
    sill = _spin(d["sill"])
    face = _choice(
        [
            ("Cara hacia la que abre (interior relativo)", "interior"),
            ("Centrada en el espesor", "centrada"),
            ("Cara opuesta (exterior relativo)", "exterior"),
            ("A distancia de una cara", "distancia"),
        ],
        d.get("face", "interior"),
    )
    curve_mode = _choice(
        [("Plana (cuerda)", "plana"), ("Curva (facetada)", "curva")], d["curve_mode"]
    )
    width_reference = _choice(
        [
            ("Cuerda (registros antiguos)", "cuerda"),
            ("Arco del eje", "eje"),
            ("Arco de cara interior", "interior"),
            ("Arco de cara exterior", "exterior"),
        ],
        d["width_reference"],
    )
    facet = _spin(d["facet_sagitta"])
    facet.setRange(0.0001, 0.02)
    facet.setDecimals(4)
    facet.setToolTip(
        "Separación máxima entre el arco y los tramos rectos que lo representan. "
        "Solo interviene cuando la geometría de la carpintería es curva."
    )
    principal = _choice([("Izquierda", "left"), ("Derecha", "right")], d["main_leaf"])
    hojas_manillas = _choice(
        [("Solo la activa", "activa"), ("Ambas hojas", "ambas")], d["handles_mode"]
    )
    from PySide6.QtWidgets import QSpinBox

    cantidad_manillas = QSpinBox()
    cantidad_manillas.setRange(1, 2)
    cantidad_manillas.setValue(d["handles"])
    cantidad_manillas.setToolTip("Manillas en la cara interior de la hoja principal de la ventana.")
    angulo_apertura = _spin(d["angle"])
    angulo_apertura.setRange(0, 180)
    angulo_apertura.setSuffix("°")
    angulo_apertura.setToolTip("0 = cerrada; la manilla de ventana queda vertical.")
    altura_manilla = _spin(d["handle_height"])
    altura_manilla.setRange(0.0, 1000.0)
    altura_manilla.setToolTip(
        "Desde el suelo del nivel; 0 = 1,05 m en puertas y centro de la hoja en ventanas. "
        "Con dos manillas indica el centro de la pareja, repartida en vertical."
    )
    setback = _spin(d.get("setback", 0.0))
    setback.setRange(0.0, 1000.0)
    setback.setSuffix(" m")
    setback_from = _choice(
        [("Cara hacia la que abre", "interior"), ("Cara opuesta", "exterior")],
        d.get("setback_from", "exterior"),
    )
    frame_w = _spin(d.get("frame_width") or 0.0)
    frame_d = _spin(d.get("frame_depth") or 0.0)
    tapajuntas_ancho = _spin(d.get("tapajuntas_ancho", 0))
    tapajuntas_espesor = _spin(d.get("tapajuntas_espesor", 0.018))
    tapajuntas_umbral = _spin(d.get("tapajuntas_umbral", 0.20))
    # Las caras las determina el cerco real; el selector no promete una opción
    # que después se sustituya silenciosamente por la regla constructiva.
    tapajuntas_caras = _choice(
        [("Automáticas según cerco y espesor", "ambas"), ("Sin tapajuntas", "ninguna")],
        "ninguna" if d.get("tapajuntas_caras") == "ninguna" else "ambas",
    )

    sill_kind = _choice(
        [("Alféizar", "alfeizar"), ("Vierteaguas", "vierteaguas"), ("Ventanal", "ventanal")],
        d.get("sill_kind") or "alfeizar",
    )
    hole = QLabel("")
    rows = [
        ("Tipo:", typ),
        ("Geometría curva:", curve_mode),
        ("Referencia del ancho:", width_reference),
        ("Precisión de la curva (flecha máxima):", facet),
        ("Apertura:", operation),
        ("Hojas:", leaves),
        ("Hoja normalizada:", preset),
        ("Hoja principal (exterior):", principal),
        ("Primera hoja desde el inicio (m):", leaf),
        ("Segunda hoja (0 = igual):", leaf2),
        ("Ancho del hueco:", width),
        ("Hueco resultante:", hole),
        ("Altura:", height),
        ("Antepecho:", sill),
        ("Hojas con manillas por ambas caras:", hojas_manillas),
        ("Manillas interiores en la hoja principal:", cantidad_manillas),
        ("Altura de manilla (m; 0 = automática):", altura_manilla),
        ("Ángulo de apertura (0 = cerrada):", angulo_apertura),
    ]
    for label, w in rows:
        f.addRow(label, w)
    if not editing:
        f.addRow("Bisagra oscilobatiente:", hinge)
    left.addWidget(model)
    return (
        f,
        typ,
        operation,
        hinge,
        leaves,
        preset,
        leaf,
        leaf2,
        width,
        height,
        sill,
        face,
        curve_mode,
        width_reference,
        facet,
        principal,
        hojas_manillas,
        cantidad_manillas,
        angulo_apertura,
        altura_manilla,
        setback,
        setback_from,
        frame_w,
        frame_d,
        tapajuntas_ancho,
        tapajuntas_espesor,
        tapajuntas_umbral,
        tapajuntas_caras,
        sill_kind,
        hole,
    )


def carpentry_form(ctx, record, *, editing=False):
    """(dialog, read) of the carpentry sheet: the model (type, opening, leaves,
    sizes, frame, sill), the material of each piece and its BIM identity,
    beside a live drawing of it (elevation and plan, from the same code
    that draws and builds it); ``editing`` adds the position in the wall and
    the side it opens to. ``read()`` returns the values. Organised after the
    opening dialog of a free BIM editor studied in audit R10 (S2): groups,
    the result seen while it is defined, what each figure means."""
    from functools import partial
    from PySide6.QtWidgets import (
        QComboBox,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QVBoxLayout,
        QWidget,
        QSpinBox,
    )
    from . import lamina_aperturas as LA
    from . import openings as OP
    from . import protecciones as PT

    QDialog, _, _, QFormLayout, QGroupBox, *_ = _widgets()
    d = OP.normalise(
        {
            "type": record.get("type", "door"),
            "width": record.get("width", 0.9),
            "sill": record.get("sill", 0.0),
            "height": record.get("height", 2.1),
            "offset": record.get("offset", 0.0),
            **{k: v for k, v in record.items() if k not in ("width", "sill", "height", "offset")},
        }
    )
    dlg, layout, buttons = _dialog(
        ctx,
        "ARQBIM-CTEX — Carpintería",
        "Modelo de puerta, ventana o hueco. Las medidas de hoja son las de la "
        "hoja; el hueco se calcula con el cerco. El dibujo de la derecha es el "
        "que se obtendrá en planta y en 3D.",
    )
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QScrollArea

    body = QHBoxLayout()
    # La columna de datos se desplaza: la ficha cabe en una pantalla corriente.
    columna = QWidget()
    left = QVBoxLayout(columna)
    left.setContentsMargins(0, 0, 4, 0)
    zona = QScrollArea()
    zona.setWidgetResizable(True)
    zona.setFrameShape(QScrollArea.NoFrame)
    zona.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    zona.setWidget(columna)
    body.addWidget(zona, 3)

    def elegir(valores):
        return _carpinteria_elegir(
            valores,
            laminas=laminas,
            leaves=leaves,
        )

    dibujos, mostrar_aperturas = LA.lamina(elegir)
    dibujos_proteccion, mostrar_protecciones = LA.lamina(elegir)
    caja_dibujos = QGroupBox("Apertura", dlg)
    QVBoxLayout(caja_dibujos).addWidget(dibujos)
    caja_protecciones = QGroupBox("Contraventana o persiana", dlg)
    QVBoxLayout(caja_protecciones).addWidget(dibujos_proteccion)
    layout.addWidget(caja_dibujos)
    layout.addWidget(caja_protecciones)
    (
        f,
        typ,
        operation,
        hinge,
        leaves,
        preset,
        leaf,
        leaf2,
        width,
        height,
        sill,
        face,
        curve_mode,
        width_reference,
        facet,
        principal,
        hojas_manillas,
        cantidad_manillas,
        angulo_apertura,
        altura_manilla,
        setback,
        setback_from,
        frame_w,
        frame_d,
        tapajuntas_ancho,
        tapajuntas_espesor,
        tapajuntas_umbral,
        tapajuntas_caras,
        sill_kind,
        hole,
    ) = _carpinteria_campos_medidas(
        QFormLayout=QFormLayout,
        QGroupBox=QGroupBox,
        QLabel=QLabel,
        d=d,
        dlg=dlg,
        editing=editing,
        left=left,
        record=record,
    )
    grupo_fijos = QGroupBox("Fijos laterales y montante superior", dlg)
    fj = QFormLayout(grupo_fijos)
    fijos = {clave: _spin(d.get(clave) or 0.0) for clave in OP.FJ.CLAVES}
    for clave, label in (
        ("fijo_inicio", "Fijo en el lado del inicio (m):"),
        ("fijo_final", "Fijo en el lado del final (m):"),
        ("fijo_superior", "Montante superior (m):"),
    ):
        fijos[clave].setToolTip(
            "Desde el borde del hueco hasta la hoja, con su cerco. 0 = sin fijo."
        )
        fijos[clave].setSpecialValueText("Sin fijo")
        fj.addRow(label, fijos[clave])
    left.addWidget(grupo_fijos)
    from PySide6.QtWidgets import QCheckBox

    grupo_sf, sf, grupo_db, db = _carpinteria_campos_sombras(
        OP=OP,
        QCheckBox=QCheckBox,
        QFormLayout=QFormLayout,
        QGroupBox=QGroupBox,
        QLineEdit=QLineEdit,
        QSpinBox=QSpinBox,
        d=d,
        dlg=dlg,
        left=left,
    )

    leer_doble = partial(
        _carpinteria_leer_doble,
        db=db,
    )

    poner_doble = partial(
        _carpinteria_poner_doble,
        db=db,
        OP=OP,
    )

    leer_sombras = partial(
        _carpinteria_leer_sombras,
        sf=sf,
        QLineEdit=QLineEdit,
    )

    poner_sombras = partial(
        _carpinteria_poner_sombras,
        sf=sf,
        QLineEdit=QLineEdit,
    )
    valores_pt = {**PT.DEFECTOS, **{k: d[k] for k in PT.CLAVES if k in d}}
    grupo_pt = QGroupBox("Contraventana o persiana", dlg)
    fp = QFormLayout(grupo_pt)
    pt_tipo = _choice(
        [("Ninguna", "ninguna"), *((PT.NOMBRES[k], k) for k in PT.TIPOS[1:])],
        valores_pt["proteccion"],
    )
    pt_apertura = _choice(
        [("Abatible", "abatible"), ("Corredera", "corredera")], valores_pt["proteccion_apertura"]
    )
    pt_hojas = _int_spin(valores_pt["proteccion_hojas"], 0, 4)
    pt_hojas.setSpecialValueText("Según el ancho")
    pt_estado = _choice(
        [("Abierta", 0.0), ("Cerrada", 1.0)], 1.0 if valores_pt["proteccion_cierre"] == 1.0 else 0.0
    )
    pt_bajada = _int_spin(round(100 * valores_pt["proteccion_cierre"]), 0, 100)
    pt_bajada.setSuffix(" %")
    pt_cajon = _choice(
        [
            ("Compacto, sobre el cerco", "compacto"),
            ("Exterior, sobre la fachada", "exterior"),
            ("En el dintel (no se dibuja)", "dintel"),
        ],
        valores_pt["proteccion_cajon"],
    )
    pt_alto = _spin(valores_pt["proteccion_alto_cajon"], positive=True)
    pt_material = QComboBox()
    pt_material.setEditable(True)
    pt_material.addItems(CARPENTRY_MATERIALS)
    pt_material.setCurrentText(valores_pt["proteccion_material"])
    for label, w in (
        ("Elemento:", pt_tipo),
        ("Apertura:", pt_apertura),
        ("Hojas:", pt_hojas),
        ("Se dibuja:", pt_estado),
        ("Bajada:", pt_bajada),
        ("Cajón:", pt_cajon),
        ("Alto del cajón:", pt_alto),
        ("Material:", pt_material),
    ):
        fp.addRow(label, w)
    left.addWidget(grupo_pt)
    laminas = {
        "operation": operation,
        "leaves": leaves,
        "proteccion": pt_tipo,
        "proteccion_apertura": pt_apertura,
    }
    frame_box = QGroupBox("Cerco y remate", dlg)
    ff = QFormLayout(frame_box)
    for label, w in (
        ("Ajuste del cerco:", face),
        ("Cara desde la que se mide:", setback_from),
        ("Retranqueo desde esa cara:", setback),
        ("Ancho de jamba:", frame_w),
        ("Profundidad (0 = automática):", frame_d),
        ("Ancho de tapajuntas:", tapajuntas_ancho),
        ("Espesor de tapajuntas:", tapajuntas_espesor),
        ("Límite de espesor para dos caras (m):", tapajuntas_umbral),
        ("Caras de tapajuntas:", tapajuntas_caras),
        ("Remate inferior:", sill_kind),
    ):
        ff.addRow(label, w)
    regla_tapajuntas = QLabel(
        "Hasta el límite de espesor elegido, cerco de cara a cara y dos tapajuntas. "
        "Por encima, uno en la cara enrasada. Sin enrase, retire las molduras."
    )
    regla_tapajuntas.setWordWrap(True)
    ff.addRow(regla_tapajuntas)
    left.addWidget(frame_box)
    mats = QGroupBox("Materiales de las piezas", dlg)
    mf = QFormLayout(mats)

    mat_box = partial(
        _carpinteria_material,
        QComboBox=QComboBox,
        record=record,
        OP=OP,
        d=d,
    )
    m_frame, m_leaf = mat_box("frame_material", "frame"), mat_box("leaf_material", "leaf")
    m_glass, m_sill = mat_box("glass_material", "glass"), mat_box("sill_material", "sill")
    m_manilla = mat_box("handle_material", "handle")
    for label, w in (
        ("Marco:", m_frame),
        ("Hojas:", m_leaf),
        ("Vidrio:", m_glass),
        ("Alféizar:", m_sill),
        ("Manilla:", m_manilla),
    ):
        mf.addRow(label, w)
    left.addWidget(mats)
    # En creación no existen controles de posición; los colaboradores reciben esa ausencia.
    place = None
    offset = None
    side = None
    if editing:
        place = QGroupBox("Posición en el muro", dlg)
        pf = QFormLayout(place)
        offset = _spin(d.get("offset", 0.0))
        side = _choice(
            [("Hacia la cara izquierda del muro", 1), ("Hacia la cara derecha del muro", -1)],
            d.get("side", 1),
        )
        pf.addRow("Distancia desde el inicio:", offset)
        pf.addRow("Abre:", side)
        pf.addRow("Bisagra:", hinge)
        left.addWidget(place)
    ident = QGroupBox("Identificación BIM", dlg)
    g = QFormLayout(ident)
    name = QLineEdit(str(record.get("name") or ""))
    type_name = QLineEdit(str(record.get("type_name") or ""))
    mark = QLineEdit(str(record.get("mark") or ""))
    g.addRow("Marca de memoria:", mark)
    material = QLineEdit(str(record.get("material") or ""))
    material.setPlaceholderText("material principal (opcional)")
    ifc = QLineEdit("")
    ifc.setReadOnly(True)
    for label, w in (
        ("Nombre:", name),
        ("Tipo:", type_name),
        ("Material:", material),
        ("Clase IFC:", ifc),
    ):
        g.addRow(label, w)
    nivel = QLineEdit(_nivel_carpinteria(ctx, record))
    # El nivel procede del muro y de la cota del hueco; mostrarlo no crea otro dato editable.
    nivel.setReadOnly(True)
    g.addRow("Nivel:", nivel)
    _ocultar_identificacion_bim(g, (name, material, ifc))
    left.addWidget(ident)
    left.addStretch()
    zona.setMinimumWidth(columna.sizeHint().width() + 24)
    right = QVBoxLayout()
    status = QLabel("")
    status.setWordWrap(True)
    rightw = QWidget()
    rightw.setLayout(right)
    layout.addLayout(body)
    layout.addWidget(buttons)

    from .perfiles import TERMICO, incluye, perfil_activo
    from .he_huecos import validar as validar_he

    panel_he = None
    if incluye(perfil_activo(), TERMICO):
        from .he_fichas import construir

        panel_he = construir(ctx, d)

    ultima = {"proteccion": valores_pt["proteccion"]}

    def show(widget, on, form=f):
        return _carpinteria_mostrar(
            widget,
            on,
            form,
        )

    fill_operations = partial(
        _carpinteria_llenar_aperturas,
        typ=typ,
        operation=operation,
        d=d,
        OP=OP,
    )

    def evaluar(v):
        return _carpinteria_evaluar(
            v,
            OP=OP,
            _sample_spec=_sample_spec,
            PT=PT,
        )

    problems = partial(
        _carpinteria_problemas,
        evaluar=evaluar,
    )

    def invalidar(mensaje):
        return _carpinteria_invalidar(
            mensaje,
            status=status,
            panel_he=panel_he,
            buttons=buttons,
            preview=preview,
        )

    def refresh(*_):
        return _carpinteria_actualizar(
            *_,
            typ=typ,
            regla_tapajuntas=regla_tapajuntas,
            tapajuntas_ancho=tapajuntas_ancho,
            facet=facet,
            curve_mode=curve_mode,
            show=show,
            operation=operation,
            editing=editing,
            hinge=hinge,
            leaves=leaves,
            principal=principal,
            angulo_apertura=angulo_apertura,
            altura_manilla=altura_manilla,
            hojas_manillas=hojas_manillas,
            cantidad_manillas=cantidad_manillas,
            m_manilla=m_manilla,
            mf=mf,
            preset=preset,
            leaf=leaf,
            leaf2=leaf2,
            width=width,
            hole=hole,
            sill_kind=sill_kind,
            ff=ff,
            frame_w=frame_w,
            frame_d=frame_d,
            face=face,
            setback=setback,
            setback_from=setback_from,
            frame_box=frame_box,
            mats=mats,
            grupo_fijos=grupo_fijos,
            grupo_sf=grupo_sf,
            grupo_db=grupo_db,
            db=db,
            sf=sf,
            m_glass=m_glass,
            fijos=fijos,
            m_sill=m_sill,
            ifc=ifc,
            OP=OP,
            pt_tipo=pt_tipo,
            caja_dibujos=caja_dibujos,
            caja_protecciones=caja_protecciones,
            grupo_pt=grupo_pt,
            pt_apertura=pt_apertura,
            pt_hojas=pt_hojas,
            pt_estado=pt_estado,
            fp=fp,
            pt_bajada=pt_bajada,
            pt_cajon=pt_cajon,
            pt_alto=pt_alto,
            pt_material=pt_material,
            laminas=laminas,
            mostrar_aperturas=mostrar_aperturas,
            LA=LA,
            mostrar_protecciones=mostrar_protecciones,
            panel_he=panel_he,
            ultima=ultima,
            PT=PT,
            read=read,
            invalidar=invalidar,
            evaluar=evaluar,
            _sample_spec=_sample_spec,
            status=status,
            record=record,
            buttons=buttons,
            preview=preview,
        )

    _sample_spec = partial(
        _carpinteria_especificacion_muestra,
        record=record,
    )

    on_preset = partial(
        _carpinteria_aplicar_medida,
        preset=preset,
        leaf=leaf,
    )

    read = partial(
        _carpinteria_leer,
        typ=typ,
        operation=operation,
        height=height,
        curve_mode=curve_mode,
        width_reference=width_reference,
        facet=facet,
        sill=sill,
        face=face,
        setback=setback,
        setback_from=setback_from,
        frame_w=frame_w,
        frame_d=frame_d,
        name=name,
        mark=mark,
        type_name=type_name,
        material=material,
        leaves=leaves,
        principal=principal,
        altura_manilla=altura_manilla,
        angulo_apertura=angulo_apertura,
        hojas_manillas=hojas_manillas,
        cantidad_manillas=cantidad_manillas,
        m_manilla=m_manilla,
        leaf=leaf,
        leaf2=leaf2,
        width=width,
        sill_kind=sill_kind,
        m_frame=m_frame,
        m_leaf=m_leaf,
        m_glass=m_glass,
        m_sill=m_sill,
        tapajuntas_umbral=tapajuntas_umbral,
        tapajuntas_ancho=tapajuntas_ancho,
        tapajuntas_espesor=tapajuntas_espesor,
        tapajuntas_caras=tapajuntas_caras,
        fijos=fijos,
        leer_sombras=leer_sombras,
        leer_doble=leer_doble,
        hinge=hinge,
        place=place,
        offset=offset,
        side=side,
        panel_he=panel_he,
        validar_he=validar_he,
        d=d,
        pt_tipo=pt_tipo,
        pt_apertura=pt_apertura,
        pt_hojas=pt_hojas,
        pt_bajada=pt_bajada,
        pt_estado=pt_estado,
        pt_cajon=pt_cajon,
        pt_alto=pt_alto,
        pt_material=pt_material,
        PT=PT,
        valores_pt=valores_pt,
    )

    preview = carpentry_preview(read, float(record.get("_wall_thickness") or 0.25))
    preview.setMinimumSize(320, 280)
    if panel_he is None:
        right.addWidget(preview, 1)
    else:
        from PySide6.QtWidgets import QTabWidget

        pestanas = QTabWidget()
        pestanas.addTab(preview, "Vista previa")
        desplazamiento = QScrollArea()
        desplazamiento.setWidgetResizable(True)
        desplazamiento.setWidget(panel_he[0])
        pestanas.addTab(desplazamiento, "DB-HE 1")
        right.addWidget(pestanas, 1)
        for control in panel_he[4].values():
            if isinstance(control, QComboBox):
                control.currentIndexChanged.connect(refresh)
            elif isinstance(control, QLineEdit):
                control.textChanged.connect(refresh)
    right.addWidget(status)
    body.addWidget(rightw, 2)
    fill_operations()
    last = {"kind": d["type"]}
    material_pt = {"clase": valores_pt["proteccion"]}

    proteccion_cambia = partial(
        _carpinteria_proteccion_cambia,
        material_pt=material_pt,
        pt_tipo=pt_tipo,
        pt_material=pt_material,
        PT=PT,
        refresh=refresh,
    )
    pt_tipo.currentIndexChanged.connect(proteccion_cambia)
    for w in (pt_apertura, pt_estado, pt_cajon):
        w.currentIndexChanged.connect(refresh)
    for w in (pt_hojas, pt_bajada, pt_alto):
        w.valueChanged.connect(refresh)
    pt_material.currentTextChanged.connect(refresh)
    armario = {"elegido": False}

    kind_changed = partial(
        _carpinteria_cambiar_clase,
        last=last,
        typ=typ,
        armario=armario,
        dlg=dlg,
        editing=editing,
        ctx=ctx,
        OP=OP,
        width=width,
        height=height,
        sill=sill,
        m_frame=m_frame,
        m_leaf=m_leaf,
        m_glass=m_glass,
        m_sill=m_sill,
        fill_operations=fill_operations,
        refresh=refresh,
    )
    typ.currentIndexChanged.connect(kind_changed)
    for w in (
        leaves,
        leaf,
        leaf2,
        frame_w,
        frame_d,
        width,
        height,
        sill,
        setback,
        altura_manilla,
        angulo_apertura,
        cantidad_manillas,
        tapajuntas_ancho,
        tapajuntas_espesor,
        tapajuntas_umbral,
        *fijos.values(),
        sf["aleta_inicio"],
        sf["aleta_final"],
    ):
        w.valueChanged.connect(refresh)
    sf["lamas"].currentIndexChanged.connect(refresh)
    sf["toldo"].toggled.connect(refresh)
    db["doble"].toggled.connect(refresh)
    ref_state = {"curve_mode": d["curve_mode"], "width_reference": d["width_reference"]}
    reference_changed = partial(
        _carpinteria_cambiar_referencia,
        record=record,
        curve_mode=curve_mode,
        width_reference=width_reference,
        width=width,
        typ=typ,
        ref_state=ref_state,
        OP=OP,
        leaf=leaf,
        leaves=leaves,
        leaf2=leaf2,
        frame_w=frame_w,
        fijos=fijos,
        place=place,
        side=side,
        d=d,
    )
    curve_mode.currentIndexChanged.connect(reference_changed)
    width_reference.currentIndexChanged.connect(reference_changed)
    for w in (
        operation,
        hinge,
        principal,
        face,
        sill_kind,
        setback_from,
        curve_mode,
        width_reference,
        tapajuntas_caras,
    ):
        w.currentIndexChanged.connect(refresh)
    facet.valueChanged.connect(refresh)
    m_manilla.currentTextChanged.connect(refresh)
    hojas_manillas.currentIndexChanged.connect(refresh)
    preset.currentIndexChanged.connect(on_preset)
    refresh()
    catalog_choice = QComboBox()
    catalog_choice.addItem("Parámetros actuales", None)
    try:
        from .parameters_arq import load_defaults
        from .compat import require_document

        for item in load_defaults(require_document(ctx))["opening_types"]:
            if not item.get("cabinet"):
                catalog_choice.addItem(item["name"], item)
    except (RuntimeError, ValueError, AttributeError) as error:
        from .incidencias_ejecucion import registrar

        registrar("carpinteria.catalogo_disponible", error)
    f.insertRow(0, "Tipo del dibujo:", catalog_choice)
    select_catalog = partial(
        _carpinteria_elegir_tipo,
        catalog_choice=catalog_choice,
        OP=OP,
        typ=typ,
        height=height,
        sill=sill,
        leaves=leaves,
        leaf=leaf,
        leaf2=leaf2,
        width=width,
        frame_w=frame_w,
        frame_d=frame_d,
        setback=setback,
        altura_manilla=altura_manilla,
        angulo_apertura=angulo_apertura,
        cantidad_manillas=cantidad_manillas,
        tapajuntas_ancho=tapajuntas_ancho,
        tapajuntas_espesor=tapajuntas_espesor,
        tapajuntas_umbral=tapajuntas_umbral,
        operation=operation,
        principal=principal,
        hojas_manillas=hojas_manillas,
        face=face,
        sill_kind=sill_kind,
        setback_from=setback_from,
        curve_mode=curve_mode,
        width_reference=width_reference,
        tapajuntas_caras=tapajuntas_caras,
        m_frame=m_frame,
        m_leaf=m_leaf,
        m_glass=m_glass,
        m_sill=m_sill,
        m_manilla=m_manilla,
        pt_material=pt_material,
        pt_tipo=pt_tipo,
        pt_apertura=pt_apertura,
        pt_cajon=pt_cajon,
        fijos=fijos,
        poner_sombras=poner_sombras,
        poner_doble=poner_doble,
        pt_hojas=pt_hojas,
        pt_alto=pt_alto,
        panel_he=panel_he,
        d=d,
        validar_he=validar_he,
        type_name=type_name,
        material=material,
        refresh=refresh,
    )
    catalog_choice.currentIndexChanged.connect(select_catalog)
    dlg._arq = dict(
        **fijos,
        **sf,
        **db,
        dibujos=dibujos,
        dibujos_proteccion=dibujos_proteccion,
        proteccion=pt_tipo,
        proteccion_apertura=pt_apertura,
        proteccion_hojas=pt_hojas,
        proteccion_estado=pt_estado,
        proteccion_bajada=pt_bajada,
        proteccion_cajon=pt_cajon,
        proteccion_alto_cajon=pt_alto,
        proteccion_material=pt_material,
        tapajuntas_umbral=tapajuntas_umbral,
        tapajuntas_ancho=tapajuntas_ancho,
        tapajuntas_espesor=tapajuntas_espesor,
        tapajuntas_caras=tapajuntas_caras,
        catalog_choice=catalog_choice,
        typ=typ,
        operation=operation,
        hinge=hinge,
        main_leaf=principal,
        angle=angulo_apertura,
        handle_height=altura_manilla,
        handle_material=m_manilla,
        handles_mode=hojas_manillas,
        handles=cantidad_manillas,
        leaves=leaves,
        preset=preset,
        leaf=leaf,
        leaf2=leaf2,
        width=width,
        height=height,
        sill=sill,
        face=face,
        sill_kind=sill_kind,
        name=name,
        mark=mark,
        clear=status,
        status=status,
        ifc=ifc,
        preview=preview,
        frame_width=frame_w,
        curve_mode=curve_mode,
        width_reference=width_reference,
        facet_sagitta=facet,
        frame_material=m_frame,
        leaf_material=m_leaf,
        glass_material=m_glass,
        sill_material=m_sill,
        setback=setback,
        setback_from=setback_from,
        problems=problems,
    )
    if panel_he is not None:
        dlg._arq["he_hueco"] = panel_he[4]
    aceptar = partial(
        _carpinteria_aceptar,
        problems=problems,
        read=read,
        invalidar=invalidar,
        dlg=dlg,
    )

    buttons.accepted.disconnect(dlg.accept)
    buttons.accepted.connect(aceptar)
    pantalla = dlg.screen().availableGeometry() if dlg.screen() is not None else None
    dlg.resize(1040, min(920, pantalla.height() - 60) if pantalla is not None else 900)

    leer = partial(
        _carpinteria_resultado,
        armario=armario,
        read=read,
    )
    return dlg, leer


def carpentry_properties(ctx, record, *, editing=False):
    """The carpentry sheet; the values, or None on Cancel."""
    QDialog = _widgets()[0]
    dlg, read = carpentry_form(ctx, record, editing=editing)
    return read() if dlg.exec() == QDialog.Accepted else None


# --- spaces -----------------------------------------------------------------------

# usual uses of a room; the list is a help, any text is accepted. Baño,
# aseo, vestíbulo, pasillo and distribuidor need 2,20 m of free height to
# count as habitable (Decreto 10/2019, art. 2.4), the rest 2,50 m.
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


# --- MUROPARALELO ------------------------------------------------------------

#: Número máximo de muros paralelos que crea una sola designación.
MAX_PARALELOS = 50


def validar_muros_paralelos(valores):
    """Valores de la ficha de muros paralelos comprobados (sin Qt: también -ORDEN).

    ``distancia`` ≥ 0 m entre la línea base y el primer muro (y entre muros
    consecutivos, de cara a cara); ``numero`` de muros (1 a MAX_PARALELOS);
    ``thickness``, ``height`` positivos y ``base`` finita, en metros."""
    import math

    out = dict(valores)
    for clave in ("distancia", "thickness", "height", "base"):
        out[clave] = float(out[clave])
        if not math.isfinite(out[clave]):
            raise ValueError("Valor no finito: " + clave)
    if out["distancia"] < 0:
        raise ValueError("La distancia no puede ser negativa")
    if out["thickness"] <= 0 or out["height"] <= 0:
        raise ValueError("Espesor y altura deben ser positivos")
    out["numero"] = int(out.get("numero", 1))
    if not 1 <= out["numero"] <= MAX_PARALELOS:
        raise ValueError(f"Número de muros entre 1 y {MAX_PARALELOS}")
    return out


def parallel_walls_form(ctx, valores, types=None):
    """(diálogo, leer) de la ficha «Muros paralelos» de MUROPARALELO.

    Fija antes de designar la línea base: tipo de muro del catálogo (o
    genérico con su espesor), distancia a la línea base, número de muros
    (cada uno a la misma distancia de la cara exterior del anterior), altura
    y cota base. ``leer()`` devuelve los valores validados."""
    QDialog, _, _, QFormLayout, QGroupBox, _, QComboBox, _, QLabel = _widgets()
    from PySide6.QtWidgets import QSpinBox
    from .parameters_arq import normalise_type, sort_types, _num

    tipos = [normalise_type(t) for t in _types_of(ctx, types)]
    dlg, layout, buttons = _dialog(
        ctx,
        "ARQBIM-CTEX — Muros paralelos",
        "Defina los muros antes de designar la línea base (cara de muro, eje, línea o arco). "
        "Con varios muros, cada uno se coloca a la distancia indicada de la cara del anterior. "
        "Todas las medidas en metros.",
    )
    grupo_tipo = QGroupBox("Tipo de muro", dlg)
    ftipo = QFormLayout(grupo_tipo)
    tipo = QComboBox()
    tipo.addItem("Genérico (espesor libre)", None)
    for t in sort_types(tipos):
        tipo.addItem(f"{_num(t['thickness'])} m — {t['name']}", t["name"])
    pos = tipo.findData(valores.get("type_name")) if valores.get("type_name") else -1
    tipo.setCurrentIndex(pos if pos >= 0 else 0)
    espesor = _spin(valores.get("thickness", 0.15), positive=True)
    ftipo.addRow("Tipo:", tipo)
    ftipo.addRow("Espesor:", espesor)
    layout.addWidget(grupo_tipo)
    grupo = QGroupBox("Distribución", dlg)
    form = QFormLayout(grupo)
    distancia = _spin(valores.get("distancia", 1.0))
    distancia.setMinimum(0.0)
    numero = QSpinBox()
    numero.setRange(1, MAX_PARALELOS)
    numero.setValue(int(valores.get("numero", 1)))
    altura = _spin(valores.get("height", 3.0), positive=True)
    cota = _spin(valores.get("base", 0.0))
    resumen = QLabel("")
    for etiqueta, control in (
        ("Distancia a la línea base:", distancia),
        ("Número de muros:", numero),
        ("Altura:", altura),
        ("Cota base:", cota),
        ("", resumen),
    ):
        form.addRow(etiqueta, control)
    layout.addWidget(grupo)
    layout.addWidget(buttons)

    def por_nombre(nombre):
        return next((t for t in tipos if t["name"] == nombre), None)

    def actualizar(*_):
        t = por_nombre(tipo.currentData())
        espesor.setEnabled(t is None)
        if t is not None:
            espesor.setValue(float(t["thickness"]))
        n = numero.value()
        ancho = n * espesor.value() + n * distancia.value()
        resumen.setText(f"{n} muro(s); franja total desde la línea base: {_num(ancho)} m")

    for senal in (
        tipo.currentIndexChanged,
        numero.valueChanged,
        distancia.valueChanged,
        espesor.valueChanged,
    ):
        senal.connect(actualizar)
    actualizar()

    def leer():
        return validar_muros_paralelos(
            {
                "type_name": tipo.currentData(),
                "tipo": por_nombre(tipo.currentData()),
                "thickness": espesor.value(),
                "distancia": distancia.value(),
                "numero": numero.value(),
                "height": altura.value(),
                "base": cota.value(),
            }
        )

    dlg._arq = {
        "tipo": tipo,
        "thickness": espesor,
        "distancia": distancia,
        "numero": numero,
        "height": altura,
        "base": cota,
        "resumen": resumen,
    }
    return dlg, leer


def parallel_walls_dialog(ctx, valores, types=None):
    """Valores validados de la ficha de muros paralelos, o None si se cancela."""
    QDialog = _widgets()[0]
    dlg, leer = parallel_walls_form(ctx, valores, types)
    if dlg.exec() != QDialog.Accepted:
        return None
    return leer()


# --- PROYECTOARQ: datos de partida ------------------------------------------


def proyecto_form(ctx, valores):
    """(diálogo, leer) del asistente PROYECTOARQ: emplazamiento y zona climática
    (Anejo B del DB-HE o fijada a mano), norte y usos del edificio.

    ``leer()`` devuelve el PARAMETROSARQ completo con los datos aplicados
    (``datos_partida.aplicar``), ya validado."""
    QDialog, _, _, QFormLayout, QGroupBox, _, QComboBox, QLineEdit, QLabel = _widgets()
    from PySide6.QtWidgets import QCheckBox
    from . import datos_partida as DP
    from . import zonas_climaticas as Z
    from .higrotermia import ZONAS

    general = valores["general"]
    sitio = DP.emplazamiento(general)
    dlg, layout, buttons = _dialog(
        ctx,
        "ARQBIM-CTEX — Datos de partida del proyecto (PROYECTOARQ)",
        "Emplazamiento, zona climática, norte y usos: los datos de los que dependen las "
        "comprobaciones del CTE. Se guardan en el dibujo con un solo Deshacer.",
    )
    g1 = QGroupBox("Emplazamiento y zona climática", dlg)
    f1 = QFormLayout(g1)
    provincia = QComboBox()
    provincia.addItem("— Elija la provincia —", "")
    for nombre in Z.provincias():
        provincia.addItem(nombre, nombre)
    provincia.setCurrentIndex(max(0, provincia.findData(sitio["provincia"])))
    # Lista del apéndice B del DB-HS 6 para la provincia; se puede escribir otro.
    from . import radon_hs6

    municipio = QComboBox()
    municipio.setEditable(True)
    municipio.setInsertPolicy(QComboBox.NoInsert)
    municipio.setToolTip(
        "La lista trae los municipios con exigencia de radón (DB-HS 6, apéndice B). Si el suyo no está, "
        "escríbalo y confírmelo en DATOSCTE."
    )
    radon = QLabel("")
    radon.setWordWrap(True)

    def cargar_municipios(*_):
        texto = municipio.currentText()
        municipio.blockSignals(True)
        municipio.clear()
        propia = provincia.currentData() or ""
        # Con documento reconocido por municipios, todos los municipios; si no, los del radón.
        municipio.addItems(Z.municipios(propia) or [n for n, _z in radon_hs6.municipios(propia)])
        municipio.setEditText(texto)
        municipio.blockSignals(False)

    municipio.setEditText(sitio["municipio"])
    cargar_municipios()
    provincia.currentIndexChanged.connect(cargar_municipios)
    altitud = _spin(sitio["altitud"] if sitio["altitud"] is not None else 0.0)
    altitud.setRange(-500.0, 4000.0)
    altitud.setDecimals(0)
    altitud.setSuffix(" m")
    altitud.setToolTip(
        "Altitud del emplazamiento sobre el nivel del mar (no la de la capital). "
        "En Extremadura decide el municipio (documento reconocido CTE-DR-052/16)."
    )
    resultado = QLabel("")
    resultado.setWordWrap(True)
    manual = QCheckBox("Fijar la zona a mano (documento reconocido de la comunidad autónoma)")
    manual.setChecked(sitio["origen_zona"] == "manual")
    zona = _choice([(z if z != "alfa" else "α", z) for z in ZONAS], general.get("zona_cte") or "C")
    verano = _choice(
        [("Sin fijar", None)] + [(str(n), n) for n in range(1, 5)], general.get("severidad_verano")
    )
    for etiqueta, control in (
        ("Provincia:", provincia),
        ("Municipio:", municipio),
        ("Radón (DB-HS 6):", radon),
        ("Altitud:", altitud),
        ("Zona:", resultado),
        ("", manual),
        ("Zona de invierno:", zona),
        ("Severidad de verano:", verano),
    ):
        f1.addRow(etiqueta, control)
    layout.addWidget(g1)
    g2 = QGroupBox("Orientación", dlg)
    f2 = QFormLayout(g2)
    norte = _spin(general.get("norte", 0.0))
    norte.setRange(-360.0, 360.0)
    norte.setSuffix(" °")
    norte.setToolTip(
        "Norte geográfico en grados, en sentido horario desde el eje +Y del dibujo "
        "(0 = norte arriba). Decide la orientación de cada fachada."
    )
    f2.addRow("Norte:", norte)
    layout.addWidget(g2)
    leer_usos, controles_usos = _grupos_usos(dlg, layout, valores.get("usos"))
    pendientes = QLabel("")
    pendientes.setWordWrap(True)
    layout.addWidget(pendientes)
    layout.addWidget(buttons)

    def actualizar(*_):
        a_mano = manual.isChecked()
        radon.setText(DP.radon_texto(provincia.currentData() or "", municipio.currentText()))
        zona.setEnabled(a_mano)
        verano.setEnabled(a_mano)
        nombre, valor = (
            Z.municipal(provincia.currentData(), municipio.currentText())
            if provincia.currentData() and municipio.currentText().strip()
            else (None, None)
        )
        if nombre:
            from .zonas_municipios import FUENTE

            resultado.setText(
                f"{valor}  ({FUENTE}: {nombre}; prevalece sobre la tabla)"
                + ("  — no se usa: zona fijada a mano" if a_mano else "")
            )
        elif valor is not None:
            resultado.setText(
                "Municipio no reconocido en el documento de la comunidad"
                + ("; ¿" + " o ".join(valor) + "?" if valor else "")
            )
        elif provincia.currentData():
            calculada = Z.zona(provincia.currentData(), altitud.value())
            resultado.setText(
                f"{calculada}  ({Z.FUENTE})"
                + ("  — no se usa: zona fijada a mano" if a_mano else "")
            )
        else:
            resultado.setText("Elija la provincia para obtener la zona.")
        ok = a_mano or bool(provincia.currentData())
        buttons.button(_widgets()[1].Ok).setEnabled(ok)
        pendientes.setText("" if ok else "Falta la provincia (o fije la zona a mano).")

    for senal in (
        provincia.currentIndexChanged,
        municipio.editTextChanged,
        altitud.valueChanged,
        manual.toggled,
    ):
        senal.connect(actualizar)
    actualizar()

    def leer():
        a_mano = manual.isChecked()
        return DP.aplicar(
            valores,
            provincia=provincia.currentData() or "",
            municipio=municipio.currentText(),
            altitud=altitud.value() if provincia.currentData() else None,
            zona_manual=zona.currentData() if a_mano else None,
            severidad_manual=verano.currentData() if a_mano else None,
            norte=norte.value(),
            usos=leer_usos(),
        )

    dlg._arq = {
        "provincia": provincia,
        "municipio": municipio,
        "altitud": altitud,
        "resultado": resultado,
        "radon": radon,
        "manual": manual,
        "zona": zona,
        "verano": verano,
        "norte": norte,
        "pendientes": pendientes,
        **controles_usos,
    }
    return dlg, leer


def proyecto_dialog(ctx, valores):
    """PARAMETROSARQ con los datos de partida aplicados, o None si se cancela."""
    QDialog = _widgets()[0]
    dlg, leer = proyecto_form(ctx, valores)
    while dlg.exec() == QDialog.Accepted:
        try:
            return leer()
        except ValueError as error:
            from PySide6.QtWidgets import QMessageBox

            QMessageBox.warning(dlg, "PROYECTOARQ", str(error))
    return None
