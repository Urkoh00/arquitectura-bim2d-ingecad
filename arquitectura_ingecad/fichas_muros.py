# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fichas muros; reutiliza los mismos valores y validaciones de las órdenes.
from __future__ import annotations

from .fichas_controles import (selector as _choice, crear_dialogo as _dialog, tabla_capas as _layers_table, ocultar_identificacion_bim as _ocultar_identificacion_bim, padre_dialogo as _parent, leer_capas as _read_layers, campo_longitud as _spin, tipos_de_contexto as _types_of, controles_qt as _widgets)
from .validacion_muros import (MAX_PARALELOS, validar_muros_paralelos)


def wall_form(ctx, record=None, types=None):
    """(dialog, read) of the wall sheet. The «Tipo de muro» list holds the
    drawing's catalogue: a type sets the thickness, the material and the
    layers (shown below); «Genérico» leaves them free."""
    QDialog, _, _, QFormLayout, QGroupBox, _, QComboBox, QLineEdit, QLabel = _widgets()
    from .parameters_arq import sort_types, normalise_type, texto_numero as _num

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
    from .parameters_arq import normalise_type, sort_types, texto_numero as _num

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


def parallel_walls_form(ctx, valores, types=None):
    """(diálogo, leer) de la ficha «Muros paralelos» de MUROPARALELO.

    Fija antes de designar la línea base: tipo de muro del catálogo (o
    genérico con su espesor), distancia a la línea base, número de muros
    (cada uno a la misma distancia de la cara exterior del anterior), altura
    y cota base. ``leer()`` devuelve los valores validados."""
    QDialog, _, _, QFormLayout, QGroupBox, _, QComboBox, _, QLabel = _widgets()
    from PySide6.QtWidgets import QSpinBox
    from .parameters_arq import normalise_type, sort_types, texto_numero as _num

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

selector = _choice

crear_dialogo = _dialog

tabla_capas = _layers_table

ocultar_identificacion_bim = _ocultar_identificacion_bim

padre_dialogo = _parent

leer_capas = _read_layers

campo_longitud = _spin

tipos_de_contexto = _types_of

controles_qt = _widgets
