# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la resistencia al fuego se declara, se compara con el DB-SI y viaja en el contrato (v1.49.28).
import pytest

from arquitectura_ingecad import architectural as MD
from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import columns as CO
from arquitectura_ingecad import cumplimiento as C
from arquitectura_ingecad import fuego, fuego_tools, incendio_si, particiones_he
from arquitectura_ingecad import incendio_zonas as Z
from arquitectura_ingecad import parameters_arq as PA
from arquitectura_ingecad import planta_recintos as PR
from arquitectura_ingecad import slabs
from arquitectura_ingecad import tipologias as T
from arquitectura_ingecad import tipologias_tools as TT
from tests.escenario_auditoria4 import Sesion
from tests.escenario_v14928 import datos, edificio
from tests.test_v14927_unidades import BLOQUE, LUGARES


def _filas(s, tipo=BLOQUE):
    return {f["clave"]: f for f in incendio_si.filas(s.d.doc, PR.leer(s.d.doc), tipo, {})}


# --- la clase ------------------------------------------------------------------------


@pytest.mark.parametrize("texto,kind,esperada", [
    ("ei60", "wall", "EI 60"), ("REI-120", "slab", "REI 120"), ("R 90", "column", "R 90"), ("E30", "elevator", "E 30"),
    ("EI₂ 60-C5", "opening", "EI2 60-C5"), ("ei 45 - c 5", "opening", "EI2 45-C5"), ("EI1 30", "opening", "EI1 30")])
def test_clase_en_su_forma_unica(texto, kind, esperada):
    assert fuego.normalizar(texto, kind) == esperada and fuego.normalizar(esperada, kind) == esperada


@pytest.mark.parametrize("texto,kind", [
    ("60", "wall"), ("EI", "wall"), ("EI 61", "wall"), ("RI 60", "wall"), ("EI60 Silíceo EI90 Calizo", "wall"),
    ("EI 60-C5", "wall"), ("EI 60", "column"), ("REI2 60", "wall"), ("", "wall"), (None, None)])
def test_clase_mal_escrita(texto, kind):
    with pytest.raises(ValueError):
        fuego.normalizar(texto, kind)


def test_comparar_clases():
    assert fuego.cumple("REI 120", "EI", 60) and fuego.cumple("REI 60", "R", 60)
    assert not fuego.cumple("EI 120", "REI", 60) and not fuego.cumple("E 60", "EI", 30)
    assert fuego.cumple("EI2 60-C5", "EI", 60, 5) and not fuego.cumple("EI2 60", "EI", 60, 5)
    assert not fuego.cumple("EI2 60-C3", "EI", 60, 5)


# --- lo que exige el DB-SI -------------------------------------------------------------


def _zona(clase, nombre="", uso="general", riesgo="", bajo=False):
    return Z.Zona(clase, nombre, uso, riesgo, bajo)


def test_tablas_1_2_y_3_1():
    assert [Z.paredes("general", h, False) for h in (15, 15.1, 28, 28.1)] == [60, 90, 90, 120]
    assert [Z.paredes("publico", h, False) for h in (15, 28, 29)] == [90, 120, 180]
    assert (Z.paredes("general", 10, True), Z.paredes("publico", 29, True)) == (120, 180)
    assert [Z.estructura("general", h, False) for h in (15, 28, 29)] == [60, 90, 120]
    assert Z.estructura("general", 5, True) == 120 and Z.estructura("unifamiliar", 3, True) == 30


def test_exigencia_entre_zonas():
    a, b, comun = _zona("vivienda", "A"), _zona("vivienda", "B"), _zona("comun")
    assert Z.exigencia(a, a, 9) is None and Z.exigencia(a, comun, 30) is None
    assert Z.exigencia(a, b, 30).minutos == 60
    local = _zona("otro", "Bar", "publico")
    assert Z.exigencia(a, local, 9)[:2] == (90, (45, 5, False))
    assert Z.exigencia(comun, _zona("escalera"), 20)[:2] == (120, (60, 5, False))
    assert Z.exigencia(comun, _zona("aparcamiento", bajo=True), 9)[:2] == (120, (30, 5, True))
    assert Z.exigencia(a, _zona("riesgo", "g", riesgo="bajo"), 3)[:2] == (90, (45, 5, False))
    # el local de riesgo no puede separar menos que el sector al que sirve
    assert Z.exigencia(a, _zona("riesgo", "g", riesgo="bajo", bajo=True), 3).minutos == 120


# --- declarar ------------------------------------------------------------------------


def test_fuegoarq_en_los_elementos_con_un_solo_deshacer():
    with Sesion() as s:
        e = edificio(s, 2)
        s.ctx.prompt = s.avisos.append
        s.ctx.finish = lambda: None
        t = fuego_tools.FuegoTool(s.ctx)
        t.start()
        pasos = s.h.depth
        t.on_selection([e["muros"]["comun_a", 0.0], e["losas"][3.0]])
        assert t.on_option("sesenta") and s.h.depth == pasos            # se corrige sin salir de la orden
        assert t.on_option("rei 60") and s.h.depth == pasos + 1
        assert [datos(x)["resistencia_fuego"] for x in (e["muros"]["comun_a", 0.0], e["losas"][3.0])] == ["REI 60"] * 2
        s.h.undo()
        assert "resistencia_fuego" not in datos(e["losas"][3.0])


def _con_tipo(s, e, nombre="Separación", fuego_=None):
    """Da a los muros de las viviendas A con la zona común un tipo de muro del catálogo."""
    tipo = {"name": nombre, "layers": [[0.2, "Ladrillo"]], "wall_category": "particion"}
    if fuego_:
        tipo["resistencia_fuego"] = fuego_
    valores = PA.load_defaults(s.d)
    valores["wall_types"] = [tipo]
    s.h.execute(PA.SetArchitecturalDefaults(valores))
    for (clave, _z), muro in e["muros"].items():
        if clave.startswith("comun"):
            s.aplicar(A.EditArchitecturalCommand(muro, {**MD.metadata(muro), "type_name": nombre}))


def test_fuegoarq_en_la_tipologia_vale_para_todos_y_prevalece_la_del_elemento():
    with Sesion() as s:
        e = edificio(s, 2)
        _con_tipo(s, e)
        muro, otro = e["muros"]["comun_a", 0.0], e["muros"]["comun_b", 3.0]
        antes = T.estado(PA.load_defaults(s.d), "muro", datos(muro))["diferencias"]
        cambios, _avisos = fuego_tools.asignar(s.ctx, [muro], "EI 90", en_tipo=True)
        assert cambios == 1 and "resistencia_fuego" not in datos(otro)
        declaradas = fuego.Declaradas(PA.load_defaults(s.d))
        assert declaradas.de(datos(otro)) == ("EI 90", "tipo")
        fuego_tools.asignar(s.ctx, [otro], "EI 120")
        assert declaradas.de(datos(otro)) == ("EI 120", "elemento")
        psets = {x["id"]: x["psets"]["Pset_WallCommon"].get("FireRating") for x in s.contrato()["elements"]
                 if x["ifc_class"] == "IfcWall"}
        assert psets[datos(muro)["id"]] == "EI 90" and psets[datos(otro)["id"]] == "EI 120"
        assert psets[datos(e["muros"]["norte", 0.0])["id"]] is None
        # TIPOLOGIAS no da por retocado un muro solo porque su tipo tenga clase
        assert T.estado(PA.load_defaults(s.d), "muro", datos(muro))["diferencias"] == antes


@pytest.mark.parametrize("familia,tipo,clase", [
    ("muro", {"name": "M", "layers": [[0.1, "Ladrillo"]]}, "EI 60"),
    ("hueco", {"name": "P", "type": "door", "values": {}}, "EI2 60-C5"),
    ("pilar", {"name": "C", "shape": "rect", "width": .3, "depth": .3}, "R 90"),
    ("forjado", {"name": "F", "thickness": .3}, "REI 60")])
def test_ficha_de_tipologias(familia, tipo, clase):
    planos = TT.planos_de(familia, T.normalizar(familia, tipo))
    assert planos["resistencia_fuego"] == "" and "resistencia_fuego" in [c.clave for c in TT.campos_familia(familia)]
    nuevo = TT.tipo_de(familia, {**planos, "resistencia_fuego": clase.lower()})
    assert nuevo["resistencia_fuego"] == clase and clase in T.resumen(familia, nuevo)
    assert "resistencia_fuego" not in TT.tipo_de(familia, {**planos, "resistencia_fuego": ""}, nuevo)
    with pytest.raises(ValueError):
        TT.tipo_de(familia, {**planos, "resistencia_fuego": "mucha"})


def test_una_clase_imposible_la_senala_la_validacion():
    from arquitectura_ingecad.validacion_fuentes import problemas
    with Sesion() as s:
        muro = datos(s.muro((0, 0), (4, 0)))
        assert problemas(muro) == []
        assert "no válida" in problemas({**muro, "resistencia_fuego": "EI 7"})[0]


# --- el panel ------------------------------------------------------------------------


@pytest.mark.parametrize("grados,origen", LUGARES)
def test_forjados_entre_viviendas_rei_60(grados, origen):
    with Sesion() as s:
        e = edificio(s, 3, grados, origen)
        fila = _filas(s)["si1_ei"]
        assert fila["estado"] == "PENDIENTE" and fila["valor"] == "0 de 2 cumplen"     # dos forjados; los muros, no
        fuego_tools.asignar(s.ctx, [e["losas"][3.0]], "REI 60")
        fuego_tools.asignar(s.ctx, [e["losas"][6.0]], "R 60")
        fila = _filas(s)["si1_ei"]
        assert fila["estado"] == "INCUMPLE" and fila["valor"] == "1 de 2 cumplen"
        assert "exige REI 60" in fila["detalle"][0]["texto"]
        assert _filas(s)["si6_estructura"]["valor"] == "2 de 2 cumplen"


def test_dos_viviendas_en_la_misma_planta_ei_60_y_la_medianera_ei_120():
    with Sesion() as s:
        q = [(0, 0), (12, 0), (12, 6), (0, 6)]
        muros = [s.muro(a, b, 0.3, reference="eje", wall_category="medianera" if i == 3 else "fachada")
                 for i, (a, b) in enumerate(zip(q, q[1:] + q[:1]))]
        medio = s.muro((6, 0), (6, 6), 0.2, reference="eje", wall_category="particion")
        from arquitectura_ingecad import unidades_tools as U
        for n, x in (("A", 3), ("B", 9)):
            s.recinto((x, 3), "Salón")
            U.asignar(s.ctx, [x_ for x_ in s.d.doc.modelspace() if (datos(x_) or {}).get("kind") == "space"
                              and not datos(x_).get("unidad_uso")], "vivienda", n)
        for clase, estado in (("EI 45", "INCUMPLE"), ("EI 60", "CUMPLE")):
            fuego_tools.asignar(s.ctx, [medio], clase)
            assert _filas(s)["si1_ei"]["estado"] == estado
        assert _filas(s)["si2_medianeras"]["estado"] == "PENDIENTE"
        fuego_tools.asignar(s.ctx, [muros[3]], "EI 120")
        assert _filas(s)["si2_medianeras"]["estado"] == "CUMPLE"
        # una puerta entre dos viviendas
        puerta = s.aplicar(A.create_opening(medio, 1, .885, 0, 2.1, kind="door"), kind="opening")
        fuego_tools.asignar(s.ctx, [puerta], "EI 30")
        assert _filas(s)["si1_puertas"]["estado"] == "INCUMPLE"                 # falta el cierre automático
        fuego_tools.asignar(s.ctx, [puerta], "EI 30-C5")
        assert _filas(s)["si1_puertas"]["estado"] == "CUMPLE"


def test_pilares_y_garaje_bajo_viviendas():
    with Sesion() as s:
        e = edificio(s, 2, sotano=True)
        pilar = s.aplicar(CO.column_command(e["q"]((4, 4)), {
            "shape": "rect", "width": .3, "depth": .3, "height": 2.7, "base": -3.0, "rotation": 0}), kind="column")
        fuego_tools.asignar(s.ctx, [pilar], "R 90")
        estructura = _filas(s)["si6_estructura"]
        assert any("R 90; exige R 120, aparcamiento" in d["texto"] for d in estructura["detalle"])
        techo = _filas(s)["si1_ei"]["detalle"]
        assert any("exige REI 120, sector de aparcamiento" in d["texto"] for d in techo)


def test_unifamiliar_con_garaje_es_local_de_riesgo_bajo():
    with Sesion() as s:
        for a, b in (((0, 0), (10, 0)), ((10, 0), (10, 6)), ((10, 6), (0, 6)), ((0, 6), (0, 0))):
            s.muro(a, b, 0.3, reference="eje", wall_category="fachada")
        medio = s.muro((4, 0), (4, 6), 0.15, reference="eje", wall_category="particion")
        puerta = s.aplicar(A.create_opening(medio, 1, .885, 0, 2.1, kind="door"), kind="opening")
        s.recinto((2, 3), "Garaje")
        s.recinto((7, 3), "Salón")
        fuego_tools.asignar(s.ctx, [medio], "EI 90")
        fuego_tools.asignar(s.ctx, [puerta], "EI2 45-C5")
        filas = _filas(s, "ViviendaUnifamiliar")
        assert filas["si1_ei"]["estado"] == filas["si1_puertas"]["estado"] == "CUMPLE"
        assert "EI 90" in str(Z.RIESGO) or Z.RIESGO["bajo"][0] == 90


def test_el_panel_ya_no_deja_el_fuego_en_revisar():
    with Sesion() as s:
        edificio(s, 2)
        filas = {f["clave"]: f for f in C.evaluar(s.d)}
        for clave in ("si1_ei", "si1_puertas", "si2_medianeras", "si6_estructura"):
            assert filas[clave]["estado"] in ("PENDIENTE", "NO APLICA", "CUMPLE", "INCUMPLE")
        assert "estructura" not in filas["si_resto"]["exigencia"]


# --- U de cada forjado (DB-HE 1, tabla 3.2) -----------------------------------------------

BIB = {"materiales": {"Hormigón": {"conductividad": 2.0}, "Lana mineral": {"conductividad": 0.04}}}


def _capas(s, losa, capas):
    s.aplicar(slabs.EditSlab(losa, {**slabs.read(losa), "layers": capas, "type_name": f"F{len(capas)}"}))


def _particiones(s, **general):
    g = PA.general_options(s.d.doc)
    g["zona_cte"] = "D"
    g["he_global"].update(general)
    return particiones_he.filas(PR.leer(s.d.doc), g, BIB, BLOQUE, {})[0]


@pytest.mark.parametrize("grados,origen", LUGARES)
def test_cada_forjado_tiene_su_u(grados, origen):
    with Sesion() as s:
        e = edificio(s, 3, grados, origen)
        _capas(s, e["losas"][3.0], [[0.05, "Lana mineral"], [0.25, "Hormigón"]])
        _capas(s, e["losas"][6.0], [[0.30, "Hormigón"]])
        u1, u2 = (particiones_he.u_forjado(slabs.read(e["losas"][z]), BIB)[0] for z in (3.0, 6.0))
        assert u1 == pytest.approx(1 / (0.2 + 0.05 / 0.04 + 0.25 / 2)) and u2 == pytest.approx(1 / (0.2 + 0.15))
        fila = _particiones(s)
        textos = [d["texto"] for d in fila["detalle"] if "Forjado" in d["texto"]]
        # el de abajo, aislado, cumple; el de arriba, 2,86 frente a 1,20, no: entre 1A y 2A, y 1B y 2B
        assert fila["estado"] == "INCUMPLE" and len(textos) == 2 and all("2,86 frente a 1,20" in t for t in textos)
        assert all("1" in t and "2" in t for t in textos)


def test_la_declarada_en_heglobal_solo_suple_a_los_que_no_tienen_capas():
    with Sesion() as s:
        e = edificio(s, 3)
        _capas(s, e["losas"][6.0], [[0.30, "Hormigón"]])
        assert any("sin composición por capas" in d["texto"] for d in _particiones(s)["detalle"])
        textos = [d["texto"] for d in _particiones(s, u_forjado_unidades=1.0)["detalle"] if "Forjado" in d["texto"]]
        assert len(textos) == 2 and all("2,86" in t for t in textos)


def test_sin_forjado_dibujado_se_dice():
    with Sesion() as s:
        edificio(s, 2, forjados=False)
        assert any("FORJADO" in d["texto"] for d in _particiones(s)["detalle"])
