# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las cotas de COTAMUROS siguen a los muros y respetan lo que el usuario cambia (v1.49.27).
import math

import pytest
from core import actions
from ezdxf.math import Matrix44

from arquitectura_ingecad import architectural as MD
from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import cotas
from arquitectura_ingecad import cotas_asociadas as CA
from tests.escenario_auditoria4 import Sesion
from tests.test_v14927_unidades import LUGARES, _colocador


def _planta(s, q):
    """Nave de 10 × 6 a ejes con un tabique en x = 4."""
    puntos = [(0, 0), (10, 0), (10, 6), (0, 6)]
    muros = [s.muro(q(a), q(b), 0.3, reference="eje") for a, b in zip(puntos, puntos[1:] + puntos[:1])]
    return muros, s.muro(q((4, 0)), q((4, 6)), 0.1, reference="eje")


def _acotar(s, p, q, total=True):
    s.ctx.prompt = s.ctx.finish = lambda *_a: None
    t = cotas.CotaMurosTool(s.ctx)
    t.start()
    t.total = total
    t.on_point(p)
    t.on_point(q)


def _cotas(s):
    return list(s.d.doc.modelspace().query("DIMENSION"))


def _medidas(s):
    return sorted(round(float(d.get_measurement()), 6) for d in _cotas(s))


def _mover_eje(s, muro, q, a, b):
    s.aplicar(A.EditArchitecturalCommand(muro, {**MD.metadata(muro), "a": list(q(a)), "b": list(q(b))}, [q(a), q(b)]))


@pytest.mark.parametrize("grados,origen", LUGARES)
def test_al_mover_un_tabique_la_cadena_lo_sigue_en_el_mismo_deshacer(grados, origen):
    q = _colocador(grados, origen)
    with Sesion() as s:
        _muros, tabique = _planta(s, q)
        _acotar(s, q((-1, 3)), q((11, 3)))
        assert _medidas(s) == pytest.approx([0.1, 0.3, 0.3, 3.8, 5.8, 10.3], abs=1e-5)
        quietas = {d.dxf.handle for d in _cotas(s) if round(float(d.get_measurement()), 3) in (0.3, 10.3)}
        pasos = s.h.depth
        _mover_eje(s, tabique, q, (5, 0), (5, 6))
        assert s.h.depth == pasos + 1
        assert _medidas(s) == pytest.approx([0.1, 0.3, 0.3, 4.8, 4.8, 10.3], abs=1e-5)
        assert quietas <= {d.dxf.handle for d in _cotas(s)}          # las que no cambian son las mismas
        s.h.undo()
        assert _medidas(s) == pytest.approx([0.1, 0.3, 0.3, 3.8, 5.8, 10.3], abs=1e-5)
        s.h.redo()
        assert _medidas(s) == pytest.approx([0.1, 0.3, 0.3, 4.8, 4.8, 10.3], abs=1e-5)
        _mover_eje(s, tabique, q, (6, 0), (6, 6))                     # y sigue ligada
        assert _medidas(s) == pytest.approx([0.1, 0.3, 0.3, 3.8, 5.8, 10.3], abs=1e-5)


@pytest.mark.parametrize("grados,origen", LUGARES)
def test_un_muro_que_sale_de_la_linea_trazada_sigue_acotado(grados, origen):
    q = _colocador(grados, origen)
    with Sesion() as s:
        muros, _t = _planta(s, q)
        _acotar(s, q((-1, 3)), q((11, 3)))
        _mover_eje(s, muros[0], q, (0, 0), (13, 0))
        _mover_eje(s, muros[2], q, (13, 6), (0, 6))
        _mover_eje(s, muros[1], q, (13, 0), (13, 6))
        assert max(_medidas(s)) == pytest.approx(13.3, abs=1e-5) and len(_cotas(s)) == 6


def test_un_muro_nuevo_parte_la_cota_y_al_borrarlo_se_rehace():
    with Sesion() as s:
        _planta(s, lambda p: p)
        _acotar(s, (-1, 3), (11, 3))
        nuevo = s.muro((7, 0), (7, 6), 0.1, reference="eje")
        assert _medidas(s) == pytest.approx([0.1, 0.1, 0.3, 0.3, 2.8, 2.9, 3.8, 10.3], abs=1e-5)
        grupo = [e for e in s.d.doc.modelspace() if (MD.metadata(e) or {}).get("id") == MD.metadata(nuevo)["id"]]
        s.h.execute(actions.EraseCommand(grupo))
        assert _medidas(s) == pytest.approx([0.1, 0.3, 0.3, 3.8, 5.8, 10.3], abs=1e-5)


@pytest.mark.parametrize("grados,origen", LUGARES)
@pytest.mark.parametrize("avance", (0.5, 1.6, -0.5))
def test_fachada_acotada_por_fuera_sigue_su_cara(grados, origen, avance):
    q = _colocador(grados, origen)
    with Sesion() as s:
        muros, tabique = _planta(s, q)
        s.aplicar(A.create_opening(muros[0], 2.0, 1.5, 0.9, 1.2, kind="window"), kind="opening")
        _acotar(s, q((-1, -1.2)), q((11, -1.2)))
        antes = _medidas(s)
        assert antes == pytest.approx([1.5, 2.15, 6.65, 10.3], abs=1e-5)
        y = -avance
        _mover_eje(s, muros[1], q, (10, y), (10, 6))
        _mover_eje(s, muros[3], q, (0, 6), (0, y))
        _mover_eje(s, muros[0], q, (0, y), (10, y))
        # al retranquear la fachada el tabique asoma y es lo más saliente: al recortarlo, la cadena se rehace
        _mover_eje(s, tabique, q, (4, y), (4, 6))
        assert _medidas(s) == pytest.approx(antes, abs=1e-5)
        # miden la cara exterior en su sitio nuevo
        esperado = q((0, y - 0.15)), q((10, y - 0.15))
        n = (-(esperado[1][1] - esperado[0][1]) / 10, (esperado[1][0] - esperado[0][0]) / 10)
        for d in _cotas(s):
            punto = d.dxf.defpoint2
            assert abs((punto.x - esperado[0][0]) * n[0] + (punto.y - esperado[0][1]) * n[1]) < 1e-5


def test_la_cota_borrada_no_vuelve_y_la_cambiada_a_mano_no_se_toca():
    with Sesion() as s:
        _muros, tabique = _planta(s, lambda p: p)
        _acotar(s, (-1, 3), (11, 3))
        total = next(d for d in _cotas(s) if d.get_measurement() > 10)
        s.h.execute(actions.EraseCommand([total]))
        _mover_eje(s, tabique, lambda p: p, (5, 0), (5, 6))
        assert _medidas(s) == pytest.approx([0.1, 0.3, 0.3, 4.8, 4.8], abs=1e-5)
        suelta = next(d for d in _cotas(s) if abs(d.dxf.defpoint2.x - 0.15) < 1e-6)
        suelta.dxf.defpoint3 = (3.0, 3.0, 0)
        _mover_eje(s, tabique, lambda p: p, (6, 0), (6, 6))
        assert suelta.is_alive and suelta.dxf.owner is not None
        assert suelta.dxf.defpoint3.x == pytest.approx(3.0)


def test_el_texto_puesto_a_mano_se_conserva():
    with Sesion() as s:
        _muros, tabique = _planta(s, lambda p: p)
        _acotar(s, (-1, 3), (11, 3))
        cota = next(d for d in _cotas(s) if abs(d.get_measurement() - 3.8) < 1e-6)
        cota.dxf.text = "<> (libre)"
        _mover_eje(s, tabique, lambda p: p, (5, 0), (5, 6))
        assert [d.dxf.text for d in _cotas(s) if "libre" in d.dxf.get("text", "")] == ["<> (libre)"]


@pytest.mark.parametrize("matriz", [Matrix44.translate(30, 5, 0), Matrix44.z_rotate(0.7) @ Matrix44.translate(9, 2, 0)])
def test_mover_todo_el_dibujo_no_rehace_las_cotas_y_siguen_ligadas(matriz):
    with Sesion() as s:
        _muros, tabique = _planta(s, lambda p: p)
        _acotar(s, (-1, 3), (11, 3))
        manejadores = {d.dxf.handle for d in _cotas(s)}
        s.h.execute(actions.TransformCommand("MOVE", list(s.d.doc.modelspace()), matriz))
        assert {d.dxf.handle for d in _cotas(s)} == manejadores
        assert _medidas(s) == pytest.approx([0.1, 0.3, 0.3, 3.8, 5.8, 10.3], abs=1e-5)

        def q(p):
            v = matriz.transform((*p, 0))
            return v.x, v.y
        _mover_eje(s, tabique, q, (5, 0), (5, 6))
        assert _medidas(s) == pytest.approx([0.1, 0.3, 0.3, 4.8, 4.8, 10.3], abs=1e-5)


def test_una_copia_de_la_planta_acotada_sigue_a_sus_propios_muros():
    with Sesion() as s:
        _muros, tabique = _planta(s, lambda p: p)
        _acotar(s, (-1, 3), (11, 3))
        s.h.execute(actions.CopyEntitiesCommand(list(s.d.doc.modelspace()), Matrix44.translate(0, 20, 0)))
        assert len(_cotas(s)) == 12
        _mover_eje(s, tabique, lambda p: p, (5, 0), (5, 6))
        arriba = sorted(round(float(d.get_measurement()), 4) for d in _cotas(s) if d.dxf.defpoint2.y > 10)
        abajo = sorted(round(float(d.get_measurement()), 4) for d in _cotas(s) if d.dxf.defpoint2.y < 10)
        assert arriba == [0.1, 0.3, 0.3, 3.8, 5.8, 10.3] and abajo == [0.1, 0.3, 0.3, 4.8, 4.8, 10.3]


def test_los_datos_sobreviven_a_guardar_y_abrir(tmp_path):
    with Sesion() as s:
        _planta(s, lambda p: p)
        _acotar(s, (-1, 3), (11, 3))
        s.d.doc.saveas(tmp_path / "c.dxf")
        import ezdxf
        leidas = CA.cadenas(ezdxf.readfile(tmp_path / "c.dxf"))
        assert len(leidas) == 1 and len(leidas[0]["cotas"]) == 6
        assert math.dist(leidas[0]["p"], (-1, 3)) < 1e-6
