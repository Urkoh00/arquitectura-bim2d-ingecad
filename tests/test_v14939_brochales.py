# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: brochales que recogen los pares cortados por ventanas de tejado y buhardillas (v1.49.39).
import math

import pytest

from arquitectura_ingecad import cubiertas as C
from arquitectura_ingecad import cubiertas_cad as CAD
from arquitectura_ingecad import cubiertas_estructura as E
from arquitectura_ingecad import cubiertas_huecos as H
from arquitectura_ingecad import estructura_modelo as M
from tests.escenario_auditoria4 import Sesion
from tests.test_v14938_tejado import BUHARDILLA, VENTANA, _casa, _con, _modelo_cubierta, _portador


def _techo(*piezas, origen=(0.0, 0.0), grados=0.0, **estructura):
    modelo, girar = _modelo_cubierta(origen, grados)
    modelo["structure"] = {**E.configuracion(), "correas": False, **estructura}
    return C.resolver(_con(modelo, girar, *piezas))


def _barras(modelo, papel):
    return [b for b in E.generar(modelo) if b["role"] == papel]


@pytest.mark.parametrize("origen,grados", (((0.0, 0.0), 0.0), ((702345.12, 4301234.56), 33.0)))
@pytest.mark.parametrize("pieza", (VENTANA, BUHARDILLA))
def test_dos_brochales_entre_pares_enteros(pieza, origen, grados):
    modelo = _techo(pieza, origen=origen, grados=grados)
    brochales = _barras(modelo, "brochal")
    assert len(brochales) == 2 and not E.pares_sin_brochal(modelo)
    pares = {E.clave_referencia(b["reference"]): b for b in _barras(modelo, "par")}
    for b in brochales:
        for punto, (ref,) in zip((b["a"], b["b"]), b["support_declaration"]["end_support_references"]):
            par = pares[E.clave_referencia(ref)]
            assert C.D.en_tramo(punto[:2], par["a"][:2], par["b"][:2])
            assert min(math.dist(punto[:2], par[x][:2]) for x in "ab") > 0.05
    # cada par cortado acaba justo en un brochal
    cortados = [(b, p) for b in pares.values() for p, borde in zip((b["a"], b["b"]), (0, 1))
                if any(C.D.en_tramo(p[:2], q["a"][:2], q["b"][:2]) for q in brochales)]
    assert len(cortados) >= 2
    hueco = H.resolver(modelo)[0][2]["hueco"]
    for par in pares.values():
        medio = [(par["a"][i] + par["b"][i]) / 2 for i in (0, 1)]
        assert not C.D.contiene(medio, hueco)


def _verificada(modelo):
    modelo["structure"]["verification"] = {**M.configuracion(modelo), "snow": 1.0, "deflection_ratio": 300}
    for perfil in modelo["structure"]["profiles"].values():
        perfil.update(material="madera", resistance_class="C24")
    densidades = modelo["structure"]["verification"]["densities"]
    modelo["layers"] = [{"id": "capa", "material": "Teja", "thickness": modelo["thickness"]["value"]}]
    densidades["Teja"] = 600.0
    return C.resolver(modelo)


def test_la_carga_de_los_pares_cortados_pasa_a_los_de_los_lados():
    entera, abierta = (_verificada(_techo(*p)) for p in ((), (VENTANA,)))
    casos, _config = M.preparar(abierta)
    brochales = [c for c in casos.values() if c["papel"] == "brochal"]
    assert len(brochales) == 2 and all(c["puntuales"] and not c["motivos"] for c in brochales)
    receptores = [c for c in casos.values() if c["papel"] == "par" and c["puntuales"]]
    assert len(receptores) == 2 and all(len(c["puntuales"]) == 2 for c in receptores)
    peor = lambda m: max(f["aprovechamiento"] for f in M.verificar(m)["por_barra"] if f["papel"] == "par")
    assert peor(abierta) > peor(entera)
    assert not [f for f in M.verificar(abierta)["por_barra"] if f["papel"] in ("par", "brochal") and f["estado"] == "SIN DATOS"]


def test_sin_brochal_el_par_cortado_no_se_da_por_apoyado():
    """En la v1.49.38 un par cortado se comprobaba como si tuviera apoyo en el borde de la ventana."""
    modelo = _verificada(_techo(VENTANA, brochales=False))
    cortados = {b["id"] for b in E.generar(modelo)
                if b["role"] == "par" and any("v1" in lado["source_edge_ids"] for borde in b["reference"]["borders"] for lado in borde)}
    filas = {f["id"]: f for f in M.verificar(modelo)["por_barra"]}
    assert cortados and all(filas[i]["estado"] == "SIN DATOS" and "sin brochal" in filas[i]["motivo"] for i in cortados)
    assert len(E.pares_sin_brochal(modelo)) == len(cortados)


def test_el_peso_de_la_buhardilla_queda_pendiente():
    modelo = _verificada(_techo(BUHARDILLA))
    filas = M.verificar(modelo)["por_barra"]
    assert all("buhardilla" in f["motivo"] for f in filas if f["papel"] == "brochal")
    assert sum("buhardilla" in f["motivo"] for f in filas if f["papel"] == "par") >= 2


def test_entre_dos_pares_no_hace_falta_y_junto_al_borde_se_avisa():
    estrecha = {**VENTANA, "width": 0.5}
    modelo = _techo(estrecha, spacing_s=1.2)
    s_pares = sorted({round(b["a"][0], 6) for b in _barras(modelo, "par")})
    libre = (s_pares[4] + s_pares[5]) / 2
    modelo = _techo({**estrecha, "xy": [libre, 1.6]}, spacing_s=1.2)
    assert not _barras(modelo, "brochal") and not E.pares_sin_brochal(modelo)
    borde = _techo({**VENTANA, "xy": [0.5, 1.6]})
    assert not _barras(borde, "brochal") and E.pares_sin_brochal(borde)


def test_siguen_a_la_ventana_con_su_identidad():
    from core import actions

    with Sesion() as s:
        cubierta, _g = _casa(s, piezas=(VENTANA,), muros=False)
        modelo = CAD.leer(cubierta)
        modelo["structure"] = {**E.configuracion(), "correas": False}
        s.aplicar(CAD.editar(cubierta, modelo), kind="roof")
        antes = {b["id"]: b for b in _barras(CAD.leer(cubierta), "brochal")}
        s.h.execute(actions.move_entities([_portador(s, "v1")], 0.0, 0.3))
        despues = {b["id"]: b for b in _barras(CAD.leer(cubierta), "brochal")}
        assert antes.keys() == despues.keys() and len(antes) == 2
        assert all(abs(despues[i]["a"][1] - antes[i]["a"][1] - 0.3) < 1e-6 for i in antes)
        s.h.execute(actions.copy_entities([cubierta], 30.0, 0.0))
        ids = [b["id"] for c in s.de_clase("roof") for b in _barras(CAD.leer(c), "brochal")]
        assert len(ids) == len(set(ids)) == 4
        s.h.undo()
        s.h.execute(actions.EraseCommand([_portador(s, "v1")]))
        assert not _barras(CAD.leer(cubierta), "brochal")


def test_un_dibujo_de_la_1_49_38_no_cambia_hasta_que_se_resuelve_su_cubierta():
    with Sesion() as s:
        cubierta, _g = _casa(s, piezas=(VENTANA,), muros=False)
        modelo = CAD.leer(cubierta)
        modelo["structure"] = {**E.configuracion(), "correas": False}
        s.aplicar(CAD.editar(cubierta, modelo), kind="roof")
        antigua = CAD.leer(cubierta)
        antigua["structure"].pop("brochales_en_piezas")
        antigua["structure"]["identities"] = [i for i in antigua["structure"]["identities"]
                                              if i["reference"]["role"] != "brochal"]
        antigua["solution"]["input_fingerprint"] = C.huella_entrada(antigua)      # como la guardó la 1.49.38
        # ``generar`` no inventa identidades al leer: el dibujo antiguo da sus mismas barras
        assert not _barras(antigua, "brochal") and len(E.pares_sin_brochal(antigua)) == 4
        s.aplicar(CAD.editar(cubierta, antigua), kind="roof")
        assert len(_barras(CAD.leer(cubierta), "brochal")) == 2
