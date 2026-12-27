# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: correcciones de la auditoría externa de la v1.49.56 (escala de vistas, capas, next, agarres).
import ast
import math
import types
from pathlib import Path

import ezdxf
import pytest

from arquitectura_ingecad import architectural as arq
from arquitectura_ingecad.capas_dxf import bloqueada, capa, visible
from arquitectura_ingecad.escala_dibujo import escala, escala_libre
from arquitectura_ingecad.incidencias_ejecucion import ERRORES_ORDEN, primero

RAIZ = Path(__file__).resolve().parents[1]
NUCLEO = RAIZ / "arquitectura_ingecad"


# 001 — escala de las vistas previas
def test_escala_no_divide_por_cero_ni_sale_negativa():
    assert escala(200, 100, 2.0, 1.0) == pytest.approx(100.0)
    assert escala(200, 100, 2.0, 0.0) == pytest.approx(100.0)   # un tramo horizontal: manda el ancho
    assert escala(200, 100, 0.0, 0.0) is None                   # un punto: nada que dibujar
    assert escala(-20, 100, 2.0, 1.0) is None                   # cuadro menor que sus márgenes
    assert escala(200, 0.5, 2.0, 1.0) is None
    assert escala(200, 100, math.inf, 1.0) == pytest.approx(100.0)
    assert escala_libre(100, 0.0) is None and escala_libre(-5, 2.0) is None
    assert escala_libre(100, 4.0) == pytest.approx(25.0)


VISTAS_PREVIAS = ("ascensor_tools.py", "rampa_tools.py", "cubiertas_huecos_tools.py", "curvas_tools.py",
                  "escaleras_ficha.py", "fichas_carpinteria_vista.py", "vistas_recinto_ficha.py", "perspectiva_ficha.py",
                  "parcelario_ficha.py", "element_sheets.py", "ayuda_panel.py", "cubiertas_esquema.py")


@pytest.mark.parametrize("nombre", VISTAS_PREVIAS)
def test_cada_vista_previa_usa_la_escala_segura(nombre):
    assert "escala_dibujo import" in (NUCLEO / nombre).read_text(encoding="utf-8")


def test_paleta_no_alarga_un_muro_sin_longitud():
    from arquitectura_ingecad.paleta_arq import preparar_cambio

    dibujo = ezdxf.new()
    msp = dibujo.modelspace()
    linea = msp.add_line((1, 1), (1, 1))
    arq._xdata(msp, linea, {"kind": "wall", "id": "m1", "a": [1.0, 1.0], "b": [1.0, 1.0], "thickness": 0.2})
    with pytest.raises(ValueError, match="no tiene longitud"):
        preparar_cambio(linea, "longitud", "3", None)


# 002 — agarres de una vista con el ancla perdida
def test_agarre_de_vista_sin_ancla_no_deja_un_paso_de_deshacer(monkeypatch):
    from arquitectura_ingecad import vistas_guias as G

    agarres = G.AgarresVista()

    def sin_ancla(_entidad):
        raise ValueError("la vista no tiene ancla")
    monkeypatch.setattr(agarres, "_ancla", sin_ancla)
    mensajes = []
    contexto = types.SimpleNamespace(echo=mensajes.append)
    assert agarres.drop(contexto, object(), 0, "guia", (0, 0)) is None
    assert mensajes == ["Vista sin modificar: la vista no tiene ancla"]


# 003 — entidades en una capa que no está en la tabla
def test_capa_ausente_es_visible_y_desbloqueada():
    dibujo = ezdxf.new()
    dibujo.modelspace().add_line((0, 0), (1, 0), dxfattribs={"layer": "FANTASMA"})
    assert "FANTASMA" not in dibujo.layers and capa(dibujo, "FANTASMA") is None
    assert visible(dibujo, "FANTASMA") and not bloqueada(dibujo, "FANTASMA")
    dibujo.layers.add("APAGADA").off()
    dibujo.layers.add("CERRADA").lock()
    assert not visible(dibujo, "APAGADA") and bloqueada(dibujo, "CERRADA")


def test_apagar_una_capa_ausente_no_rompe_la_orden_ni_su_deshacer():
    from arquitectura_ingecad.convert_tools import _LayerOff

    documento = types.SimpleNamespace(doc=ezdxf.new())
    paso = _LayerOff("NO-ESTA")
    paso.do(documento)
    paso.undo(documento)
    assert paso.was is None
    documento.doc.layers.add("SI-ESTA")
    paso = _LayerOff("SI-ESTA")
    paso.do(documento)
    assert documento.doc.layers.get("SI-ESTA").is_off()
    paso.undo(documento)
    assert documento.doc.layers.get("SI-ESTA").is_on()


def test_pixel_de_las_cotas_editables_sin_funcion_del_anfitrion():
    pytest.importorskip("PySide6")
    from arquitectura_ingecad.cotas_seleccion import _pixel

    assert _pixel(types.SimpleNamespace()) > 0
    roto = types.SimpleNamespace(host=types.SimpleNamespace(tools=types.SimpleNamespace(px_to_space=lambda _v: 0)))
    assert _pixel(roto) > 0
    bueno = types.SimpleNamespace(host=types.SimpleNamespace(tools=types.SimpleNamespace(px_to_space=lambda v: 0.02 * v)))
    assert _pixel(bueno) == pytest.approx(0.02)


# 005 — next() sin valor por defecto
def test_primero_da_un_error_que_las_ordenes_capturan():
    assert primero(x for x in (3, 4) if x > 3) == 4
    with pytest.raises(ValueError, match="el nivel no figura"):
        primero((x for x in () if x), "el nivel no figura en el catálogo de niveles")
    assert issubclass(ValueError, ERRORES_ORDEN)


#: next(...) que siguen sin valor por defecto porque una guarda previa asegura un elemento
#: (len(...) == 1, un bucle «while», un contador sin fin o una geometría emparejada).
CON_GUARDA = {
    "capas_envolvente.py": 1, "conversion_curves.py": 1, "cubiertas_estructura_tools.py": 1,
    "cubiertas_tools.py": 2, "estructura_enlaces.py": 1, "geom/circulo.py": 2, "geom/polygon.py": 1,
    "geom/spaces.py": 1, "vistas_modelo.py": 1, "vistas_propiedades.py": 1,
}


def test_no_quedan_next_sin_respaldo_fuera_de_las_guardas_revisadas():
    encontrados = {}
    for fichero in sorted(NUCLEO.rglob("*.py")):
        arbol = ast.parse(fichero.read_text(encoding="utf-8"))
        n = sum(1 for nodo in ast.walk(arbol)
                if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Name)
                and nodo.func.id == "next" and len(nodo.args) == 1 and not nodo.keywords)
        if n:
            encontrados[fichero.relative_to(NUCLEO).as_posix()] = n
    assert encontrados == CON_GUARDA


# 007 — identidad residual del reactor
def test_el_reactor_lleva_la_identidad_del_plugin():
    from arquitectura_ingecad.identidad_plugin import IDENTIFICADOR
    from arquitectura_ingecad.reactor import ArquitecturaReactor

    assert ArquitecturaReactor.name == IDENTIFICADOR == "arquitectura_ingecad"


# 008 — documentos citados en el dosier de fuentes
def test_el_dosier_de_fuentes_anexa_los_documentos_que_cita_el_codigo():
    texto = (RAIZ / "scripts" / "empaquetar.py").read_text(encoding="utf-8")
    assert "def documentos_citados" in texto and "Anejo — documentos citados por el código" in texto


# Auditoría de la v1.49.60 (1.49.62)
def test_solar_convierte_una_division_por_cero_en_aviso(monkeypatch):
    pytest.importorskip("PySide6")
    import core.calc
    from arquitectura_ingecad.utilidades_tools import _numero_solar

    with pytest.raises(ValueError):
        _numero_solar("1/0")                      # CalcError de IngeCAD, que es un ValueError

    def evaluador_que_divide(_texto):
        raise ZeroDivisionError("division by zero")
    monkeypatch.setattr(core.calc, "evaluate", evaluador_que_divide)
    with pytest.raises(ValueError, match="División por cero"):
        _numero_solar("1/0")


def test_no_quedan_lecturas_directas_de_capas_sin_el_modulo_comun():
    import re

    # Una lectura directa vale si la misma línea comprueba antes que la capa está en la tabla.
    patron = re.compile(r"\.layers\.get\([^)]*\)\.(is_|on\(|off\(|color|description|lock)")
    directas = [f"{f.name}:{n}" for f in NUCLEO.rglob("*.py") if f.name != "capas_dxf.py"
                for n, linea in enumerate(f.read_text(encoding="utf-8").splitlines(), 1)
                if patron.search(linea) and " in " not in linea]
    assert directas == []


def test_mediciones_traer_comprueba_la_seleccion_antes_de_indexarla():
    texto = (NUCLEO / "mediciones_tools.py").read_text(encoding="utf-8")
    assert "senalados()[0]" not in texto and "if not grupos:" in texto
