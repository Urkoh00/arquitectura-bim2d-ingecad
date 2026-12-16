# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el amueblado automático no tapa las ventanas ni pone la cama debajo si cabe en otro sitio (v1.49.27).
import pytest

from arquitectura_ingecad import architectural as MD
from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import muebles, muebles_auto, muebles_catalogo
from arquitectura_ingecad.geom import polygon as P
from arquitectura_ingecad.ventanas_recinto import franjas
from tests.escenario_auditoria4 import Sesion
from tests.test_v14927_unidades import LUGARES, _colocador, _recinto


def _habitacion(s, q, uso, ventanas, ancho=4.5, fondo=4.0):
    """Cuarto con puerta en el lado derecho y ventanas {lado: (posición, ancho, antepecho)}."""
    puntos = [(0, 0), (ancho, 0), (ancho, fondo), (0, fondo)]
    muros = [s.muro(q(a), q(b), 0.2, reference="eje") for a, b in zip(puntos, puntos[1:] + puntos[:1])]
    s.aplicar(A.create_opening(muros[1], 0.3, 0.885, 0, 2.1, kind="door"), kind="opening")
    for lado, (donde, hueco, antepecho) in ventanas.items():
        s.aplicar(A.create_opening(muros[lado], donde, hueco, antepecho, 1.2, kind="window"), kind="opening")
    recinto = _recinto(s, q((ancho / 2, fondo / 2)), uso, 0.0)
    s.aplicar(A.EditArchitecturalCommand(recinto, {**MD.metadata(recinto), "use": uso}))
    return recinto


def _tapadas(s, recinto, siempre=()):
    informe = muebles_auto.proponer(s.d.doc, recinto)
    zonas = franjas(s.d.doc, MD.metadata(recinto)["id"])
    malas = []
    for posicion, datos in informe["colocadas"]:
        piezas = P.convex_parts(muebles.puntos_planta({**datos, "position": posicion}, muebles_catalogo.contorno(datos)))
        for franja, antepecho, dintel in zonas:
            alto = datos["base"] + datos["height"] > antepecho + 1e-6 and datos["base"] < dintel
            if (alto or datos["furniture_type"] in siempre) and P.overlap_area(piezas, franja) > 1e-6:
                malas.append(datos["furniture_type"])
    return informe, malas


@pytest.mark.parametrize("grados,origen", LUGARES)
@pytest.mark.parametrize("uso,ventanas", [
    ("Dormitorio", {0: (1.2, 1.8, 0.9)}), ("Dormitorio", {2: (0.4, 2.0, 0.9), 3: (1.0, 1.5, 0.9)}),
    ("Cocina", {0: (0.5, 3.0, 1.0)}), ("Baño", {0: (0.6, 2.5, 1.0)}), ("Salón", {0: (1.0, 2.4, 0.4)})])
def test_ningun_mueble_alto_delante_de_una_ventana(grados, origen, uso, ventanas):
    with Sesion() as s:
        informe, malas = _tapadas(s, _habitacion(s, _colocador(grados, origen), uso, ventanas))
        assert informe["colocadas"] and malas == []


def test_la_cama_evita_la_ventana_si_cabe_en_otra_pared():
    with Sesion() as s:
        informe, malas = _tapadas(s, _habitacion(s, _colocador(0, (0, 0)), "Dormitorio", {0: (1.2, 2.0, 0.9)}),
                                  siempre=("cama_doble",))
        assert "cama_doble" in [d["furniture_type"] for _p, d in informe["colocadas"]] and malas == []


def test_sin_pared_libre_el_armario_se_omite_y_lo_dice():
    with Sesion() as s:
        recinto = _habitacion(s, _colocador(0, (0, 0)), "Dormitorio",
                              {0: (0.15, 4.2, 0.9), 2: (0.15, 4.2, 0.9), 3: (0.15, 3.7, 0.9)})
        informe, malas = _tapadas(s, recinto)
        assert malas == []
        assert "tapar ventanas" in dict(informe["omitidas"])["armario_exento"]
