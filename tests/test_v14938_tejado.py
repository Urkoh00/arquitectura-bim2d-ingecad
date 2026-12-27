# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ventanas de tejado y buhardillas: geometría, seguimiento del dibujo, contrato e IFC (v1.49.38).
import itertools
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

from arquitectura_ingecad import cubiertas as C
from arquitectura_ingecad import cubiertas_cad as CAD
from arquitectura_ingecad import cubiertas_huecos as H
from arquitectura_ingecad import cubiertas_huecos_cad as HC
from arquitectura_ingecad import exchange as X
from arquitectura_ingecad import levels as L
from arquitectura_ingecad.architectural import metadata
from arquitectura_ingecad.geom import solido_afin as A
from arquitectura_ingecad.geom.soldadura import es_estanco
from tests.escenario_auditoria4 import Sesion
from tests.test_v14934_ifc_directo import _geometria, _modelo

VENTANA = {"tipo": "ventana", "id": "v1", "xy": [9.0, 1.6]}
BUHARDILLA = {"tipo": "buhardilla", "id": "b1", "xy": [5.0, 1.2]}


def _modelo_cubierta(origen=(0.0, 0.0), grados=0.0, criterio="normal", nivel="n", desfase=2.7, pendiente=0.6):
    c, s = math.cos(math.radians(grados)), math.sin(math.radians(grados))
    girar = lambda x, y: [x * c - y * s, x * s + y * c]
    contorno = [girar(*p) for p in [(0, 0), (12, 0), (12, 10), (0, 10)]]
    modelo = C.crear_fuente(contorno, nivel_id=nivel, origen=origen, pendiente=pendiente, vuelo=0.5, criterio=criterio,
                            desfase=desfase)
    for lado in (modelo["edges"][1], modelo["edges"][3]):
        lado.update(role="gable", slope=None, overhang=0.0)
    return C.resolver(modelo), girar


def _con(modelo, girar, *piezas):
    for pieza in piezas:
        modelo = H.poner(modelo, {**pieza, "xy": girar(*pieza["xy"])})
    return modelo


# --- Geometría -------------------------------------------------------------------------

@pytest.mark.parametrize("origen", ((0.0, 0.0), (702345.12, 4301234.56)))
@pytest.mark.parametrize("grados", (0.0, 21.0, 133.0))
def test_solidos_cerrados_y_volumen_exacto(origen, grados):
    hechas = 0
    for criterio, forma, pendiente, vuelo in itertools.product(("normal", "vertical"), H.REMATES, (0.05, 0.45), (0.0, 0.25)):
        modelo, girar = _modelo_cubierta(origen, grados, criterio)
        entera = C.solido(modelo)[1]
        modelo = _con(modelo, girar, VENTANA, {**BUHARDILLA, "roof_shape": forma, "pitch": pendiente, "overhang": vuelo,
                                               "front_height": 1.4})
        for pieza, _sitio, trazado, motivo in H.resolver(modelo):
            if motivo:
                assert forma == "un_agua" and pendiente == 0.45, (pieza, motivo)
                continue
            hechas += 1
            solidos = ([c for *_x, c in trazado["piezas"]] if "piezas" in trazado
                       else [trazado["frente"], trazado["frente_entero"], *trazado["mejillas"], trazado["cubierta"]])
            for celdas in solidos:
                caras, volumen = A.frontera(celdas)
                assert volumen > 0 and es_estanco(X._faces_json(caras))[0]
        caras, volumen = C.solido(modelo)
        assert es_estanco(X._faces_json(caras))[0]
        assert entera - volumen == pytest.approx(H.perdida(modelo)["volumen"], abs=1e-6)
    assert hechas > 40


def test_la_buhardilla_apoya_en_el_faldon_y_no_lo_invade():
    """Ningún sólido de la buhardilla baja de la cara superior del faldón, y el hueco queda cubierto entero."""
    for forma in H.REMATES:
        modelo, girar = _modelo_cubierta()
        modelo = _con(modelo, girar, {**BUHARDILLA, "roof_shape": forma, "pitch": 0.1})
        (_p, sitio, trazado, motivo), = H.resolver(modelo)
        assert not motivo
        for celdas in (trazado["frente"], *trazado["mejillas"], trazado["cubierta"]):
            for poligono, bajo, _alto in celdas:
                assert min(A.altura(bajo, p) - C.cota(sitio.plano, p) for p in poligono) > -1e-9
        from arquitectura_ingecad.geom import dominio_cubierta as D
        tapado = sum(abs(D.area(r)) for c, _b, _a in trazado["cubierta"] if (r := D.interseccion(c, trazado["hueco"])))
        assert tapado == pytest.approx(D.area(trazado["hueco"]), abs=1e-9)


@pytest.mark.parametrize("pieza,texto", (
    ({**VENTANA, "xy": [0.1, 0.1]}, "se sale"), ({**VENTANA, "xy": [40, 1]}, "fuera"),
    ({**BUHARDILLA, "front_height": 2.6}, "no cabe"), ({**BUHARDILLA, "win_sill": 0.05}, "antepecho"),
    ({**BUHARDILLA, "xy": [9.0, 1.2]}, "se solapa"), ({**BUHARDILLA, "roof_shape": "un_agua", "pitch": 0.7}, "menos pendiente"),
))
def test_lo_que_no_cabe_queda_sin_abrir_y_dice_por_que(pieza, texto):
    modelo, girar = _modelo_cubierta()
    entera = C.solido(modelo)[1]
    piezas = [VENTANA, pieza] if pieza["id"] == "b1" else [pieza]
    modelo = _con(modelo, girar, *piezas)
    assert texto in H.comprobar(modelo, pieza["id"])
    esperado = H.perdida(modelo)["volumen"]
    assert entera - C.solido(modelo)[1] == pytest.approx(esperado, abs=1e-6)


@pytest.mark.parametrize("cambio", ({"width": 0}, {"width": float("nan")}, {"win_width": 5.0}, {"win_height": 3.0},
                                    {"roof_shape": "rara"}, {"win_leaves": 4}, {"front_height": 0.05}))
def test_medidas_imposibles_se_rechazan(cambio):
    with pytest.raises(ValueError):
        H.normalizar({**BUHARDILLA, **cambio})


# --- En el dibujo ----------------------------------------------------------------------

def _casa(s, origen=(0.0, 0.0), grados=0.0, piezas=(VENTANA, BUHARDILLA), muros=True):
    modelo, girar = _modelo_cubierta(origen, grados, nivel=L.load(s.d)["active"])
    cubierta = s.aplicar(CAD.crear(modelo), kind="roof")
    if muros:
        en = lambda x, y: tuple(a + b for a, b in zip(girar(x, y), origen))
        esquinas = [en(.15, .15), en(11.85, .15), en(11.85, 9.85), en(.15, 9.85)]
        for a, b in zip(esquinas, esquinas[1:] + esquinas[:1]):
            s.muro(a, b, height_constraint="roof", roof_id=metadata(cubierta)["id"])
    for pieza in piezas:
        s.aplicar(CAD.editar(cubierta, _con(CAD.leer(cubierta), girar, pieza)), kind="roof")
    return cubierta, girar


def _portador(s, ident):
    (e,) = [e for e in s.de_clase(HC.PIEZA) if metadata(e)["opening_id"] == ident]
    return e


def _piezas(cubierta):
    return {p["id"]: p for p in H.lista(CAD.leer(cubierta))}


def test_mover_copiar_y_borrar_el_dibujo_cambia_la_cubierta():
    from core import actions

    with Sesion() as s:
        cubierta, _g = _casa(s)
        ids_muros = [m["height"] for m in s.datos("wall")]
        s.h.execute(actions.move_entities([_portador(s, "v1")], 0.5, 0.2))
        assert _piezas(cubierta)["v1"]["xy"] == pytest.approx([9.5, 1.8])
        s.h.undo()
        assert _piezas(cubierta)["v1"]["xy"] == pytest.approx([9.0, 1.6])
        assert len(s.de_clase(HC.PIEZA)) == 2
        s.h.redo()
        assert _piezas(cubierta)["v1"]["xy"] == pytest.approx([9.5, 1.8])
        s.h.execute(actions.copy_entities([_portador(s, "v1")], -7.5, 0.0))
        assert len(_piezas(cubierta)) == 3 and len(s.de_clase(HC.PIEZA)) == 3
        assert sorted(p["xy"][0] for p in _piezas(cubierta).values()) == pytest.approx([2.0, 5.0, 9.5])
        s.h.execute(actions.EraseCommand([_portador(s, "b1")]))
        assert "b1" not in _piezas(cubierta) and len(_piezas(cubierta)) == 2
        s.h.undo()
        assert len(_piezas(cubierta)) == 3
        assert [m["height"] for m in s.datos("wall")] == ids_muros


def test_la_cubierta_se_lleva_sus_piezas_y_su_copia_tiene_las_suyas():
    from core import actions

    with Sesion() as s:
        cubierta, _g = _casa(s, muros=False)
        s.h.execute(actions.move_entities([cubierta], 100.0, 50.0))
        assert _piezas(cubierta)["v1"]["xy"] == pytest.approx([9.0, 1.6])
        assert metadata(_portador(s, "v1"))["anchor"] == pytest.approx([109.0, 51.6])
        # todo junto: la cubierta, los portadores y sus detalles
        s.h.execute(actions.move_entities([e for e in s.entidades()], -100.0, -50.0))
        assert metadata(_portador(s, "v1"))["anchor"] == pytest.approx([9.0, 1.6])
        for seleccion in ([cubierta], s.entidades()):
            antes = len(s.de_clase("roof"))
            s.h.execute(actions.copy_entities(list(seleccion), 20.0 * antes, 0.0))
            cubiertas = s.de_clase("roof")
            assert len(cubiertas) == 2 * antes or len(cubiertas) == antes + 1
            ids = [i for c in cubiertas for i in _piezas(c)]
            assert len(ids) == len(set(ids)) == 2 * len(cubiertas) == len(s.de_clase(HC.PIEZA))
            for c in cubiertas:
                assert sorted(p["xy"][0] for p in _piezas(c).values()) == pytest.approx([5.0, 9.0])
        s.h.undo()
        s.h.undo()
        s.h.execute(actions.EraseCommand([cubierta]))
        assert not s.de_clase(HC.PIEZA) and not s.de_clase(HC.DETALLE)
        s.h.undo()
        assert len(_piezas(cubierta)) == 2 and len(s.de_clase(HC.PIEZA)) == 2


def test_simetria_giro_y_escala_conservan_las_piezas_en_su_faldon():
    from core import actions

    with Sesion() as s:
        cubierta, _g = _casa(s, muros=False)
        volumen = C.solido(CAD.leer(cubierta))[1]
        for orden, factor in ((lambda e: actions.mirror_entities(e, (0, 0), (0, 1), keep_source=False), 1.0),
                              (lambda e: actions.rotate_entities(e, (3, 3), 40.0), 1.0),
                              (lambda e: actions.mirror_entities(e, (1, 2), (5, 3), keep_source=False), 1.0)):
            for seleccion in ([cubierta], s.entidades()):
                s.h.execute(orden(list(seleccion)))
                modelo = CAD.leer(cubierta)
                assert [m for *_x, m in H.resolver(modelo)] == ["", ""], H.resolver(modelo)
                assert C.solido(modelo)[1] == pytest.approx(volumen * factor, rel=1e-9)
                assert len(s.de_clase(HC.PIEZA)) == 2
        for _vez in range(6):
            s.h.undo()
        assert _piezas(cubierta)["v1"]["xy"] == pytest.approx([9.0, 1.6])
        with_copy = actions.mirror_entities([cubierta], (-1, 0), (-1, 1), keep_source=True)
        s.h.execute(with_copy)
        assert len(s.de_clase("roof")) == 2 and len(s.de_clase(HC.PIEZA)) == 4


def test_otra_simetria_despues_de_deshacer_la_primera():
    """IngeCAD deshace una simetría sin devolver su marco: la siguiente partía del equivocado."""
    from core import actions

    for piezas in ((), (VENTANA,)):
        with Sesion() as s:
            cubierta, _g = _casa(s, piezas=piezas, muros=False)
            espejo = lambda: actions.mirror_entities([cubierta], (0, 0), (0, 1), keep_source=False)
            s.h.execute(espejo())
            s.h.undo()
            s.h.execute(actions.move_entities([cubierta], 5.0, 0.0))
            assert CAD.leer(cubierta)["origin_xy"] == pytest.approx([5.0, 0.0])
            s.h.execute(espejo())
            assert len(H.lista(CAD.leer(cubierta))) == len(s.de_clase(HC.PIEZA)) == len(piezas)
            if piezas:
                s.h.undo()
                portador = _portador(s, "v1")
                s.h.execute(actions.mirror_entities([portador], (0, 0), (0, 1), keep_source=False))
                s.h.undo()
                s.h.execute(actions.move_entities([_portador(s, "v1")], -1.0, 0.0))
                assert _piezas(cubierta)["v1"]["xy"] == pytest.approx([8.0, 1.6])


def test_una_cubierta_sin_piezas_no_cambia():
    with Sesion() as s:
        cubierta, _g = _casa(s, piezas=())
        datos = metadata(cubierta)
        assert H.CLAVE not in datos and HC.DIBUJADAS not in datos
        assert HC.CAPA not in s.d.doc.layers
        roof, = [e for e in X.build(s.d.doc)["elements"] if e["ifc_class"] == "IfcRoof"]
        assert "openings" not in roof and roof["quantities"]["NetArea"] == roof["quantities"]["GrossArea"]


def test_si_deja_de_caber_avisa_y_no_se_exporta():
    from core import actions

    with Sesion() as s:
        cubierta, _g = _casa(s)
        s.h.execute(actions.move_entities([_portador(s, "v1")], -9.0, -1.6))
        assert "se sale" in s.d._arq_aviso_cubiertas
        assert _piezas(cubierta)["v1"]["xy"] == pytest.approx([0.0, 0.0])
        assert not [e for e in X.build(s.d.doc)["elements"] if e["id"] == "v1"]


# --- Contrato e IFC ---------------------------------------------------------------------

@pytest.mark.parametrize("origen,grados", (((0.0, 0.0), 0.0), ((702345.12, 4301234.56), 21.0)))
def test_ifc_valido_con_huecos_y_rellenos(tmp_path, origen, grados):
    with Sesion() as s:
        _casa(s, origen, grados)
        contrato, ifc, _avisos = _modelo(s, tmp_path / "tejado.ifc")
        X.comprobar_estanqueidad(contrato)
        por_id = {e["id"]: e for e in contrato["elements"]}
        assert {"v1", "b1-frente", "b1-ventana", "b1-lateral-1", "b1-lateral-2", "b1-cubierta"} <= por_id.keys()
        ventana = ifc.by_guid(por_id["v1"]["guid"])
        assert ventana.is_a("IfcWindow") and ventana.PredefinedType == "SKYLIGHT"
        hueco = ventana.FillsVoids[0].RelatingOpeningElement
        assert hueco.VoidsElements[0].RelatingBuildingElement.is_a("IfcRoof")
        delante = ifc.by_guid(por_id["b1-ventana"]["guid"])
        assert delante.FillsVoids[0].RelatingOpeningElement.VoidsElements[0].RelatingBuildingElement.Name.startswith("Frente")
        assert len(ifc.by_type("IfcRelVoidsElement")) == 3
        _geometria(contrato, ifc)


def test_llega_a_ingetrazo_con_sus_huecos(tmp_path):
    with Sesion() as s:
        _casa(s)
        contrato = X.build(s.d.doc)
    ruta = tmp_path / "e.arqbim"
    ruta.write_text(json.dumps(contrato), encoding="utf-8")
    hecho = subprocess.run([sys.executable, "-X", "utf8", "-I", str(Path(__file__).with_name("escenario_v14938_tejado.py")), str(ruta)],
                           capture_output=True, text=True, encoding="utf-8", timeout=180, check=False)
    assert hecho.returncode == 0, hecho.stderr[-1500:]


# --- Estructura, energía, fases y mediciones ---------------------------------------------

def test_los_pares_se_interrumpen_en_el_hueco_y_se_avisa():
    from arquitectura_ingecad import cubiertas_estructura as E
    from arquitectura_ingecad import quality

    from core import actions

    with Sesion() as s:
        cubierta, girar = _casa(s, piezas=())
        modelo = CAD.leer(cubierta)
        modelo["structure"] = {**E.configuracion(), "enabled": True, "pares": True, "spacing_s": 0.6}
        s.aplicar(CAD.editar(cubierta, modelo), kind="roof")
        antes = len(E.generar(CAD.leer(cubierta)))
        s.aplicar(CAD.editar(cubierta, _con(CAD.leer(cubierta), girar, BUHARDILLA)), kind="roof")
        barras = E.generar(CAD.leer(cubierta))
        assert len(barras) > antes
        hueco = H.resolver(CAD.leer(cubierta))[0][2]["hueco"]
        for barra in barras:
            medio = [(barra["a"][i] + barra["b"][i]) / 2 for i in (0, 1)]
            assert barra["role"] != "par" or not C.D.contiene(medio, hueco)
        textos = lambda: " ".join(map(str, quality.audit_architecture(s.d)["incidencias"]))
        # Desde la v1.49.39 los recogen dos brochales; solo se avisa si faltan.
        assert sum(b["role"] == "brochal" for b in barras) == 2 and "sin brochal" not in textos()
        modelo = CAD.leer(cubierta)
        modelo["structure"]["brochales"] = False
        s.aplicar(CAD.editar(cubierta, modelo), kind="roof")
        assert "sin brochal" in textos()
        s.h.execute(actions.move_entities([_portador(s, "b1")], 1.0, 0.0))
        assert E.generar(CAD.leer(cubierta)) and _piezas(cubierta)["b1"]["xy"][0] == pytest.approx(6.0)


def test_la_envolvente_cuenta_las_piezas_y_no_da_por_cumplido_lo_que_falta():
    from arquitectura_ingecad import he_global_modelo as G

    with Sesion() as s:
        cubierta, girar = _casa(s)
        s.recinto((6.0, 5.0), "Estar")
        medicion = G.medir(s.d.doc)
        nombres = {h["descripcion"]: h for h in medicion["huecos"]}
        assert nombres["Ventana de tejado 0,78 × 1,18"]["area"] == pytest.approx(0.78 * 1.18)
        assert all(h["U"] is None and h["motivo"] for h in nombres.values()) and len(nombres) == 2
        techo = sum(o["area"] for o in medicion["opacos"] if o["descripcion"].startswith("Techo"))
        planta = H.perdida(CAD.leer(cubierta))["area_planta"]
        sala, = G._salas(s.d.doc, _red(s), [])
        assert techo == pytest.approx(sala["area"] - planta, abs=1e-4)
        opaco, = [o for o in medicion["opacos"] if "Paredes" in o["descripcion"]]
        assert opaco["area"] > 5 and opaco["U"] is None
        modelo = H.poner(CAD.leer(cubierta), {**_piezas(cubierta)["b1"], "u_value": 1.4, "u_opaque": 0.3})
        s.aplicar(CAD.editar(cubierta, modelo), kind="roof")
        opaco, = [o for o in G.medir(s.d.doc)["opacos"] if "Paredes" in o["descripcion"]]
        assert opaco["U"] == 0.3


# --- Órdenes, ficha y agarres ------------------------------------------------------------

def _orden(s, clase, recibidos=None):
    ctx = s.ctx
    ctx.prompt = (recibidos if recibidos is not None else []).append
    ctx.finish = lambda: None
    ctx.services = None
    herramienta = clase(ctx)
    herramienta.start()
    return herramienta


@pytest.mark.parametrize("tipo", sorted(H.TIPOS))
def test_orden_por_texto_coloca_varias_y_recuerda_las_medidas(tipo):
    from arquitectura_ingecad import cubiertas_huecos_tools as HT

    with Sesion() as s:
        cubierta, _g = _casa(s, piezas=())
        orden = _orden(s, HT.VentanaTejadoTexto if tipo == "ventana" else HT.BuhardillaTexto)
        while orden._campos_texto is not None:
            campo = orden._campos_texto[orden._indice_texto]
            if campo.clave == "width":
                assert orden.on_option("1,55" if tipo == "buhardilla" else "0,94")
            else:
                orden.on_enter()
        assert len(orden.preview_segments((4.0, 1.2))) > 6 and not orden.preview_segments((40.0, 1.2))
        fondo = len(s.h._undo) if hasattr(s.h, "_undo") else None
        orden.on_point((4.0, 1.2))
        orden.on_point((8.0, 1.2))
        orden.on_point((8.1, 1.2))
        assert "se solapa" in s.avisos[-1]
        assert len(_piezas(cubierta)) == 2
        assert {p["width"] for p in _piezas(cubierta).values()} == {1.55 if tipo == "buhardilla" else 0.94}
        s.h.undo()
        assert len(_piezas(cubierta)) == 1, fondo
        assert s.d._arq_piezas_tejado[tipo]["width"] in (1.55, 0.94)


@pytest.mark.parametrize("pieza", (VENTANA, BUHARDILLA))
def test_la_ficha_lee_lo_que_muestra(pieza):
    from PySide6.QtWidgets import QApplication

    from arquitectura_ingecad import cubiertas_huecos_tools as HT

    app = QApplication.instance() or QApplication([])
    datos = H.normalizar(pieza)
    ficha, leer = HT.formulario(type("C", (), {"services": None})(), datos)
    assert leer() == datos
    assert set(ficha._arq) == {c.clave for c in HT.campos(pieza["tipo"])} == set(H.INICIALES[pieza["tipo"]]) - {"tipo"}
    ficha._arq["width"].setValue(1.9)
    ficha._arq["u_value"].setText("1,3")
    assert leer()["width"] == 1.9 and leer()["u_value"] == 1.3
    ficha.resize(470, 800)
    assert not ficha.grab().isNull()
    app.processEvents()


def test_el_agarre_lleva_la_pieza_solo_a_donde_cabe():
    from arquitectura_ingecad import cubiertas_huecos_tools as HT

    with Sesion() as s:
        cubierta, _g = _casa(s)
        portador, agarre = _portador(s, "v1"), HT.AgarrePieza()
        assert agarre.grips(portador) == [(9.0, 1.6, HT.AgarrePieza.PAPEL)]
        antes = [tuple(p) for p in portador.get_points("xy")]
        for destino in ((9.3, 2.0), (2.0, 2.0)):
            agarre.move(portador, destino)
            ahora = [tuple(p) for p in portador.get_points("xy")]
            assert ahora[0] == pytest.approx((antes[0][0] + destino[0] - 9.0, antes[0][1] + destino[1] - 1.6))
        portador.set_points(antes, format="xy")
        s.h.execute(agarre.drop(s.ctx, portador, (2.0, 2.0)))
        assert _piezas(cubierta)["v1"]["xy"] == pytest.approx([2.0, 2.0])
        s.h.execute(agarre.drop(s.ctx, _portador(s, "v1"), (5.0, 2.0)))
        assert "se solapa" in s.avisos[-1] and _piezas(cubierta)["v1"]["xy"] == pytest.approx([2.0, 2.0])


def _red(s):
    from arquitectura_ingecad.geom.bands import solve_records

    muros, pilares, _h, _a = X.read_model(s.d.doc)
    return solve_records(muros, pilares)


def test_mediciones_fases_e_interferencias():
    from arquitectura_ingecad import interferencias, mediciones

    with Sesion() as s:
        _casa(s)
        contrato = X.build(s.d.doc)
        grupos, _avisos = mediciones.medir(s.d.doc)
        resumenes = " | ".join(g.resumen for g in grupos)
        assert "Ventana de tejado" in resumenes and "Pared de buhardilla de 0,15 m" in resumenes
        assert "Cubierta de buhardilla a dos aguas" in resumenes
        roof = next(e for e in contrato["elements"] if e.get("openings") and e["ifc_class"] == "IfcRoof")
        assert roof["quantities"]["NetArea"] < roof["quantities"]["GrossArea"]
        encontradas = interferencias.detectar(contrato)
        assert not [c for c in encontradas if "b1" in str(c) or "v1" in str(c)]
