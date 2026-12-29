# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: indicaciones 002-005 de Grok — sintaxis 3.11, sincronización que falla, lados de cubierta y FF simplificado.
import ast
import copy
from pathlib import Path

import pytest

from arquitectura_ingecad import cumplimiento
from arquitectura_ingecad import he_global as G
from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_v14903_he_global import (  # noqa: F401
    _general,
    _muros,
    _ventana,
    biblioteca,
    planta,
    _con_recintos,
)
from tests.test_wall_tools import Session, draw

RAIZ = Path(__file__).resolve().parents[1]


# --- 002: ninguna construcción exclusiva de Python 3.11 ---------------------------------------


def test_ningun_subindice_desempaqueta_con_asterisco():
    """``d[a, *b]`` (PEP 646) no existe antes de 3.11; una tupla explícita vale en todas."""
    encontrados = []
    for ruta in sorted((RAIZ / "arquitectura_ingecad").rglob("*.py")):
        arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.Subscript):
                indice = nodo.slice
                elementos = indice.elts if isinstance(indice, ast.Tuple) else [indice]
                if any(isinstance(e, ast.Starred) for e in elementos):
                    encontrados.append(f"{ruta.relative_to(RAIZ)}:{nodo.lineno}")
    assert encontrados == []


# --- 003: una sincronización que falla no deja su regeneración sin Deshacer -------------------


def _estado(documento):
    from arquitectura_ingecad.architectural import metadata

    return sorted((e.dxf.handle, e.dxftype(), repr(metadata(e))) for e in documento.doc.modelspace())


def test_candados_que_fallan_retiran_la_regeneracion_y_avisan(plugin, monkeypatch):
    from core import actions, commands

    from arquitectura_ingecad import muros_vecinos, reactor

    sesion = Session(plugin)
    muro = sesion.tool("MURO")
    muro.thickness, muro.reference = 0.30, "eje"
    draw(muro, (0, 0), (6, 0), (6, 4))
    movido = next(e for e in sesion.walls().values() if e.dxftype() != "INSERT")

    # Sin el reactor: lo que deja el cambio nativo por sí solo.
    sesion.history.execute(actions.move_entities([movido], 0.0, 0.5))
    solo_nativo = _estado(sesion.document)
    sesion.history.undo()
    inicial = _estado(sesion.document)

    def contradicen(self, document):
        raise ValueError("Los candados de cotas se contradicen; quite alguno")

    monkeypatch.setattr(muros_vecinos.SeguirCandados, "do", contradicen)
    propietario = "ensayo-v14975-sincronizacion"
    commands.register_reactor(reactor.ArquitecturaReactor(), propietario)
    try:
        sesion.history.execute(actions.move_entities([movido], 0.0, 0.5))
        # La regeneración se retiró: el dibujo es el del cambio nativo, sin piezas huérfanas.
        assert _estado(sesion.document) == solo_nativo
        assert not getattr(sesion.history._undo[-1], "plugin_followups", ())
        aviso = getattr(sesion.document, "_arq_aviso_cubiertas", "") or ""
        assert "se contradicen" in aviso and "Deshacer" in aviso
        sesion.history.undo()
        assert _estado(sesion.document) == inicial
    finally:
        commands.unregister_reactors(propietario)


# --- 004: la cubierta automática rechaza contornos inabarcables antes de calcular -------------


def test_cubierta_automatica_comprueba_los_lados_antes_del_esqueleto():
    from arquitectura_ingecad import cubiertas

    fuente = Path(cubiertas.__file__).read_text(encoding="utf-8")
    # El límite se aplica antes de las dos llamadas al esqueleto, en el mismo bloque.
    comprobacion = fuente.index("if lados > MAXIMO_LADOS_AUTOMATICO:")
    assert comprobacion < fuente.index("trazas, _frentes = esqueleto(")


def test_maximo_de_lados_es_el_documentado():
    from arquitectura_ingecad import cubiertas

    assert cubiertas.MAXIMO_LADOS_AUTOMATICO == 500


# --- 005: qsol,jul dice cuándo toma FF = 0,25 simplificado -------------------------------------


def test_factores_solares_declaran_el_origen_de_ff():
    from arquitectura_ingecad import he_huecos

    registro = {"type": "window", "width": 1.2, "height": 1.2}
    sin = he_huecos.factores_solares(registro, {"orientacion": "S"})
    assert sin["FF"] == 0.25 and sin["FF_origen"] == "simplificado"
    con = he_huecos.factores_solares({**registro, "params": {"he_fraccion_vidrio": 0.7}}, {"orientacion": "S"})
    if con["FF_origen"] == "declarado":
        assert con["FF"] == pytest.approx(0.3)


def _medicion_y_general():
    from arquitectura_ingecad.he_global_modelo import medir

    doc, ids = planta([(0, 0), (10, 0), (10, 8), (0, 8)])
    _muros(doc)
    _con_recintos(doc, [(5, 4)])
    _ventana(doc, ids[0])
    psi = {f: 1 for f in ("jamba", "dintel", "alfeizar", "cubierta", "solera")}
    return medir(doc), _general(doc, u_suelo_terreno=0.5, u_cubierta=0.35, psi=psi)


def test_qsol_cuenta_y_rotula_los_huecos_con_ff_simplificado():
    medicion, general = _medicion_y_general()
    vidriados = [h for h in medicion["huecos"] if h["btr"] and not h.get("sin_vidrio")]
    assert vidriados and all(h["FF_origen"] == "simplificado" for h in vidriados)
    r = G.calcular(copy.deepcopy(medicion), general, "residencial privado")
    assert r["estado_qsol"] == "CUMPLE"            # la simplificación es de la norma, no un pendiente
    assert r["FF_simplificado"] == len(vidriados)
    fila = next(f for f in cumplimiento.he_global(r) if f["clave"] == "he1_qsol")
    assert "FF = 0,25 simplificado (DB-HE, Anejo A)" in fila["alcance"]

    declarados = copy.deepcopy(medicion)
    for hueco in declarados["huecos"]:
        hueco["FF_origen"] = "declarado"
    r = G.calcular(declarados, general, "residencial privado")
    assert r["FF_simplificado"] == 0
    fila = next(f for f in cumplimiento.he_global(r) if f["clave"] == "he1_qsol")
    assert "simplificado" not in fila["alcance"]
