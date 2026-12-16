# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el ascensor se inserta, se edita, se exporta y resuelve la accesibilidad entre plantas (v1.49.28).
from collections import Counter

import pytest
from core import actions
from ezdxf.math import Matrix44

from arquitectura_ingecad import accesibilidad_sua9 as AC
from arquitectura_ingecad import ascensor_tools as AT
from arquitectura_ingecad import ascensores as AS
from arquitectura_ingecad import cumplimiento, fuego_tools, incendio_si, interferencias
from arquitectura_ingecad import levels as L
from arquitectura_ingecad import planta_recintos as PR
from arquitectura_ingecad import superficies
from tests.escenario_auditoria4 import Sesion
from tests.escenario_v14928 import ascensor, datos, edificio
from tests.test_v14927_unidades import BLOQUE, LUGARES


def _fila(s, clave, filas=None):
    modelo = PR.leer(s.d.doc)
    filas = filas or (lambda: AC.filas(modelo, BLOQUE, {}))
    return next(f for f in filas() if f["clave"] == clave)


def _ascensores(s):
    return [e for e in s.d.doc.modelspace() if (datos(e) or {}).get("kind") == AS.KIND]


def test_la_cabina_tiene_que_caber_en_su_hueco():
    with pytest.raises(ValueError, match="no caben"):
        AS.normalizar({"shaft_depth": 1.45})
    with pytest.raises(ValueError, match="no caben"):
        AS.normalizar({"doors": "enfrentadas", "shaft_depth": 1.60})
    with pytest.raises(ValueError, match="más ancha"):
        AS.normalizar({"door_width": 1.2})
    with pytest.raises(ValueError, match="finito"):
        AS.normalizar({"rise": float("nan")})


def test_paradas_en_las_plantas_del_recorrido():
    base = AS.normalizar({"base": 0.0, "rise": 9.0})
    assert AS.paradas(base, [-3.0, 0.0, 3.0, 6.0, 9.0, 12.0]) == [0.0, 3.0, 6.0, 9.0]
    assert AS.paradas(base, []) == [0.0, 9.0]


@pytest.mark.parametrize("cabina,puertas,paso,amplia,estados", [
    ((1.00, 1.25), "una", 0.80, False, ["CUMPLE", "CUMPLE"]), ((1.00, 1.25), "una", 0.80, True, ["INCUMPLE", "CUMPLE"]),
    ((1.10, 1.40), "enfrentadas", 0.80, True, ["CUMPLE", "CUMPLE"]),
    ((1.10, 1.40), "angulo", 0.80, False, ["INCUMPLE", "CUMPLE"]), ((1.40, 1.40), "angulo", 0.70, True, ["CUMPLE", "INCUMPLE"])])
def test_cabina_accesible_segun_el_anejo_a(cabina, puertas, paso, amplia, estados):
    d = AS.normalizar({"cabin_width": cabina[0], "cabin_depth": cabina[1], "doors": puertas, "door_width": paso,
                       "shaft_width": 2.0, "shaft_depth": 2.0})
    assert [c[3] for c in AS.comprobaciones(d, amplia)] == estados


@pytest.mark.parametrize("grados,origen", LUGARES)
def test_insertar_descuenta_superficie_en_cada_parada_y_se_deshace(grados, origen):
    with Sesion() as s:
        e = edificio(s, 3, grados, origen, hueco_fondo=1.8)
        pasos, antes = s.h.depth, [round(r["useful"], 6) for r in superficies.table(s.d.doc)[0]]
        entidad = ascensor(s, e)
        assert s.h.depth == pasos + 1 and len(_ascensores(s)) == 1
        # el hueco está cerrado por sus muros: no es suelo de ningún recinto y las superficies no cambian
        assert [round(r["useful"], 6) for r in superficies.table(s.d.doc)[0]] == antes
        modelo = PR.leer(s.d.doc)
        assert modelo["avisos"] == [] and modelo["ascensores"][0]["paradas"] == [0.0, 3.0, 6.0]
        for _cara, delante in AS.embarques_planta(AS.leer(entidad)):
            assert PR.recinto_en(modelo, delante, 3.2, 1.0)["nombre"] == "Rellano"
        s.h.undo()
        assert _ascensores(s) == [] and AS.CAPA not in s.d.doc.layers


def test_sin_muros_el_hueco_se_descuenta_del_recinto():
    with Sesion() as s:
        e = edificio(s, 2)
        antes = [r["useful"] for r in superficies.table(s.d.doc)[0] if r["name"] in ("Portal", "Rellano")]
        AT.insertar(s.ctx, e["q"]((9.2, 3.0)), 0.0, {"base": 0.0, "rise": 3.0})
        despues = [r["useful"] for r in superficies.table(s.d.doc)[0] if r["name"] in ("Portal", "Rellano")]
        assert [a - b for a, b in zip(antes, despues)] == pytest.approx([1.6 * 1.75] * 2)


@pytest.mark.parametrize("grados,origen", LUGARES)
def test_contrato_con_solido_cerrado_y_datos(grados, origen):
    with Sesion() as s:
        ascensor(s, edificio(s, 2, grados, origen))
        contrato = s.contrato()
        assert contrato["issues"] == []
        el = next(x for x in contrato["elements"] if x["ifc_class"] == "IfcTransportElement")
        assert el["enums"]["PredefinedType"] == "ELEVATOR" and el["params"]["stops"] == [0.0, 3.0]
        assert el["psets"]["Pset_TransportElementElevator"] == {"ClearWidth": 1.1, "ClearDepth": 1.4, "ClearHeight": 2.2}
        assert el["volume"] == pytest.approx(1.1 * 1.4 * 2.2)
        aristas = Counter()
        for cara in el["faces"]:
            lazo = [tuple(p) for p in cara["outer"]]
            aristas.update(zip(lazo, lazo[1:] + lazo[:1]))
        assert all(aristas[b, a] == n == 1 for (a, b), n in aristas.items())


def test_copiar_mover_girar_y_reflejar_conservan_el_ascensor():
    with Sesion() as s:
        entidad = AT.insertar(s.ctx, (5.0, 5.0), 30.0, {"doors": "angulo", "cabin_width": 1.4, "shaft_width": 1.8})
        entidad = entidad.entity
        s.h.execute(actions.TransformCommand("MOVE", [entidad], Matrix44.translate(2, 1, 0)))
        assert AS.leer(entidad)["position"] == pytest.approx([7.0, 6.0])
        s.h.execute(actions.TransformCommand("ROTATE", [entidad], Matrix44.z_rotate(0.5)))
        assert AS.leer(entidad)["rotation"] == pytest.approx(30 + 28.64788975654116)
        s.h.execute(actions.mirror_entities([entidad], (0, 0), (1, 0)))
        uno, otro = _ascensores(s)
        assert datos(uno)["id"] != datos(otro)["id"]
        espejo = next(AS.leer(x) for x in (uno, otro) if AS.leer(x)["mirrored"])
        original = next(AS.leer(x) for x in (uno, otro) if not AS.leer(x)["mirrored"])
        for (a, _d), (b, _e) in zip(AS.embarques_planta(original), AS.embarques_planta(espejo)):
            assert b == pytest.approx((a[0], -a[1]))


def test_editar_cambia_medidas_y_conserva_la_identidad():
    with Sesion() as s:
        entidad = ascensor(s, edificio(s, 2))
        identidad = datos(entidad)["id"]
        s.aplicar(AT.EditarAscensor(entidad, {"cabin_width": 1.0, "cabin_depth": 1.25, "name": "Norte"}))
        assert (datos(entidad)["id"], datos(entidad)["cabin_width"], datos(entidad)["name"]) == (identidad, 1.0, "Norte")
        s.h.undo()
        assert datos(entidad)["cabin_width"] == 1.1


def test_se_dibuja_en_la_capa_de_cada_planta():
    with Sesion() as s:
        e = edificio(s, 3)
        s.h.execute(L.StoreCatalog({**L.load(s.d.doc), "layer_managed": True}))
        ascensor(s, e)
        capas = {x.dxf.layer for x in s.d.doc.modelspace() if (datos(x) or {}).get("kind") in (AS.KIND, "elevator_symbol")}
        assert capas == {"ARQ-ASCENSORES@P00", "ARQ-ASCENSORES@P01", "ARQ-ASCENSORES@P02"}
        simbolos = [x for x in s.d.doc.modelspace() if (datos(x) or {}).get("kind") == "elevator_symbol"]
        s.h.execute(actions.TransformCommand("MOVE", _ascensores(s), Matrix44.translate(0.1, 0, 0)))
        nuevos = [x for x in s.d.doc.modelspace() if (datos(x) or {}).get("kind") == "elevator_symbol"]
        assert len(nuevos) == len(simbolos) and not set(map(id, nuevos)) & set(map(id, simbolos))
        s.h.undo()
        vueltos = [x for x in s.d.doc.modelspace() if (datos(x) or {}).get("kind") == "elevator_symbol"]
        assert set(map(id, vueltos)) == set(map(id, simbolos))


def test_la_ultima_parada_sigue_a_su_planta():
    with Sesion() as s:
        entidad = ascensor(s, edificio(s, 2, forjados=False))
        catalogo = L.load(s.d.doc)
        catalogo["levels"][1]["elevation"] = 3.4
        for paso in L.catalog_steps(s.d, catalogo):
            s.h.execute(paso)
        assert AS.leer(entidad)["rise"] == pytest.approx(3.4)


def test_el_forjado_sin_hueco_se_senala():
    with Sesion() as s:
        e = edificio(s, 3)
        ascensor(s, e)
        assert interferencias.detectar(s.contrato()) == []
        ultimo = e["losas"][6.0]
        from arquitectura_ingecad import slabs
        s.aplicar(slabs.EditSlab(ultimo, {**slabs.read(ultimo), "holes": [], "hole_ids": []}))
        choques = [c["texto"] for c in interferencias.detectar(s.contrato())]
        assert len(choques) == 1 and "falta el hueco de forjado" in choques[0]


# --- DB-SUA 9, 1.1.2 ----------------------------------------------------------------


def test_cuatro_plantas_sin_ascensor_incumplen_y_con_el_cumplen():
    with Sesion() as s:
        e = edificio(s, 4)
        sin = _fila(s, "sua9_plantas")
        assert sin["estado"] == "INCUMPLE" and "No hay ninguno" in sin["detalle"][0]["texto"]
        ascensor(s, e)
        con = _fila(s, "sua9_plantas")
        assert con["estado"] == "CUMPLE" and con["detalle"] == [] and "ascensores: 1" in con["valor"]


@pytest.mark.parametrize("valores,motivo", [
    ({"rise": 6.0}, "no para en la planta a 9,00 m"), ({"cabin_width": 0.9}, "cabina 0,90 × 1,40 m"),
    ({"door_width": 0.7}, "paso libre de la puerta 0,70 m")])
def test_un_ascensor_que_no_sirve_incumple_y_dice_por_que(valores, motivo):
    with Sesion() as s:
        ascensor(s, edificio(s, 4), **valores)
        fila = _fila(s, "sua9_plantas")
        assert fila["estado"] == "INCUMPLE" and any(motivo in d["texto"] for d in fila["detalle"])


def test_dos_plantas_no_lo_exigen_salvo_vivienda_accesible_arriba():
    with Sesion() as s:
        edificio(s, 2)
        assert _fila(s, "sua9_plantas")["estado"] == "CUMPLE"
    with Sesion() as s:
        edificio(s, 2, accesible=True)
        fila = _fila(s, "sua9_plantas")
        assert fila["estado"] == "INCUMPLE" and "viviendas accesibles" in fila["detalle"][0]["texto"]


def test_ante_la_puerta_tiene_que_caber_el_giro():
    with Sesion() as s:
        e = edificio(s, 4)
        s.muro(e["q"]((8.1, 4.9)), e["q"]((13.9, 4.9)), 0.1, base=3.0, reference="eje")
        ascensor(s, e)
        assert any("giro" in d["texto"] or "zona común" in d["texto"] for d in _fila(s, "sua9_plantas")["detalle"])


def test_la_escalera_aprovecha_el_ascensor_del_modelo():
    from arquitectura_ingecad import escalera_tools
    with Sesion() as s:
        e = edificio(s, 2)
        escalera_tools.insertar(s.ctx, e["q"]((9.0, 1.0)), 90.0, {"rise": 3.0, "risers": 17, "going": 0.28, "width": 0.9})
        contrahuella = [d["texto"] for d in cumplimiento.escaleras(s.d.doc)["detalle"] if "contrahuella" in d["texto"]]
        assert contrahuella and "0,175" in contrahuella[0]
        ascensor(s, e)
        assert not [d for d in cumplimiento.escaleras(s.d.doc)["detalle"] if "contrahuella" in d["texto"]]


# --- DB-SI 1, 1.4 -------------------------------------------------------------------


def test_un_ascensor_que_baja_al_aparcamiento_pide_vestibulo_y_puertas_e30():
    with Sesion() as s:
        e = edificio(s, 2, sotano=True)

        def filas():
            return incendio_si.filas(s.d.doc, PR.leer(s.d.doc), BLOQUE, {})
        entidad = ascensor(s, e, base=-3.0)
        fila = _fila(s, "si1_ascensor", filas)
        assert fila["estado"] == "INCUMPLE" and any("vestíbulo" in d["texto"] for d in fila["detalle"])
        assert any("sin declarar" in d["texto"] for d in fila["detalle"])
        fuego_tools.asignar(s.ctx, [entidad], "e30")
        assert datos(entidad)["resistencia_fuego"] == "E 30"
        assert any(d["estado"] == "CUMPLE" for d in _fila(s, "si1_ascensor", filas)["detalle"])


def test_dentro_de_un_solo_sector_no_se_exige_nada_a_sus_puertas():
    with Sesion() as s:
        ascensor(s, edificio(s, 2))
        fila = _fila(s, "si1_ascensor", lambda: incendio_si.filas(s.d.doc, PR.leer(s.d.doc), BLOQUE, {}))
        assert fila["estado"] == "NO APLICA"


# --- órdenes --------------------------------------------------------------------------


def test_por_linea_con_recorrido_hasta_la_ultima_planta():
    with Sesion() as s:
        edificio(s, 3)
        s.ctx.prompt = s.avisos.append
        s.ctx.finish = lambda: None
        t = AT.AscensorTexto(s.ctx)
        t.start()
        assert t.values["rise"] == 6.0
        assert t.on_option("Puerta") and t.on_option("0,9")
        t.on_point((11.0, 6.0))
        t.on_point((11.0, 8.0))
        d = AS.leer(_ascensores(s)[0])
        assert (d["door_width"], d["rise"], d["rotation"]) == (0.9, 6.0, 90.0)
        assert any("3 paradas: 0,00; 3,00; 6,00 m" in a for a in s.avisos)


def test_ficha_lee_avisa_y_no_deja_aceptar_lo_imposible():
    QtWidgets = pytest.importorskip("PySide6.QtWidgets")
    QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    with Sesion() as s:
        ficha, leer = AT.formulario(s.ctx, {**AS.POR_DEFECTO, "shaft_depth": 1.8123456})
        assert leer()["shaft_depth"] == 1.8123456                # lo que no se toca no se redondea
        ficha._arq["cabin_width"].setValue(0.9)
        assert leer()["cabin_width"] == pytest.approx(0.9) and "incumple" in ficha._arq["aviso"].text()
        ficha._arq["shaft_width"].setValue(0.5)
        ok = ficha.findChild(QtWidgets.QDialogButtonBox).button(QtWidgets.QDialogButtonBox.Ok)
        assert not ok.isEnabled()
        ficha.deleteLater()


def test_la_puerta_del_ascensor_no_es_una_salida_y_el_acceso_no_es_el_garaje():
    with Sesion() as s:
        e = edificio(s, 2, sotano=True)
        ascensor(s, e, base=-3.0)
        modelo = PR.leer(s.d.doc)
        recorridos = incendio_si.recorridos(modelo, PR.unidades(modelo, BLOQUE), [], 0.0)
        assert [r["salidas"] for r in recorridos if r["base"] == 0.0] == [1, 1]
        assert "plantas sobre el acceso: 1;" in _fila(s, "sua9_plantas")["valor"]


@pytest.mark.parametrize("clase", ["escalera", "ascensor"])
def test_el_bloque_sube_con_su_planta_y_vuelve_al_deshacer(clase):
    from arquitectura_ingecad import escalera_tools
    from tests.escenario_v14928 import niveles
    with Sesion() as s:
        niveles(s, 3)
        planta = L.load(s.d.doc)["levels"][1]
        valores = {"base": 3.0, "rise": 3.0, "level_id": planta["id"], "level": planta["name"]}
        entidad = (escalera_tools if clase == "escalera" else AT).insertar(s.ctx, (0, 0), 0, valores).entity
        catalogo = L.load(s.d.doc)
        catalogo["levels"][1]["elevation"] = 3.5
        from arquitectura_ingecad.transactions import SafeArchitecturalCommand
        s.h.execute(SafeArchitecturalCommand("niveles", L.catalog_steps(s.d, catalogo)))
        assert entidad.dxf.insert.z == pytest.approx(3.5) and datos(entidad)["base"] == pytest.approx(3.5)
        s.h.undo()
        assert entidad.dxf.insert.z == pytest.approx(3.0) and datos(entidad)["base"] == pytest.approx(3.0)
