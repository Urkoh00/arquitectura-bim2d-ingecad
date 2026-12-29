# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: IFC escrito directamente por el plugin: esquema, geometría, huecos, capas, tipos y elección de ficheros (v1.49.34).
import datetime
import json
import math
from collections import Counter

import pytest

from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import bim_export as B
from arquitectura_ingecad import exchange as X
from arquitectura_ingecad import ifc_directo as I
from arquitectura_ingecad import ifc_esquema as E
from tests.escenario_auditoria4 import Sesion
from tests.escenario_v14928 import ascensor, edificio
from tests.escenario_v14931 import bajante, torre
from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_r27_archivos_conversion import muro, responder
from tests.test_v14927_unidades import LUGARES
from tests.test_wall_tools import Session

ifcopenshell = pytest.importorskip("ifcopenshell")
FECHA = datetime.datetime(2026, 12, 17, 12, tzinfo=datetime.timezone.utc)


def _modelo(s, ruta):
    """(contrato, IFC abierto, avisos); siempre sin errores de esquema ni de reglas."""
    import ifcopenshell.validate as V

    cuerpos = {}
    contrato = X.build(s.d.doc, project="Casa Ñandú", cuerpos=cuerpos)
    avisos = I.escribir(contrato, cuerpos, ruta, version="prueba", fecha=FECHA)
    modelo = ifcopenshell.open(str(ruta))
    registro = V.json_logger()
    V.validate(modelo, registro, express_rules=True)
    assert not registro.statements, registro.statements[:3]
    return contrato, modelo, avisos


def _geometria(contrato, modelo):
    """Cada sólido, con sus huecos restados, tiene el volumen y el sitio del contrato."""
    import ifcopenshell.geom as G
    import ifcopenshell.util.shape as S

    propio, mundo = G.settings(), G.settings()
    mundo.set("use-world-coords", True)
    for e in contrato["elements"]:
        pieza = modelo.by_guid(e["guid"])
        volumen = S.get_volume(G.create_shape(propio, pieza).geometry)
        esperado = (e.get("quantities") or {}).get("NetVolume", e["volume"])
        assert volumen == pytest.approx(esperado, rel=2e-3, abs=1e-4), e["name"]
        vertices = S.get_vertices(G.create_shape(mundo, pieza).geometry)
        puntos = [p for c in e["faces"] for p in c["outer"]]
        for i in range(3):
            # A coordenadas UTM el lector solo da 3 mm.
            assert vertices[:, i].min() == pytest.approx(min(p[i] for p in puntos), abs=3e-3)
            assert vertices[:, i].max() == pytest.approx(max(p[i] for p in puntos), abs=3e-3)


# --- Modelo completo -------------------------------------------------------------

@pytest.mark.parametrize("grados,origen", LUGARES)
def test_edificio_completo(tmp_path, grados, origen):
    with Sesion() as s:
        e = edificio(s, 3, grados=grados, origen=origen)
        ascensor(s, e)
        contrato, m, avisos = _modelo(s, tmp_path / "e.ifc")
        _geometria(contrato, m)
    assert not avisos and m.schema == "IFC4"
    guids = {p.GlobalId for p in m.by_type("IfcProduct")}
    assert {x["guid"] for x in contrato["elements"]} <= guids
    assert Counter(x["ifc_class"] for x in contrato["elements"]) == Counter(
        p.is_a() for p in (*m.by_type("IfcElement"), *m.by_type("IfcSpace")) if not p.is_a("IfcOpeningElement"))
    huecos = [h for x in contrato["elements"] for h in x.get("openings", [])]
    assert len(m.by_type("IfcRelVoidsElement")) == len(huecos)
    rellenos = {r.RelatedBuildingElement.GlobalId: r.RelatingOpeningElement.GlobalId for r in m.by_type("IfcRelFillsElement")}
    assert rellenos == {x["guid"]: x["fills"] for x in contrato["elements"] if x.get("fills")}
    plantas = {p.GlobalId: p.Elevation for p in m.by_type("IfcBuildingStorey")}
    assert plantas == {n["guid"]: n["elevation"] for n in contrato["levels"]}
    assert m.by_type("IfcProject")[0].Name == "Casa Ñandú"
    # Nada se mide lejos del origen: la parcela lleva el desplazamiento.
    lejos = [p for p in m.by_type("IfcCartesianPoint") if max(map(abs, p.Coordinates)) > 1000]
    assert len(lejos) == (1 if max(map(abs, origen)) > 1000 else 0)


def test_cada_elemento_en_su_planta(tmp_path):
    from ifcopenshell.util.element import get_container

    with Sesion() as s:
        edificio(s, 3)
        contrato, m, _a = _modelo(s, tmp_path / "e.ifc")
    nombres = {n["id"]: n["guid"] for n in contrato["levels"]}
    for x in contrato["elements"]:
        pieza = m.by_guid(x["guid"])
        planta = pieza.Decomposes[0].RelatingObject if x["ifc_class"] == "IfcSpace" else get_container(pieza)
        assert planta.GlobalId == nombres[x["level_id"]]


def test_propiedades_y_cantidades_segun_las_plantillas_oficiales(tmp_path):
    from ifcopenshell.util.element import get_psets
    from ifcopenshell.util.pset import PsetQto

    with Sesion() as s:
        e = edificio(s, 3)
        ascensor(s, e)
        bajante(s, e["q"]((1.0, 7.0)), rise=9.0)
        contrato, m, _a = _modelo(s, tmp_path / "e.ifc")
    plantillas = PsetQto("IFC4")
    for grupo in (*m.by_type("IfcPropertySet"), *m.by_type("IfcElementQuantity")):
        if grupo.Name.startswith("ARQ_"):
            continue
        plantilla = {h.Name: h for h in plantillas.get_by_name(grupo.Name).HasPropertyTemplates}
        for p in grupo.HasProperties if grupo.is_a("IfcPropertySet") else grupo.Quantities:
            assert p.Name in plantilla, (grupo.Name, p.Name)
            if p.is_a("IfcPropertySingleValue"):
                assert p.NominalValue.is_a() == plantilla[p.Name].PrimaryMeasureType
    for x in contrato["elements"]:
        datos = get_psets(m.by_guid(x["guid"]))
        for nombre, valor in (x.get("quantities") or {}).items():
            escritos = [g[nombre] for n, g in datos.items() if nombre in g and (n.startswith("Qto_") or n == "ARQ_Cantidades")]
            assert escritos == [pytest.approx(valor)]


def test_la_tabla_del_esquema_es_la_de_ifc4():
    esquema = ifcopenshell.ifcopenshell_wrapper.schema_by_name("IFC4")
    for clase, (propios, enumerados, tipo, del_tipo) in E.CLASES.items():
        nombres = [a.name() for a in esquema.declaration_by_name(clase).all_attributes()]
        assert tuple(nombres[len(nombres) - len(propios):]) == propios
        for a in esquema.declaration_by_name(clase).all_attributes():
            if a.name() in enumerados:
                assert enumerados[a.name()] == set(a.type_of_attribute().declared_type().enumeration_items())
        if tipo:
            nombres = [a.name() for a in esquema.declaration_by_name(tipo).all_attributes()]
            assert tuple(nombres[len(nombres) - len(del_tipo):]) == del_tipo


# --- Muros: capas, tipos y uniones ----------------------------------------------

CAPAS = [[0.115, "Ladrillo"], [0.08, "Lana mineral"], [0.105, "Hormigón"]]


def _recinto(s, **muro):
    esquinas = [(0, 0), (6, 0), (6, 4), (0, 4)]
    muros = [s.aplicar(A.create_wall(a, b, 0.3, 2.7, reference=muro.pop("referencia", "eje") if i == 0 else "eje", **muro))
             for i, (a, b) in enumerate(zip(esquinas, esquinas[1:] + esquinas[:1]))]
    s.recinto((3, 2), "Salón")
    return muros


def test_capas_en_su_sitio_desde_la_cara_exterior(tmp_path):
    with Sesion() as s:
        _recinto(s, layers=CAPAS, orden_capas="exterior-interior", type_name="Fachada tipo", wall_role="muros")
        contrato, m, avisos = _modelo(s, tmp_path / "e.ifc")
        _geometria(contrato, m)
    assert not avisos
    usos = m.by_type("IfcMaterialLayerSetUsage")
    assert len(usos) == 1 and len(m.by_type("IfcMaterialLayerSet")) == 1
    capas = [(c.LayerThickness, c.Material.Name) for c in usos[0].ForLayerSet.MaterialLayers]
    assert capas == [tuple(c) for c in CAPAS]
    for x in contrato["elements"]:
        if x["ifc_class"] == "IfcWall":
            # Dibujado en sentido antihorario, el exterior queda a la derecha del eje: y = −0,15.
            assert x["params"]["cara_exterior_resuelta"] == "derecha"
            assert (usos[0].DirectionSense, usos[0].OffsetFromReferenceLine) == ("POSITIVE", pytest.approx(-0.15))
            primera = x["params"]["capas_colocadas"][0]
            assert primera["min"] == pytest.approx(usos[0].OffsetFromReferenceLine) and primera["material"] == "Ladrillo"


@pytest.mark.parametrize("lado,sentido,desplazamiento", [("izquierda", "NEGATIVE", 0.15), ("derecha", "POSITIVE", -0.15)])
def test_capas_con_la_cara_exterior_elegida(tmp_path, lado, sentido, desplazamiento):
    with Sesion() as s:
        s.aplicar(A.create_wall((0, 0), (5, 0), 0.3, 2.7, reference="eje", layers=CAPAS, orden_capas="exterior-interior",
                                cara_exterior=lado, type_name="F", wall_role="muros"))
        _c, m, _a = _modelo(s, tmp_path / "e.ifc")
    uso = m.by_type("IfcMaterialLayerSetUsage")[0]
    assert (uso.DirectionSense, uso.OffsetFromReferenceLine) == (sentido, pytest.approx(desplazamiento))


def test_capas_sin_cara_exterior_se_avisan(tmp_path):
    with Sesion() as s:
        s.aplicar(A.create_wall((0, 0), (5, 0), 0.3, 2.7, reference="eje", layers=CAPAS, orden_capas="exterior-interior",
                                type_name="F", wall_role="muros"))
        _c, m, avisos = _modelo(s, tmp_path / "e.ifc")
    assert len(m.by_type("IfcMaterialLayer")) == 3 and "CARAEXTERIOR" in avisos[0]


def test_un_tipo_por_cada_muro_distinto(tmp_path):
    from ifcopenshell.util.element import get_type

    with Sesion() as s:
        edificio(s, 3)
        contrato, m, _a = _modelo(s, tmp_path / "e.ifc")
    for x in contrato["elements"]:
        tipo = get_type(m.by_guid(x["guid"]))
        assert tipo is not None and tipo.Name, x["name"]
        if x["ifc_class"] == "IfcWall":
            capas = next(r.RelatingMaterial for r in tipo.HasAssociations if r.is_a("IfcRelAssociatesMaterial"))
            assert capas.TotalThickness == pytest.approx(x["params"]["thickness"])
    nombres = [t.Name for t in m.by_type("IfcWallType")]
    assert len(nombres) == len(set(nombres)) and "Muro de fachada de 0,30 m" in nombres


def test_las_uniones_de_muros(tmp_path):
    with Sesion() as s:
        _recinto(s)
        _c, m, _a = _modelo(s, tmp_path / "e.ifc")
    uniones = m.by_type("IfcRelConnectsPathElements")
    assert len(uniones) == 4
    assert {(u.RelatingConnectionType, u.RelatedConnectionType) for u in uniones} <= {("ATSTART", "ATEND"), ("ATEND", "ATSTART")}


def test_un_tabique_se_une_al_costado_de_la_fachada(tmp_path):
    with Sesion() as s:
        _recinto(s)
        tabique = X.ifc_guid(X.metadata(s.aplicar(A.create_wall((3, 0), (3, 4), 0.1, 2.7, reference="eje")))["id"])
        _c, m, _a = _modelo(s, tmp_path / "e.ifc")
    suyas = [u for u in m.by_type("IfcRelConnectsPathElements") if u.RelatedElement.GlobalId == tabique]
    assert sorted(u.RelatedConnectionType for u in suyas) == ["ATEND", "ATSTART"]
    assert {u.RelatingConnectionType for u in suyas} == {"ATPATH"} and len(m.by_type("IfcRelConnectsPathElements")) == 6


@pytest.mark.parametrize("bulge", (0.4, -0.7))
def test_muro_curvo_con_huecos(tmp_path, bulge):
    with Sesion() as s:
        muro = s.aplicar(A.create_wall((0, 0), (6, 0), 0.3, 2.7, bulge=bulge, reference="izquierda"))
        s.aplicar(A.create_opening(muro, 1.5, 1.2, 0.9, 1.2, kind="window"))
        s.aplicar(A.create_opening(muro, 3.5, 1.0, 0.0, 2.1, kind="gap"))
        contrato, m, _a = _modelo(s, tmp_path / "e.ifc")
        _geometria(contrato, m)
    eje = next(r for r in m.by_type("IfcWall")[0].Representation.Representations if r.RepresentationIdentifier == "Axis")
    assert eje.Items[0].is_a("IfcIndexedPolyCurve")


# --- Huecos y carpinterías -------------------------------------------------------

@pytest.mark.parametrize("lado", (1, -1))
@pytest.mark.parametrize("bisagra", (0, 1))
def test_la_puerta_abre_hacia_su_eje_y(tmp_path, lado, bisagra):
    """OperationType se lee mirando hacia +Y: el giro izquierdo tiene la bisagra en el origen."""
    import ifcopenshell.util.placement as U

    with Sesion() as s:
        muro = s.aplicar(A.create_wall((1, 2), (7, 5), 0.2, 2.7, reference="eje"))
        s.aplicar(A.create_opening(muro, 2.0, 0.9, 0.0, 2.1, kind="door", side=lado, hinge=bisagra))
        contrato, m, _a = _modelo(s, tmp_path / "e.ifc")
        _geometria(contrato, m)
    puerta = m.by_type("IfcDoor")[0]
    matriz = U.get_local_placement(puerta.ObjectPlacement)
    u = (6 / math.hypot(6, 3), 3 / math.hypot(6, 3))
    assert tuple(matriz[:2, 1]) == pytest.approx((-u[1] * lado, u[0] * lado))
    jamba = 2.0 + 0.9 * bisagra
    en_el_origen = math.dist(matriz[:2, 3], (1 + u[0] * jamba, 2 + u[1] * jamba)) < 1e-6
    assert puerta.OperationType == ("SINGLE_SWING_LEFT" if en_el_origen else "SINGLE_SWING_RIGHT")
    assert puerta.ObjectPlacement.PlacementRelTo == puerta.FillsVoids[0].RelatingOpeningElement.ObjectPlacement


@pytest.mark.parametrize("modo,huecos,tipo", [("nicho", 1, "RECESS"), ("adosado", 0, None), ("tabique", 1, "OPENING")])
def test_armarios(tmp_path, modo, huecos, tipo):
    with Sesion() as s:
        muro = s.aplicar(A.create_wall((0, 0), (6, 0), 0.2, 2.7, reference="eje"))
        s.aplicar(A.create_opening(muro, 2.0, 1.2, 0.0, 2.1, kind="door", cabinet=True, cabinet_mode=modo, leaves=2,
                                   operation="SLIDING", niche_depth=0.1))
        contrato, m, _a = _modelo(s, tmp_path / "e.ifc")
        _geometria(contrato, m)
    assert [h.PredefinedType for h in m.by_type("IfcOpeningElement")] == [tipo] * huecos


def test_el_mobiliario_conserva_la_clase_que_declara(tmp_path):
    with Sesion() as s:
        torre(s, 1)
        contrato, m, _a = _modelo(s, tmp_path / "e.ifc")
        _geometria(contrato, m)
    declaradas = {x["guid"]: x["psets"]["ARQ_Mobiliario"]["ClaseIFCDeclarada"] for x in contrato["elements"] if "ARQ_Mobiliario" in x["psets"]}
    assert declaradas and all(m.by_guid(g).is_a() == clase for g, clase in declaradas.items())


@pytest.mark.parametrize("grados,origen", LUGARES)
def test_rejilla_y_particion_virtual(tmp_path, grados, origen):
    from arquitectura_ingecad import grids
    from arquitectura_ingecad import particiones_virtuales as VP

    a = math.radians(grados)

    def q(x, y):
        return (origen[0] + x * math.cos(a) - y * math.sin(a), origen[1] + x * math.sin(a) + y * math.cos(a))
    with Sesion() as s:
        for p, r in (((0, 0), (6, 0)), ((6, 0), (6, 4)), ((6, 4), (0, 4)), ((0, 4), (0, 0))):
            s.aplicar(A.create_wall(q(*p), q(*r), 0.2, 2.7, reference="eje"))
        s.aplicar(VP.create([q(3, 0.1), q(3, 3.9)]))
        s.recinto(q(1, 1), "Salón")
        s.ctx.execute(grids.create_grid(q(0, 0), {"x": "1x6", "y": "1x4", "angle": grados}))
        contrato, m, _a = _modelo(s, tmp_path / "e.ifc")
        _geometria(contrato, m)
    rejilla = m.by_type("IfcGrid")[0]
    assert sorted(e.AxisTag for e in (*rejilla.UAxes, *rejilla.VAxes)) == ["1", "2", "A", "B"]
    largos = sorted(math.dist(*(p.Coordinates for p in e.AxisCurve.Points)) for e in (*rejilla.UAxes, *rejilla.VAxes))
    esperados = sorted(math.dist(*e["points"]) for e in contrato["reference_grids"]["grids"][0]["axes"])
    assert largos == pytest.approx(esperados)
    virtual = m.by_type("IfcVirtualElement")[0]
    assert virtual.GlobalId == contrato["virtual_partitions"][0]["guid"] and virtual.ContainedInStructure


def test_fase_de_reforma(tmp_path):
    from ifcopenshell.util.element import get_psets

    from arquitectura_ingecad.architectural import _xdata, metadata
    with Sesion() as s:
        _recinto(s)
        entidad = next(e for e in s.entidades() if (metadata(e) or {}).get("kind") == "wall")
        _xdata(s.d.doc.modelspace(), entidad, {**metadata(entidad), "fase": "demoler"})
        guid = X.ifc_guid(metadata(entidad)["id"])
        _c, m, _a = _modelo(s, tmp_path / "e.ifc")
    assert get_psets(m.by_guid(guid))["Pset_WallCommon"]["Status"] == ["DEMOLISH"]


# --- Texto STEP ------------------------------------------------------------------

def test_textos_y_numeros():
    assert I.cadena("L'Ñ\\ 😀") == "'L''\\X2\\00D1\\X0\\\\\\ \\X2\\D83DDE00\\X0\\'"
    valores = (0, -0.0, 1, 0.3, 1e-13, 1234567.125, 1e20)
    # El intercambio conserva el dato, también cuando es menor que la antigua precisión.
    assert [float(I.real(valor)) for valor in valores] == list(valores)
    assert math.copysign(1, float(I.real(-0.0))) == -1
    assert float(I.real(1e-13)) != 0
    for malo in (math.nan, math.inf):
        with pytest.raises(ValueError, match="no finita"):
            I.real(malo)
    with pytest.raises(TypeError):
        I.valor_step(object())


def test_un_enumerado_desconocido_no_estropea_el_fichero():
    elemento = {"ifc_class": "IfcWall", "name": "Muro", "psets": {}, "enums": {"PredefinedType": "RARO"}}
    assert I.clase_y_enumerados(elemento)[:3] == ("IfcWall", {"PredefinedType": "USERDEFINED"}, "RARO")
    assert I.clase_y_enumerados({**elemento, "ifc_class": "IfcNave"})[0] == "IfcBuildingElementProxy"


def test_exportar_dos_veces_da_el_mismo_fichero(tmp_path):
    with Sesion() as s:
        edificio(s, 2)
        cuerpos = {}
        contrato = X.build(s.d.doc, cuerpos=cuerpos)
        uno, dos = (I.texto(contrato, cuerpos, fecha=FECHA)[0] for _ in range(2))
    assert uno == dos and uno.isascii()


# --- Elección de ficheros --------------------------------------------------------

@pytest.fixture
def _preferencia(tmp_path, monkeypatch):
    monkeypatch.setenv("ARQ_CONFIG_EXPORTACION", str(tmp_path / "conf" / "exportacion.json"))


@pytest.mark.parametrize("palabras,ficheros", [
    (["obra.arqbim"], {"obra.arqbim"}), (["obra.ifc"], {"obra.ifc"}), (["ambos", "obra.ifc"], {"obra.arqbim", "obra.ifc"}),
    (["ifc", "obra"], {"obra.ifc"}), (["obra v1.2"], {"obra v1.2.arqbim"})])
def test_por_orden(tmp_path, _preferencia, palabras, ficheros):
    destino = tmp_path / "salida"
    destino.mkdir()
    with Sesion() as s:
        _recinto(s)
        assert B.exportar_bim(s.ctx, *palabras[:-1], str(destino / palabras[-1]))
        texto = "\n".join(s.avisos)
    assert {p.name for p in destino.iterdir()} == ficheros
    assert ("Ábralo en IngeTrazo" in texto) == any(f.endswith(".arqbim") for f in ficheros)


def test_los_dos_ficheros_llevan_los_mismos_elementos(tmp_path, _preferencia):
    with Sesion() as s:
        edificio(s, 2)
        B.exportar_bim(s.ctx, "ambos", str(tmp_path / "obra"))
    contrato = json.loads((tmp_path / "obra.arqbim").read_text(encoding="utf-8"))
    m = ifcopenshell.open(str(tmp_path / "obra.ifc"))
    assert "ifc_avisos" not in contrato
    assert all(m.by_guid(e["guid"]) for e in contrato["elements"])


def test_si_el_ifc_falla_no_se_escribe_nada(tmp_path, _preferencia, monkeypatch):
    def fallo(*_a, **_k):
        raise ValueError("medida no finita")
    monkeypatch.setattr(I, "texto", fallo)
    with Sesion() as s:
        _recinto(s)
        assert B.exportar_bim(s.ctx, "ambos", str(tmp_path / "obra")) is None
        assert "medida no finita" in "\n".join(s.avisos)
    assert not list(tmp_path.glob("obra*"))


def test_la_ficha_explica_lo_que_escribe_y_recuerda_la_eleccion(tmp_path, _preferencia):
    from PySide6.QtWidgets import QApplication

    _app = QApplication.instance() or QApplication([])
    assert B.salida_preferida() == "arqbim"
    (tmp_path / "obra.ifc").write_text("x")
    with Sesion() as s:
        piezas = B.formulario(s.ctx, tmp_path / "obra", B.salida_preferida())._arq
        assert piezas["resumen"].text() == "Se escribirá obra.arqbim."
        piezas["opciones"]["ambos"].setChecked(True)
        assert piezas["resumen"].text() == "Se escribirá obra.arqbim y obra.ifc. Se reemplaza obra.ifc."
        from arquitectura_ingecad.familias_exportacion import CLAVES
        assert piezas["leer"]() == (str(tmp_path / "obra"), "ambos", list(CLAVES))   # todas, por omisión
    B.recordar_salida("ambos")
    assert B.salida_preferida() == "ambos"


def test_por_linea_de_ordenes(plugin, tmp_path, _preferencia):
    sesion = Session(plugin)
    muro(sesion)
    herramienta = sesion.tool("-EXPORTARBIM")
    responder(herramienta, {"salida": "IFC4 (.ifc)", "ruta": str(tmp_path / "obra")})
    assert [p.name for p in tmp_path.glob("obra*")] == ["obra.ifc"] and B.salida_preferida() == "ifc"
