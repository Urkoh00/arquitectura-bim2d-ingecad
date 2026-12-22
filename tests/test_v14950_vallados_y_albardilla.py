# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: v1.49.50: barandilla de vidrio, vallado de malla y albardilla del antepecho (DEFENSA).
import pytest

from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import defensas as DF
from arquitectura_ingecad.architectural import metadata
from arquitectura_ingecad.exchange import build
from arquitectura_ingecad.geom.solids import face_volume
from tests.escenario_auditoria4 import Sesion


def _defensa(s, a, b, tipo, **extra):
    d = DF.defaults(tipo)
    return s.aplicar(A.create_wall(a, b, d["thickness"], d["height"], wall_category="defensa",
                                   defense_type=tipo, **extra), kind="wall")


def _elementos(s):
    return build(s.d.doc)["elements"]


def _cerrado(e):
    caras = [(f["outer"], f.get("holes", [])) if isinstance(f, dict) else (f[0], f[1]) for f in e["faces"]]
    return face_volume(caras)


def test_valores_de_partida_y_huecos_fijos():
    assert DF.defaults("malla") == {"thickness": 0.05, "height": 2.0, "void_ratio": 0.9}
    assert DF.defaults("vidrio")["void_ratio"] == 0.0
    assert DF.void_ratio({"defense_type": "vidrio", "void_ratio": 0.5}) == 0.0
    assert DF.built({"defense_type": "vidrio"}) and DF.built({"defense_type": "malla"})
    assert not DF.built({"defense_type": "antepecho"})
    # Un vallado no es una barrera de protección: no avisa del DB-SUA 1.
    assert DF.sua_warning(0.8, "malla") == "" and DF.sua_warning(0.8) != ""


def test_albardilla_solo_en_antepecho():
    assert DF.coping({"defense_type": "antepecho"}) == "ninguna"
    assert DF.coping({"defense_type": "antepecho", "coping": "derecha"}) == "derecha"
    with pytest.raises(ValueError):
        DF.coping({"defense_type": "barandilla", "coping": "plana"})
    with pytest.raises(ValueError):
        DF.coping({"defense_type": "antepecho", "coping": "inclinada"})


def test_barandilla_de_vidrio_vidrio_continuo_bajo_el_pasamanos():
    with Sesion() as s:
        _defensa(s, (0, 0), (4, 0), "vidrio")
        e, = _elementos(s)
        assert (e["ifc_class"], e["enums"]["PredefinedType"]) == ("IfcRailing", "GUARDRAIL")
        # Pasamanos 0,05 × 0,05 y vidrio de 2 cm bajo él, a lo largo de 4 m.
        esperado = 4 * (0.05 * 0.05 + DF.GLASS * (1.10 - 0.05))
        assert e["volume"] == pytest.approx(esperado, rel=1e-6)
        assert _cerrado(e) == pytest.approx(e["volume"], rel=1e-6)


def test_vallado_de_malla_postes_cada_dos_metros_y_medio():
    with Sesion() as s:
        _defensa(s, (0, 0), (10, 0), "malla")
        e, = _elementos(s)
        assert e["enums"]["PredefinedType"] == "USERDEFINED"
        assert e["attributes"]["ObjectType"] == "Vallado de malla de simple torsión"
        postes = 5                                     # 10 m / 2,50: cinco postes
        esperado = postes * 0.05 * 0.05 * 2.0 + DF.MESH * 2.0 * (10 - postes * 0.05)
        assert e["volume"] == pytest.approx(esperado, rel=1e-6)
        assert _cerrado(e) == pytest.approx(e["volume"], rel=1e-6)
        assert e["psets"]["ARQ_Defensa"]["PorcentajeHuecos"] == 90.0


@pytest.mark.parametrize("clase, medio", [("plana", 0.05), ("izquierda", 0.04), ("derecha", 0.04)])
def test_albardilla_ifccovering_propio_sobre_el_antepecho(clase, medio):
    with Sesion() as s:
        # Sin vuelo (desde la 1.49.51 lo lleva por defecto; tests/test_v14951_… lo prueba).
        muro = _defensa(s, (0, 0), (4, 0), "antepecho", coping=clase, coping_overhang=0.0)
        ident = metadata(muro)["id"]
        peto, alb = _elementos(s)
        assert peto["psets"]["ARQ_Defensa"]["Albardilla"] == DF.COPINGS[clase]
        assert (alb["ifc_class"], alb["enums"]["PredefinedType"], alb["attributes"]["ObjectType"]) == (
            "IfcCovering", "USERDEFINED", "Albardilla")
        assert alb["host"] == ident and alb["id"] == ident + "-albardilla"
        assert alb["volume"] == pytest.approx(4 * 0.15 * medio, rel=1e-6)
        assert _cerrado(alb) == pytest.approx(alb["volume"], rel=1e-6)
        zs = [v[2] for f in alb["faces"] for v in (f["outer"] if isinstance(f, dict) else f[0])]
        assert min(zs) == pytest.approx(1.10)


def test_albardilla_vierte_hacia_el_lado_elegido():
    with Sesion() as s:
        _defensa(s, (0, 0), (4, 0), "antepecho", coping="izquierda", coping_overhang=0.0)
        _peto, alb = _elementos(s)
        # Dibujado hacia +X, la izquierda es +Y: allí la albardilla es más baja.
        arriba = [v for f in alb["faces"] for v in (f["outer"] if isinstance(f, dict) else f[0]) if v[2] > 1.10 + 1e-9]
        izquierda = max(v[2] for v in arriba if v[1] > 0)
        derecha = max(v[2] for v in arriba if v[1] < 0)
        assert izquierda == pytest.approx(1.13) and derecha == pytest.approx(1.15)


def test_editar_quita_la_albardilla_al_dejar_de_ser_antepecho():
    with Sesion() as s:
        muro = _defensa(s, (0, 0), (4, 0), "antepecho", coping="plana")
        assert metadata(muro)["coping"] == "plana"
        s.h.execute(A.edit_wall(muro, defense_type="barandilla"))
        assert "coping" not in metadata(muro)
        assert [e["ifc_class"] for e in _elementos(s)] == ["IfcRailing"]


def test_orden_defensa_con_vidrio_malla_y_albardilla():
    from arquitectura_ingecad.wall_tools import DefensaTool

    with Sesion() as s:
        avisos = []
        s.ctx.prompt = avisos.append
        s.ctx.echo = avisos.append
        t = DefensaTool(s.ctx)
        t.start()
        t.on_option("VI")
        assert t.bim["defense_type"] == "vidrio"
        t.on_option("H")
        assert any("no tiene huecos" in str(a) for a in avisos)
        t.on_option("MA")
        assert (t.bim["defense_type"], t.height) == ("malla", 2.0)
        t.on_option("AL")
        assert any("corona un antepecho" in str(a) for a in avisos)
        t.on_option("P")
        t.on_option("AL")
        t.on_option("D")
        assert t.bim["coping"] == "derecha"
        assert "albardilla con caída a la derecha" in t._type_label()
