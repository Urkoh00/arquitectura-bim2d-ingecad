# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cada pieza accesible es física, ligera y estanca; sus ayudas no generan material.
from collections import Counter
import math

import pytest
from tests.aceptacion_planos2d import cargar_perfil, modulo

cargar_perfil()
CATALOGO = modulo("muebles_catalogo")
FISICOS = (
    "inodoro_accesible",
    "lavabo_accesible",
    "barra_abatible",
    "barra_fija",
    "barra_u",
    "asidero_vertical",
    "espejo_inclinable",
    "ducha_accesible",
    "griferia_ducha_accesible",
    "asiento_abatible",
    "pulsador_asistencia",
    "senal_accesibilidad",
)
AYUDAS = (
    "giro_150",
    "giro_120",
    "simbolo_pmr",
    "plaza_pmr",
    "area_inodoro_referencia",
    "transferencia_080_120",
)


def comprobar_cierre(caras):
    soldador = modulo("geom.soldadura").Soldador()
    aristas = Counter()
    for exterior, huecos in caras:
        for lazo in [exterior, *huecos]:
            vertices = [soldador.indice(p) for p in lazo]
            for a, b in zip(vertices, vertices[1:] + vertices[:1]):
                assert a != b
                aristas[tuple(sorted((a, b)))] += 1
    assert set(aristas.values()) == {2}, {k: v for k, v in aristas.items() if v != 2}


@pytest.mark.parametrize("tipo", FISICOS)
def test_cada_pieza_accesible_es_un_solido_cerrado_con_vistas_y_anclaje(tipo):
    datos = {**CATALOGO.definicion(tipo), "position": (0, 0), "mirrored": False}
    assert datos["base"] == 0 and datos["punto_insercion"] == "superior_izquierda"
    assert not datos["solo_2d"] and datos["ifc_class"] != "IfcAnnotation"
    geometria = CATALOGO.geometria(datos)
    assert sum(len(t["points"]) for t in geometria["planta"]) <= 80
    caras, volumen, partes = modulo("muebles_modelo").solido(datos)
    assert 0 < len(caras) <= 300 and volumen > 0
    comprobar_cierre(caras)
    assert modulo("geom.solids").face_volume(caras) == pytest.approx(volumen, rel=1e-8)
    assert math.fsum(p["volume"] for p in partes) == pytest.approx(volumen)
    for vista in ("Planta", "Alzado", "Lateral", "Sección", "Axonométrica"):
        assert modulo("muebles_vistas").proyectar(datos, vista)


@pytest.mark.parametrize("tipo", AYUDAS)
def test_las_reservas_y_simbolos_son_2d_sin_volumen(tipo):
    datos = {**CATALOGO.definicion(tipo), "position": (0, 0)}
    assert datos["solo_2d"] and datos["height"] == 0
    assert CATALOGO.simbolo(datos)
    assert modulo("muebles_modelo").solido(datos) == ([], 0.0, [])


def test_ducha_enrasada_sin_borde_con_pendiente_maxima_dos_por_ciento():
    datos = {**CATALOGO.definicion("ducha_accesible"), "position": (0, 0)}
    caras, _v, _p = modulo("muebles_modelo").solido(datos)
    puntos = [p for cara, _ in caras for p in cara]
    assert max(p[2] for p in puntos) == pytest.approx(0, abs=1e-9)
    assert min(p[2] for p in puntos) == pytest.approx(-datos["height"])
    pendientes = []
    for cara, _ in caras:
        a, b, c = cara[:3]
        u = [b[i] - a[i] for i in range(3)]
        v = [c[i] - a[i] for i in range(3)]
        normal = [
            u[1] * v[2] - u[2] * v[1],
            u[2] * v[0] - u[0] * v[2],
            u[0] * v[1] - u[1] * v[0],
        ]
        if abs(normal[2]) > 1e-10:
            pendientes.append(math.hypot(*normal[:2]) / abs(normal[2]))
    assert max(pendientes) == pytest.approx(0.02, rel=1e-8)


def test_asiento_y_lavabo_respetan_las_cotas_reales_y_el_hueco_inferior():
    for tipo in ("inodoro_accesible", "asiento_abatible"):
        datos = CATALOGO.definicion(tipo)
        assert datos["asiento_altura"] == pytest.approx(0.47)
        assert not modulo("accesibilidad_bano").diagnostico(datos)
    datos = {**CATALOGO.definicion("lavabo_accesible"), "position": (0, 0)}
    caras, _v, _p = modulo("muebles_modelo").solido(datos)
    assert min(p[2] for cara, _ in caras for p in cara) >= 0.70
    assert datos["lavabo_altura"] <= 0.85 and datos["depth"] >= 0.5


def test_el_asiento_real_mide_cuarenta_por_cuarenta_no_solo_su_envolvente():
    datos = CATALOGO.definicion("asiento_abatible")
    piezas = CATALOGO.geometria(datos)["piezas"]
    asiento = next(p for p in piezas if p["nombre"] == "Asiento abatible")
    assert max(x for x, y in asiento["perfil"]) - min(
        x for x, y in asiento["perfil"]
    ) == pytest.approx(0.40)
    assert max(y for x, y in asiento["perfil"]) - min(
        y for x, y in asiento["perfil"]
    ) == pytest.approx(0.40)
    assert asiento["z1"] == pytest.approx(0.47)


def test_una_escala_vertical_no_uniforme_de_la_ducha_advierte_sin_cambiar_el_modelo():
    datos = CATALOGO.definicion("ducha_accesible")
    datos.update(height=datos["height"] * 2, detalle_escala=[1, 1, 2])
    assert any(
        "pendiente" in a for a in modulo("accesibilidad_bano").diagnostico(datos)
    )
    assert CATALOGO.validar(datos)["detalle_escala"] == [1, 1, 2]


def test_el_inodoro_tiene_asiento_anular_diferenciado_y_descarga_de_gran_superficie():
    datos = CATALOGO.definicion("inodoro_accesible")
    piezas = CATALOGO.geometria(datos)["piezas"]
    asiento = next(p for p in piezas if p["nombre"] == "Asiento anular del inodoro")
    assert asiento["material"] == "Plástico"
    assert asiento["z1"] == pytest.approx(0.47)
    pulsador = next(p for p in piezas if p["nombre"] == "Pulsador de gran superficie")
    puntos = [p for cara, _ in pulsador["caras_locales"] for p in cara]
    ancho = max(p[0] for p in puntos) - min(p[0] for p in puntos)
    alto = max(p[2] for p in puntos) - min(p[2] for p in puntos)
    assert ancho * alto >= 0.005
    # La sección del asiento conserva un hueco real, no un óvalo macizo.
    assert asiento["volumen_local"] < abs(
        modulo("geom.polygon").area(asiento["perfil"])
    ) * (asiento["z1"] - asiento["z0"])


def test_la_palanca_gerontologica_se_extiende_hacia_el_usuario():
    piezas = CATALOGO.geometria(CATALOGO.definicion("lavabo_accesible"))["piezas"]
    palanca = next(p for p in piezas if p["nombre"] == "Palanca alargada")
    assert (
        max(y for x, y in palanca["perfil"]) - min(y for x, y in palanca["perfil"])
        >= 0.20
    )
    assert any(
        p["nombre"] == "Articulación de la palanca gerontológica" for p in piezas
    )


def test_el_espejo_inclina_su_borde_superior_hacia_la_persona():
    piezas = CATALOGO.geometria(CATALOGO.definicion("espejo_inclinable"))["piezas"]
    puntos = [p for cara, _ in piezas[0]["caras_locales"] for p in cara]
    bajo, alto = min(p[2] for p in puntos), max(p[2] for p in puntos)
    posterior_bajo = max(p[1] for p in puntos if abs(p[2] - bajo) < 1e-8)
    posterior_alto = max(p[1] for p in puntos if abs(p[2] - alto) < 1e-8)
    assert posterior_alto < posterior_bajo
    assert math.degrees(
        math.atan2(posterior_bajo - posterior_alto, alto - bajo)
    ) == pytest.approx(10)


def test_la_ducha_tiene_su_griferia_al_alcance_y_rociador_representado():
    datos = CATALOGO.definicion("griferia_ducha_accesible")
    piezas = CATALOGO.geometria(datos)["piezas"]
    mando = next(p for p in piezas if p["nombre"] == "Palanca gerontológica de ducha")
    assert 0.7 <= mando["z0"] <= mando["z1"] <= 1.2
    assert any(p["nombre"] == "Ducha de mano" for p in piezas)
