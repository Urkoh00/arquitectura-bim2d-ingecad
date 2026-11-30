# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ficha de comparación del contrato y el metrado nativo; selecciona por GlobalId y exporta CSV.
from pathlib import Path

ESTADOS = {
    "coincide": "Coincide",
    "diferente": "Diferente",
    "sin_medida_nativa": "Sin medida nativa",
    "unidad_distinta": "Unidad distinta",
    "referencia_no_valida": "Referencia no válida",
    "cantidad_no_comparable": "No comparable",
    "sin_referencia": "Sin referencia",
    "objeto_ausente": "Objeto ausente",
}


def formulario(app, api, presentacion):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (
        QAbstractItemView,
        QCheckBox,
        QDialog,
        QDialogButtonBox,
        QFileDialog,
        QHBoxLayout,
        QLabel,
        QMessageBox,
        QPushButton,
        QTableWidget,
        QTableWidgetItem,
        QTextEdit,
        QVBoxLayout,
    )

    dialogo = QDialog(app.window)
    dialogo.setWindowTitle("Arquitectura — Contrato y metrado de IngeTrazo")
    dialogo.resize(1140, 680)
    principal = QVBoxLayout(dialogo)
    nota = QLabel(
        "Se comparan las referencias de Arquitectura con el metrado nativo de todo el modelo, "
        "también lo oculto. No se corrigen cantidades ni se cambia geometría. "
        "Este contraste no valida las relaciones ni la semántica del IFC."
    )
    nota.setWordWrap(True)
    principal.addWidget(nota)
    resumen = QLabel()
    resumen.setWordWrap(True)
    principal.addWidget(resumen)
    filtro = QCheckBox("Solo diferencias y avisos")
    filtro.setChecked(True)
    principal.addWidget(filtro)
    tabla = QTableWidget(0, 8)
    tabla.setHorizontalHeaderLabels(
        (
            "Elemento",
            "Planta",
            "Cantidad",
            "Unidad",
            "Contrato",
            "IngeTrazo",
            "Diferencia",
            "Estado",
        )
    )
    tabla.setEditTriggers(QAbstractItemView.NoEditTriggers)
    tabla.setSelectionBehavior(QAbstractItemView.SelectRows)
    tabla.setSelectionMode(QAbstractItemView.SingleSelection)
    principal.addWidget(tabla, 1)
    avisos = QTextEdit()
    avisos.setReadOnly(True)
    avisos.setMaximumHeight(110)
    principal.addWidget(avisos)
    acciones = QHBoxLayout()
    actualizar = QPushButton("Actualizar")
    seleccionar = QPushButton("Seleccionar en el modelo")
    guardar = QPushButton("Guardar comparación CSV…")
    usd = QPushButton("Exportar escena a USDZ…")
    usd.setToolTip(
        "Presentación con el escritor nativo; no sustituye al contrato ni al IFC."
    )
    for boton in (actualizar, seleccionar, guardar, usd):
        acciones.addWidget(boton)
    principal.addLayout(acciones)
    cerrar = QDialogButtonBox(QDialogButtonBox.Close)
    cerrar.rejected.connect(dialogo.reject)
    principal.addWidget(cerrar)
    estado = {"informe": None, "version": None}

    def pintar():
        informe = estado["informe"]
        if informe is None:
            return
        tabla.setRowCount(0)
        referencias_con_aviso = {
            (i.get("modelo"), i.get("source_id")) for i in informe["incidencias"]
        }
        for fila in informe["filas"]:
            con_aviso = (fila["modelo"], fila["source_id"]) in referencias_con_aviso
            if filtro.isChecked() and fila["estado"] == "coincide" and not con_aviso:
                continue
            indice = tabla.rowCount()
            tabla.insertRow(indice)
            valores = (
                fila["nombre"],
                fila["planta"],
                fila["cantidad"],
                fila["unidad"],
                fila["referencia"],
                fila["nativo"],
                fila["diferencia"],
                ESTADOS[fila["estado"]],
            )
            for columna, valor in enumerate(valores):
                texto = (
                    "—"
                    if valor is None
                    else format(valor, ".9g")
                    if isinstance(valor, float)
                    else str(valor)
                )
                item = QTableWidgetItem(texto)
                item.setData(Qt.UserRole, fila["global_id"])
                item.setToolTip(
                    f"Modelo: {fila['modelo']}\nOrigen: {fila['source_id']}\n"
                    f"GlobalId IFC: {fila['global_id']}\nTolerancia: {fila['tolerancia']}\n"
                    + fila.get("detalle", "")
                )
                tabla.setItem(indice, columna, item)
        tabla.resizeColumnsToContents()
        seleccionar.setEnabled(False)

    def refrescar():
        try:
            informe = api.revisar(app.scene)
        except (ValueError, RuntimeError) as error:
            QMessageBox.warning(dialogo, "Comparación de cantidades", str(error))
            return
        estado.update(informe=informe, version=app.scene.version)
        resumen.setText(
            f"IngeTrazo {informe['version_ingetrazo']} · "
            f"{informe['objetos_arquitectura']} objetos de Arquitectura · "
            + "; ".join(f"{ESTADOS[k]}: {v}" for k, v in informe["resumen"].items())
        )
        avisos.setPlainText("\n".join(i["detalle"] for i in informe["incidencias"]))
        avisos.setVisible(bool(informe["incidencias"]))
        guardar.setEnabled(bool(informe["filas"]))
        pintar()
        return True

    def designar():
        item = tabla.item(tabla.currentRow(), 0)
        if item is None or not item.data(Qt.UserRole):
            return
        ausentes = api.seleccionar(app.scene, [item.data(Qt.UserRole)])
        app.viewport.notify_scene_changed()
        app.viewport.update()
        if ausentes:
            refrescar()
            QMessageBox.information(
                dialogo, "Selección", "El elemento ya no está en el modelo."
            )

    def exportar():
        ruta, _tipo = QFileDialog.getSaveFileName(
            dialogo,
            "Guardar comparación de cantidades",
            "comparacion_arquitectura.csv",
            "CSV (*.csv)",
        )
        if not ruta:
            return
        try:
            if estado["version"] != app.scene.version and not refrescar():
                return
            api.guardar_csv(estado["informe"], Path(ruta).with_suffix(".csv"))
        except (OSError, ValueError) as error:
            QMessageBox.warning(dialogo, "Guardar comparación", str(error))

    def exportar_usd():
        ruta, _tipo = QFileDialog.getSaveFileName(
            dialogo, "Exportar escena a USDZ", "arquitectura.usdz", "USDZ (*.usdz)"
        )
        if not ruta:
            return
        try:
            presentacion.exportar_usdz(app.scene, Path(ruta).with_suffix(".usdz"))
        except (OSError, ValueError, RuntimeError) as error:
            QMessageBox.warning(dialogo, "Exportar USDZ", str(error))

    def habilitar_seleccion(fila, _columna, _antes, _columna_antes):
        item = tabla.item(fila, 0)
        seleccionar.setEnabled(item is not None and bool(item.data(Qt.UserRole)))

    tabla.currentCellChanged.connect(habilitar_seleccion)
    filtro.toggled.connect(pintar)
    actualizar.clicked.connect(refrescar)
    seleccionar.clicked.connect(designar)
    guardar.clicked.connect(exportar)
    usd.clicked.connect(exportar_usd)
    dialogo._arq = {
        "tabla": tabla,
        "filtro": filtro,
        "actualizar": actualizar,
        "seleccionar": seleccionar,
        "guardar": guardar,
        "usd": usd,
        "estado": estado,
    }
    refrescar()
    return dialogo


def setup(app, api, presentacion):
    def mostrar():
        formulario(app, api, presentacion).exec()

    app.add_menu_action("Comparar cantidades de Arquitectura…", mostrar)
