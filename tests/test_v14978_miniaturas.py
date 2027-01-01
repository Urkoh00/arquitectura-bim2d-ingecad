# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: los límites de miniaturas retiran primero lo antiguo y no alteran archivos ajenos.
from tests.test_muebles_miniaturas_cache import entorno  # noqa: F401
from tests.test_ingecad_integration import plugin  # noqa: F401


def test_memoria_tiene_tope_y_conserva_lo_reciente(entorno, monkeypatch):
    mini, _catalogo, datos, renders, _ruta = entorno
    monkeypatch.setattr(mini, 'MAX_ICONOS_MEMORIA', 2, raising=False)
    primero = mini.icono_cacheado(datos, 'primero')
    mini.icono_cacheado(datos, 'segundo')
    assert mini.icono_cacheado(datos, 'primero') is primero
    mini.icono_cacheado(datos, 'tercero')
    assert len(mini._memoria) == 2
    assert mini._clave('segundo', datos, 112) not in mini._memoria
    assert mini.icono_cacheado(datos, 'primero') is primero
    assert renders['n'] == 3


def test_memoria_no_guarda_un_icono_que_supera_el_tope_de_bytes(entorno, monkeypatch):
    mini, _catalogo, datos, _renders, _ruta = entorno
    monkeypatch.setattr(mini, 'MAX_BYTES_MEMORIA', 1, raising=False)
    assert not mini.icono_cacheado(datos, 'grande').isNull()
    assert not mini._memoria


def test_disco_retirar_antiguos_sin_borrar_un_png_ajeno(entorno, monkeypatch):
    import os

    mini, _catalogo, datos, _renders, ruta = entorno
    mini.icono_cacheado(datos, 'antiguo')
    archivo = next(ruta.glob('antiguo-*.png'))
    os.utime(archivo, ns=(1_000_000_000, 1_000_000_000))
    ajeno = ruta / 'imagen_personal.png'
    ajeno.write_bytes(b'No es una miniatura del plugin')
    monkeypatch.setattr(mini, 'MAX_BYTES_DISCO', archivo.stat().st_size, raising=False)
    assert not mini.icono_cacheado(datos, 'nuevo').isNull()
    assert not archivo.exists()
    assert ajeno.read_bytes() == b'No es una miniatura del plugin'
    propios = [p for p in ruta.glob('*.png') if p != ajeno]
    assert sum(p.stat().st_size for p in propios) <= mini.MAX_BYTES_DISCO
