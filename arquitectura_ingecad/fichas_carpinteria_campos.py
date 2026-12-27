# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fichas carpinteria campos; reutiliza los mismos valores y validaciones de las órdenes.
from __future__ import annotations

from .fichas_controles import (ARMARIO, selector as _choice, campo_entero as _int_spin, campo_longitud as _spin)


def campos_sombras_carpinteria(
    *, OP, QCheckBox, QFormLayout, QGroupBox, QLineEdit, QSpinBox, d, dlg, left
):
    """Campos sombras carpinteria; comparte la implementación usada por las órdenes."""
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

# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_campos_sombras = campos_sombras_carpinteria


def campos_medidas_carpinteria(*, QFormLayout, QGroupBox, QLabel, d, dlg, editing, left, record):
    """Campos medidas carpinteria; comparte la implementación usada por las órdenes."""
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

# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_campos_medidas = campos_medidas_carpinteria

selector = _choice

campo_entero = _int_spin

campo_longitud = _spin
