# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: aviso de MEMORIAS-CTEX (23-12-2026): en el BC3, cada muro y recinto con su planta; aviso si su cota cae en otra.
from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import mediciones as M
from tests.escenario_auditoria4 import Sesion
from tests.escenario_v14928 import edificio, niveles


def _plantas(grupos, capitulo):
    return {m.comentario.rsplit(", ", 1)[-1] for g in grupos if g.capitulo == capitulo for m in g.medidas}


def test_cada_muro_recinto_y_forjado_del_bc3_lleva_su_planta():
    with Sesion() as s:
        edificio(s, plantas=3)
        grupos, avisos = M.medir(s.d.doc)
    assert _plantas(grupos, "MUR") == {"Planta baja", "Planta 1", "Planta 2"}
    assert _plantas(grupos, "REV") == {"Planta baja", "Planta 1", "Planta 2"}
    assert _plantas(grupos, "EST") >= {"Planta 1", "Planta 2"}
    assert not [a for a in avisos if "su cota" in str(a)]
    # un recinto de la planta 1 deduce una ventana de la planta 1, no de la baja
    salon = next(m for g in grupos if g.capitulo == "REV" for m in g.medidas if m.comentario.startswith("Salón-cocina (1A)")
                 and m.huecos)
    assert all("Planta baja" not in h[0] for h in salon.huecos)


def test_aviso_si_la_cota_de_un_elemento_cae_en_otra_planta():
    with Sesion() as s:
        niveles(s, 3)
        s.aplicar(A.create_wall((0, 0), (5, 0), 0.25, 2.7, base=6.0, reference="eje", level="Planta baja"), kind="wall")
        _grupos, avisos = M.medir(s.d.doc)
    textos = [str(a) for a in avisos if "su cota" in str(a)]
    assert len(textos) == 1 and "Planta baja" in textos[0] and "Planta 2" in textos[0] and "NIVELASIGNAR" in textos[0]
