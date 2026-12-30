# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: hallazgos verificados de la auditoría de Google AI Studio sobre la v1.49.75 (G1-G8 y menores).
import copy
import gzip
import io
import sys
from pathlib import Path

import ezdxf
import pytest

from arquitectura_ingecad import architectural as arq
from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_wall_tools import Session, draw

RAIZ = Path(__file__).resolve().parents[1]


# --- G1: editar un hueco en IngeTrazo alcanza a su segunda carpintería y a sus sombras fijas ---


def _arq_edit():
    import importlib.util

    ruta = RAIZ / "arquitectura_ingetrazo" / "_arq_edit.py"
    spec = importlib.util.spec_from_file_location("_arq_edit_v14976", ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules["_arq_edit_v14976"] = modulo
    spec.loader.exec_module(modulo)
    return modulo


def test_las_piezas_de_un_hueco_son_las_que_deriva_el_intercambio():
    from arquitectura_ingecad import doble, sombras_fijas

    AE = _arq_edit()
    piezas = AE.piezas("v1")
    assert {"v1", "v1-cuerpo", "v1-proteccion"} <= piezas
    assert "v1-doble" in piezas
    assert '"-doble"' in Path(doble.__file__).read_text(encoding="utf-8")   # id de doble.segunda
    assert {f"v1-{elemento}" for elemento in sombras_fijas.NOMBRES} <= piezas


def test_la_edicion_marca_pendiente_lo_que_la_propuesta_ya_no_trae():
    fuente = (RAIZ / "arquitectura_ingetrazo" / "_arq_edit.py").read_text(encoding="utf-8")
    assert "familia = piezas(ident)" in fuente
    assert "source not in replacements" in fuente


# --- G2: el ancho bloqueado de una puerta descuenta sus fijos laterales -------------------------


def test_ancho_bloqueado_de_puerta_con_fijos_laterales(plugin):
    sesion = Session(plugin)
    carpinteria = sesion.tool("CARPINTERIA")
    carpinteria.v.update(type="door", leaves=1, frame_width=0.04, fijo_inicio=0.40, fijo_final=0.30)
    carpinteria.v.pop("curve_mode", None)
    carpinteria._hole_width(1.80, None, 0)
    assert carpinteria._width() == pytest.approx(1.80)


# --- G3: un tipo sin orden de capas no se reinterpreta desde la paleta -------------------------


def test_paleta_con_tipo_sin_orden_no_impone_cara_dibujada(plugin):
    from arquitectura_ingecad import parameters_arq
    from arquitectura_ingecad.paleta_arq import preparar_cambio

    sesion = Session(plugin)
    muro = sesion.tool("MURO")
    muro.thickness, muro.reference = 0.30, "eje"
    draw(muro, (0, 0), (6, 0))
    entidad = next(e for e in sesion.walls().values() if e.dxftype() != "INSERT")
    datos = arq.metadata(entidad)
    valores = parameters_arq.load_defaults(sesion.document)
    valores = copy.deepcopy(valores)
    valores["wall_types"].append({"name": "Antiguo sin orden", "thickness": 0.30, "material": "Ladrillo",
                                  "wall_category": "fachada", "layers": [[0.30, "Ladrillo"]]})
    parameters_arq.SetArchitecturalDefaults(valores).do(sesion.document)
    from arquitectura_ingecad.architectural_v10 import edit_wall

    sesion.history.execute(edit_wall(entidad, orden_capas="exterior-interior"))
    assert arq.metadata(entidad)["orden_capas"] == "exterior-interior"
    ctx = sesion.tool("MURO").ctx
    for orden in preparar_cambio(entidad, "type_name", "Antiguo sin orden", ctx):
        sesion.history.execute(orden)
    final = arq.metadata(entidad)
    assert final["type_name"] == "Antiguo sin orden" and "orden_capas" not in final
    assert datos["id"] == final["id"]


# --- G4: añadir un nivel con una fila seleccionada no lee una fila a medias -------------------


def test_anadir_nivel_con_fila_seleccionada(plugin, monkeypatch):
    from PySide6.QtWidgets import QApplication, QPushButton

    from arquitectura_ingecad import levels as niveles

    app = QApplication.instance() or QApplication([])
    errores = []
    monkeypatch.setattr(sys, "excepthook", lambda *datos: errores.append(datos))
    sesion = Session(plugin)
    ctx = sesion.tool("MURO").ctx
    dialogo, leer = niveles.form(ctx, niveles.load(sesion.document))
    try:
        tabla = dialogo._arq["table"]
        tabla.setCurrentCell(0, 0)
        filas = tabla.rowCount()
        boton = next(b for b in dialogo.findChildren(QPushButton) if b.text() == "Añadir nivel")
        boton.click()
        app.processEvents()
        assert tabla.rowCount() == filas + 1
        assert errores == []
        assert len(leer()["levels"]) == filas + 1
    finally:
        dialogo.close()


# --- G5: la sincronización se retira ante cualquier error, no solo ValueError ------------------


def test_sincronizacion_retira_la_regeneracion_ante_otro_error(plugin, monkeypatch):
    from core import actions, commands

    from arquitectura_ingecad import muros_vecinos, reactor
    from tests.test_v14975_grok import _estado

    sesion = Session(plugin)
    muro = sesion.tool("MURO")
    muro.thickness, muro.reference = 0.30, "eje"
    draw(muro, (0, 0), (6, 0), (6, 4))
    movido = next(e for e in sesion.walls().values() if e.dxftype() != "INSERT")
    sesion.history.execute(actions.move_entities([movido], 0.0, 0.5))
    solo_nativo = _estado(sesion.document)
    sesion.history.undo()

    def falla(self, document):
        raise OSError("disco no disponible")

    monkeypatch.setattr(muros_vecinos.SeguirCandados, "do", falla)
    propietario = "ensayo-v14976-sincronizacion"
    commands.register_reactor(reactor.ArquitecturaReactor(), propietario)
    try:
        sesion.history.execute(actions.move_entities([movido], 0.0, 0.5))
        assert _estado(sesion.document) == solo_nativo
        assert not getattr(sesion.document, "_arq_reacting", False)
    finally:
        commands.unregister_reactors(propietario)


# --- G6: una puerta opaca con fijos acristalados tiene ganancia solar en su ficha --------------


def test_puerta_opaca_con_fijos_no_es_no_aplica():
    from arquitectura_ingecad import he_huecos

    registro = {"type": "door", "width": 1.6, "height": 2.1, "leaves": 1, "frame_width": 0.05,
                "he_fraccion_vidrio": 0.0, "he_envolvente": "si"}
    sin = he_huecos.comprobar(registro, {"zona_cte": "C"})
    con = he_huecos.comprobar({**registro, "fijo_inicio": 0.4}, {"zona_cte": "C"})
    assert sin["solar"]["estado"] == "NO APLICA"
    assert con["solar"]["estado"] != "NO APLICA"


# --- G7: un dato nuevo de las piezas de cubierta no invalida las guardadas --------------------


def test_pieza_de_cubierta_sin_un_dato_posterior_se_completa(monkeypatch):
    from arquitectura_ingecad import cubiertas_huecos as H

    pieza = {**H.normalizar({"tipo": "ventana"}), "id": "p1", "xy": [1.0, 2.0]}
    guardada = copy.deepcopy(pieza)
    nuevas = copy.deepcopy(H.INICIALES)
    nuevas["ventana"]["dato_posterior"] = "valor inicial"
    monkeypatch.setattr(H, "INICIALES", nuevas)
    H.validar([guardada])
    assert guardada["dato_posterior"] == "valor inicial"
    with pytest.raises(ValueError, match="desconocidos"):
        H.validar([{**pieza, "inventado": 1}])
    with pytest.raises(ValueError, match="incompletos"):
        H.validar([{**pieza, "name": "  con espacios  "}])


# --- G8: DATOSCTE aplica los máximos de la ficha al validar -----------------------------------


def test_datos_cte_rechaza_porcentajes_por_encima_del_maximo():
    from arquitectura_ingecad import datos_cte

    datos = datos_cte.defectos()
    datos["acs"]["solar"] = 150.0
    with pytest.raises(ValueError, match="acs.solar"):
        datos_cte.validar(datos)
    datos["acs"]["solar"] = 60.0
    assert datos_cte.validar(datos)["acs"]["solar"] == 60.0


# --- Menores -----------------------------------------------------------------------------------


def test_esqueleto_no_identifica_anillos_por_id():
    fuente = (RAIZ / "arquitectura_ingecad" / "geom" / "esqueleto_cubierta.py").read_text(encoding="utf-8")
    assert "id(puntos)" not in fuente


def test_limites_de_espacio_comprueban_la_referencia_escrita():
    fuente = (RAIZ / "arquitectura_ingecad" / "ifc_limites_espacio.py").read_text(encoding="utf-8")
    assert "if creada != referencias[limite['id']]" in fuente


def _respuesta(datos):
    class R(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *_):
            self.close()
    return R(datos)


def test_descarga_que_no_se_puede_importar_conserva_la_copia(tmp_path, monkeypatch):
    import hashlib

    from arquitectura_ingecad import biblioteca_termica as B

    datos = gzip.compress(b"contenido")
    monkeypatch.setattr(B, "ruta_usuario", lambda: tmp_path / "biblioteca.json")
    monkeypatch.setattr(B, "SHA256_DESCARGA", hashlib.sha256(datos).hexdigest())

    def ilegible(_ruta):
        raise ValueError("catálogo ilegible")

    monkeypatch.setattr(B, "importar", ilegible)
    copia = tmp_path / "BDCatalogo.bdc.utf8.gz"
    copia.write_bytes(b"anterior")
    with pytest.raises(ValueError, match="ilegible"):
        B.descargar(abrir=lambda _u: _respuesta(datos))
    assert copia.read_bytes() == b"anterior"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["BDCatalogo.bdc.utf8.gz"]


def test_comentario_step_sin_cerrar_se_avisa():
    from arquitectura_ingecad import catalogo_constructivo as C

    _entidades, _cabecera, avisos = C.leer_step("ISO-10303-21;\nDATA;\n#1=IFCWALL('a');\n/* sin cerrar\n#2=IFCWALL('b');")
    assert avisos.get("comentario_sin_cerrar") == 1


def test_catalogo_de_niveles_en_metros_va_troceado(monkeypatch):
    from arquitectura_ingecad import levels, unidades_exportacion

    largo = {"schema": 1, "active": "n0", "levels": [
        {"id": f"n{i}", "name": f"Planta número {i}", "elevation": 3.0 * i} for i in range(20)]}
    monkeypatch.setattr(levels, "load", lambda _dibujo: copy.deepcopy(largo))
    dibujo = ezdxf.new()
    dibujo.header["$INSUNITS"] = 4
    copia = unidades_exportacion.copia_en_metros(dibujo)
    registro = copia.rootdict.get(levels.KEY)
    assert all(len(str(t.value)) <= 240 for t in registro.tags if t.code == 1)


def test_hueco_sin_medida_es_error_de_datos():
    muro = {"id": "m1", "a": [0.0, 0.0], "b": [5.0, 0.0], "thickness": 0.2, "height": 2.7,
            "openings": [{"id": "h1", "offset": None, "width": 1.0, "sill": 0.0, "height": 2.0},
                         {"id": "h2", "offset": 2.0, "width": 1.0, "sill": 0.0, "height": 2.0,
                          "cabinet_mode": "adosado"}]}
    with pytest.raises(ValueError):
        arq.validate_wall(muro)


def test_ordenes_de_datos_del_cte_en_el_perfil_de_normativa():
    from arquitectura_ingecad import perfiles

    for orden in ("FUEGOARQ", "CLASESSUA", "ILUMINACIONARQ", "UNIDADUSO"):
        assert perfiles.minimo_de(orden) == perfiles.TERMICO
