# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: exige las bibliotecas de Qt y un contexto OpenGL válido antes del recorrido en ventana.
import argparse
import json
from pathlib import Path
import subprocess
import sys

from PySide6.QtCore import QLibraryInfo
from PySide6.QtOpenGLWidgets import QOpenGLWidget
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication


def main():
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument('--salida', required=True, type=Path)
    opciones = argumentos.parse_args()
    # El aviso de Qt sobre xcb-cursor no identifica necesariamente la biblioteca
    # ausente: ldd deja el diagnóstico real antes de gastar tiempo en la batería.
    if sys.platform == 'linux':
        complemento = Path(QLibraryInfo.path(QLibraryInfo.PluginsPath)) / 'platforms/libqxcb.so'
        dependencias = subprocess.run(
            ['ldd', str(complemento)], capture_output=True, text=True, encoding='utf-8', check=True,
        )
        print(dependencias.stdout, flush=True)
        assert 'not found' not in dependencias.stdout, 'Faltan bibliotecas de la plataforma Qt xcb'
    aplicacion = QApplication([])
    assert aplicacion.platformName() not in ('offscreen', 'minimal'), (
        'La prueba de ventanas necesita una plataforma que admita QOpenGLWidget')
    ventana = QOpenGLWidget()
    ventana.resize(400, 300)
    ventana.show()
    assert QTest.qWaitForWindowExposed(ventana, 5000), 'La ventana OpenGL no se ha expuesto'
    aplicacion.processEvents()
    resultado = {'plataforma': aplicacion.platformName(), 'contexto_gl_valido': ventana.isValid()}
    ventana.close()
    assert resultado['contexto_gl_valido'], 'Qt no ha creado un contexto OpenGL válido'
    opciones.salida.parent.mkdir(parents=True, exist_ok=True)
    opciones.salida.write_text(json.dumps(resultado, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps(resultado, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
