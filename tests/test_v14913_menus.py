# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: una sola orden de carpintería (con armarios) y un desplegable de forjados y cubiertas.
from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_fichas_tipos_usos import qapp  # noqa: F401  (fixture)
from tests.test_wall_tools import Session
from tests.escenarios_r27 import modulo


def _submenu(entradas, titulo):
    for item in entradas:
        if getattr(item, "label", None) == titulo and getattr(item, "items", None):
            return [getattr(h, "command", None) for h in item.items]
    raise AssertionError(f"no hay submenú «{titulo}»")


def _ordenes(entradas):
    vistas = []
    for item in entradas:
        vistas += _ordenes(getattr(item, "items", None) or ())
        if getattr(item, "command", None):
            vistas.append(item.command)
    return vistas


def test_forjados_y_cubiertas_tienen_su_desplegable(plugin):
    hijos = _submenu(plugin.menu, "Forjados y cubiertas")
    for orden in ("FORJADO", "HUECOFORJADO", "CUBIERTAARQ", "CUBEDIT", "CUBCSV",
                  "ESTRUCTURACUBIERTA", "ESTRUCTURAVERIFICAR", "PLUVIALCUBIERTA"):
        assert orden in hijos
    raiz = [getattr(h, "command", None) for h in plugin.menu]
    assert "FORJADO" not in raiz and "CUBIERTAARQ" not in raiz


def test_carpinteria_y_armarios_van_juntos_sin_atajos_repetidos(plugin):
    assert _submenu(plugin.menu, "Carpinterías y armarios")[:2] == ["CARPINTERIA", "ARMARIOBIM"]
    en_menu = _ordenes(plugin.menu) + [b.command for b in plugin.toolbar]
    for atajo in ("PUERTAARQ", "VENTANAARQ", "HUECOARQ"):
        assert atajo not in en_menu
        assert atajo in plugin.tools          # siguen invocables por su nombre


def _con_arranque(sesion, nombre):
    herramienta = sesion.tool(nombre)
    iniciadas = []
    sesion.services.start_tool = iniciadas.append
    return herramienta, iniciadas


def test_opcion_armario_pasa_a_armariobim(plugin):
    sesion = Session(plugin)
    herramienta, iniciadas = _con_arranque(sesion, "CARPINTERIA")
    assert any("ARmario" in str(t) for t in sesion.out)
    assert herramienta.on_option("AR") is True
    assert iniciadas == ["ARMARIOBIM"]


def test_ficha_ofrece_el_armario_solo_al_crear(plugin, qapp):
    sesion = Session(plugin)
    fichas = modulo(plugin, "bim_dialogs")
    ctx = sesion.tool("CARPINTERIA").ctx
    registro = {"type": "door", "width": 0.9, "height": 2.1, "sill": 0.0}
    ficha, leer = fichas.carpentry_form(ctx, registro)
    tipo = ficha._arq["typ"]
    assert tipo.findData(fichas.ARMARIO) >= 0
    tipo.setCurrentIndex(tipo.findData(fichas.ARMARIO))
    assert leer() == {"type": fichas.ARMARIO}
    ficha.close()
    edicion, _ = fichas.carpentry_form(ctx, registro, editing=True)
    assert edicion._arq["typ"].findData(fichas.ARMARIO) < 0
    edicion.close()


def test_sin_controlador_termina_y_lo_indica(plugin):
    sesion = Session(plugin)
    herramienta = sesion.tool("CARPINTERIA")
    assert herramienta.on_option("armario") is True
    assert sesion.out[-1] == "<fin>"
    assert any("ARMARIOBIM" in str(t) for t in sesion.out)


def test_ficha_con_armario_entrega_la_orden(plugin, monkeypatch):
    sesion = Session(plugin)
    fichas = modulo(plugin, "bim_dialogs")
    monkeypatch.setattr(fichas, "available", lambda _ctx: True)
    monkeypatch.setattr(fichas, "carpentry_properties", lambda *_a, **_k: {"type": fichas.ARMARIO})
    herramienta, iniciadas = _con_arranque(sesion, "CARPINTERIA")
    salida = len(sesion.out)
    assert herramienta.on_option("D") is True
    assert iniciadas == ["ARMARIOBIM"]
    assert not any("CARPINTERIA (" in str(t) for t in sesion.out[salida:])
