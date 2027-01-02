# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fichas carpinteria lectura; reutiliza los mismos valores y validaciones de las órdenes.
from __future__ import annotations
from .contextos_carpinteria import (
    ContextoActualizarCarpinteria,
    ContextoCambiarClaseCarpinteria,
    ContextoCambiarReferenciaCarpinteria,
    ContextoElegirTipoCarpinteria,
    ContextoLeerCarpinteria,
)
from .controles import seleccionar_dato

from .fichas_carpinteria_vista import (
    CARPENTRY_MATERIALS,
    PREVIEW_PARTS,
    papeles_carpinteria as _papeles_carpinteria,
)
from .fichas_controles import ARMARIO


def elegir_carpinteria(valores, *, laminas, leaves):
    """Elegir carpinteria; comparte la implementación usada por las órdenes."""
    for clave, valor in valores.items():
        control = laminas[clave]
        if control is leaves:
            control.setValue(valor)
        else:
            seleccionar_dato(control, valor)


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_elegir = elegir_carpinteria


def leer_doble_carpinteria(activa, *, db):
    """Leer doble carpinteria; comparte la implementación usada por las órdenes."""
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


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_leer_doble = leer_doble_carpinteria


def poner_doble_carpinteria(valores, *, db, OP):
    """Poner doble carpinteria; comparte la implementación usada por las órdenes."""
    db["doble"].setChecked(bool(valores.get("doble")))
    seleccionar_dato(db["doble_operation"], valores.get("doble_operation", "SLIDING"))
    db["doble_leaves"].setValue(int(valores.get("doble_leaves") or 2))
    for clave in ("doble_frame_width", "doble_frame_depth", "doble_uh", "doble_rs"):
        db[clave].setValue(float(valores.get(clave) or OP.DB.DEFECTOS[clave] or 0.0))
    for clave in ("doble_material", "doble_glass_material"):
        db[clave].setText(str(valores.get(clave) or OP.DB.DEFECTOS[clave]))


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_poner_doble = poner_doble_carpinteria


def leer_sombras_carpinteria(activas, *, sf, QLineEdit):
    """Leer sombras carpinteria; comparte la implementación usada por las órdenes."""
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


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_leer_sombras = leer_sombras_carpinteria


def poner_sombras_carpinteria(valores, *, sf, QLineEdit):
    """Poner sombras carpinteria; comparte la implementación usada por las órdenes."""
    for clave, control in sf.items():
        if clave not in valores:
            continue
        if clave == "lamas":
            seleccionar_dato(control, valores[clave])
        elif clave == "toldo":
            control.setChecked(bool(valores[clave]))
        elif isinstance(control, QLineEdit):
            control.setText(str(valores[clave]))
        else:
            control.setValue(float(valores[clave]))


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_poner_sombras = poner_sombras_carpinteria


def material_carpinteria(key, role, *, QComboBox, record, OP, d):
    """Material carpinteria; comparte la implementación usada por las órdenes."""
    box = QComboBox()
    box.setEditable(True)
    box.addItems(CARPENTRY_MATERIALS)
    box.setCurrentText(str(record.get(key) or OP.part_material(d, role)))
    return box


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_material = material_carpinteria


def mostrar_carpinteria(widget, on, form):
    """Mostrar carpinteria; comparte la implementación usada por las órdenes."""
    widget.setVisible(on)
    lab = form.labelForField(widget)
    if lab is not None:
        lab.setVisible(on)


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_mostrar = mostrar_carpinteria


def llenar_aperturas_carpinteria(*, typ, operation, d, OP):
    """Llenar aperturas carpinteria; comparte la implementación usada por las órdenes."""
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


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_llenar_aperturas = llenar_aperturas_carpinteria


def evaluar_carpinteria(v, *, OP, _sample_spec, PT):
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


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_evaluar = evaluar_carpinteria


def problemas_carpinteria(v, *, evaluar):
    """Problemas carpinteria; comparte la implementación usada por las órdenes."""
    return evaluar(v)[0]


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_problemas = problemas_carpinteria


def invalidar_carpinteria(mensaje, *, status, panel_he, buttons, preview):
    """Invalidar carpinteria; comparte la implementación usada por las órdenes."""
    status.setText(mensaje)
    if panel_he is not None:
        panel_he[4]["resultado"].setText("PENDIENTE · " + mensaje)
    buttons.button(buttons.StandardButton.Ok).setEnabled(False)
    preview.update()


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_invalidar = invalidar_carpinteria


def actualizar_carpinteria(*_, campos_formulario: ContextoActualizarCarpinteria):
    """Actualizar carpinteria; comparte la implementación usada por las órdenes."""
    kind = campos_formulario.typ.currentData()
    door, window = kind == "door", kind == "window"
    campos_formulario.regla_tapajuntas.setVisible(
        kind != "gap" and campos_formulario.tapajuntas_ancho.value() > 0
    )
    # En una geometría plana este dato se conserva, pero no interviene.
    campos_formulario.facet.setEnabled(campos_formulario.curve_mode.currentData() == "curva")
    campos_formulario.show(campos_formulario.operation, kind != "gap")
    if not campos_formulario.editing:
        campos_formulario.show(
            campos_formulario.hinge,
            window and campos_formulario.operation.currentData() == "TILTANDTURN",
        )
    campos_formulario.show(campos_formulario.leaves, kind != "gap")
    campos_formulario.principal.setEnabled(kind != "gap" and campos_formulario.leaves.value() == 2)
    con_manilla = kind != "gap" and campos_formulario.operation.currentData() != "FIXED"
    campos_formulario.show(
        campos_formulario.angulo_apertura,
        con_manilla
        and campos_formulario.operation.currentData() in ("SWINGING", "SIDEHUNG", "TILTANDTURN"),
    )
    campos_formulario.show(campos_formulario.altura_manilla, con_manilla)
    campos_formulario.show(
        campos_formulario.hojas_manillas,
        door
        and campos_formulario.operation.currentData() == "SWINGING"
        and campos_formulario.leaves.value() == 2,
    )
    campos_formulario.show(
        campos_formulario.cantidad_manillas,
        window and campos_formulario.operation.currentData() not in ("FIXED", "SLIDING"),
    )
    campos_formulario.show(campos_formulario.m_manilla, con_manilla, campos_formulario.mf)
    campos_formulario.leaves.setMaximum(2 if door else 6)
    for w in (campos_formulario.preset, campos_formulario.leaf, campos_formulario.leaf2):
        campos_formulario.show(w, door)
    campos_formulario.show(campos_formulario.leaf2, door and campos_formulario.leaves.value() == 2)
    campos_formulario.show(
        campos_formulario.width, not door or campos_formulario.curve_mode.currentData() == "curva"
    )
    campos_formulario.show(campos_formulario.hole, door)
    campos_formulario.show(campos_formulario.sill_kind, window, campos_formulario.ff)
    for w in (campos_formulario.frame_w, campos_formulario.frame_d, campos_formulario.face):
        campos_formulario.show(w, kind != "gap", campos_formulario.ff)
    campos_formulario.show(
        campos_formulario.setback,
        kind != "gap" and campos_formulario.face.currentData() == "distancia",
        campos_formulario.ff,
    )
    campos_formulario.show(
        campos_formulario.setback_from,
        kind != "gap" and campos_formulario.face.currentData() == "distancia",
        campos_formulario.ff,
    )
    campos_formulario.frame_box.setVisible(kind != "gap")
    campos_formulario.mats.setVisible(kind != "gap")
    plana = kind != "gap" and campos_formulario.curve_mode.currentData() != "curva"
    campos_formulario.grupo_fijos.setVisible(plana)
    campos_formulario.grupo_sf.setVisible(plana)
    campos_formulario.grupo_db.setVisible(plana)
    for clave, control in campos_formulario.db.items():
        if clave != "doble":
            control.setEnabled(campos_formulario.db["doble"].isChecked())
    con_lamas = campos_formulario.sf["lamas"].currentData() != "ninguna"
    for clave in (
        "lamas_angulo",
        "lamas_ancho",
        "lamas_paso",
        "lamas_separacion",
        "lamas_material",
    ):
        campos_formulario.sf[clave].setEnabled(con_lamas)
    for clave in ("aletas_espesor", "aletas_material"):
        campos_formulario.sf[clave].setEnabled(
            bool(
                campos_formulario.sf["aleta_inicio"].value()
                or campos_formulario.sf["aleta_final"].value()
            )
        )
    for clave in ("toldo_salida", "toldo_angulo", "toldo_material"):
        campos_formulario.sf[clave].setEnabled(campos_formulario.sf["toldo"].isChecked())
    campos_formulario.show(
        campos_formulario.m_glass,
        window or plana and any(w.value() for w in campos_formulario.fijos.values()),
        campos_formulario.mf,
    )
    campos_formulario.show(
        campos_formulario.m_sill,
        window and campos_formulario.sill_kind.currentData() != "ventanal",
        campos_formulario.mf,
    )
    campos_formulario.ifc.setText(
        campos_formulario.OP.IFC[kind] if kind != "gap" else "IfcOpeningElement"
    )
    clase = campos_formulario.pt_tipo.currentData()
    contraventana, persiana = clase in ("contraventana", "mallorquina"), clase == "persiana"
    campos_formulario.caja_dibujos.setVisible(kind != "gap")
    campos_formulario.caja_protecciones.setVisible(kind != "gap")
    campos_formulario.grupo_pt.setVisible(kind != "gap")
    for w in (
        campos_formulario.pt_apertura,
        campos_formulario.pt_hojas,
        campos_formulario.pt_estado,
    ):
        campos_formulario.show(w, contraventana, campos_formulario.fp)
    for w in (campos_formulario.pt_bajada, campos_formulario.pt_cajon):
        campos_formulario.show(w, persiana, campos_formulario.fp)
    campos_formulario.show(
        campos_formulario.pt_alto,
        persiana and campos_formulario.pt_cajon.currentData() != "dintel",
        campos_formulario.fp,
    )
    campos_formulario.show(campos_formulario.pt_material, clase != "ninguna", campos_formulario.fp)
    campos_formulario.pt_hojas.setMaximum(
        2 if campos_formulario.pt_apertura.currentData() == "corredera" else 4
    )
    elegido = {
        clave: control.value() if control is campos_formulario.leaves else control.currentData()
        for clave, control in campos_formulario.laminas.items()
    }
    campos_formulario.mostrar_aperturas(kind, campos_formulario.LA.APERTURAS[kind], elegido)
    if kind != "gap":
        campos_formulario.mostrar_protecciones("window", campos_formulario.LA.PROTECCIONES, elegido)
    if campos_formulario.panel_he is not None:
        termica = campos_formulario.panel_he[4]["he_proteccion"]
        dibujada = kind != "gap" and clase != "ninguna"
        if (
            dibujada or campos_formulario.ultima["proteccion"] != "ninguna"
        ):  # al quitarla, se quita también su dato térmico
            bloqueada = termica.blockSignals(True)
            seleccionar_dato(termica, campos_formulario.PT.TERMICA.get(clase, "ninguna"))
            termica.blockSignals(bloqueada)
        termica.setEnabled(not dibujada)
    campos_formulario.ultima["proteccion"] = clase
    try:
        v = campos_formulario.read()
    except ValueError as exc:
        campos_formulario.invalidar(str(exc) + ".")
        return
    if door:
        campos_formulario.hole.setText(
            f"{v['width']:.3f} m de ancho (hojas, cerco y fijos)".replace(".", ",")
        )
    errores, pieces = campos_formulario.evaluar(v)
    notes = list(errores)
    if door and v.get("curve_mode") == "curva":
        notes.append(
            "Paso libre en carpintería curva: comprobación específica pendiente; no certifica accesibilidad."
        )
    elif door and not errores:
        notes.append(campos_formulario.OP.sua_text(v))
    if kind == "gap":
        notes.append("Hueco sin carpintería: en 3D, el vano abierto en el muro.")
    else:
        roles = _papeles_carpinteria(pieces)
        names = [nombre for papel, nombre in PREVIEW_PARTS if papel in roles]
        if names:
            notes.append("En 3D: " + ", ".join(names) + ".")
        if not errores and "trim" in roles:
            caras = campos_formulario.OP.caras_tapajuntas(
                campos_formulario._sample_spec(v), campos_formulario.OP.normalise(v)
            )
            notes.append("Tapajuntas construidos: " + ", ".join(caras) + ".")
    campos_formulario.status.setText("\n".join(n for n in notes if n))
    if campos_formulario.panel_he is not None:
        if errores:
            campos_formulario.panel_he[4]["resultado"].setText("PENDIENTE · " + "; ".join(errores))
        else:
            campos_formulario.panel_he[2]({**campos_formulario.record, **v})
    ok = (
        campos_formulario.buttons.button(campos_formulario.buttons.StandardButton.Ok)
        if hasattr(campos_formulario.buttons, "StandardButton")
        else None
    )
    if ok is not None:
        ok.setEnabled(not errores)
    campos_formulario.preview.update()


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_actualizar = actualizar_carpinteria


def especificacion_muestra_carpinteria(v, *, record):
    """Especificacion muestra carpinteria; comparte la implementación usada por las órdenes."""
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


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_especificacion_muestra = especificacion_muestra_carpinteria


def aplicar_medida_carpinteria(*_, preset, leaf):
    """Aplicar medida carpinteria; comparte la implementación usada por las órdenes."""
    val = preset.currentData()
    if val is not None:
        leaf.setValue(val)


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_aplicar_medida = aplicar_medida_carpinteria


def leer_carpinteria(*, campos_formulario: ContextoLeerCarpinteria):
    """Leer carpinteria; comparte la implementación usada por las órdenes."""
    from .linea_fichas import normalizar_carpinteria

    values = dict(
        type=campos_formulario.typ.currentData(),
        operation=campos_formulario.operation.currentData() or "",
        height=campos_formulario.height.value(),
        curve_mode=campos_formulario.curve_mode.currentData(),
        width_reference=campos_formulario.width_reference.currentData(),
        facet_sagitta=campos_formulario.facet.value(),
        sill=campos_formulario.sill.value(),
        face=campos_formulario.face.currentData(),
        setback=campos_formulario.setback.value(),
        setback_from=campos_formulario.setback_from.currentData(),
        frame_width=campos_formulario.frame_w.value(),
        frame_depth=campos_formulario.frame_d.value(),
        name=campos_formulario.name.text().strip(),
        mark=campos_formulario.mark.text().strip(),
        type_name=campos_formulario.type_name.text().strip(),
        material=campos_formulario.material.text().strip(),
        leaves=campos_formulario.leaves.value(),
        main_leaf=campos_formulario.principal.currentData(),
        handle_height=campos_formulario.altura_manilla.value(),
        angle=campos_formulario.angulo_apertura.value(),
        handles_mode=campos_formulario.hojas_manillas.currentData(),
        handles=campos_formulario.cantidad_manillas.value(),
        handle_material=campos_formulario.m_manilla.currentText().strip(),
        leaf=campos_formulario.leaf.value(),
        leaf2=campos_formulario.leaf2.value(),
        width=campos_formulario.width.value(),
        sill_kind=campos_formulario.sill_kind.currentData(),
        frame_material=campos_formulario.m_frame.currentText().strip(),
        leaf_material=campos_formulario.m_leaf.currentText().strip(),
        glass_material=campos_formulario.m_glass.currentText().strip(),
        sill_material=campos_formulario.m_sill.currentText().strip(),
    )
    values.update(
        tapajuntas_umbral=campos_formulario.tapajuntas_umbral.value(),
        tapajuntas_ancho=campos_formulario.tapajuntas_ancho.value(),
        tapajuntas_espesor=campos_formulario.tapajuntas_espesor.value(),
        tapajuntas_caras=campos_formulario.tapajuntas_caras.currentData(),
    )
    # El grupo se oculta en un vano y en una carpintería curva: ahí no hay fijos.
    con_fijos = values["type"] != "gap" and values["curve_mode"] != "curva"
    values.update(
        {
            clave: control.value() if con_fijos else 0.0
            for clave, control in campos_formulario.fijos.items()
        }
    )
    values.update(campos_formulario.leer_sombras(con_fijos))
    values.update(campos_formulario.leer_doble(con_fijos))
    if values["type"] == "window" and values["operation"] == "TILTANDTURN":
        values["hinge"] = campos_formulario.hinge.currentData()
    if campos_formulario.place is not None:
        values.update(
            offset=campos_formulario.offset.value(),
            side=campos_formulario.side.currentData(),
            hinge=campos_formulario.hinge.currentData(),
        )
    values.update(
        campos_formulario.panel_he[1]()
        if campos_formulario.panel_he is not None
        else campos_formulario.validar_he(campos_formulario.d)
    )
    clase = campos_formulario.pt_tipo.currentData()
    values["proteccion"] = clase if values["type"] != "gap" else "ninguna"
    if values["proteccion"] != "ninguna":
        values.update(
            proteccion_apertura=campos_formulario.pt_apertura.currentData(),
            proteccion_hojas=campos_formulario.pt_hojas.value(),
            proteccion_cierre=campos_formulario.pt_bajada.value() / 100
            if clase == "persiana"
            else campos_formulario.pt_estado.currentData(),
            proteccion_cajon=campos_formulario.pt_cajon.currentData(),
            proteccion_alto_cajon=campos_formulario.pt_alto.value(),
            proteccion_material=campos_formulario.pt_material.currentText().strip(),
        )
        values["he_proteccion"] = campos_formulario.PT.TERMICA[clase]
    elif (
        campos_formulario.valores_pt["proteccion"] != "ninguna"
        and campos_formulario.panel_he is None
    ):
        values["he_proteccion"] = "ninguna"
    return normalizar_carpinteria(values, validar=False)


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_leer = leer_carpinteria


def proteccion_cambia_carpinteria(*_, material_pt, pt_tipo, pt_material, PT, refresh):
    """Proteccion cambia carpinteria; comparte la implementación usada por las órdenes."""
    antes, ahora = material_pt["clase"], pt_tipo.currentData()
    if pt_material.currentText().strip() in ("", PT.MATERIALES.get(antes, "")):
        pt_material.setCurrentText(PT.MATERIALES.get(ahora, ""))
    material_pt["clase"] = ahora
    refresh()


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_proteccion_cambia = proteccion_cambia_carpinteria


def cambiar_clase_carpinteria(*_, campos_formulario: ContextoCambiarClaseCarpinteria):
    """Cambiar clase carpinteria; comparte la implementación usada por las órdenes."""
    old, new = campos_formulario.last["kind"], campos_formulario.typ.currentData()
    if new == ARMARIO:
        # Se cierra la ficha y la orden pasa a ARMARIOBIM, que tiene la suya.
        campos_formulario.armario["elegido"] = True
        campos_formulario.dlg.accept()
        return
    if not campos_formulario.editing and new == "window":
        from .parameters_arq import load_defaults
        from .compat import document_of

        # Al cambiar de familia se ofrecen los valores del dibujo, como en la variante textual.
        # La misma ficha también sirve como muestra independiente, sin dibujo activo.
        documento = document_of(campos_formulario.ctx)
        ventana = (
            campos_formulario.OP.DEFAULTS["window"]
            if documento is None
            else load_defaults(documento)["window"]
        )
        for clave, control in (
            ("width", campos_formulario.width),
            ("height", campos_formulario.height),
            ("sill", campos_formulario.sill),
        ):
            control.setValue(ventana[clave])
    for box, role in (
        (campos_formulario.m_frame, "frame"),
        (campos_formulario.m_leaf, "leaf"),
        (campos_formulario.m_glass, "glass"),
        (campos_formulario.m_sill, "sill"),
    ):
        if box.currentText().strip() in (
            "",
            campos_formulario.OP.MATERIALS.get(old, {}).get(role, ""),
        ):
            box.setCurrentText(campos_formulario.OP.MATERIALS.get(new, {}).get(role, ""))
    campos_formulario.last["kind"] = new
    campos_formulario.fill_operations()
    campos_formulario.refresh()


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_cambiar_clase = cambiar_clase_carpinteria


def cambiar_referencia_carpinteria(*_, campos_formulario: ContextoCambiarReferenciaCarpinteria):
    """Cambiar referencia carpinteria; comparte la implementación usada por las órdenes."""
    spec = campos_formulario.record.get("_wall_spec")
    now = {
        "curve_mode": campos_formulario.curve_mode.currentData(),
        "width_reference": campos_formulario.width_reference.currentData(),
    }
    if spec is not None:
        ancho_actual = campos_formulario.width.value()
        if (
            campos_formulario.typ.currentData() == "door"
            and campos_formulario.ref_state["curve_mode"] != "curva"
        ):
            # La puerta plana se mide por sus hojas y cerco; el ancho oculto
            # conserva el valor inicial aunque el usuario haya editado las hojas.
            ancho_actual = (
                campos_formulario.OP.door_width(
                    campos_formulario.leaf.value(),
                    campos_formulario.leaves.value(),
                    campos_formulario.leaf2.value(),
                    campos_formulario.frame_w.value(),
                )
                + campos_formulario.fijos["fijo_inicio"].value()
                + campos_formulario.fijos["fijo_final"].value()
            )
        # En edición manda la cara elegida ahora, no la guardada al abrir.
        cara_actual = (
            campos_formulario.side.currentData()
            if campos_formulario.place is not None
            else int(campos_formulario.d.get("side", 1))
        )
        ancho_eje = campos_formulario.OP.span_of(
            spec, ancho_actual, campos_formulario.ref_state, cara_actual
        )
        ancho_convertido = campos_formulario.OP.measure_of(spec, ancho_eje, now, cara_actual)
        bloqueado = campos_formulario.width.blockSignals(True)
        campos_formulario.width.setValue(ancho_convertido)
        campos_formulario.width.blockSignals(bloqueado)
    campos_formulario.ref_state.update(now)


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_cambiar_referencia = cambiar_referencia_carpinteria


def elegir_tipo_carpinteria(*_, campos_formulario: ContextoElegirTipoCarpinteria):
    """Elegir tipo carpinteria; comparte la implementación usada por las órdenes."""
    item = campos_formulario.catalog_choice.currentData()
    if not item:
        return
    valores = dict(item["values"])
    valores.update(campos_formulario.OP.parametros_tapajuntas(valores))
    valores["tapajuntas_caras"] = (
        "ninguna" if valores.get("tapajuntas_caras") == "ninguna" else "ambas"
    )
    seleccionar_dato(campos_formulario.typ, item["type"])
    medidas = (
        ("height", campos_formulario.height),
        ("sill", campos_formulario.sill),
        ("leaves", campos_formulario.leaves),
        ("leaf", campos_formulario.leaf),
        ("leaf2", campos_formulario.leaf2),
        ("width", campos_formulario.width),
        ("frame_width", campos_formulario.frame_w),
        ("frame_depth", campos_formulario.frame_d),
        ("setback", campos_formulario.setback),
        ("handle_height", campos_formulario.altura_manilla),
        ("angle", campos_formulario.angulo_apertura),
        ("handles", campos_formulario.cantidad_manillas),
        ("tapajuntas_ancho", campos_formulario.tapajuntas_ancho),
        ("tapajuntas_espesor", campos_formulario.tapajuntas_espesor),
        ("tapajuntas_umbral", campos_formulario.tapajuntas_umbral),
    )
    opciones = (
        ("operation", campos_formulario.operation),
        ("main_leaf", campos_formulario.principal),
        ("handles_mode", campos_formulario.hojas_manillas),
        ("face", campos_formulario.face),
        ("sill_kind", campos_formulario.sill_kind),
        ("setback_from", campos_formulario.setback_from),
        ("curve_mode", campos_formulario.curve_mode),
        ("width_reference", campos_formulario.width_reference),
        ("tapajuntas_caras", campos_formulario.tapajuntas_caras),
    )
    materiales = (
        ("frame_material", campos_formulario.m_frame),
        ("leaf_material", campos_formulario.m_leaf),
        ("glass_material", campos_formulario.m_glass),
        ("sill_material", campos_formulario.m_sill),
        ("handle_material", campos_formulario.m_manilla),
        ("proteccion_material", campos_formulario.pt_material),
    )
    opciones += (
        ("proteccion", campos_formulario.pt_tipo),
        ("proteccion_apertura", campos_formulario.pt_apertura),
        ("proteccion_cajon", campos_formulario.pt_cajon),
    )
    medidas += tuple(campos_formulario.fijos.items())
    campos_formulario.poner_sombras({**campos_formulario.OP.SF.DEFECTOS, **valores})
    campos_formulario.poner_doble({**campos_formulario.OP.DB.DEFECTOS, **valores})
    for clave in campos_formulario.fijos:
        valores.setdefault(clave, 0.0)
    medidas += (
        ("proteccion_hojas", campos_formulario.pt_hojas),
        ("proteccion_alto_cajon", campos_formulario.pt_alto),
    )
    valores.setdefault("proteccion", "ninguna")
    for clave, control in medidas:
        if clave in valores:
            control.setValue(valores[clave])
    for clave, control in opciones:
        if clave in valores:
            seleccionar_dato(control, valores[clave])
    for clave, control in materiales:
        if clave in valores:
            control.setCurrentText(valores[clave])
    if campos_formulario.panel_he is not None:
        campos_formulario.panel_he[3](valores)
    else:
        campos_formulario.d.update(campos_formulario.validar_he(valores))
    campos_formulario.type_name.setText(item["name"])
    campos_formulario.material.setText(valores.get("material", ""))
    campos_formulario.refresh()


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_elegir_tipo = elegir_tipo_carpinteria


def aceptar_carpinteria(*, problems, read, invalidar, dlg):
    """Aceptar carpinteria; comparte la implementación usada por las órdenes."""
    try:
        errores = problems(read())
    except (ValueError, KeyError, TypeError) as error:
        errores = [str(error)]
    if errores:
        invalidar("; ".join(errores))
        return
    dlg.accept()


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_aceptar = aceptar_carpinteria


def resultado_carpinteria(*, armario, read):
    """Resultado carpinteria; comparte la implementación usada por las órdenes."""
    return {"type": ARMARIO} if armario["elegido"] else read()


# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_resultado = resultado_carpinteria

papeles_carpinteria = _papeles_carpinteria
