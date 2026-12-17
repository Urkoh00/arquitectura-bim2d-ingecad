# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ventanas de tejado y de buhardilla en la memoria de carpintería y en la habitabilidad (v1.49.39).
import pytest

from arquitectura_ingecad import cubiertas_cad as CAD
from arquitectura_ingecad import cubiertas_huecos as H
from arquitectura_ingecad import cubiertas_huecos_recintos as HR
from arquitectura_ingecad import habitabilidad as HAB
from arquitectura_ingecad import memoria_modelo as MM
from arquitectura_ingecad import memoria_plano as MP
from arquitectura_ingecad import planta_recintos as PR
from arquitectura_ingecad import quality, slabs
from arquitectura_ingecad.architectural import metadata
from arquitectura_ingecad.architectural_v10 import create_opening
from tests.escenario_auditoria4 import Sesion
from tests.test_v14938_tejado import BUHARDILLA, VENTANA, _casa, _con, _piezas, _portador

MEMORIA = {"accion": "generar", "modo": "todo", "planta": "all", "agrupar": "marca", "escala": 50, "huecos": True,
           "rotulos": True, "seccion": True}


def _dos_recintos(s, **casa):
    cubierta, girar = _casa(s, **casa)
    s.muro((7.0, 0.3), (7.0, 9.7), 0.1, height_constraint="roof", roof_id=metadata(cubierta)["id"])
    return cubierta, girar, s.recinto((3.0, 5.0), "Salón"), s.recinto((10.0, 5.0), "Dormitorio")


def _recintos(s):
    return {r["nombre"].split(" — ")[0]: r for r in PR.leer(s.d.doc)["recintos"]}


def test_cada_ventana_ilumina_el_recinto_de_debajo():
    with Sesion() as s:
        _dos_recintos(s)
        r = _recintos(s)
        assert HAB.luz_y_aire(r["Salón"]) == pytest.approx((0.9, 0.9))
        assert HAB.luz_y_aire(r["Dormitorio"]) == pytest.approx((0.78 * 1.18,) * 2)


def test_a_caballo_de_dos_recintos_se_reparte_y_la_fija_no_ventila():
    with Sesion() as s:
        cubierta, girar, *_ = _dos_recintos(s, piezas=())
        pieza = {**VENTANA, "xy": [7.1, 1.6], "width": 1.2, "operation": "fija"}
        s.aplicar(CAD.editar(cubierta, _con(CAD.leer(cubierta), girar, pieza)), kind="roof")
        salon, dormitorio = (HAB.luz_y_aire(_recintos(s)[n]) for n in ("Salón", "Dormitorio"))
        area = 1.2 * 1.18
        assert salon == pytest.approx((area * (6.95 - 6.5) / 1.2, 0.0)) and dormitorio == pytest.approx((area * (7.7 - 7.05) / 1.2, 0.0))


def test_con_un_forjado_entre_medias_no_ilumina_el_recinto():
    with Sesion() as s:
        _dos_recintos(s)
        s.aplicar(slabs.create([(0, 0), (7, 0), (7, 10), (0, 10)], thickness=0.2, top=2.7), kind="slab")
        r = _recintos(s)
        assert HAB.luz_y_aire(r["Salón"]) == (0.0, 0.0) and HAB.luz_y_aire(r["Dormitorio"])[0] > 0.9


def test_la_memoria_las_mide_las_marca_y_las_rotula():
    with Sesion() as s:
        cubierta, girar, *_ = _dos_recintos(s)
        muro = s.de_clase("wall")[0]
        s.aplicar(create_opening(muro, 1.0, 1.0, 0.3, 0.9, "window", leaves=2, frame_width=0.05), kind="opening")
        s.aplicar(CAD.editar(cubierta, _con(CAD.leer(cubierta), girar, {**VENTANA, "id": "v2", "xy": [10.5, 1.6]})), kind="roof")
        antes = s.foto()
        MP.generar(s.ctx, MEMORIA, (30.0, 0.0))
        (_e, plano), = MP.planos(s.d.doc)
        filas = {f["marca"]: f for f in plano["rows"]}
        assert filas["T1"]["unidades"] == 2 and filas["T1"]["recintos"] == ["Dormitorio"]
        assert (filas["T1"]["ancho"], filas["T1"]["alto"]) == (0.78, 1.18)
        del_muro, = {m["mark"] for m in s.datos("opening")}
        assert len([m for m in filas if m[0] == "V"]) == 2               # la de la buhardilla no es la del muro
        textos = " ".join(getattr(e, "text", "") or e.dxf.get("text", "") for e in s.entidades() if e.dxftype() in ("MTEXT", "TEXT"))
        assert "Ventana de tejado" in textos and "sobre el faldón" in textos and "faldón de 31°" in textos
        piezas = _piezas(cubierta)
        assert piezas["v1"]["mark"] == piezas["v2"]["mark"] == "T1" and piezas["b1"]["mark"] != del_muro
        assert filas[piezas["b1"]["mark"]]["recintos"] == ["Salón"]
        rotulos = lambda: [e.dxf.text for e in s.de_clase("roof_opening_detail") if (metadata(e) or {}).get("role") == "mark"]
        assert sorted(rotulos()) == sorted(["T1", "T1", piezas["b1"]["mark"]])
        assert not MP.avisos(s.d.doc)
        s.h.undo()
        assert s.foto() == antes and not rotulos()
        s.h.redo()
        assert len(rotulos()) == 3 and not MP.avisos(s.d.doc)


def test_al_cambiarla_recibe_otra_marca_y_al_moverla_no():
    from core import actions

    with Sesion() as s:
        cubierta, girar, *_ = _dos_recintos(s)
        MP.generar(s.ctx, MEMORIA, (30.0, 0.0))
        s.h.execute(actions.move_entities([_portador(s, "v1")], 0.3, 0.0))
        assert _piezas(cubierta)["v1"]["mark"] == "T1" and MP.avisos(s.d.doc)
        MP.actualizar(s.ctx)
        assert not MP.avisos(s.d.doc) and MP.planos(s.d.doc)[0][1]["rows"][0]["marca"] == "T1"
        s.aplicar(CAD.editar(cubierta, H.poner(CAD.leer(cubierta), {**_piezas(cubierta)["v1"], "width": 1.14})), kind="roof")
        assert _piezas(cubierta)["v1"]["mark"] == "T2" and _piezas(cubierta)["b1"]["mark"] == "V1"
        s.h.undo()
        assert _piezas(cubierta)["v1"]["mark"] == "T1"
        s.h.redo()
        s.muro((20, 0), (22, 0))
        MP.actualizar(s.ctx)
        assert _piezas(cubierta)["v1"]["mark"] == "T2"
        assert not MP.avisos(s.d.doc)
        assert not [i for i in quality.audit_architecture(s.d)["incidencias"] if "emoria" in str(i)]


def test_solo_con_ventanas_de_tejado_tambien_hay_memoria():
    with Sesion() as s:
        _casa(s, piezas=({**VENTANA, "operation": "giratoria", "u_value": 1.3}, BUHARDILLA), muros=False)
        piezas = MM.leer(s.d.doc)
        assert [p["prefijo"] for p in piezas] == ["T", "V"] and all(p["recintos"] == [] for p in piezas)
        grupos, _c = MM.memoria.asignar_marcas(piezas)
        filas = MM.filas(grupos, MEMORIA)
        assert {f["marca"]: f["u"] for f in filas} == {"T1": 1.3, "V1": None}
        assert filas[0]["medidas"]["simbolo"] == [[(0.11, 0.59), (0.67, 0.59)]]


def test_una_cubierta_ilegible_no_tumba_los_recintos(monkeypatch):
    with Sesion() as s:
        _dos_recintos(s)

        def falla(_entidad, **_k):
            raise ValueError("rota")

        monkeypatch.setattr(CAD, "leer", falla)
        avisos = []
        assert HR.leer(s.d.doc, avisos) == [] and "rota" in avisos[0]
