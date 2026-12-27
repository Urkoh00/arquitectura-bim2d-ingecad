# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fichas proyecto; reutiliza los mismos valores y validaciones de las órdenes.
from __future__ import annotations

from .fichas_controles import (selector as _choice, crear_dialogo as _dialog, padre_dialogo as _parent, campo_longitud as _spin, controles_qt as _widgets)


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


def grupos_usos(dlg, layout, usos):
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

# Alias interno conservado para los módulos que aún usan este nombre.
_grupos_usos = grupos_usos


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

selector = _choice

crear_dialogo = _dialog

padre_dialogo = _parent

campo_longitud = _spin

controles_qt = _widgets
