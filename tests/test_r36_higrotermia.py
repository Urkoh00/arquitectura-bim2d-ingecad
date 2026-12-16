# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: R36 comprueba la higrotermia CTE DB-HE 1 — U frente a U_lim por zona y
# condensaciones por Glaser — transversal a muros y cubiertas. Las pruebas fallan
# sin el módulo arquitectura_ingecad.higrotermia.
import pytest

import arquitectura_ingecad.higrotermia as H
from arquitectura_ingecad.clima_mensual import anual


def _bib():
    return {"materiales": {
        "Mortero": {"conductividad": 1.0, "difusion_vapor": 10},
        "XPS": {"conductividad": 0.034, "difusion_vapor": 100},
        "Ladrillo": {"conductividad": 0.35, "difusion_vapor": 10},
        "Enlucido": {"conductividad": 0.30, "difusion_vapor": 6},
        "Lana": {"conductividad": 0.040, "difusion_vapor": 1},
        "ChapaExt": {"conductividad": 50.0, "difusion_vapor": 100000},
        "Teja": {"conductividad": 1.0, "difusion_vapor": 30},
    }}


# composición de exterior a interior
MURO = [("Mortero", 0.015), ("XPS", 0.06), ("Ladrillo", 0.14), ("Enlucido", 0.015)]


def test_p_sat_magnus_tetens():
    assert H.p_sat(20.0) == pytest.approx(2337.0, abs=2.0)
    assert H.p_sat(0.0) == pytest.approx(610.5, abs=0.1)
    assert H.p_sat(-5.0) == pytest.approx(401.2, abs=2.0)
    # la rama T<0 es continua con la de T≥0 en 0 °C
    assert H.p_sat(-1e-9) == pytest.approx(H.p_sat(0.0), abs=0.1)


def test_u_lim_tabla_cte():
    # CTE DB-HE 1, Tabla 3.1.1.a
    assert H.u_lim("fachada", "C") == pytest.approx(0.49)
    assert H.u_lim("fachada", "E") == pytest.approx(0.37)
    assert H.u_lim("cubierta", "alfa") == pytest.approx(0.55)
    assert H.u_lim("cubierta", "E") == pytest.approx(0.33)
    assert H.u_lim("terreno", "C") == pytest.approx(0.70)


def test_u_y_cumplimiento_por_zona():
    bib = _bib()
    rc = H.comprobar(bib, MURO, elemento="fachada", zona="C")
    assert rc["U"] == pytest.approx(0.417, abs=0.005)
    assert rc["cumple_U"] is True          # 0.417 <= 0.49
    re = H.comprobar(bib, MURO, elemento="fachada", zona="E")
    assert re["U"] == pytest.approx(rc["U"], abs=1e-9)   # U no depende de la zona
    assert re["cumple_U"] is False         # 0.417 > 0.37


def test_muro_normal_sin_condensacion():
    res = H.comprobar(_bib(), MURO, elemento="fachada", zona="C", clima=anual("Badajoz"))
    assert res["condensacion"] is False
    assert res["donde"] == []
    # el perfil de temperatura cae de interior a exterior
    temps = [t for _n, t, _ps, _p, _c in res["intercaras"]]
    assert temps == sorted(temps, reverse=True)


def test_barrera_exterior_provoca_condensacion_intersticial():
    # chapa de alto μ en la cara fría exterior + interior húmedo: condensa
    capas = [("ChapaExt", 0.001), ("Lana", 0.08), ("Ladrillo", 0.14), ("Enlucido", 0.015)]
    res = H.comprobar(_bib(), capas, elemento="fachada", zona="E", hr_i=70.0, clima=anual("Burgos"))
    assert res["condensacion"] is True
    assert any("Lana" in d for d in res["donde"])


def test_transversal_cubierta_usa_rsi_ascendente():
    # el mismo módulo vale para cubierta: Rsi=0,10 (ascendente), no 0,13 (vertical)
    bib = _bib()
    capas = [("Teja", 0.02), ("XPS", 0.08), ("Ladrillo", 0.12)]
    cub = H.comprobar(bib, capas, elemento="cubierta", zona="C")
    fac = H.comprobar(bib, capas, elemento="fachada", zona="C")
    assert cub["U_lim"] == pytest.approx(0.40)      # cubierta zona C
    assert fac["U_lim"] == pytest.approx(0.49)      # fachada zona C
    # con Rsi menor (0,10 vs 0,13) la U de la cubierta es algo mayor
    assert cub["U"] > fac["U"]


class _Ctx:
    def __init__(self):
        self.lineas = []

    def echo(self, t=""):
        self.lineas.append(str(t))


def test_comando_bibliotecahe_he(monkeypatch):
    import arquitectura_ingecad.biblioteca_termica as BT
    bib = _bib()
    bib["composiciones"] = {"Fachada tipo": {"capas": MURO}}
    monkeypatch.setattr(BT, "cargar", lambda *a, **k: bib)
    ctx = _Ctx()
    res = BT.biblioteca_he(ctx, "he", "Fachada", "tipo", "zona", "E")
    texto = "\n".join(ctx.lineas)
    assert res is not None and res["zona"] == "E"
    assert "U_lim" not in texto  # se muestra legible, no la clave cruda
    assert "NO CUMPLE" in texto and "0.37" in texto  # U=0.417 > límite E 0.37


def test_zona_proyecto_set_get():
    prev = H.zona_proyecto()
    try:
        assert H.set_zona_proyecto("d") == "D"
        assert H.zona_proyecto() == "D"
        assert H.set_zona_proyecto("alfa") == "alfa"
        with pytest.raises(ValueError):
            H.set_zona_proyecto("Z")
    finally:
        H.set_zona_proyecto(prev)


def test_comprobar_tipo_fachada():
    bib = _bib()
    tipo = {"wall_category": "fachada", "orden_capas": "exterior-interior", "layers": [
        [0.015, "Mortero"], [0.06, "XPS"], [0.14, "Ladrillo"], [0.015, "Enlucido"]]}
    res = H.comprobar_tipo(tipo, bib, zona="C")
    assert res["ok"] is True
    assert res["U"] == pytest.approx(0.417, abs=0.005)
    assert res["cumple_U"] is True
    assert res["orden_fiable"] is True
    assert "CUMPLE" in H.resumen_tipo(res)


def test_comprobar_tipo_particion_no_es_envolvente():
    tipo = {"wall_category": "particion", "layers": [[0.07, "Ladrillo"]]}
    res = H.comprobar_tipo(tipo, _bib(), zona="C")
    assert res["ok"] is False
    assert "envolvente" in res["motivo"]


def test_comprobar_tipo_material_ausente():
    tipo = {"wall_category": "fachada", "orden_capas": "exterior-interior",
            "layers": [[0.14, "Material inexistente"]]}
    res = H.comprobar_tipo(tipo, _bib(), zona="C")
    assert res["ok"] is False
    assert "faltan" in res["motivo"] and "Material inexistente" in res["motivo"]


def test_comando_bibliotecahe_zona(monkeypatch):
    import arquitectura_ingecad.biblioteca_termica as BT
    prev = H.zona_proyecto()
    try:
        ctx = _Ctx()
        BT.biblioteca_he(ctx, "zona", "D")
        assert H.zona_proyecto() == "D"
        assert any("D" in line for line in ctx.lineas)
    finally:
        H.set_zona_proyecto(prev)
