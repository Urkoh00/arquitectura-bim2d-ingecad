# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ESCALERAARQ — escalera BIM recta, en L y en U: planta, Deshacer, IfcStair y DB-SUA 1, 4 (1.49.10).
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.escenarios_r27 import modulo
from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_wall_tools import Session


def _escaleras(s):
    A = modulo(s.plugin, "architectural")
    return [e for e in s.document.doc.modelspace() if (A.metadata(e) or {}).get("kind") == "stair"]


def _insertar(s, opciones=(), textos=(), elecciones=(), arranque=(0.0, 0.0), subida=(5.0, 0.0)):
    t = s.tool("ESCALERAARQ")
    respuestas_texto = list(textos)
    respuestas_eleccion = list(elecciones)
    t.ctx.ask_text = lambda pregunta, defecto="": respuestas_texto.pop(0)
    t.ctx.ask_choice = lambda pregunta, opciones, defecto="": respuestas_eleccion.pop(0)
    for opcion in opciones:
        assert t.on_option(opcion) is True
    t.on_point(arranque)
    t.on_point(subida)
    return t


def test_geometria_y_contrahuella_sin_redondeo(plugin):
    E = modulo(plugin, "escaleras")
    datos = E.normalizar({"rise": 2.85, "risers": 17})
    assert E.contrahuella(datos) == 2.85 / 17
    assert E.tramos(datos) == [17]
    forma = E.disposicion(datos)
    [tramo] = forma["tramos"]
    assert len(tramo["huellas"]) == 16 and tramo["largo"] == pytest.approx(16 * 0.28)
    assert tramo["huellas"][-1]["cota"] == pytest.approx(16 * 2.85 / 17)
    # en L: dos tramos y una meseta cuadrada a la mitad de la subida
    datos = E.normalizar({"stair_type": "l", "rise": 2.80, "risers": 16})
    forma = E.disposicion(datos)
    assert E.tramos(datos) == [8, 8]
    [meseta] = forma["mesetas"]
    assert meseta["cota"] == pytest.approx(1.40)
    xs = [p[0] for p in meseta["contorno"]]
    assert max(xs) - min(xs) == pytest.approx(1.00)
    # en U: el segundo tramo vuelve por el otro lado del ojo
    datos = E.normalizar({"stair_type": "u", "rise": 2.80, "risers": 16, "gap": 0.2})
    segundo = E.disposicion(datos)["tramos"][1]
    ys = {round(p[1], 9) for p in segundo["contorno"]}
    assert ys == {round(0.5 + 0.2, 9), round(1.5 + 0.2, 9)}
    assert E.longitud_recorrido(datos) == pytest.approx(7 * 0.28 * 2 + 1.0)


def test_datos_no_validos(plugin):
    E = modulo(plugin, "escaleras")
    for malos in ({"width": 0}, {"risers": 1}, {"stair_type": "helicoidal"}, {"rise": float("nan")},
                  {"stair_type": "u", "risers": 3}, {"use": "otro"}, {"gap": -0.1}):
        with pytest.raises(ValueError):
            E.normalizar(malos)
    assert E.peldanos_recomendados(2.80) == 16 and E.peldanos_recomendados(3.0) == 18


def test_db_sua_uso_general_y_restringido(plugin):
    E = modulo(plugin, "escaleras")

    def estados(**valores):
        return {criterio: estado for criterio, _v, _l, estado in E.comprobaciones(E.normalizar(valores))}

    # 2,80 m en 16 peldaños: C 0,175, H 0,28, 2C+H 0,63; tramo único de 2,80 m > 2,25 m
    recta = estados(rise=2.80, risers=16)
    assert recta["Contrahuella"] == recta["Huella"] == recta["Relación 2C + H"] == "CUMPLE"
    assert recta["Altura salvada por tramo"] == "INCUMPLE"
    assert recta["Pasamanos"] == "REVISAR"
    # en U con meseta a media altura: 1,40 m por tramo
    assert estados(stair_type="u", rise=2.80, risers=16)["Altura salvada por tramo"] == "CUMPLE"
    # con ascensor y fuera de zona pública valen 0,185 m y 3,20 m por tramo
    con_ascensor = estados(rise=2.96, risers=16, lift=True)
    assert con_ascensor["Contrahuella"] == "CUMPLE" and con_ascensor["Altura salvada por tramo"] == "CUMPLE"
    assert estados(rise=2.96, risers=16)["Contrahuella"] == "INCUMPLE"
    assert estados(going=0.25)["Huella"] == "INCUMPLE"
    assert estados(width=0.90)["Anchura del tramo"] == "REVISAR"
    # uso restringido: C ≤ 0,20, H ≥ 0,22, anchura ≥ 0,80
    restringido = estados(use="restringido", rise=2.80, risers=14, going=0.22, width=0.80)
    assert set(restringido.values()) == {"CUMPLE"}
    assert estados(use="restringido", rise=2.80, risers=13)["Contrahuella"] == "INCUMPLE"


def test_insertar_deshacer_y_bloque_compartido(plugin):
    s = Session(plugin)
    profundidad = s.history.depth
    t = _insertar(s, opciones=["Tipo", "Desnivel"], elecciones=["En U (meseta de media vuelta)"],
                  textos=["2,80"], subida=(0.0, 5.0))
    [escalera] = _escaleras(s)
    datos = modulo(plugin, "architectural").metadata(escalera)
    assert s.history.depth == profundidad + 1
    assert datos["stair_type"] == "u" and datos["risers"] == 16 and datos["ifc_class"] == "IfcStair"
    assert datos["rotation"] == pytest.approx(90.0) and escalera.dxf.layer.startswith("ARQ-ESCALERAS")
    assert escalera.dxf.name in s.document.doc.blocks
    assert any("DB-SUA 1, 4 (comprobación parcial): REVISAR" in linea for linea in s.out)
    assert "<fin>" in s.out and t.arranque == (0.0, 0.0)
    # la segunda escalera igual comparte el bloque; deshacerla no lo borra
    _insertar(s, arranque=(10.0, 0.0), subida=(10.0, 5.0))
    primera, segunda = _escaleras(s)
    assert primera.dxf.name == segunda.dxf.name
    s.history.undo()
    assert primera.dxf.name in s.document.doc.blocks
    s.history.undo()
    assert _escaleras(s) == [] and primera.dxf.name not in s.document.doc.blocks
    s.history.redo()
    assert len(_escaleras(s)) == 1


def test_opcion_no_valida_conserva_los_datos(plugin):
    s = Session(plugin)
    t = s.tool("ESCALERAARQ")
    t.ctx.ask_text = lambda pregunta, defecto="": "1"
    assert t.on_option("Peldaños") is True
    assert t.values["risers"] == 16
    assert any("al menos 2 peldaños" in linea for linea in s.out)
    t.ctx.ask_text = lambda pregunta, defecto="": "abc"
    t.on_option("Anchura")
    assert t.values["width"] == 1.0 and any("valor no válido" in linea for linea in s.out)
    t.on_point((0, 0))
    assert t.on_point((0, 0)) is None and _escaleras(s) == []
    assert any("distinta del arranque" in linea for linea in s.out)


def test_simbolo_de_planta_y_vista_previa(plugin):
    s = Session(plugin)
    E = modulo(plugin, "escaleras")
    t = s.tool("ESCALERAARQ")
    segmentos = t.preview_segments((1.0, 1.0))
    datos = E.normalizar({})
    # contorno, 16 contrahuellas, línea de huella, flecha y marca de arranque
    trazos = E.simbolo(datos)
    assert len(trazos) == 1 + 16 + 1 + 1 + 1
    assert len(segmentos) == sum(len(tr["points"]) - (0 if tr["closed"] else 1) for tr in trazos)
    t.on_point((0.0, 0.0))
    xs = [p[0] for a, b in t.preview_segments((0.0, -3.0)) for p in (a, b)]
    assert max(map(abs, xs)) == pytest.approx(0.5)          # gira hacia el cursor: baja por -y


def test_exportacion_ifcstair_valida_en_ingetrazo(plugin, tmp_path):
    s = Session(plugin)
    _insertar(s, opciones=["Tipo", "Giro"], elecciones=["En L (meseta en esquina)", "derecha"])
    data = s.export(tmp_path)
    [escalera] = [e for e in data["elements"] if e["ifc_class"] == "IfcStair"]
    assert escalera["enums"] == {"PredefinedType": "QUARTER_TURN_STAIR"}
    E = modulo(plugin, "escaleras")
    datos = E.normalizar(escalera["params"])
    assert escalera["psets"]["Pset_StairCommon"] == {
        "NumberOfRiser": 16, "NumberOfTreads": 14, "RiserHeight": pytest.approx(0.175), "TreadLength": 0.28}
    volumen = sum(abs(E._area(p)) * (z1 - z0) for p, (z0, z1) in E.celdas(datos))
    assert escalera["volume"] == pytest.approx(volumen) and volumen > 0
    assert escalera["plan_area"] == pytest.approx(2 * 7 * 0.28 * 1.0 + 1.0)
    # giro a la derecha: el segundo tramo queda por debajo del eje (y < 0)
    assert min(p[1] for o, _h in escalera["footprint"] for p in o) == pytest.approx(-0.5 - 7 * 0.28)
    z = [v[2] for cara in escalera["faces"] for v in cara["outer"]]
    assert (min(z), max(z)) == pytest.approx((0.0, 15 * 0.175))   # la última huella es el forjado
    from arquitectura_ingetrazo import arquitectura_bim as X
    contrato = json.loads(json.dumps(data))
    X.validate_contract(contrato)
    if not os.environ.get("INGETRAZO_SRC"):
        return
    # escena e IFC con las fuentes de IngeTrazo, en su propio proceso (otro paquete core)
    ruta = tmp_path / "escalera.arqbim"
    ruta.write_text(json.dumps(data), encoding="utf-8")
    proceso = subprocess.run(
        [sys.executable, "-X", "utf8", "-I", str(Path(__file__).with_name("escenario_v14910_escalera.py")), str(ruta)],
        env=os.environ.copy(), text=True, encoding="utf-8", capture_output=True, timeout=90, check=False)
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr


def test_desplazar_y_girar_con_ordenes_de_ingecad(plugin, tmp_path):
    from core.actions import TransformCommand
    from ezdxf.math import Matrix44

    s = Session(plugin)
    _insertar(s)
    [escalera] = _escaleras(s)
    E = modulo(plugin, "escaleras")
    matriz = Matrix44.z_rotate(math.pi / 2) @ Matrix44.translate(3.0, 4.0, 0.0)
    s.history.execute(TransformCommand("ROTATE", [escalera], matriz))
    datos = E.leer(escalera)
    assert datos["position"] == pytest.approx([3.0, 4.0])
    assert datos["rotation"] == pytest.approx(90.0)
    [huella] = E.huella_planta(datos)
    assert sorted({round(p[1], 9) for p in huella}) == pytest.approx([4.0, 4.0 + 15 * 0.28])
    s.history.undo()
    assert E.leer(escalera)["position"] == pytest.approx([0.0, 0.0])


def test_fila_del_panel_cumplimiento(plugin):
    s = Session(plugin)
    C = modulo(plugin, "cumplimiento")
    assert C.escaleras(s.document.doc)["estado"] == "NO APLICA"
    _insertar(s)
    fila = C.escaleras(s.document.doc)
    assert fila["estado"] == "INCUMPLE" and fila["valor"] == "1 escalera"
    textos = [d["texto"] for d in fila["detalle"]]
    assert any("altura salvada por tramo" in texto for texto in textos)
    assert all(d["handles"] == [_escaleras(s)[0].dxf.handle] for d in fila["detalle"])
