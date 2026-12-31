# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: PRESELECCIONHE: muestra las soluciones multicapa que pueden cumplir en la zona climática del proyecto y descarta las demás.
from . import higrotermia as H
from . import preseleccion_clima as P

USO = ("PRESELECCIONHE [elemento] [zona X] [todas] [aislante «nombre»] [max cm]\n"
       "  elemento: fachada, cubierta, suelo, terreno, medianera o hueco (por omisión, fachada)\n"
       "  zona: alfa, A, B, C, D o E (por omisión, la del proyecto)\n"
       "  todas: lista también las descartadas, con su motivo")


def _contexto(ctx):
    """(zona, clima, documento) del proyecto, si hay dibujo."""
    documento = getattr(ctx, "document", None)
    if documento is None:
        return H.zona_proyecto(), None, None
    from .clima_mensual import del_proyecto
    from .parameters_arq import general_options

    general = general_options(documento)
    zona = general.get("zona_cte") or H.zona_proyecto()
    return zona, del_proyecto(general), documento


def _bibliotecas():
    from .biblioteca_termica import cargar as cargar_termica
    from .catalogo_constructivo import cargar as cargar_catalogo

    return cargar_termica(), cargar_catalogo()


def _leer(palabras):
    opciones = {"elemento": "fachada", "zona": None, "todas": False, "aislante": P.AISLANTE,
                "maximo": P.ESPESOR_MAXIMO, "fraccion": P.FRACCION_MARCO}
    import shlex
    partes = shlex.split(palabras)
    i = 0
    while i < len(partes):
        p = partes[i].casefold()
        if p in dict(P.ELEMENTOS):
            opciones["elemento"] = p
        elif p == "todas":
            opciones["todas"] = True
        elif p in ("zona", "aislante", "max", "marco") and i + 1 < len(partes):
            valor = partes[i + 1]
            i += 1
            if p == "zona":
                opciones["zona"] = "alfa" if valor.casefold() == "alfa" else valor.upper()
            elif p == "aislante":
                opciones["aislante"] = valor
            elif p == "max":
                opciones["maximo"] = float(valor.replace(",", ".")) / 100.0
            else:
                opciones["fraccion"] = float(valor.replace(",", "."))
        else:
            raise ValueError(f"no entiendo «{partes[i]}». Uso: " + USO)
        i += 1
    return opciones


def calcular(ctx, opciones):
    zona, clima, _documento = _contexto(ctx)
    zona = opciones.get("zona") or zona
    termica, catalogo = _bibliotecas()
    filas = P.preseleccionar(opciones["elemento"], zona, termica, catalogo, clima,
                             fraccion_marco=opciones["fraccion"], aislante=opciones["aislante"],
                             espesor_maximo=opciones["maximo"])
    return zona, clima, filas


def preseleccion_he(ctx, *args):
    """PRESELECCIONHE: con ventana, la ficha; con palabras (o -PRESELECCIONHE), la lista."""
    palabras = " ".join(str(a) for a in args).strip()
    from .bim_dialogs import available

    if not palabras and available(ctx):
        return ficha(ctx)
    return texto(ctx, palabras)


def texto(ctx, palabras=""):
    try:
        opciones = _leer(palabras)
        zona, clima, filas = calcular(ctx, opciones)
    except (ValueError, KeyError) as error:
        ctx.echo(f"PRESELECCIONHE: {error}")
        return None
    cuenta = P.recuento(filas)
    rotulo = dict(P.ELEMENTOS)[opciones["elemento"]].lower()
    ctx.echo(f"PRESELECCIONHE: {rotulo}, zona {zona}"
             + (f", clima de {clima['texto']}" if clima else ", sin clima (condensaciones sin evaluar)")
             + f": {cuenta[P.APTA]} aptas, {cuenta[P.DESCARTADA]} descartadas y "
             f"{cuenta[P.SIN_DATOS]} sin datos.")
    mostradas = [f for f in filas if opciones["todas"] or f["estado"] == P.APTA]
    for fila in mostradas[:40]:
        ctx.echo("  " + P.linea(fila))
    if len(mostradas) > 40:
        ctx.echo(f"  … y {len(mostradas) - 40} más (la ficha las muestra todas).")
    ctx.echo("  Preselección elemento a elemento: el edificio se comprueba con HEGLOBAL (K) y qsol;jul.")
    return filas


def ficha(ctx):
    """Ficha con la tabla de soluciones; «Crear tipo de muro» convierte la elegida."""
    dlg = construir_ficha(ctx)
    if dlg is None:
        return None
    dlg.exec()
    return dlg._arq["filas"]["filas"]


def construir_ficha(ctx):
    """La ficha, sin abrirla (las pruebas la recorren sin bloquear)."""
    from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel,
                                   QPushButton, QTableWidget, QTableWidgetItem)

    from .bim_dialogs import crear_dialogo as _dialog
    zona0, _clima, documento = _contexto(ctx)
    try:
        termica, _catalogo = _bibliotecas()
    except (OSError, ValueError) as error:
        ctx.echo(f"PRESELECCIONHE: {error}")
        return None
    if not termica:
        ctx.echo("PRESELECCIONHE: no hay biblioteca térmica. Use «BIBLIOTECAHE descargar» o «BIBLIOTECAHE importar».")
        return None
    dlg, disposicion, botones = _dialog(
        ctx, "Preselección por clima",
        "Soluciones multicapa de sus bibliotecas que pueden cumplir el DB-HE en la zona: U frente a "
        "U límite, riesgo de mohos y condensaciones con el clima de la provincia del proyecto. En las "
        "plantillas del Ministerio se calcula el aislante que necesitan. El edificio se comprueba "
        "después con HEGLOBAL.")
    dlg.setMinimumWidth(820)
    formulario = QFormLayout()
    elemento, zona, aislante = QComboBox(), QComboBox(), QComboBox()
    for clave, rotulo in P.ELEMENTOS:
        elemento.addItem(rotulo, clave)
    for z in H.ZONAS:
        zona.addItem("α" if z == "alfa" else z, z)
    zona.setCurrentIndex(H.ZONAS.index(zona0) if zona0 in H.ZONAS else 3)
    aislantes = sorted(n for n, m in termica["materiales"].items()
                       if m.get("grupo") == "Aislantes" and m.get("conductividad"))
    for nombre in aislantes:
        aislante.addItem(nombre, nombre)
    if P.AISLANTE in aislantes:
        aislante.setCurrentIndex(aislantes.index(P.AISLANTE))
    maximo, fraccion = QDoubleSpinBox(), QDoubleSpinBox()
    maximo.setRange(1, 50)
    maximo.setValue(P.ESPESOR_MAXIMO * 100)
    maximo.setSuffix(" cm")
    fraccion.setRange(0, 1)
    fraccion.setSingleStep(0.05)
    fraccion.setValue(P.FRACCION_MARCO)
    todas = QCheckBox("Mostrar también las descartadas, con su motivo")
    for rotulo, control in (("Elemento", elemento), ("Zona de invierno", zona), ("Aislante", aislante),
                            ("Aislante como máximo", maximo), ("Fracción de marco (huecos)", fraccion)):
        formulario.addRow(rotulo + ":", control)
    disposicion.addLayout(formulario)
    disposicion.addWidget(todas)
    resumen = QLabel()
    resumen.setWordWrap(True)
    disposicion.addWidget(resumen)
    tabla = QTableWidget(0, 7)
    tabla.setHorizontalHeaderLabels(["Estado", "Fuente", "Solución", "U (W/m²K)", "Espesor",
                                     "Capas, de exterior a interior", "Notas"])
    tabla.setSelectionBehavior(QTableWidget.SelectRows)
    tabla.setEditTriggers(QTableWidget.NoEditTriggers)
    tabla.setMinimumHeight(320)
    disposicion.addWidget(tabla)
    fila_botones = QHBoxLayout()
    crear = QPushButton("Crear tipo de muro con la elegida")
    fila_botones.addWidget(crear)
    fila_botones.addStretch(1)
    disposicion.addLayout(fila_botones)
    disposicion.addWidget(botones)
    estado = {"filas": []}

    def opciones():
        return {"elemento": elemento.currentData(), "zona": zona.currentData(), "todas": todas.isChecked(),
                "aislante": aislante.currentData() or P.AISLANTE, "maximo": maximo.value() / 100.0,
                "fraccion": fraccion.value()}

    def actualizar(*_):
        try:
            z, clima, filas = calcular(ctx, opciones())
        except (ValueError, KeyError) as error:
            resumen.setText(str(error))
            tabla.setRowCount(0)
            return
        cuenta = P.recuento(filas)
        resumen.setText(f"Zona {z}" + (f", clima de {clima['texto']}" if clima else
                                       ", sin provincia en PROYECTOARQ: condensaciones sin evaluar")
                        + f". {cuenta[P.APTA]} aptas, {cuenta[P.DESCARTADA]} descartadas, "
                        f"{cuenta[P.SIN_DATOS]} sin datos.")
        visibles = [f for f in filas if todas.isChecked() or f["estado"] == P.APTA]
        estado["filas"] = visibles
        tabla.setRowCount(len(visibles))
        for i, f in enumerate(visibles):
            notas = "; ".join(f["motivos"]) or f.get("revisar", "")
            if f.get("espesor_aislante"):
                notas = (f"{f['espesor_aislante'] * 100:.0f} cm de {f['aislante']}" + ("; " + notas if notas else ""))
            valores = (f["estado"], f["fuente"], f["nombre"] + (f" — {f['denominacion']}" if f.get("denominacion") else ""),
                       "" if f["U"] is None else f"{f['U']:.2f}".replace(".", ","),
                       "" if not f["espesor"] else f"{f['espesor'] * 100:.1f} cm".replace(".", ","),
                       capas_texto(f), notas)
            for j, valor in enumerate(valores):
                celda = QTableWidgetItem(valor)
                celda.setToolTip(valor)
                tabla.setItem(i, j, celda)
        tabla.resizeColumnsToContents()
        crear.setEnabled(elemento.currentData() in ("fachada", "medianera", "terreno") and documento is not None)

    def crear_tipo():
        filas = estado["filas"]
        indice = tabla.currentRow()
        if not 0 <= indice < len(filas):
            ctx.echo("PRESELECCIONHE: elija una solución de la tabla.")
            return
        crear_tipo_de_muro(ctx, filas[indice])

    for control in (elemento, zona, aislante):
        control.currentIndexChanged.connect(actualizar)
    for control in (maximo, fraccion):
        control.valueChanged.connect(actualizar)
    todas.toggled.connect(actualizar)
    crear.clicked.connect(crear_tipo)
    actualizar()
    dlg._arq = {"tabla": tabla, "elemento": elemento, "zona": zona, "todas": todas, "resumen": resumen,
                "crear": crear, "filas": estado}
    return dlg


def capas_texto(fila, ancho=26):
    """Las capas en una línea: «Ladrillo perforado 11,5 + EPS… 8 + Enlucido 1,5» (cm)."""
    partes = []
    for material, espesor in fila["capas"]:
        nombre = material if len(material) <= ancho else material[:ancho - 1] + "…"
        partes.append(nombre + (f" {espesor * 100:g}".replace(".", ",") if espesor else ""))
    return " + ".join(partes)


def crear_tipo_de_muro(ctx, fila):
    """Tipo de muro del dibujo desde una fila apta (un Deshacer)."""
    if fila["estado"] != P.APTA:
        ctx.echo("PRESELECCIONHE: solo se convierten las soluciones aptas.")
        return None
    if fila["fuente"] != "Ministerio":
        from .catalogo_constructivo import crear_tipo_constructivo as _crear_tipo, cargar, solucion
        return _crear_tipo(ctx, solucion(cargar(), fila["nombre"]), None)
    from .parameters_arq import SetArchitecturalDefaults, layers_text, load_defaults, sort_types
    tipo = P.tipo_de_muro(fila)
    actual = load_defaults(ctx.document)
    actual["wall_types"] = sort_types([t for t in actual["wall_types"] if t["name"].casefold() != tipo["name"].casefold()]
                                      + [tipo])
    ctx.execute(SetArchitecturalDefaults(actual))
    ctx.echo(f"PRESELECCIONHE: tipo «{tipo['name']}» ({tipo['wall_category']}): {layers_text(tipo)}.")
    return tipo
