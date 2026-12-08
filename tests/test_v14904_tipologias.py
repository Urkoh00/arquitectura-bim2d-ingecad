# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: TIPOLOGIAS — biblioteca de tipologías por familia, vínculo con los elementos y biblioteca de usuario (1.49.04).
import json
import types
import uuid
from pathlib import Path

import pytest

from arquitectura_ingecad import architectural as arq
from arquitectura_ingecad import columns, slabs
from arquitectura_ingecad import cubiertas as C
from arquitectura_ingecad import parameters_arq as P
from arquitectura_ingecad import tipologias as T
from tests.test_v14901_alzado_esquinas import planta

MURO = {"name": "Fachada ladrillo", "layers": [[0.115, "Ladrillo"], [0.06, "XPS"], [0.07, "Ladrillo hueco"]],
        "wall_category": "fachada"}
PILAR = {"name": "HA 35x35", "shape": "rect", "width": 0.35, "depth": 0.35, "radius": 0.15,
         "material": "Hormigón armado"}
FORJADO = {"name": "Unidireccional 30", "slab_kind": "forjado",
           "layers": [[0.25, "Forjado unidireccional"], [0.05, "Mortero"]]}
CUBIERTA = {"name": "Plana invertida", "layers": [[0.25, "Forjado"], [0.08, "XPS"], [0.05, "Grava"]]}


@pytest.fixture(autouse=True)
def biblioteca(tmp_path, monkeypatch):
    monkeypatch.setenv("ARQ_BIBLIOTECA_TIPOLOGIAS", str(tmp_path / "tipologias.json"))


class Historia:
    """Ejecuta órdenes de edición sobre el dibujo y las deshace en orden inverso."""

    def __init__(self, doc):
        self.documento = types.SimpleNamespace(doc=doc, dirty=False)
        self.hechas = []

    def execute(self, orden):
        orden.do(self.documento)
        self.hechas.append(orden)

    def undo(self):
        self.hechas.pop().undo(self.documento)


def caso():
    """Caja de 6×5 con cuatro muros, un pilar de 30×30 y un forjado de 0,20 con cara superior a 3 m."""
    puntos = [(0, 0), (6, 0), (6, 5), (0, 5)]
    doc, _ids = planta(puntos)
    msp = doc.modelspace()
    pilar = {"kind": "column", "schema": 2, "id": uuid.uuid4().hex, "ifc_class": "IfcColumn",
             "center": [2.0, 2.0], "shape": "rect", "width": 0.3, "depth": 0.3, "height": 3.0,
             "base": 0.0, "rotation": 0.0}
    arq._xdata(msp, msp.add_lwpolyline(columns.column_points((2, 2), pilar), close=True), pilar)
    losa = slabs.validate({"kind": "slab", "schema": 1, "id": uuid.uuid4().hex, "ifc_class": "IfcSlab",
                           "name": "Forjado", "slab_kind": slabs.DEFAULT_KIND, "material": "Sin definir",
                           "outer": [list(p) for p in puntos], "holes": [], "thickness": 0.2, "base": 2.8})
    sombreado = msp.add_hatch()
    slabs._geometry(sombreado, losa)
    slabs._xdata(msp, sombreado, losa)
    return doc, Historia(doc)


def _de(doc, kind):
    return [(e, arq.metadata(e)) for e in doc.modelspace() if (arq.metadata(e) or {}).get("kind") == kind]


def test_normalizar_y_validar_familias():
    muro = T.normalizar("muro", MURO)
    assert muro["thickness"] == pytest.approx(0.245) and muro["id"] == T.ident_por_nombre("muro", MURO["name"])
    forjado = T.normalizar("forjado", FORJADO)
    assert forjado["thickness"] == pytest.approx(0.30) and forjado["material"] == "Forjado unidireccional"
    pilar = T.normalizar("pilar", PILAR)
    assert pilar["cover"] == 0.0 and pilar["insulation_mode"] == "auto"
    with pytest.raises(ValueError, match="repetida"):
        T.validar_familia("pilar", [PILAR, {**PILAR, "name": " ha 35X35 "}])
    with pytest.raises(ValueError, match="forma"):
        T.normalizar("pilar", {**PILAR, "shape": "estrella"})
    with pytest.raises(ValueError, match="sin nombre"):
        T.normalizar("forjado", {**FORJADO, "name": " "})
    # Los parámetros conservan id y descripción de los tipos de muro y validan las familias nuevas.
    valores = P.copy.deepcopy(P.DEFAULTS)
    valores["wall_types"] = [{**MURO, "id": "abc", "descripcion": "Fachada principal"}]
    valores["column_types"] = [PILAR]
    P.validate_defaults(valores)
    assert valores["column_types"][0]["id"] == T.ident_por_nombre("pilar", PILAR["name"])
    tipo = P.normalise_type(valores["wall_types"][0])
    assert tipo["id"] == "abc" and tipo["descripcion"] == "Fachada principal"


def test_vincular_propagar_y_deshacer():
    doc, sesion = caso()
    valores = P.copy.deepcopy(P.DEFAULTS)
    valores = T.a_proyecto(valores, {"muro": [MURO], "pilar": [PILAR], "forjado": [FORJADO]})
    muro = T.lista(valores, "muro")[0]
    pilar = T.lista(valores, "pilar")[0]
    forjado = T.lista(valores, "forjado")[0]
    # Sin tipología todavía.
    assert {T.estado(valores, f, r)["estado"] for f, _e, r in T.elementos(doc)} == {"sin"}
    # Asignar: una orden por elemento, aplicadas en un Deshacer.
    ordenes = [T.cambio_elemento("muro", e, muro) for e, _r in _de(doc, "wall")]
    ordenes += [T.cambio_elemento("pilar", e, pilar) for e, _r in _de(doc, "column")]
    ordenes += [T.cambio_elemento("forjado", e, forjado) for e, _r in _de(doc, "slab")]
    for orden in ordenes:
        sesion.execute(orden)
    estados = {(f, T.estado(valores, f, r)["estado"]) for f, _e, r in T.elementos(doc)}
    assert estados == {("muro", "vinculado"), ("pilar", "vinculado"), ("forjado", "vinculado")}
    (_e, losa), = _de(doc, "slab")
    assert losa["base"] + losa["thickness"] == pytest.approx(3.0) and losa["thickness"] == pytest.approx(0.30)
    assert losa["tipologia"] == forjado["id"] and losa["layers"] == forjado["layers"]
    (_e, columna), = _de(doc, "column")
    assert columna["width"] == pytest.approx(0.35) and columna["tipologia"] == pilar["id"]
    # Retoque a mano: el muro queda modificado.
    entidad, _registro = _de(doc, "wall")[0]
    from arquitectura_ingecad.architectural_v10 import edit_wall

    sesion.execute(edit_wall(entidad, thickness=0.3))
    info = T.estado(valores, "muro", arq.metadata(entidad))
    assert info["estado"] == "modificado" and "thickness" in info["diferencias"]
    cuenta, huerfanos = T.recuento(valores, doc)
    assert cuenta[("muro", muro["id"])] == {"vinculado": 3, "modificado": 1} and not huerfanos
    # La tipología cambia: «solo vinculados» respeta el retoque; sin la opción, lo sobrescribe.
    # Se juzga frente a la definición anterior (aún en «valores»).
    nuevo = T.normalizar("muro", {**muro, "layers": [[0.24, "Bloque"]]})
    assert nuevo["id"] == muro["id"]
    ordenes, avisos = T.cambios_propagar(valores, doc, "muro", nuevo, solo_vinculados=True)
    assert len(ordenes) == 3 and not avisos
    ordenes, avisos = T.cambios_propagar(valores, doc, "muro", nuevo)
    assert len(ordenes) == 4
    valores["wall_types"] = [nuevo]
    for orden in ordenes:
        sesion.execute(orden)
    assert [arq.metadata(e)["thickness"] for e, _r in _de(doc, "wall")] == pytest.approx([0.24] * 4)
    for _orden in ordenes:
        sesion.undo()
    assert arq.metadata(entidad)["thickness"] == pytest.approx(0.3)
    assert {T.estado(valores, "muro", r)["estado"] for _e, r in _de(doc, "wall")} == {"modificado"}
    # Borrar la tipología deja huérfanos los elementos vinculados.
    valores["column_types"] = []
    assert T.recuento(valores, doc)[1] == {"pilar": 1}


def test_desde_elemento_y_tipos_anteriores():
    doc, _sesion = caso()
    (_e, columna), = _de(doc, "column")
    tipo = T.desde_elemento("pilar", columna, "Pilar existente")
    assert tipo["width"] == pytest.approx(0.3) and tipo["id"] != T.ident_por_nombre("pilar", "Pilar existente")
    (_e, losa), = _de(doc, "slab")
    tipo = T.desde_elemento("forjado", losa, "Losa 20")
    assert tipo["thickness"] == pytest.approx(0.2) and "0,2 m" in T.resumen("forjado", tipo)
    # Un tipo de muro sin id (anterior a 1.49.04) se reconoce por el type_name del muro.
    valores = P.copy.deepcopy(P.DEFAULTS)
    valores["wall_types"] = [P.normalise_type({**MURO, "name": "Muro viejo"})]
    registro = {"kind": "wall", "id": "x", "type_name": "Muro viejo", "thickness": 0.245,
                "layers": MURO["layers"], "wall_category": "fachada", "material": "Ladrillo"}
    assert T.estado(valores, "muro", registro)["estado"] == "vinculado"


def test_biblioteca_de_usuario(tmp_path):
    assert T.leer_biblioteca() == {}
    ruta = T.escribir_biblioteca({"pilar": [PILAR], "forjado": [FORJADO]})
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    assert datos["formato"] == T.FORMATO and set(datos["familias"]) == {"pilar", "forjado"}
    leida = T.leer_biblioteca()
    proyecto = {"pilar": [{**PILAR, "width": 0.4, "id": "propio"}]}
    combinada, informe = T.combinar(proyecto, leida)
    assert informe == {"añadidas": 1, "sustituidas": 0, "conservadas": ["Pilares: HA 35x35"]}
    assert combinada["pilar"][0]["width"] == pytest.approx(0.4)
    combinada, informe = T.combinar(proyecto, leida, sustituir=True)
    assert informe["sustituidas"] == 1
    assert combinada["pilar"][0]["width"] == pytest.approx(0.35) and combinada["pilar"][0]["id"] == "propio"
    (tmp_path / "malo.json").write_text('{"formato": "otro"}', encoding="utf-8")
    with pytest.raises(ValueError, match="no es una biblioteca"):
        T.leer_biblioteca(tmp_path / "malo.json")


def test_cubierta_toma_espesor_y_estratos():
    modelo = json.loads(sorted((Path(__file__).parent / "datos/cubiertas_b0").glob("*.json"))[6].read_text())["model"]
    modelo.update(mode="automatic", solution=None)
    tipo = T.normalizar("cubierta", CUBIERTA)
    assert tipo["thickness"] == pytest.approx(0.38) and tipo["material"] == "Forjado"
    nuevo = C.resolver(T.modelo_cubierta(modelo, T.valores_de("cubierta", tipo)))
    assert nuevo["thickness"]["value"] == pytest.approx(0.38) and len(nuevo["layers"]) == 3
    assert nuevo["tipologia"] == tipo["id"] and nuevo["type_name"] == "Plana invertida"
    assert T.estado({"roof_types": [tipo]}, "cubierta", nuevo)["estado"] == "vinculado"
    # Al cambiar de tipología, los estratos conservan su identidad por posición.
    otro = T.normalizar("cubierta", {**CUBIERTA, "layers": [[0.3, "Forjado"], [0.1, "XPS"]]})
    segundo = C.resolver(T.modelo_cubierta(nuevo, T.valores_de("cubierta", otro)))
    assert [c["id"] for c in segundo["layers"]] == [c["id"] for c in nuevo["layers"][:2]]


def test_campos_de_la_ficha_ida_y_vuelta():
    from arquitectura_ingecad import tipologias_tools as H
    from arquitectura_ingecad.linea_campos import ErrorValidacionCampo

    assert H.leer_capas("0,115 Ladrillo perforado; 6 cm XPS;") == [[0.115, "Ladrillo perforado"], [0.06, "XPS"]]
    with pytest.raises(ErrorValidacionCampo):
        H.leer_capas("0,1")
    for familia, tipo in (("muro", MURO), ("pilar", PILAR), ("forjado", FORJADO), ("cubierta", CUBIERTA),
                          ("hueco", {"name": "V1", "type": "window", "values": {"width": 1.2, "height": 1.3,
                                                                              "he_uh": 1.8}})):
        normal = T.normalizar(familia, tipo)
        planos = H.planos_de(familia, normal)
        assert H.tipo_de(familia, planos, normal) == normal
        claves = {c.clave for c in H.campos_familia(familia)}
        assert set(planos) <= claves | {"descripcion"}
    # Forjado sin capas: espesor y material propios.
    planos = {**H.planos_de("forjado", {}), "name": "Losa", "capas": "", "thickness": 0.25, "material": "HA"}
    losa = H.tipo_de("forjado", planos)
    assert losa["thickness"] == pytest.approx(0.25) and losa["layers"] == [] and losa["material"] == "HA"


def test_transaccion_actualiza_asigna_y_respeta_retoques():
    from arquitectura_ingecad import tipologias_tools as H
    from arquitectura_ingecad.architectural_v10 import edit_wall

    doc, sesion = caso()
    valores = T.a_proyecto(P.copy.deepcopy(P.DEFAULTS), {"muro": [MURO], "pilar": [PILAR]})
    muros = _de(doc, "wall")
    (columna, _r), = _de(doc, "column")
    # Asignar: tres muros y el pilar; el cuarto muro queda sin tipología.
    familias = T.de_proyecto(valores)
    ident_muro, ident_pilar = familias["muro"][0]["id"], familias["pilar"][0]["id"]
    nuevos, ordenes, avisos = H.transaccion(
        valores, doc, familias, asignaciones=[*((e, ident_muro) for e, _r in muros[:3]), (columna, ident_pilar)])
    assert len(ordenes) == 4 and not avisos
    for orden in ordenes:
        sesion.execute(orden)
    sesion.execute(edit_wall(muros[0][0], thickness=0.4))
    lineas = H.informe(nuevos, doc)
    assert "Muros: 1 tipologías (1 sin tipología)" in lineas
    assert any("Fachada ladrillo" in linea and "3 elementos, 1 retocados" in linea for linea in lineas)
    assert [f for f, _e, _t in H.desfasados_de(nuevos, doc)] == ["muro"]
    # Cambiar la tipología del muro: solo los dos vinculados; con «incluir», también el retocado.
    familias = T.de_proyecto(nuevos)
    familias["muro"][0] = T.normalizar("muro", {**familias["muro"][0], "layers": [[0.3, "Bloque"]]})
    _n, ordenes, _a = H.transaccion(nuevos, doc, familias)
    assert len(ordenes) == 2
    _n, ordenes, _a = H.transaccion(nuevos, doc, familias, incluir_modificados=True)
    assert len(ordenes) == 3
    # Sin cambios de contenido no hay órdenes.
    assert H.transaccion(nuevos, doc, T.de_proyecto(nuevos))[1] == []


def test_exportar_e_importar_entre_proyectos():
    from arquitectura_ingecad import tipologias_tools as H

    origen = T.a_proyecto(P.copy.deepcopy(P.DEFAULTS), {"pilar": [PILAR], "cubierta": [CUBIERTA]})
    ruta, informe = H.exportar(origen)
    # También viajan los tipos de muro que el dibujo trae por defecto.
    assert ruta == T.ruta_biblioteca()
    assert informe["añadidas"] == sum(len(T.lista(origen, f)) for f in T.FAMILIAS)
    destino = T.a_proyecto(P.copy.deepcopy(P.DEFAULTS), {"pilar": [{**PILAR, "width": 0.5}]})
    nuevos, informe = H.importar(destino)
    assert informe["añadidas"] == 1 and "Pilares: HA 35x35" in informe["conservadas"]
    assert nuevos["roof_types"][0]["name"] == "Plana invertida"
    assert nuevos["column_types"][0]["width"] == pytest.approx(0.5)
    P.validate_defaults(nuevos)
