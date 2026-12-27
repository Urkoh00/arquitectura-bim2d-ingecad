# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: contraventanas y persianas, nombres útiles en el IFC y apertura elegida sobre dibujos (v1.49.36).
import itertools
import math

import pytest

from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import exchange as X
from arquitectura_ingecad import mediciones as M
from arquitectura_ingecad import openings as OP
from arquitectura_ingecad import protecciones as PT
from arquitectura_ingecad.geom import junctions as J
from arquitectura_ingecad.geom.soldadura import es_estanco
from tests.escenario_auditoria4 import Sesion
from tests.test_v14934_ifc_directo import _geometria, _modelo

VENTANA = dict(type="window", width=1.2, sill=0.9, height=1.2, sill_kind="alfeizar")
PUERTA = dict(type="door", width=1.2, sill=0.0, height=2.1)
ELECCIONES = [dict(proteccion="persiana", proteccion_cajon=c, proteccion_cierre=b) for c in PT.CAJONES for b in (0.0, 0.4, 1.0)]
ELECCIONES += [dict(proteccion=k, proteccion_apertura=a, proteccion_hojas=h, proteccion_cierre=c)
               for k in ("contraventana", "mallorquina") for a in PT.APERTURAS
               for h in ((0, 1, 2) if a == "corredera" else (1, 2, 3, 4)) for c in (0.0, 1.0)]


def _muro(espesor=0.30):
    return J.Wall("m", (1.0, 2.0), (7.0, 4.0), espesor, "eje")


def _registro(medidas, **datos):
    return {"id": "h", "kind": "opening", "wall_id": "m", "offset": 2.0, "leaves": 2, **medidas, **datos}


def _volumen(caras):
    """Volumen con signo: positivo solo si todas las caras miran hacia fuera."""
    suma = 0.0
    for exterior, huecos in caras:
        for anillo in (exterior, *huecos):
            a = anillo[0]
            for b, c in zip(anillo[1:], anillo[2:]):
                suma += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
                         + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6
    return suma


def _cajas(pieza):
    pieza = pieza.get("unrolled", pieza)
    if "box" in pieza:
        return [pieza["box"]]
    if "boxes" in pieza:
        return pieza["boxes"]
    contorno, huecos, p, q = pieza["prism"]
    (x0, z0), (x1, z1), (u0, v0), (u1, v1) = contorno[0], contorno[2], huecos[0][0], huecos[0][2]
    return [(x0, u0, p, q, z0, z1), (u1, x1, p, q, z0, z1), (u0, u1, p, q, z0, v0), (u0, u1, p, q, v1, z1)]


# --- Geometría ---------------------------------------------------------------------

@pytest.mark.parametrize("medidas", (VENTANA, PUERTA), ids=("ventana", "puerta"))
@pytest.mark.parametrize("lado,bisagra", list(itertools.product((1, -1), (0, 1))))
def test_solidos_cerrados_y_sin_solapes(medidas, lado, bisagra):
    muro, hechos = _muro(), 0
    for ajuste, tapajuntas, eleccion in itertools.product(("interior", "centrada", "exterior"), (0.0, 0.07), ELECCIONES):
        r = _registro(medidas, side=lado, hinge=bisagra, face=ajuste, tapajuntas_ancho=tapajuntas, **eleccion)
        if ajuste == "exterior" and eleccion["proteccion"] == "persiana" and eleccion["proteccion_cajon"] != "exterior":
            with pytest.raises(ValueError, match="necesita 3 cm"):
                PT.piezas(muro, r, 0.0)
            continue
        piezas = PT.piezas(muro, r, 0.0)
        for pieza in piezas:
            caras, _partes, volumen = X._solidos([pieza], muro, 0.0)
            assert es_estanco(X._faces_json(caras))[0], pieza["name"]
            assert _volumen(caras) == pytest.approx(volumen, abs=1e-9), pieza["name"]
        s0, s1, z0, z1 = 2.0, 3.2, r["sill"], r["sill"] + r["height"]
        ajenas = [("muro", (a, b, muro.lo, muro.hi, c, d)) for a, b, c, d in
                  ((-1, s0, 0, 3), (s1, 9, 0, 3), (s0, s1, -1, z0), (s0, s1, z1, 3))]
        ajenas += [(p["name"], c) for p in OP.carpentry_parts(muro, r, 0.0) for c in _cajas(p)]
        propias = [(p["name"], c) for p in piezas for c in _cajas(p)]
        for k, (nombre, a) in enumerate(propias):
            for otro, b in ajenas + propias[k + 1:]:
                solape = min(min(a[2 * i + 1], b[2 * i + 1]) - max(a[2 * i], b[2 * i]) for i in range(3))
                assert solape <= 1e-7 or nombre == otro, (nombre, otro, r)
        hechos += 1
    assert hechos > 100


def test_el_cajon_compacto_baja_el_cerco_y_el_exterior_no():
    muro = _muro()
    libre = OP.limites_verticales_hoja(OP.normalise(_registro(VENTANA)))[1]
    compacto = OP.limites_verticales_hoja(OP.normalise(_registro(VENTANA, proteccion="persiana", proteccion_alto_cajon=0.2)))[1]
    fuera = OP.limites_verticales_hoja(OP.normalise(_registro(VENTANA, proteccion="persiana", proteccion_cajon="exterior")))[1]
    assert libre - compacto == pytest.approx(0.2) and fuera == libre
    cerco = next(p for p in OP.carpentry_parts(muro, _registro(VENTANA, proteccion="persiana"), 0.0) if p["role"] == "frame")
    assert max(z for _s, z in cerco["prism"][0]) == pytest.approx(1.9)


def test_hojas_abiertas_a_cada_lado_y_plegadas():
    muro = _muro()
    r = _registro(VENTANA, proteccion="contraventana", side=1)
    marcos = [p["prism"] for p in PT.piezas(muro, r, 0.0) if p["role"] == "shutter"]
    assert len(marcos) == 2                                             # 1,20 m: dos hojas
    assert [min(v[0] for v in m[0]) < 2.0 for m in marcos] == [True, False]
    assert all(m[3] < muro.lo for m in marcos)                          # por delante de la fachada
    plegada = [p["prism"] for p in PT.piezas(muro, {**r, "proteccion_hojas": 4}, 0.0) if p["role"] == "shutter"]
    assert len({round(m[2], 4) for m in plegada}) == 2                  # dos capas en cada lado
    assert PT.alcance(OP.normalise(r)) == pytest.approx((0.6, 0.6))
    assert PT.alcance(OP.normalise({**r, "proteccion_cierre": 1.0})) == (0.0, 0.0)


@pytest.mark.parametrize("datos,motivo", (
    (dict(proteccion="toldo"), "Protección"),
    (dict(proteccion="contraventana", proteccion_hojas=5), "Hojas"),
    (dict(proteccion="contraventana", proteccion_apertura="corredera", proteccion_hojas=3), "Hojas"),
    (dict(proteccion="contraventana", proteccion_cierre=0.5), "abierta"),
    (dict(proteccion="persiana", proteccion_cierre=1.5), "Cierre"),
    (dict(proteccion="persiana", proteccion_alto_cajon=float("nan")), "cajón"),
    (dict(proteccion="persiana", proteccion_cajon="otro"), "Cajón"),
))
def test_datos_imposibles(datos, motivo):
    with pytest.raises(ValueError, match=motivo):
        OP.normalise(_registro(VENTANA, **datos))


def test_muro_curvo_admite_persiana_y_no_contraventana():
    curvo = J.Wall("m", (0.0, 0.0), (6.0, 0.0), 0.30, "eje", bulge=0.2)
    assert PT.piezas(curvo, _registro(VENTANA, proteccion="persiana", proteccion_cierre=0.5), 0.0)
    for datos in (dict(proteccion="contraventana"), dict(proteccion="persiana", proteccion_cajon="exterior")):
        with pytest.raises(ValueError, match="muro"):
            PT.piezas(curvo, _registro(VENTANA, **datos), 0.0)


def test_sin_proteccion_el_registro_no_cambia():
    antes = OP.normalise(_registro(VENTANA))
    assert not any(clave in antes for clave in PT.CLAVES)
    assert OP.normalise(_registro(VENTANA, proteccion="ninguna", proteccion_cajon="dintel")) == antes


# --- Modelo, IFC y mediciones ------------------------------------------------------

def _casa(s, **proteccion):
    m = s.muro((0, 0), (8, 0), 0.30, type_name="Fachada ladrillo visto 30 cm", wall_category="fachada")
    s.muro((8, 0), (8, 5), 0.30)
    s.muro((8, 5), (0, 5), 0.30)
    s.muro((0, 5), (0, 0), 0.30)
    s.muro((4, 0), (4, 5), 0.10, wall_category="particion")
    for x in (1.2, 5.2):
        s.aplicar(A.create_opening(m, x, 1.2, 0.9, 1.2, kind="window", **proteccion), kind="opening")
    return m


@pytest.mark.parametrize("proteccion", (
    dict(proteccion="mallorquina"), dict(proteccion="contraventana", proteccion_apertura="corredera"),
    dict(proteccion="persiana", proteccion_cierre=0.4), dict(proteccion="persiana", proteccion_cajon="exterior")),
    ids=("mallorquina", "corredera", "compacto", "exterior"))
def test_ifc_valido_con_su_elemento(tmp_path, proteccion):
    with Sesion() as s:
        _casa(s, **proteccion)
        contrato, modelo, _avisos = _modelo(s, tmp_path / "p.ifc")
        _geometria(contrato, modelo)
        grupos, _issues = M.medir(s.d.doc)
    elementos = modelo.by_type("IfcShadingDevice")
    assert len(elementos) == 2 and {e.PredefinedType for e in elementos} == {"SHUTTER"}
    nombre = PT.NOMBRES[proteccion["proteccion"]]
    assert all(e.Name.startswith(nombre + " de ") for e in elementos)
    en_contrato = [e for e in contrato["elements"] if e["ifc_class"] == "IfcShadingDevice"]
    ventanas = {e["id"] for e in contrato["elements"] if e["ifc_class"] == "IfcWindow"}
    assert {e["host"] for e in en_contrato} == ventanas
    partida = next(g for g in grupos if g.clave.startswith("proteccion|"))
    assert len(partida.medidas) == 2 and partida.resumen.startswith(nombre) and "1,20 × 1,20" in partida.resumen


def test_nombres_utiles(tmp_path):
    with Sesion() as s:
        m = _casa(s)
        s.aplicar(A.create_opening(m, 3.0, 0.8, 0.0, 2.1, kind="door", mark="P1"), kind="opening")
        s.recinto((2, 2), "Salón")
        contrato, modelo, _avisos = _modelo(s, tmp_path / "n.ifc")
    muros = sorted(w.Name for w in modelo.by_type("IfcWall"))
    assert muros.count("Fachada ladrillo visto 30 cm") == 1 and "Partición de 0,10 m" in muros
    assert "Muro" not in muros
    assert modelo.by_type("IfcDoor")[0].Name == "P1 · 0,80 × 2,10"
    assert {w.Name for w in modelo.by_type("IfcWindow")} == {"Ventana · 1,20 × 1,20"}
    recinto = modelo.by_type("IfcSpace")[0]
    assert recinto.Name.endswith("· Salón") and recinto.LongName == "Salón"
    assert next(e for e in contrato["elements"] if e["ifc_class"] == "IfcSpace")["name"] == "Salón"


def test_el_nombre_puesto_por_el_usuario_manda():
    with Sesion() as s:
        m = s.muro((0, 0), (5, 0), 0.30, name="Muro de la calle", type_name="Fachada")
        s.aplicar(A.create_opening(m, 1, 1.2, 0.9, 1.2, kind="window", name="Mirador"), kind="opening")
        nombres = {e["name"] for e in X.build(s.d.doc)["elements"]}
    assert nombres == {"Muro de la calle", "Mirador"}


def test_editar_quitar_y_deshacer():
    with Sesion() as s:
        _casa(s)
        ventana = next(e for e in s.d.doc.modelspace() if (A.metadata(e) or {}).get("kind") == "opening")
        s.aplicar(A.edit_opening(ventana, proteccion="persiana", proteccion_cierre=0.5))
        datos = A.metadata(ventana)
        assert datos["proteccion"] == "persiana" and datos["he_proteccion"] == "persiana"
        assert datos["proteccion_material"] == "Aluminio"
        s.aplicar(A.edit_opening(ventana, width=1.0))
        assert A.metadata(ventana)["proteccion_cierre"] == 0.5           # otra edición la conserva
        s.aplicar(A.edit_opening(ventana, proteccion="ninguna"))
        datos = A.metadata(ventana)
        assert "proteccion" not in datos and datos["he_proteccion"] == "ninguna"


def test_avisa_si_la_hoja_abierta_choca():
    with Sesion() as s:
        m = s.muro((0, 0), (8, 0), 0.30)
        for x in (1.0, 2.5):
            s.aplicar(A.create_opening(m, x, 1.2, 0.9, 1.2, kind="window", proteccion="contraventana"), kind="opening")
        avisos = X.build(s.d.doc)["issues"]
        from arquitectura_ingecad.quality import audit_architecture
        informe = audit_architecture(s.d)
        choques = [x for x in informe["localizables"] if "choca con otra" in x["text"]]
        assert len(choques) == 2 and all(len(x["handles"]) == 1 for x in choques)
    assert any("choca con otra carpintería" in a for a in avisos)


def test_fase_de_reforma_sigue_a_la_ventana():
    from arquitectura_ingecad.fases import aplicar_al_contrato

    elementos = [{"id": "v", "params": {}}, {"id": "v-proteccion", "params": {"shading_of": "v"}}]
    aplicar_al_contrato({"v": {"id": "v", "kind": "opening", "fase": "demoler"}}, elementos)
    assert elementos[0].get("status") == elementos[1].get("status") is not None


# --- Vistas, memoria y térmica -------------------------------------------------------

def test_el_alzado_la_ensena_y_lleva_a_su_ventana():
    from arquitectura_ingecad.geom import vistas as V
    from arquitectura_ingecad.vistas_origen import mapa

    with Sesion() as s:
        _casa(s, proteccion="mallorquina")
        contrato = X.build(s.d.doc)
    vistos = V.vistos([e for e in contrato["elements"] if e["ifc_class"] in V.CLASES],
                      V.Camara((-1, -2), (9, -2), (4, 2), seccion=False))
    propietarios = {p for _a, _b, ident in vistos for p in ((ident,) if isinstance(ident, str) else ident)}
    protecciones = {e["id"] for e in contrato["elements"] if e["ifc_class"] == "IfcShadingDevice"}
    assert len(protecciones) == 2 and protecciones <= propietarios
    ventana = next(e["id"] for e in contrato["elements"] if e["ifc_class"] == "IfcWindow")
    assert mapa(contrato, {ventana: object()})[ventana + "-proteccion"] == (ventana,)


def test_la_memoria_separa_tipos_pero_no_por_la_posicion():
    from arquitectura_ingecad import memoria_carpinteria as MC

    muro = _muro()

    def igual(a, b):
        return MC.iguales(MC.definir(muro, _registro(VENTANA, **a)), MC.definir(muro, _registro(VENTANA, **b)))
    assert not igual({}, dict(proteccion="mallorquina"))
    assert not igual(dict(proteccion="contraventana"), dict(proteccion="mallorquina"))
    assert igual(dict(proteccion="mallorquina"), dict(proteccion="mallorquina", proteccion_cierre=1.0))
    assert "proteccion" not in MC.definir(muro, _registro(VENTANA))


def test_capialzado_segun_el_cajon():
    assert PT.tiene_capialzado({"type": "window", "he_proteccion": "persiana"})          # dato anterior, sin dibujar
    for cajon, espera in (("compacto", True), ("dintel", True), ("exterior", False)):
        assert PT.tiene_capialzado(OP.normalise(_registro(VENTANA, proteccion="persiana", proteccion_cajon=cajon))) is espera


# --- Láminas y fichas ------------------------------------------------------------------

@pytest.mark.parametrize("tipo", ("door", "window"))
def test_cada_dibujo_de_la_lamina_es_distinto_y_valido(tipo):
    from arquitectura_ingecad import lamina_aperturas as L

    vistos = []
    for _titulo, valores in L.APERTURAS[tipo]:
        assert valores["operation"] in OP.OPERATIONS[tipo]
        trazos = L.trazos(tipo, valores)
        assert trazos and trazos not in vistos
        assert all(math.isfinite(v) for puntos, _c, _p in trazos for punto in puntos for v in punto)
        vistos.append(trazos)
    titulos = [t for t, _v in L.APERTURAS[tipo]]
    assert len(set(titulos)) == len(titulos)


def test_la_ficha_se_rellena_con_los_dibujos():
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from arquitectura_ingecad import bim_dialogs as B

    app = widgets.QApplication.instance() or widgets.QApplication([])
    assert app is not None

    with Sesion() as s:
        cuadro, leer = B.carpentry_form(s.ctx, {"type": "window", "width": 1.2, "height": 1.2, "sill": 0.9})
        control = cuadro._arq
        botones = {b.text(): b for b in control["dibujos"].botones()}
        botones["Corredera triple"].click()
        assert (leer()["operation"], leer()["leaves"]) == ("SLIDING", 3)
        assert botones["Corredera triple"].isChecked() and not botones["Dos hojas"].isChecked()
        {b.text(): b for b in control["dibujos_proteccion"].botones()}["Mallorq. corredera"].click()
        datos = leer()
        assert (datos["proteccion"], datos["proteccion_apertura"]) == ("mallorquina", "corredera")
        assert datos["proteccion_material"] == "Madera" and datos["he_proteccion"] == "contraventana"
        control["proteccion"].setCurrentIndex(control["proteccion"].findData("persiana"))
        control["proteccion_bajada"].setValue(35)
        datos = leer()
        assert datos["proteccion_cierre"] == pytest.approx(0.35) and datos["proteccion_material"] == "Aluminio"
        control["proteccion"].setCurrentIndex(control["proteccion"].findData("ninguna"))
        assert leer()["proteccion"] == leer()["he_proteccion"] == "ninguna"
        control["typ"].setCurrentIndex(control["typ"].findData("door"))
        assert [b.text() for b in control["dibujos"].botones()][0] == "Abatible" and len(control["dibujos"].botones()) == 4
        cuadro.deleteLater()


def test_tipologia_lleva_y_retira_la_proteccion():
    from arquitectura_ingecad import tipologias as T

    con = OP.normalise(_registro(VENTANA, proteccion="persiana"))
    sin = OP.normalise(_registro(VENTANA))
    assert T.desde_elemento("hueco", con, "V")["values"]["proteccion"] == "persiana"
    assert T.desde_elemento("hueco", sin, "V")["values"]["proteccion"] == "ninguna"


def test_ingetrazo_la_recibe_y_la_exporta(tmp_path):
    import json
    import os
    import subprocess
    import sys
    from pathlib import Path

    if not os.environ.get("INGETRAZO_SRC"):
        pytest.skip("IngeTrazo no está disponible")
    with Sesion() as s:
        _casa(s, proteccion="mallorquina")
        contrato = X.build(s.d.doc)
    ruta = tmp_path / "casa.arqbim"
    ruta.write_text(json.dumps(contrato), encoding="utf-8")
    hecho = subprocess.run([sys.executable, "-X", "utf8", "-I", str(Path(__file__).with_name("escenario_v14936_proteccion.py")), str(ruta)],
                           capture_output=True, text=True, encoding="utf-8", timeout=180, check=False)
    assert hecho.returncode == 0, hecho.stderr[-1500:]
