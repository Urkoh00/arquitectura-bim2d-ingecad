# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: sin capturas genéricas de excepciones; deshacer ante cualquier fallo sin ocultar el error (1.49.10).
import ast
from pathlib import Path

import pytest

from tests.escenarios_r27 import modulo
from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_wall_tools import Session

RAIZ = Path(__file__).resolve().parents[1]
GENERICAS = {"Exception", "BaseException"}


def _capturas_genericas():
    for carpeta in ("arquitectura_ingecad", "arquitectura_ingetrazo"):
        for ruta in sorted((RAIZ / carpeta).rglob("*.py")):
            if "arq_shared" in ruta.parts:
                continue                    # copia generada de arquitectura_ingecad
            for nodo in ast.walk(ast.parse(ruta.read_text(encoding="utf-8"))):
                if not isinstance(nodo, ast.ExceptHandler):
                    continue
                tipos = (nodo.type.elts if isinstance(nodo.type, ast.Tuple) else [nodo.type])
                if nodo.type is None or any(isinstance(t, ast.Name) and t.id in GENERICAS for t in tipos):
                    yield f"{ruta.relative_to(RAIZ)}:{nodo.lineno}"


def test_no_hay_capturas_genericas():
    assert list(_capturas_genericas()) == []


def test_errores_de_orden_no_incluyen_errores_de_programacion(plugin):
    I = modulo(plugin, "incidencias_ejecucion")
    for clase in (ValueError, KeyError, RuntimeError, OSError, ImportError):
        assert issubclass(clase, I.ERRORES_ORDEN)
    for clase in (NameError, AssertionError, StopIteration, KeyboardInterrupt):
        assert not issubclass(clase, I.ERRORES_ORDEN)


@pytest.mark.parametrize("error", [RuntimeError, NameError, KeyboardInterrupt])
def test_transaccion_deshace_ante_cualquier_fallo_y_lo_relanza(plugin, error):
    from core.commands import Command

    sesion = Session(plugin)
    contexto = sesion.tool("MURO").ctx
    arquitectura = modulo(plugin, "architectural_v10")
    transacciones = modulo(plugin, "transactions")
    huella = modulo(plugin, "conversion_plan").fingerprint
    antes = huella(sesion.document.doc)

    class Fallo(Command):
        def do(self, _documento):
            raise error("fallo de ensayo")

        def undo(self, _documento):
            pass

    cambio = arquitectura.create_wall((0, 3), (4, 3), 0.3, 2.7)
    with pytest.raises(error, match="fallo de ensayo"):
        transacciones.SafeArchitecturalCommand("Ensayo", [cambio, Fallo()]).do(sesion.document)
    assert huella(sesion.document.doc) == antes
    assert not sesion.walls()


def test_fallo_al_deshacer_se_suma_sin_ocultar_el_original(plugin):
    from core.commands import Command

    sesion = Session(plugin)
    transacciones = modulo(plugin, "transactions")

    class Roto(Command):
        name = "Roto"

        def do(self, _documento):
            pass

        def undo(self, _documento):
            raise ValueError("no se puede deshacer")

    class Fallo(Command):
        def do(self, _documento):
            raise RuntimeError("original")

        def undo(self, _documento):
            pass

    with pytest.raises(RuntimeError, match="Roto: no se puede deshacer") as info:
        transacciones.SafeArchitecturalCommand("Ensayo", [Roto(), Fallo()]).do(sesion.document)
    assert str(info.value.__cause__) == "original"
