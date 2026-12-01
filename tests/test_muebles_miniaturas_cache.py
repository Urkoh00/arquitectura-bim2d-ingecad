# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las miniaturas de la biblioteca se renderizan una sola vez por pieza y
#   versión; después se sirven de memoria o de disco, para que abrir la biblioteca
#   no vuelva a bloquear casi un minuto renderizando las ~142 piezas.
import pytest

from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.escenarios_r27 import modulo


@pytest.fixture
def entorno(plugin, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    monkeypatch.setenv("ARQ_MINIATURAS_CACHE", str(tmp_path))
    mini = modulo(plugin, "muebles_miniaturas")
    mini._memoria.clear()
    catalogo = modulo(plugin, "muebles_catalogo")
    datos = catalogo.definicion(catalogo.CATALOGO[0][0])
    renders = {"n": 0}
    original = mini._pixmap

    def contar(d, lado=112):
        renders["n"] += 1
        return original(d, lado)

    monkeypatch.setattr(mini, "_pixmap", contar)
    return mini, catalogo, datos, renders, tmp_path


def test_primer_render_cachea_en_disco_y_memoria(entorno):
    mini, _catalogo, datos, renders, tmp_path = entorno
    icono = mini.icono_cacheado(datos, "pieza_x")
    assert not icono.isNull()
    assert renders["n"] == 1
    assert list(tmp_path.glob("pieza_x-*.png")), "debe quedar el PNG en la caché"
    # Segunda vez en la misma sesión: de memoria, sin volver a renderizar.
    mini.icono_cacheado(datos, "pieza_x")
    assert renders["n"] == 1


def test_sesion_nueva_sirve_del_disco_sin_render(entorno):
    mini, _catalogo, datos, renders, _tmp = entorno
    mini.icono_cacheado(datos, "pieza_x")
    assert renders["n"] == 1
    mini._memoria.clear()  # simula abrir la biblioteca en otra sesión
    icono = mini.icono_cacheado(datos, "pieza_x")
    assert not icono.isNull()
    assert renders["n"] == 1, "la segunda sesión debe cargar el PNG, no renderizar"


def test_cambiar_la_pieza_invalida_la_cache(entorno):
    mini, _catalogo, datos, renders, _tmp = entorno
    mini.icono_cacheado(datos, "pieza_x")
    distintos = dict(datos)
    distintos["width"] = datos["width"] + 0.37  # otra geometría → otra miniatura
    mini.icono_cacheado(distintos, "pieza_x")
    assert renders["n"] == 2
