# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la ficha y -BLOQUE comparten los parámetros accesibles y conservan la edición de escala.
import pytest
from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo
from tests.test_fichas import qt  # noqa: F401

SPEC = cargar_perfil()


@pytest.mark.usefixtures("qt")
def test_ficha_y_linea_comparten_lado_diametro_y_longitud():
    sesion = Sesion(SPEC)
    catalogo = modulo("muebles_catalogo")
    dialogo, leer = modulo("muebles_ficha").formulario(
        sesion.ctx, catalogo.definicion("barra_abatible")
    )
    controles = dialogo._arq
    controles["lado"].setCurrentIndex(controles["lado"].findData("derecha"))
    controles["diametro_barra"].setValue(0.04)
    controles["depth"].setValue(0.8)
    ficha = leer()
    dialogo.reject()
    herramienta = sesion.herramienta("-BLOQUE")
    for texto in (
        "tipo barra_abatible",
        "lado derecha",
        "diametro 0.04",
        "longitud 0.8",
    ):
        assert herramienta.on_option(texto)
    for clave in ("width", "depth", "height", "lado", "diametro_barra"):
        assert herramienta.valores[clave] == ficha[clave]
    assert catalogo.geometria(ficha) == catalogo.geometria(herramienta.valores)


@pytest.mark.usefixtures("qt")
def test_asiento_escalado_conserva_su_cota_real_al_abrir_y_aceptar_la_ficha():
    sesion = Sesion(SPEC)
    catalogo = modulo("muebles_catalogo")
    originales = catalogo.definicion("asiento_abatible")
    datos = {
        **originales,
        **{c: originales[c] * 2 for c in ("width", "depth", "height")},
        "detalle_escala": [2, 2, 2],
    }
    dialogo, leer = modulo("muebles_ficha").formulario(sesion.ctx, datos)
    assert dialogo._arq["asiento_altura"].value() == pytest.approx(0.94)
    leidos = leer()
    assert leidos["detalle_escala"] == [2, 2, 2]
    assert catalogo.geometria(leidos) == catalogo.geometria(datos)
    assert modulo("accesibilidad_bano").diagnostico(leidos)
    dialogo.reject()


def test_escalar_todas_las_piezas_conserva_la_geometria_y_no_oculta_incumplimientos():
    from tests.test_r52_piezas import FISICOS

    catalogo = modulo("muebles_catalogo")
    for tipo in FISICOS:
        datos = {**catalogo.definicion(tipo), "position": (0, 0)}
        _c, v, _p = modulo("muebles_modelo").solido(datos)
        escalada = {
            **datos,
            **{c: datos[c] * 0.55 for c in ("width", "depth", "height")},
            "detalle_escala": [0.55] * 3,
        }
        _c, nuevo, _p = modulo("muebles_modelo").solido(escalada)
        assert nuevo == pytest.approx(v * 0.55**3, rel=1e-8), tipo
