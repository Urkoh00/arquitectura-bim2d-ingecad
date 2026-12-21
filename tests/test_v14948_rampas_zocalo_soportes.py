# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: v1.49.48: pendiente transversal, zócalo de protección, montantes y barrotes de la rampa.
import math

import pytest

from arquitectura_ingecad import rampas as RA
from arquitectura_ingecad import rampas_pasamanos as P
from arquitectura_ingecad.geom.solids import face_volume


def _datos(**v):
    d = RA.normalizar({"rise": 0.9, "radius": 8.0, **v})
    d["id"], d["position"] = "r1", (2.0, 3.0)
    return d


def _estados(d):
    return {c: e for c, _v, _l, e in RA.comprobaciones(d)}


def test_pendiente_transversal_accesible_hasta_el_2_por_ciento():
    assert _estados(_datos(cross_slope=2.0))["Pendiente transversal"] == "CUMPLE"
    assert _estados(_datos(cross_slope=2.5))["Pendiente transversal"] == "INCUMPLE"
    assert "Pendiente transversal" not in _estados(_datos(cross_slope=4.0, accessible=False))
    with pytest.raises(ValueError):
        _datos(cross_slope=-1.0)
    with pytest.raises(ValueError):
        _datos(cross_slope=12.0)


def test_zocalo_comprobado_en_itinerario_accesible():
    assert _estados(_datos())["Zócalo de protección"] == "REVISAR"
    assert _estados(_datos(kerb="ambos"))["Zócalo de protección"] == "CUMPLE"
    assert _estados(_datos(kerb="un_lado"))["Zócalo de protección"] == "REVISAR"
    assert _estados(_datos(kerb="ambos", kerb_height=0.05))["Zócalo de protección"] == "INCUMPLE"
    with pytest.raises(ValueError):
        _datos(kerb="ambos", kerb_height=0.6)


def test_barrera_de_proteccion_en_desniveles_de_mas_de_55_cm():
    assert _estados(_datos(railing_type="barandilla"))["Barrera de protección (desnivel > 0,55 m)"] == "CUMPLE"
    assert _estados(_datos())["Barrera de protección (desnivel > 0,55 m)"] == "REVISAR"
    assert "Barrera de protección (desnivel > 0,55 m)" not in _estados(_datos(rise=0.5))


@pytest.mark.parametrize("tipo", ["recta", "l", "u", "curva"])
def test_zocalo_cerrado_y_del_largo_del_borde(tipo):
    d = _datos(ramp_type=tipo, kerb="ambos")
    for lado in ("izquierdo", "derecho"):
        borde = P.bordes(d)[lado]
        largo = math.fsum(math.dist(a[:2], b[:2]) for a, b in zip(borde, borde[1:]))
        caras, dentro = P.zocalo_local(d, lado)
        # Banda de 5 × 10 cm: el inglete cambia algo el volumen en los giros.
        assert face_volume([(c, []) for c in caras]) == pytest.approx(largo * 0.05 * 0.10, rel=0.02)
        assert len(dentro) == len(borde)


def test_zocalo_es_un_ifcrailing_propio_derivado_de_la_rampa():
    d = _datos(kerb="un_lado", handrails="ninguno")
    elementos = P.elementos(d)
    assert [e["id"] for e in elementos] == ["r1-zocalo-izquierdo"]
    z = elementos[0]
    assert z["ifc_class"] == "IfcRailing" and z["host"] == "r1"
    assert z["enums"]["PredefinedType"] == "USERDEFINED"
    assert z["attributes"]["ObjectType"] == "Zócalo de protección"
    assert z["volume"] > 0
    # Su cara interior se dibuja en planta.
    assert len(P.planta(d)) == 1


def _alturas_de(cajas):
    return sorted({(round(z0, 3), round(z1, 3)) for _c, z0, z1 in cajas})


def test_montantes_cada_metro_y_medio_sin_atravesar_los_pasamanos():
    d = _datos()
    cajas = P.soportes(d, "izquierdo")
    eje = P._desplazar(P.bordes(d)["izquierdo"], -P.RETRANQUEO)
    largo = P._abscisas(eje)[-1]
    # Dos piezas por montante (bajo y sobre el segundo pasamanos).
    montantes = len(cajas) // 2
    assert montantes >= math.ceil(largo / P.PASO_SOPORTE) + 1
    for contorno, z0, z1 in cajas:
        assert z1 > z0
        lados = [math.dist(a, b) for a, b in zip(contorno, contorno[1:] + contorno[:1])]
        assert lados == pytest.approx([P.MONTANTE] * 4, abs=1e-6)


def test_barrotes_con_claro_de_10_cm_como_mucho():
    d = _datos(railing_type="barandilla")
    cajas = P.soportes(d, "derecho")
    eje = P._desplazar(P.bordes(d)["derecho"], P.RETRANQUEO)
    largo = P._abscisas(eje)[-1]
    barrotes = len(cajas) // 2
    assert (largo - P.BARROTE) / max(1, barrotes - 1) <= P.CLARO + P.BARROTE + 1e-6


def test_soportes_entre_pisada_y_cara_inferior_del_pasamanos_en_un_tramo_recto():
    from arquitectura_ingecad import escaleras_pasamanos as EP

    d = _datos(rise=0.3, slope=6.0, accessible=False)       # un solo pasamanos, un solo tramo
    for contorno, z0, z1 in P.soportes(d, "izquierdo"):
        # Rampa de 6 %: el soporte de 4 cm de canto abarca 2,4 mm de desnivel.
        assert z1 - z0 == pytest.approx(d["handrail_height"] - EP.SECCION / 2 - P.HOLGURA, abs=0.004)


def test_pasamanos_con_soportes_cerrados_y_tipo_ifc():
    for tipo, clase in (("pasamanos", "HANDRAIL"), ("barandilla", "BALUSTRADE")):
        d = _datos(railing_type=tipo)
        e = P.elementos(d)[0]
        assert e["enums"]["PredefinedType"] == clase
        assert e["psets"]["ARQ_Pasamanos"]["PiezasDeSoporte"] == len(P.soportes(d, "izquierdo"))
        sin = _datos(railing_type=tipo)
        tubos = []
        for altura in P.alturas(sin):
            tubos += EP_tubo(P.recorrido(sin, "izquierdo", altura))
        cajas = P._cajas(P.soportes(d, "izquierdo"))
        assert face_volume([(c, []) for c in cajas]) > 0
        assert e["volume"] == pytest.approx(face_volume([(c, []) for c in tubos + cajas]), rel=1e-6)


def EP_tubo(puntos):
    from arquitectura_ingecad import escaleras_pasamanos as EP
    return EP._tubo(puntos)


def test_nuevos_datos_en_la_ficha_y_en_el_esquema():
    from arquitectura_ingecad import rampa_tools as RT
    from arquitectura_ingecad.esquemas_modelo import ESQUEMAS

    claves = {c.clave for c in RT.campos_edicion()}
    assert {"railing_type", "kerb", "kerb_height", "cross_slope"} <= claves
    opcionales = ESQUEMAS["ramp"]
    texto = repr(opcionales)
    for clave in ("railing_type", "kerb", "kerb_height", "cross_slope"):
        assert clave in texto
