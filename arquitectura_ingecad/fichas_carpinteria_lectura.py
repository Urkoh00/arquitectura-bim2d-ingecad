# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fichas carpinteria lectura; reutiliza los mismos valores y validaciones de las órdenes.
from __future__ import annotations

from .fichas_carpinteria_vista import (CARPENTRY_MATERIALS, PREVIEW_PARTS, papeles_carpinteria as _papeles_carpinteria)
from .fichas_controles import (ARMARIO)


def elegir_carpinteria(valores, *, laminas, leaves):
    """Elegir carpinteria; comparte la implementación usada por las órdenes."""
    for clave, valor in valores.items():
        control = laminas[clave]
        if control is leaves:
            control.setValue(valor)
        else:
            control.setCurrentIndex(control.findData(valor))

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
    db["doble_operation"].setCurrentIndex(
        db["doble_operation"].findData(valores.get("doble_operation", "SLIDING"))
    )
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
            control.setCurrentIndex(control.findData(valores[clave]))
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


def actualizar_carpinteria(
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
    """Actualizar carpinteria; comparte la implementación usada por las órdenes."""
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


def leer_carpinteria(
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
    """Leer carpinteria; comparte la implementación usada por las órdenes."""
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


def cambiar_clase_carpinteria(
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
    """Cambiar clase carpinteria; comparte la implementación usada por las órdenes."""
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

# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_cambiar_clase = cambiar_clase_carpinteria


def cambiar_referencia_carpinteria(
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
    """Cambiar referencia carpinteria; comparte la implementación usada por las órdenes."""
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

# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_cambiar_referencia = cambiar_referencia_carpinteria


def elegir_tipo_carpinteria(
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
    """Elegir tipo carpinteria; comparte la implementación usada por las órdenes."""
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
