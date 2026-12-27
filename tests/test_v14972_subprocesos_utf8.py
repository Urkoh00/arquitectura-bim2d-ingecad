# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: los procesos hijos de pruebas y scripts hablan UTF-8 también en un Windows en cp1252.
"""``-I`` hace que el hijo ignore ``PYTHONUTF8``: hay que pedirle UTF-8 con ``-X utf8``
y leer su salida con ``encoding="utf-8"``, sin depender de la configuración del equipo."""
import ast
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FICHEROS = sorted([*(RAIZ / "tests").glob("*.py"), *(RAIZ / "scripts").glob("*.py")])


def defectos(codigo):
    encontrados = []
    for nodo in ast.walk(ast.parse(codigo)):
        if isinstance(nodo, ast.Call):
            opciones = {o.arg: o.value for o in nodo.keywords}
            if getattr(opciones.get("text"), "value", None) is True and "encoding" not in opciones:
                encontrados.append((nodo.lineno, "text=True sin encoding"))
        elif (isinstance(nodo, ast.List) and nodo.elts and ast.unparse(nodo.elts[0]) == "sys.executable"
              and [getattr(e, "value", None) for e in nodo.elts[1:3]] != ["-X", "utf8"]):
            encontrados.append((nodo.lineno, "Python hijo sin -X utf8"))
    return encontrados


def test_cada_subproceso_declara_su_codificacion():
    hallados = {ruta.name: defectos(ruta.read_text(encoding="utf-8")) for ruta in FICHEROS}
    assert {nombre: lista for nombre, lista in hallados.items() if lista} == {}


def test_la_revision_detecta_los_dos_defectos():
    codigo = "subprocess.run([sys.executable, '-I', 'x.py'], text=True)"
    assert {texto for _, texto in defectos(codigo)} == {"text=True sin encoding", "Python hijo sin -X utf8"}


def test_hijo_aislado_conserva_los_acentos_sin_ayuda_del_entorno():
    texto = "Edición — cañón, 25 m², µ"
    proceso = subprocess.run([sys.executable, "-X", "utf8", "-I", "-c", f"print({texto!r})"],
                             capture_output=True, text=True, encoding="utf-8", check=True)
    assert proceso.stdout.strip() == texto
