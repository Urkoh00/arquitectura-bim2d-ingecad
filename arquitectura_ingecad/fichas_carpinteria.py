# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fichas carpinteria; reutiliza los mismos valores y validaciones de las órdenes.
from __future__ import annotations
from .contextos_carpinteria import (
    ContextoActualizarCarpinteria,
    ContextoCambiarClaseCarpinteria,
    ContextoCambiarReferenciaCarpinteria,
    ContextoElegirTipoCarpinteria,
    ContextoLeerCarpinteria,
)

from .fichas_carpinteria_campos import (
    campos_medidas_carpinteria as _carpinteria_campos_medidas,
    campos_sombras_carpinteria as _carpinteria_campos_sombras,
)
from .fichas_carpinteria_lectura import (
    aceptar_carpinteria as _carpinteria_aceptar,
    actualizar_carpinteria as _carpinteria_actualizar,
    aplicar_medida_carpinteria as _carpinteria_aplicar_medida,
    cambiar_clase_carpinteria as _carpinteria_cambiar_clase,
    cambiar_referencia_carpinteria as _carpinteria_cambiar_referencia,
    elegir_carpinteria as _carpinteria_elegir,
    elegir_tipo_carpinteria as _carpinteria_elegir_tipo,
    especificacion_muestra_carpinteria as _carpinteria_especificacion_muestra,
    evaluar_carpinteria as _carpinteria_evaluar,
    invalidar_carpinteria as _carpinteria_invalidar,
    leer_carpinteria as _carpinteria_leer,
    leer_doble_carpinteria as _carpinteria_leer_doble,
    leer_sombras_carpinteria as _carpinteria_leer_sombras,
    llenar_aperturas_carpinteria as _carpinteria_llenar_aperturas,
    material_carpinteria as _carpinteria_material,
    mostrar_carpinteria as _carpinteria_mostrar,
    poner_doble_carpinteria as _carpinteria_poner_doble,
    poner_sombras_carpinteria as _carpinteria_poner_sombras,
    problemas_carpinteria as _carpinteria_problemas,
    proteccion_cambia_carpinteria as _carpinteria_proteccion_cambia,
    resultado_carpinteria as _carpinteria_resultado,
)
from .fichas_carpinteria_vista import CARPENTRY_MATERIALS, carpentry_preview
from .fichas_controles import (
    selector as _choice,
    crear_dialogo as _dialog,
    campo_entero as _int_spin,
    nivel_carpinteria as _nivel_carpinteria,
    ocultar_identificacion_bim as _ocultar_identificacion_bim,
    campo_longitud as _spin,
    controles_qt as _widgets,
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
            campos_formulario=ContextoActualizarCarpinteria(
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
            ),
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
        campos_formulario=ContextoLeerCarpinteria(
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
        ),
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
        campos_formulario=ContextoCambiarClaseCarpinteria(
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
        ),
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
        campos_formulario=ContextoCambiarReferenciaCarpinteria(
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
        ),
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
        campos_formulario=ContextoElegirTipoCarpinteria(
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
        ),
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


campos_medidas_carpinteria = _carpinteria_campos_medidas

campos_sombras_carpinteria = _carpinteria_campos_sombras

aceptar_carpinteria = _carpinteria_aceptar

actualizar_carpinteria = _carpinteria_actualizar

aplicar_medida_carpinteria = _carpinteria_aplicar_medida

cambiar_clase_carpinteria = _carpinteria_cambiar_clase

cambiar_referencia_carpinteria = _carpinteria_cambiar_referencia

elegir_carpinteria = _carpinteria_elegir

elegir_tipo_carpinteria = _carpinteria_elegir_tipo

especificacion_muestra_carpinteria = _carpinteria_especificacion_muestra

evaluar_carpinteria = _carpinteria_evaluar

invalidar_carpinteria = _carpinteria_invalidar

leer_carpinteria = _carpinteria_leer

leer_doble_carpinteria = _carpinteria_leer_doble

leer_sombras_carpinteria = _carpinteria_leer_sombras

llenar_aperturas_carpinteria = _carpinteria_llenar_aperturas

material_carpinteria = _carpinteria_material

mostrar_carpinteria = _carpinteria_mostrar

poner_doble_carpinteria = _carpinteria_poner_doble

poner_sombras_carpinteria = _carpinteria_poner_sombras

problemas_carpinteria = _carpinteria_problemas

proteccion_cambia_carpinteria = _carpinteria_proteccion_cambia

resultado_carpinteria = _carpinteria_resultado

selector = _choice

crear_dialogo = _dialog

campo_entero = _int_spin

nivel_carpinteria = _nivel_carpinteria

ocultar_identificacion_bim = _ocultar_identificacion_bim

campo_longitud = _spin

controles_qt = _widgets
