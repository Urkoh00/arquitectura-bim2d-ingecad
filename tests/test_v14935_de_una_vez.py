# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: copiar plantas, cotas exteriores, etiquetas, cuatro alzados y cuatro muros (v1.49.35).
import math

import pytest
from core import actions

from arquitectura_ingecad import alzados_edificio as AE
from arquitectura_ingecad import architectural as MD
from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import cabinets
from arquitectura_ingecad import copia_plantas as CP
from arquitectura_ingecad import cotas
from arquitectura_ingecad import cotas_exteriores as CE
from arquitectura_ingecad import escalera_tools as ESC
from arquitectura_ingecad import etiquetas as ET
from arquitectura_ingecad import exchange as X
from arquitectura_ingecad import fases_tools
from arquitectura_ingecad import levels as L
from arquitectura_ingecad import muebles, muebles_catalogo, particiones_virtuales, slabs
from arquitectura_ingecad import muros_rectangulo as MR
from arquitectura_ingecad import vistas_arq as V
from arquitectura_ingecad import vistas_edicion, vistas_estado
from tests.escenario_auditoria4 import Sesion, giro_utm
from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_wall_tools import Session

P1 = {"id": "n1", "name": "Planta primera", "elevation": 3.0}
P2 = {"id": "n2", "name": "Planta segunda", "elevation": 6.2}
CAJA = ((0, 0), (8, 0)), ((8, 0), (8, 5)), ((8, 5), (0, 5)), ((0, 5), (0, 0))


def plantas(s, *extra):
    catalogo = L.load(s.d)
    catalogo["levels"] += [dict(v) for v in (extra or (P1, P2))]
    L.apply(s.ctx, catalogo)
    return L.load(s.d)["active"]


def por_nivel(s, clase):
    salida = {}
    for m in s.datos(clase):
        salida.setdefault(m.get("level"), []).append(m)
    return salida


def vivienda(s):
    """Una planta con un elemento de cada clase que se copia."""
    muros = [s.muro(a, b) for a, b in CAJA]
    tabique = s.muro((4, 0), (4, 5), 0.1, wall_category="particion")
    s.aplicar(A.create_opening(muros[0], 1, 1.2, 0.9, 1.2, kind="window"), kind="opening")
    s.aplicar(A.create_opening(tabique, 3.5, 0.8, 0, 2.1, kind="door"), kind="opening")
    s.pilar((6, 2))
    s.recinto((2, 2), "Salón")
    slabs.apply_new(s.ctx, [(0, 0), (8, 0), (8, 5), (0, 5)], [[(5, 3.5), (7, 3.5), (7, 4.5), (5, 4.5)]])
    s.aplicar(particiones_virtuales.create([(4.05, 3), (7.85, 3)]), kind="virtual_partition")
    datos = muebles_catalogo.definicion("cama_individual")
    datos.update(base=0.0, level_id=L.load(s.d)["active"], level="Planta baja")
    muebles.insertar(s.ctx, (1, 4.4), datos)
    ESC.insertar(s.ctx, (5, 1), 0, {"rise": 3.0, "risers": 18})
    return muros, tabique


# --- copiar a otras plantas --------------------------------------------------
def test_la_planta_entera_se_copia_con_identidad_propia_y_un_solo_deshacer():
    with Sesion() as s:
        baja = plantas(s)
        vivienda(s)
        antes, hondo = s.foto(), s.h.depth
        orden = CP.copiar(s.ctx, CP.filtrar(CP.inventario(s.d.doc), baja), ["n1"])
        assert s.h.depth == hondo + 1
        assert orden.recuento() == {"wall": 5, "opening": 2, "column": 1, "slab": 1, "space": 1,
                                    "virtual_partition": 1, "furniture": 1, "stair": 1}
        for clase in CP.CLASES:
            ids = [m["id"] for m in s.datos(clase)]
            assert len(ids) == len(set(ids)), clase
        muros = {m["id"]: m for m in s.datos("wall")}
        for hueco in s.datos("opening"):
            origen = hueco.get("copied_from")
            assert (muros[hueco["wall_id"]]["level_id"] == "n1") == bool(origen)
        despues = s.foto()
        s.h.undo()
        assert s.foto() == antes
        s.h.redo()
        assert s.foto() == despues
        assert not s.contrato()["issues"]


def test_las_alturas_se_ajustan_a_la_planta_de_destino():
    with Sesion() as s:
        baja = plantas(s)                                    # planta baja de 3,00 m y primera de 3,20 m
        vivienda(s)
        s.muro((9, 0), (9, 2), altura=1.1)                   # un murete no llega al techo
        CP.copiar(s.ctx, CP.filtrar(CP.inventario(s.d.doc), baja), ["n1"])
        arriba = por_nivel(s, "wall")["Planta primera"]
        assert sorted({round(m["height"], 6) for m in arriba}) == [1.1, 2.9]
        assert {m["base"] for m in arriba} == {3.0}
        assert por_nivel(s, "column")["Planta primera"][0]["height"] == pytest.approx(2.9)
        escalera = por_nivel(s, "stair")["Planta primera"][0]
        assert escalera["rise"] == pytest.approx(3.2)
        assert 0.13 <= escalera["rise"] / escalera["risers"] <= 0.175
        sala_baja, sala_alta = (por_nivel(s, "space")[n][0] for n in ("Planta baja", "Planta primera"))
        assert sala_alta["area"] == pytest.approx(sala_baja["area"]) and sala_alta["number"] != sala_baja["number"]


def test_sin_ajustar_conserva_las_medidas():
    with Sesion() as s:
        baja = plantas(s)
        vivienda(s)
        CP.copiar(s.ctx, CP.filtrar(CP.inventario(s.d.doc), baja), ["n1"], ajustar=False)
        assert {m["height"] for m in por_nivel(s, "wall")["Planta primera"]} == {2.7}
        assert por_nivel(s, "stair")["Planta primera"][0]["rise"] == 3.0


def test_un_muro_ligado_a_la_planta_de_encima_sube_con_la_copia():
    with Sesion() as s:
        baja = plantas(s)
        s.muro((0, 0), (5, 0), height_constraint="level", top_level_id="n1", base_offset=0.0, top_offset=-0.3)
        orden = CP.copiar(s.ctx, CP.filtrar(CP.inventario(s.d.doc), baja), ["n1", "n2"])
        primera, segunda = (por_nivel(s, "wall")[n][0] for n in ("Planta primera", "Planta segunda"))
        assert primera["top_level_id"] == "n2" and primera["height"] == pytest.approx(2.9)
        assert segunda["height_constraint"] == "fixed" and segunda["height"] == pytest.approx(2.7)
        assert any("altura fija" in a for a in orden.avisos)


def test_no_repite_lo_que_ya_esta_y_lo_dice():
    with Sesion() as s:
        baja = plantas(s)
        vivienda(s)
        s.muro((8, 0), (0, 0), base=3.0, level_id="n1", level="Planta primera")     # al revés, pero el mismo
        orden = CP.copiar(s.ctx, CP.filtrar(CP.inventario(s.d.doc), baja), ["n1"])
        assert orden.omitidos == 2                            # el muro y su ventana
        assert orden.recuento()["wall"] == 4
        with pytest.raises(ValueError, match="ya tenía"):
            CP.copiar(s.ctx, CP.filtrar(CP.inventario(s.d.doc), baja), ["n1"])


def test_solo_lo_seleccionado_y_la_carpinteria_va_con_su_muro():
    with Sesion() as s:
        plantas(s)
        muros, _t = vivienda(s)
        cara = next(e for e in s.entidades() if (m := MD.metadata(e) or {}).get("kind") == "junction_edge"
                    and m["wall_ids"] == [MD.metadata(muros[0])["id"]])
        grupos = CP.inventario(s.d.doc, [cara])
        assert CP.copiar(s.ctx, grupos, ["n1"]).recuento() == {"wall": 1, "opening": 1}
        ventana = s.de_clase("opening")[0]
        assert CP.inventario(s.d.doc, [ventana]) == {}


def test_lo_que_es_de_todo_el_edificio_no_se_copia_y_la_unidad_de_uso_tampoco():
    from arquitectura_ingecad.unidades_tools import asignar
    with Sesion() as s:
        from arquitectura_ingecad import cubiertas, cubiertas_cad
        baja = plantas(s)
        vivienda(s)
        asignar(s.ctx, s.de_clase("space"), "vivienda", "Vivienda 1")
        s.aplicar(cubiertas_cad.crear(cubiertas.crear_fuente(
            [(0, 0), (8, 0), (8, 5), (0, 5)], nivel_id=baja, pendiente=0.4, vuelo=0.3)), kind="roof")
        orden = CP.copiar(s.ctx, CP.filtrar(CP.inventario(s.d.doc), baja), ["n1"])
        assert len(s.datos("roof")) == 1 and any("cubiertas" in a for a in orden.avisos)
        assert "unidad_uso" not in por_nivel(s, "space")["Planta primera"][0]
        assert any("UNIDADUSO" in a for a in orden.avisos)


def test_una_ventana_que_no_cabe_en_la_planta_baja_de_techo_se_rechaza_sin_tocar_nada():
    with Sesion() as s:
        baja = plantas(s, P1, {"id": "n2", "name": "Altillo", "elevation": 5.0},
                       {"id": "n3", "name": "Cubierta", "elevation": 8.0})
        muro = s.muro((0, 0), (8, 0))
        s.aplicar(A.create_opening(muro, 1, 1.2, 0.9, 1.5, kind="window"), kind="opening")
        antes = s.foto()
        with pytest.raises(ValueError, match="no cabe en «Planta primera»"):
            CP.copiar(s.ctx, CP.filtrar(CP.inventario(s.d.doc), baja), ["n1"])
        assert s.foto() == antes


def test_armario_muro_curvo_barandilla_y_fase_se_copian_iguales():
    with Sesion() as s:
        baja = plantas(s)
        muros, _t = vivienda(s)
        s.aplicar(cabinets.create(muros[2], 1.0, 1.6, 0.6, 2.4, mode="adosado"), kind="opening")
        s.muro((10, 0), (14, 0), bulge=0.5)
        s.muro((10, 4), (14, 4), 0.05, 1.1, wall_category="defensa", defense_type="barandilla", void_ratio=0.8)
        fases_tools.asignar(s.ctx, [muros[1]], "nuevo")
        CP.copiar(s.ctx, CP.filtrar(CP.inventario(s.d.doc), baja), ["n1"])
        contrato = s.contrato()
        assert not contrato["issues"]
        abajo, arriba = por_nivel(s, "wall")["Planta baja"], por_nivel(s, "wall")["Planta primera"]
        for clave in ("bulge", "fase", "wall_category", "defense_type"):
            assert sorted(str(m.get(clave)) for m in abajo) == sorted(str(m.get(clave)) for m in arriba)
        assert {m["height"] for m in arriba if m["wall_category"] == "defensa"} == {1.1}


def test_el_ifc_del_edificio_copiado_es_valido(tmp_path):
    ifcopenshell = pytest.importorskip("ifcopenshell")
    import ifcopenshell.validate as validador
    from arquitectura_ingecad import bim_export
    with Sesion() as s:
        baja = plantas(s)
        vivienda(s)
        CP.copiar(s.ctx, CP.filtrar(CP.inventario(s.d.doc), baja), ["n1", "n2"])
        bim_export.exportar_bim(s.ctx, "ifc", str(tmp_path / "torre"))
    modelo = ifcopenshell.open(str(tmp_path / "torre.ifc"))
    registro = validador.json_logger()
    validador.validate(modelo, registro, express_rules=True)
    assert not registro.statements
    assert len(modelo.by_type("IfcWall")) == 15 and len(modelo.by_type("IfcBuildingStorey")) == 3


def test_variante_por_texto(plugin):
    sesion = Session(plugin)
    niveles = __import__(plugin.tools["MURO"].__module__.rsplit(".", 1)[0] + ".levels", fromlist=["x"])
    ctx = sesion.tool("COTAMUROS").ctx
    catalogo = niveles.load(sesion.document)
    catalogo["levels"].append(dict(P1))
    niveles.apply(ctx, catalogo)
    muro = sesion.tool("MURO")
    for p in ((0, 0), (5, 0), (5, 4)):
        muro.on_point(p)
    herramienta = sesion.tool("-COPIARPLANTA")
    while sesion.walls() and len(sesion.walls()) == 2 and herramienta._campos_texto is not None:
        herramienta.on_enter()                               # Intro acepta lo propuesto: la planta activa, a la de encima
    assert len(sesion.walls()) == 4


# --- cotas exteriores --------------------------------------------------------
L_ = ((0, 0), (10, 0), (10, 6), (6, 6), (6, 9), (0, 9))


def cuerpo_en_l(s, lugar=lambda p: p):
    muros = [s.muro(lugar(a), lugar(b)) for a, b in zip(L_, L_[1:] + L_[:1])]
    s.aplicar(A.create_opening(muros[0], 2, 1.2, 0.9, 1.2, kind="window"), kind="opening")
    return muros


def medidas(s, fila):
    return sorted(round(e.get_measurement(), 4) for e, d, *_r in CE.puestas(s.d.doc) if d["fila"] == fila)


@pytest.mark.parametrize("utm", (False, True))
def test_todo_el_exterior_huecos_quiebros_y_total(utm):
    matriz = giro_utm(27)
    with Sesion() as s:
        cuerpo_en_l(s, (lambda p: tuple(matriz.transform((*p, 0)))[:2]) if utm else (lambda p: p))
        hondo = s.h.depth
        nuevas, viejas = CE.acotar(s.ctx)
        assert s.h.depth == hondo + 1 and not viejas
        assert medidas(s, "total") == pytest.approx([9.3, 9.3, 10.3, 10.3], abs=1e-4)
        assert medidas(s, "quiebros") == pytest.approx([3.0, 4.0, 6.3, 6.3], abs=1e-4)
        assert medidas(s, "huecos") == pytest.approx([1.2, 2.15, 6.95], abs=1e-4)
        assert CE.acotar(s.ctx)[1] == nuevas                   # repetir la orden no duplica
        assert len(CE.puestas(s.d.doc)) == nuevas


def test_siguen_al_edificio_en_el_mismo_deshacer():
    with Sesion() as s:
        muros = cuerpo_en_l(s)
        CE.acotar(s.ctx)
        antes = s.foto()
        hondo = s.h.depth
        s.aplicar(A.create_opening(muros[0], 6, 1.5, 0.9, 1.2, kind="window"), kind="opening")
        assert s.h.depth == hondo + 1
        assert medidas(s, "huecos") == pytest.approx([1.2, 1.5, 2.15, 2.65, 2.8])
        s.h.undo()
        assert s.foto() == antes and medidas(s, "huecos") == pytest.approx([1.2, 2.15, 6.95])
        s.h.redo()
        assert medidas(s, "huecos") == pytest.approx([1.2, 1.5, 2.15, 2.65, 2.8])


def test_una_cota_borrada_no_vuelve_y_una_apartada_conserva_su_fila():
    with Sesion() as s:
        muros = cuerpo_en_l(s)
        CE.acotar(s.ctx)
        borrada = next(e for e, d, a, b, _l in CE.puestas(s.d.doc)
                       if d["fila"] == "total" and abs(a[1] - b[1]) < 1e-6)
        s.h.execute(actions.EraseCommand([borrada]))
        fila = [e for e, d, a, _b, _l in CE.puestas(s.d.doc) if d["fila"] == "huecos"]
        for e in fila:
            e.dxf.defpoint = (e.dxf.defpoint.x, e.dxf.defpoint.y - 2.0)
        s.aplicar(A.create_opening(muros[0], 6, 1.5, 0.9, 1.2, kind="window"), kind="opening")
        assert len(medidas(s, "total")) == 3
        assert {round(linea[1], 6) for _e, d, _a, _b, linea in CE.puestas(s.d.doc) if d["fila"] == "huecos"} == {-3.15}


def test_al_borrar_el_edificio_no_falla_y_al_moverlo_entero_las_cotas_van_con_el():
    with Sesion() as s:
        cuerpo_en_l(s)
        n, _v = CE.acotar(s.ctx)
        s.h.execute(actions.move_entities(s.entidades(), 20.0, 5.0))
        assert len(CE.puestas(s.d.doc)) == n
        assert min(a[0] for _e, _d, a, _b, _l in CE.puestas(s.d.doc)) == pytest.approx(19.85)
        s.h.execute(actions.EraseCommand([e for e in s.entidades() if e.dxftype() != "DIMENSION"]))
        s.h.undo()
        assert len(CE.puestas(s.d.doc)) == n


def test_patio_abierto_solo_acota_lo_que_se_ve_desde_fuera():
    u = [(0, 0), (12, 0), (12, 8), (8, 8), (8, 3), (4, 3), (4, 8), (0, 8)]
    lados = CE.lados([(float(x), float(y)) for x, y in u])
    norte = next(lado for lado in lados if lado["n"][1] > 0.99)
    este = next(lado for lado in lados if lado["n"][0] > 0.99)
    assert sorted(round(d, 6) for _a, _b, d in norte["caras"]) == [3.0, 8.0, 8.0]
    assert [round(d, 6) for _a, _b, d in este["caras"]] == [12.0]     # la cara interior del patio no se ve


# --- cotas y huecos, planta por planta ---------------------------------------
def test_cada_planta_se_acota_con_sus_muros_y_en_su_capa():
    with Sesion() as s:
        plantas(s)
        for a, b in CAJA:
            s.muro(a, b)
        for a, b in (((0, 0), (6, 0)), ((6, 0), (6, 5)), ((6, 5), (0, 5)), ((0, 5), (0, 0))):
            s.muro(a, b, base=3.0, level_id="n1", level="Planta primera")
        baja = cotas.nivel_de_trabajo(s.d)
        cortes = cotas.crossings(cotas.outline_edges(s.d.doc, baja), (-1, 2.5), (9, 2.5))
        assert [round(p[0], 4) for p in cortes] == [-0.15, 0.15, 7.85, 8.15]
        CE.acotar(s.ctx)
        assert {e.dxf.layer for e, *_r in CE.puestas(s.d.doc)} == {"ARQ-COTAS@P00"}
        assert medidas(s, "total") == pytest.approx([5.3, 5.3, 8.3, 8.3])
        n = len(CE.puestas(s.d.doc))
        s.muro((3, 0), (3, 5), 0.1, base=3.0, level_id="n1", level="Planta primera")
        assert len(CE.puestas(s.d.doc)) == n                   # lo de arriba no toca lo de abajo


def test_un_muro_de_dos_plantas_no_abre_abajo_la_ventana_de_arriba():
    with Sesion() as s:
        baja = plantas(s)
        muro = s.muro((0, 0), (8, 0), altura=6.0)
        s.aplicar(A.create_opening(muro, 1, 1.2, 0.9, 1.2, kind="window"), kind="opening")
        s.aplicar(A.create_opening(muro, 5, 1.2, 3.9, 1.2, kind="window"), kind="opening")

        def jambas(nivel):
            return sorted({round(p[0], 4) for e in cotas.outline_edges(s.d.doc, nivel) for p in e[1:3]})

        assert jambas(baja) == [0.0, 1.0, 2.2, 8.0]
        assert jambas("n1") == [0.0, 5.0, 6.2, 8.0]


# --- etiquetas ---------------------------------------------------------------
CAPAS = [[0.115, "Ladrillo"], [0.06, "Lana mineral"], [0.07, "LHD"], [0.055, "Yeso"]]


def con_etiquetas(s):
    muros = [s.muro(a, b, layers=CAPAS, type_name="Fachada", orden_capas="exterior-interior") for a, b in CAJA]
    ventana = s.aplicar(A.create_opening(muros[0], 1, 1.2, 0.9, 1.2, kind="window"), kind="opening")
    pilar = s.pilar((4, 2.5))
    ET.etiquetar(s.ctx, [(MD.metadata(ventana)["id"], (1.6, -1.5), 0.0, 0.5, True),
                         (MD.metadata(muros[1])["id"], (10, 3), 0.0, 0.5, True),
                         (MD.metadata(pilar)["id"], (5, 3.5), 0.0, 0.5, True)])
    return muros, ventana, pilar


def textos(s):
    return {m["target_id"]: e.text.split("\\P") for e, m in ET.etiquetas(s.d.doc)}


def test_la_etiqueta_lee_el_elemento_y_cambia_con_el():
    with Sesion() as s:
        muros, ventana, pilar = con_etiquetas(s)
        ids = [MD.metadata(e)["id"] for e in (ventana, muros[1], pilar)]
        t = textos(s)
        assert t[ids[0]] == ["V1", "1,20 × 1,20"] and t[ids[2]] == ["30 × 30"]
        assert t[ids[1]] == ["Fachada · 30 cm (de fuera a dentro)", "11,5 Ladrillo", "6 Lana mineral", "7 LHD",
                             "5,5 Yeso"]
        antes = s.foto()
        s.aplicar(A.edit_opening(ventana, width=1.5), kind="opening")
        assert textos(s)[ids[0]][1] == "1,50 × 1,20"
        s.h.undo()
        assert s.foto() == antes and textos(s)[ids[0]] == ["V1", "1,20 × 1,20"]


def test_la_etiqueta_se_mueve_se_borra_y_se_copia_con_su_elemento():
    with Sesion() as s:
        _muros, _ventana, pilar = con_etiquetas(s)
        ident = MD.metadata(pilar)["id"]
        s.h.execute(actions.move_entities([pilar], 1.0, 0.5))
        sitio = {m["target_id"]: ET._xy(e) for e, m in ET.etiquetas(s.d.doc)}
        assert sitio[ident] == pytest.approx((6.0, 4.0))
        s.h.execute(actions.copy_entities(s.entidades(), 20.0, 0.0))
        todos = ET.elementos(s.d.doc)
        pares = [(ET._xy(e), ET.ancla(*todos[m["target_id"]], m["f"])) for e, m in ET.etiquetas(s.d.doc)]
        assert len(pares) == 6 and len({m["id"] for _e, m in ET.etiquetas(s.d.doc)}) == 6
        assert all(math.dist(a, b) < 4.0 for a, b in pares)     # cada copia señala a su propia copia
        s.h.undo()
        s.h.execute(actions.EraseCommand([pilar]))
        assert ident not in textos(s) and len(ET.etiquetas(s.d.doc)) == 2
        guias = [e for e in s.entidades() if (MD.metadata(e) or {}).get("kind") == ET.GUIA]
        assert len(guias) == 2
        s.h.undo()
        assert ident in textos(s)


def test_un_texto_escrito_a_mano_se_respeta():
    with Sesion() as s:
        _muros, ventana, _pilar = con_etiquetas(s)
        ident = MD.metadata(ventana)["id"]
        propia = next(e for e, m in ET.etiquetas(s.d.doc) if m["target_id"] == ident)
        propia.text = "Ventana existente"
        s.aplicar(A.edit_opening(ventana, width=1.5), kind="opening")
        assert propia.text == "Ventana existente"


def test_rotular_todas_no_repite_y_guarda_la_capa_de_su_planta():
    with Sesion() as s:
        baja = plantas(s)
        vivienda(s)
        CP.copiar(s.ctx, CP.filtrar(CP.inventario(s.d.doc), baja), ["n1"])
        filas = ET.pendientes(s.d, baja)
        assert len(filas) == 2
        ET.etiquetar(s.ctx, [(*f, True) for f in filas])
        assert not ET.pendientes(s.d, baja) and len(ET.pendientes(s.d, "n1")) == 2
        assert {e.dxf.layer for e, _m in ET.etiquetas(s.d.doc)} == {"ARQ-ETIQUETAS@P00"}
        assert not s.contrato()["issues"]


# --- cuatro alzados ----------------------------------------------------------
@pytest.mark.parametrize("giro,nombres", ((0, ["NORTE", "ESTE", "SUR", "OESTE"]),
                                          (45, ["NOROESTE", "NORESTE", "SURESTE", "SUROESTE"])))
def test_los_cuatro_alzados_llevan_el_nombre_de_su_orientacion(giro, nombres):
    c, n = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    with Sesion() as s:
        cuerpo_en_l(s, lambda p: (p[0] * c - p[1] * n, p[0] * n + p[1] * c))
        hondo = s.h.depth
        cambios = AE.generar(s.ctx, (30, 0))
        assert s.h.depth == hondo + 1
        assert sorted(x.datos["nombre"] for x in cambios) == sorted(nombres)
        con_ventana = max(cambios, key=lambda x: x.resumen["lineas"])
        assert con_ventana.datos["nombre"] == ("SUR" if giro == 0 else "SURESTE")
        anchos = [math.dist(x.datos["p"], x.datos["q"]) for x in cambios]
        sitios = [x.datos["insert"][0] for x in cambios]
        assert all(b - a > ancho for a, b, ancho in zip(sitios, sitios[1:], anchos))


def test_al_actualizar_se_ajustan_al_edificio_que_ha_crecido():
    with Sesion() as s:
        cuerpo_en_l(s)
        AE.generar(s.ctx, (30, 0))
        s.muro((10, 0), (16, 0))
        assert all(e["estado"] == "obsoleta" for _a, _m, e in vistas_estado.estados(s.d.doc))
        V.actualizar(s.ctx)
        anchos = {m["nombre"]: math.dist(m["p"], m["q"]) for _a, m in V.vistas(s.d.doc)}
        assert anchos["SUR"] > 16 + 2 * AE.MARGEN
        assert all(e["estado"] == "al día" for _a, _m, e in vistas_estado.estados(s.d.doc))


def test_si_el_usuario_cambia_la_linea_la_vista_es_suya():
    with Sesion() as s:
        cuerpo_en_l(s)
        AE.generar(s.ctx, (30, 0))
        ancla, datos = next((a, m) for a, m in V.vistas(s.d.doc) if m["nombre"] == "SUR")
        assert "guia_edificio" in vistas_edicion.normalizar(ancla, {"nombre": "PRINCIPAL"})
        nuevos = vistas_edicion.normalizar(ancla, {"p_x": datos["p"][0] + 3.0})
        assert "guia_edificio" not in nuevos


# --- cuatro muros por dos esquinas -------------------------------------------
def test_el_rectangulo_es_antihorario_se_marque_como_se_marque():
    for a, b in (((0, 0), (5, 4)), ((5, 4), (0, 0)), ((0, 4), (5, 0)), ((5, 0), (0, 4))):
        v = MR.esquinas(a, b)
        assert sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(v, v[1:] + v[:1])) / 2 == pytest.approx(20)
    with pytest.raises(ValueError):
        MR.esquinas((0, 0), (5, 0))


def test_cuatro_muros_por_medidas_un_deshacer_y_sin_repetir_el_muro_comun(plugin):
    sesion = Session(plugin)
    h = sesion.tool("MURO")
    h.on_option("u")
    h.on_option("i")                                           # medida exterior
    h.on_point((0, 0))
    assert len(h.preview_segments((3, 3))) == 16
    h.on_option("5x4")
    assert len(sesion.walls()) == 4
    xs = [p[0] for e in sesion.document.doc.modelspace() if e.dxftype() == "LINE" for p in (e.dxf.start, e.dxf.end)]
    assert (min(xs), max(xs)) == pytest.approx((0.0, 5.0))      # 5 m por fuera
    h.on_point((5, 0))
    h.on_point((8, 4))                                          # la estancia de al lado, desde la cara de fuera
    assert len(sesion.walls()) == 8
    h.on_point((0, 4))
    h.on_point((5, 7))
    sesion.history.undo()
    assert len(sesion.walls()) == 8
    h.on_enter()
    assert h.rectangulo is None


def test_dos_estancias_a_ejes_comparten_su_muro(plugin):
    sesion = Session(plugin)
    h = sesion.tool("MURO")
    h.reference = "eje"
    h.on_option("u")
    for p in ((0, 0), (5, 4), (5, 0), (9, 4)):
        h.on_point(p)
    assert len(sesion.walls()) == 7
    for p in ((0, 0), (5, 4)):
        h.on_point(p)
    assert len(sesion.walls()) == 7                             # ya había muros en los cuatro lados
