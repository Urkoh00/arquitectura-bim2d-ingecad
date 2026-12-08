# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: captura en ventana real el banco numérico, sin simular una orden integrada.
import argparse
import json
import sys
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from arquitectura_ingecad import estructura_calculo as calculo
from arquitectura_ingecad import estructura_catalogo as catalogo


def main():
    argumentos = argparse.ArgumentParser()
    argumentos.add_argument("--salida", type=Path, required=True)
    opciones = argumentos.parse_args()
    opciones.salida.mkdir(parents=True, exist_ok=True)
    aplicacion = QApplication.instance() or QApplication(sys.argv)
    ventana = QWidget()
    ventana.setWindowTitle("Arquitectura — R37: banco numérico para revisión")
    ventana.resize(1800, 650)
    disposicion = QVBoxLayout(ventana)
    aviso = QLabel(
        "ESCENARIO ANALÍTICO SINTÉTICO. No es la orden ESTRUCTURAVERIFICAR.\n"
        + calculo.ALCANCE
        + "\nViga biapoyada: L=3,5 m; ancho tributario=0,6 m; paquete=0,6 kN/m²; "
        "nieve=0,8 kN/m²; viento=0; límite L/300."
    )
    aviso.setWordWrap(True)
    disposicion.addWidget(aviso)
    selector = QComboBox()
    selector.addItems([perfil["code"] for perfil in catalogo.catalogo()])
    disposicion.addWidget(selector)
    cabeceras = (
        "Perfil",
        "G (kN/m)",
        "Q (kN/m)",
        "MEd (kN·m)",
        "σ (MPa)",
        "fd (MPa)",
        "Uso (%)",
        "Flecha (mm)",
        "Límite (mm)",
        "Estado",
    )
    tabla = QTableWidget(1, len(cabeceras))
    tabla.setHorizontalHeaderLabels(cabeceras)
    tabla.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    tabla.setEditTriggers(QTableWidget.NoEditTriggers)
    disposicion.addWidget(tabla)
    propuesta = calculo.proponer("madera", 3.5, 0.6, 0.6, 0.8, 0)
    disposicion.addWidget(
        QLabel(
            "Menor área que pasa: "
            + propuesta["perfil"]["code"]
            + ". Propuesta sin asignación al modelo."
        )
    )
    resultados = []
    errores = []

    def actualizar():
        perfil = catalogo.obtener(selector.currentText())
        resultado = calculo.verificar(perfil, 3.5, 0.6, 0.6, 0.8, 0)
        valores = [
            resultado["perfil"],
            resultado["G"],
            resultado["Q"],
            resultado["M_Ed"],
            resultado["sigma"],
            resultado["fd"],
            resultado["aprovechamiento"],
            resultado["flecha"],
            resultado["flecha_limite"],
            resultado["estado"],
        ]
        for columna, valor in enumerate(valores):
            texto = f"{valor:.6f}" if isinstance(valor, float) else str(valor)
            tabla.setItem(0, columna, QTableWidgetItem(texto))
        return resultado

    def capturar(codigo, nombre, esperado, siguiente):
        try:
            selector.setCurrentIndex(selector.findText(codigo))
            resultado = actualizar()
            assert resultado["estado"] == esperado
            resultados.append(resultado)

            def guardar():
                try:
                    assert ventana.isVisible()
                    assert aplicacion.platformName() == "xcb"
                    assert ventana.grab().save(str(opciones.salida / nombre))
                    siguiente()
                except Exception as error:
                    terminar(error)

            QTimer.singleShot(300, guardar)
        except Exception as error:
            terminar(error)

    def terminar(error=None):
        if error is not None:
            errores.append(repr(error))
        contenido = {
            "tipo": "banco numérico; orden y modelo CAD aún no integrados",
            "plataforma": aplicacion.platformName(),
            "resultados": resultados,
            "propuesta": propuesta,
            "errores": errores,
        }
        (opciones.salida / "RESULTADO.json").write_text(
            json.dumps(contenido, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        aplicacion.exit(1 if errores else 0)

    def segundo():
        capturar("GL24h 100x240", "02_seccion_mayor.png", "OK", terminar)

    selector.currentIndexChanged.connect(actualizar)
    actualizar()
    ventana.show()
    QTimer.singleShot(
        500,
        lambda: capturar("C24 60x120", "01_falla_por_flecha.png", "NO CUMPLE", segundo),
    )
    return aplicacion.exec()


if __name__ == "__main__":
    sys.exit(main())
