# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la bajante se inserta, se edita, se copia, se dibuja en sus plantas y se exporta (v1.49.31).
import math
from collections import Counter

import pytest
from core import actions
from ezdxf.math import Matrix44

from arquitectura_ingecad import arq_properties
from arquitectura_ingecad import bajante_tools as BT
from arquitectura_ingecad import bajantes as BA
from arquitectura_ingecad import levels as L
from tests.escenario_auditoria4 import Sesion
from tests.escenario_v14928 import ascensor, datos, edificio, niveles
from tests.escenario_v14931 import bajante, torre
from tests.test_v14927_unidades import LUGARES


def _clase(s, *clases):
    return [e for e in s.d.doc.modelspace() if (datos(e) or {}).get("kind") in clases]


@pytest.mark.parametrize("valores,texto", [
    ({"diameter": 100}, "diámetro"), ({"rise": 0}, "positiva"), ({"rise": float("nan")}, "finito"), ({"rise": True}, "finito"),
    ({"extension": -0.1}, "negativa"), ({"ventilation": "otra"}, "ventilación"), ({"walkable": 1}, "lógicos")])
def test_datos_no_validos(valores, texto):
    with pytest.raises(ValueError, match=texto):
        BA.normalizar(valores)


def test_plantas_que_atraviesa():
    d = BA.normalizar({"base": 0.0, "rise": 9.0})
    assert BA.plantas(d, [-3.0, 0.0, 3.0, 6.0, 9.0]) == [0.0, 3.0, 6.0]       # la cubierta no es una planta servida
    assert BA.arriba(d) == pytest.approx(10.3)
    assert BA.arriba({**d, "ventilation": "aireacion"}) == 9.0


@pytest.mark.parametrize("grados,origen", LUGARES)
def test_insertar_y_deshacer_en_un_paso(grados, origen):
    with Sesion() as s:
        e = torre(s, 3, grados, origen)
        antes, pasos = len(s.entidades()), s.h.depth
        bajante(s, e["q"]((5.3, 3.7)))
        assert s.h.depth == pasos + 1 and len(_clase(s, BA.KIND)) == 1
        assert _clase(s, "drain_label")[0].dxf.text == "B1 Ø110"
        s.h.undo()
        assert len(s.entidades()) == antes and BA.CAPA not in s.d.doc.layers
        s.h.redo()
        assert len(_clase(s, BA.KIND)) == 1


def test_se_dibuja_con_su_rotulo_en_la_capa_de_cada_planta():
    with Sesion() as s:
        e = torre(s, 3)
        s.h.execute(L.StoreCatalog({**L.load(s.d.doc), "layer_managed": True}))
        bajante(s, e["q"]((5.3, 3.7)))
        capas = [f"ARQ-SANEAMIENTO@P0{n}" for n in range(3)]
        assert sorted(x.dxf.layer for x in _clase(s, "drain_label")) == capas
        assert sorted({x.dxf.layer for x in _clase(s, BA.KIND, "drain_symbol")}) == capas
        assert len(_clase(s, "drain_symbol")) == 6
        for trazo in _clase(s, "drain_symbol"):
            xs = [p[0] for p in trazo.get_points("xy")]
            assert (min(xs) + max(xs)) / 2 == pytest.approx(5.3)


def test_el_simbolo_y_el_rotulo_llevan_a_su_elemento():
    with Sesion() as s:
        e = edificio(s, 3)
        s.h.execute(L.StoreCatalog({**L.load(s.d.doc), "layer_managed": True}))
        entidad, cabina = bajante(s, e["q"]((1.0, 7.0))), ascensor(s, e)
        for clase, destino in (("drain_symbol", entidad), ("drain_label", entidad), ("elevator_symbol", cabina)):
            assert arq_properties.resolve_arch_entity(s.d, _clase(s, clase)[0])[0] is destino


@pytest.mark.parametrize("grados,origen", LUGARES)
def test_contrato_con_tubo_cerrado_y_datos(grados, origen):
    with Sesion() as s:
        e = torre(s, 2, grados, origen)
        bajante(s, e["q"]((5.3, 3.7)), ventilation="secundaria")
        contrato = s.contrato()
        assert contrato["issues"] == []
        el = next(x for x in contrato["elements"] if x["ifc_class"] == "IfcPipeSegment")
        assert (el["name"], el["enums"]["PredefinedType"], el["material"]) == ("B1 DN 110", "RIGIDSEGMENT", "PVC")
        assert el["quantities"]["Length"] == pytest.approx(5.7 + 1.3) and el["params"]["diameter"] == 110
        assert el["psets"]["ARQ_Saneamiento"]["Ventilacion"] == "Primaria y secundaria"
        aristas = Counter()
        for cara in el["faces"]:
            for lazo in (cara["outer"], *cara["holes"]):
                lazo = [tuple(p) for p in lazo]
                aristas.update(zip(lazo, lazo[1:] + lazo[:1]))
        assert all(aristas[b, a] == n == 1 for (a, b), n in aristas.items())


def test_mover_copiar_y_reflejar():
    with Sesion() as s:
        niveles(s, 1)
        entidad = BT.insertar(s.ctx, (5.0, 5.0), {}).entity
        s.h.execute(actions.TransformCommand("MOVE", [entidad], Matrix44.translate(2, 1, 0)))
        assert BA.leer(entidad)["position"] == pytest.approx([7.0, 6.0])
        s.h.execute(actions.mirror_entities([entidad], (0, 0), (1, 0)))
        uno, otro = _clase(s, BA.KIND)
        assert datos(uno)["id"] != datos(otro)["id"]
        assert sorted(BA.leer(x)["position"][1] for x in (uno, otro)) == pytest.approx([-6.0, 6.0])
        assert len(_clase(s, "drain_label")) == 2


def test_no_admite_escala():
    with Sesion() as s:
        niveles(s, 1)
        entidad = BT.insertar(s.ctx, (1.0, 1.0), {}).entity
        s.h.execute(actions.TransformCommand("SCALE", [entidad], Matrix44.scale(2, 2, 2)))
        with pytest.raises(ValueError, match="no admite cambios de escala"):
            BA.leer(entidad)


def test_editar_conserva_identidad_posicion_y_deshace():
    with Sesion() as s:
        e = torre(s, 1)
        entidad = bajante(s, e["q"]((5.3, 3.7)))
        identidad = datos(entidad)["id"]
        s.aplicar(BT.EditarBajante(entidad, {"diameter": 125, "name": "Baño", "position": [0, 0]}))
        assert (datos(entidad)["id"], datos(entidad)["diameter"], datos(entidad)["position"]) == (identidad, 125, [5.3, 3.7])
        assert _clase(s, "drain_label")[0].dxf.text == "Baño Ø125"
        ancho = [p[0] for x in entidad.virtual_entities() for p in x.get_points("xy")]
        assert max(ancho) - min(ancho) == pytest.approx(3 * 0.125 / 2)
        s.h.undo()
        assert datos(entidad)["diameter"] == 110 and _clase(s, "drain_label")[0].dxf.text == "B1 Ø110"


def test_cambiar_la_cota_de_su_planta():
    with Sesion() as s:
        niveles(s, 2)
        entidad = BT.insertar(s.ctx, (1.0, 1.0), {"base": 0.0, "rise": 5.7}).entity
        catalogo = L.load(s.d.doc)
        arriba = [dict(n, elevation=n["elevation"] + 1.0) for n in catalogo["levels"]]
        L.apply(s.ctx, {**catalogo, "levels": arriba})
        assert (BA.leer(entidad)["base"], BA.leer(entidad)["rise"]) == (pytest.approx(1.0), pytest.approx(5.7))


def test_simbolo_a_su_diametro():
    circulo = BA.simbolo(BA.normalizar({"diameter": 125}))[0]["points"]
    assert all(math.hypot(*p) == pytest.approx(0.0625) for p in circulo)


def _orden(s, clase):
    s.ctx.prompt, s.ctx.finish = s.avisos.append, lambda: s.avisos.append("FIN")
    orden = clase(s.ctx)
    orden.start()
    return orden


def test_por_texto_se_cambian_los_datos_y_un_error_no_los_toca():
    with Sesion() as s:
        torre(s, 2)
        orden = _orden(s, BT.BajanteTexto)
        assert orden.values["rise"] == pytest.approx(5.7)
        orden.on_option("diámetro")
        orden.on_option("125")
        orden.on_option("ventilación")
        for respuesta in ("Primaria y secundaria", "2", "sí"):
            orden.on_option(respuesta)
        assert (orden.values["diameter"], orden.values["ventilation"], orden.values["extension"],
                orden.values["walkable"]) == (125, "secundaria", 2.0, True)
        orden.on_option("altura")
        orden.on_option("-3")
        assert orden.values["rise"] == pytest.approx(5.7)


def test_la_ficha_devuelve_los_datos_sin_redondear():
    from PySide6.QtWidgets import QApplication

    _app = QApplication.instance() or QApplication([])
    with Sesion() as s:
        ficha, leer = BT.formulario(s.ctx, {"rise": 5.7123456, "level": "Baja"})
        assert leer()["rise"] == 5.7123456
        c = ficha._arq
        c["ventilation"].setCurrentIndex(c["ventilation"].findData("aireacion"))
        assert not c["extension"].isEnabled() and leer()["ventilation"] == "aireacion"


def test_varias_seguidas_con_nombre_propio_y_un_deshacer_cada_una():
    with Sesion() as s:
        torre(s, 1)
        orden, pasos = _orden(s, BT.BajanteTexto), s.h.depth
        orden.on_point((5.3, 3.7))
        orden.on_point((1.0, 1.0))
        assert s.h.depth == pasos + 2 and {datos(e)["name"] for e in _clase(s, BA.KIND)} == {"B1", "B2"}
        s.h.undo()
        assert [datos(e)["name"] for e in _clase(s, BA.KIND)] == ["B1"]
