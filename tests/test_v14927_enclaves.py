# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: parcelas con enclaves interiores: se leen, dibujan, descuentan, validan y escriben en GML (v1.49.27).
import xml.etree.ElementTree as ET
from types import SimpleNamespace

import pytest

from arquitectura_ingecad import parcelario as PA
from arquitectura_ingecad import parcelario_tools as PT
from arquitectura_ingecad.geom import polygon as P
from tests.escenario_auditoria4 import UTM, Sesion


def _en_utm(anillo):
    return [(x + UTM[0], y + UTM[1]) for x, y in anillo]


PARCELA = _en_utm([(0, 0), (40, 0), (40, 30), (0, 30)])
ENCLAVE = _en_utm([(10, 10), (20, 10), (20, 20), (10, 20)])
VECINA = _en_utm([(40, 0), (60, 0), (60, 30), (40, 30)])


def test_gml_de_ida_y_vuelta_con_el_enclave_en_sentido_horario():
    texto = PA.escribir_gml(PARCELA, referencia="1234567AB1234C", interiores=[ENCLAVE])
    parcela, = PA.leer_gml(texto)
    assert parcela["superficie"] == pytest.approx(1100.0, abs=1e-6)
    assert sorted(parcela["interiores"][0]) == sorted(ENCLAVE)                # sin recortar decimales
    raiz = ET.fromstring(texto)
    sentidos = {}
    for borde in ("exterior", "interior"):
        valores = list(map(float, raiz.find(f".//gml:{borde}//gml:posList", PA.NS).text.split()))
        puntos = list(zip(valores[::2], valores[1::2]))
        assert puntos[0] == puntos[-1]
        sentidos[borde] = P.area(puntos[:-1]) > 0
    assert sentidos == {"exterior": True, "interior": False}


@pytest.mark.parametrize("malo,motivo", [
    (_en_utm([(35, 10), (45, 10), (45, 20), (35, 20)]), "dentro de la parcela"),
    (_en_utm([(10, 10), (20, 20), (20, 10), (10, 20)]), "anillo simple")])
def test_un_enclave_impropio_no_se_escribe(malo, motivo):
    with pytest.raises(ValueError, match=motivo):
        PA.escribir_gml(PARCELA, interiores=[malo])


def test_dos_enclaves_que_se_pisan_son_un_error():
    otro = _en_utm([(15, 15), (25, 15), (25, 25), (15, 25)])
    with pytest.raises(ValueError, match="se pisan"):
        PA.escribir_gml(PARCELA, interiores=[ENCLAVE, otro])


def test_la_validacion_compara_superficies_netas():
    textos = [c["texto"] for c in PA.validar(PARCELA, catastral=PARCELA, interiores=[ENCLAVE],
                                             catastral_interiores=[ENCLAVE], colindantes=[VECINA])]
    assert any("1100.00 m²" in t and "1 enclave" in t for t in textos)
    assert any("+0.00 m²" in t for t in textos)
    assert any("0.00 m² fuera de ella y 0.00 m²" in t for t in textos)
    sin_enclave = PA.validar(PARCELA, catastral=PARCELA, catastral_interiores=[ENCLAVE])
    assert any("100.00 m² fuera" in c["texto"] and c["nivel"] == "aviso" for c in sin_enclave)


def test_la_parcela_de_dentro_no_solapa_con_la_que_la_rodea():
    notas = PA.validar(PARCELA, interiores=[ENCLAVE], colindantes=[ENCLAVE])
    assert all(n["nivel"] == "correcto" for n in notas)
    assert any("Solape" in n["texto"] for n in PA.validar(PARCELA, colindantes=[ENCLAVE]))


def test_la_orden_dibuja_el_enclave_lo_descuenta_y_deshace_de_una_vez():
    with Sesion() as s:
        msp = s.d.doc.modelspace()
        parcela = msp.add_lwpolyline(PARCELA, close=True)
        antes, pasos = len(msp), s.h.depth
        s.h.execute(PT.orden(parcela, {"anillo": PARCELA, "enclaves": [ENCLAVE], "cuadro": True}))
        assert s.h.depth == pasos + 1
        (_e, anillo), = PT.enclaves_de(s.d.doc, parcela, PARCELA)
        assert anillo == ENCLAVE
        textos = [t.dxf.text for t in msp.query("TEXT")]
        assert "E1.4" in textos and any("1100.00 m²" in t and "descontados 1" in t for t in textos)
        # la ficha vuelve a aceptar lo mismo: no se duplica; sin él, se borra
        actuales = PT.enclaves_de(s.d.doc, parcela, PARCELA)
        s.h.execute(PT.orden(parcela, {"anillo": PARCELA, "enclaves": [ENCLAVE[1:] + ENCLAVE[:1]]}, actuales))
        assert len(PT.enclaves_de(s.d.doc, parcela, PARCELA)) == 1
        s.h.execute(PT.orden(parcela, {"anillo": PARCELA, "enclaves": []}, actuales))
        assert PT.enclaves_de(s.d.doc, parcela, PARCELA) == []
        for _ in range(3):
            s.h.undo()
        assert len(msp) == antes


def test_ficha_trae_el_enclave_del_gml_y_lo_exporta(tmp_path):
    QtWidgets = pytest.importorskip("PySide6.QtWidgets")
    QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    from arquitectura_ingecad.parcelario_ficha import formulario
    (tmp_path / "in.gml").write_text(PA.escribir_gml(PARCELA, referencia="X", interiores=[ENCLAVE]), encoding="utf-8")
    with Sesion() as s:
        parcela = s.d.doc.modelspace().add_lwpolyline(PARCELA, close=True)
        ctx = SimpleNamespace(document=s.d, services=None, window=None, echo=print)
        dlg, leer = formulario(ctx, [(parcela, PARCELA)])
        dlg._arq["importar"](nombre=str(tmp_path / "in.gml"))
        assert "Usar la geometría catastral" in dlg._arq["mensaje"].text()
        dlg._arq["usar"]()
        dlg._arq["exportar"](nombre=str(tmp_path / "out.gml"))
        salida, = PA.leer_gml((tmp_path / "out.gml").read_text(encoding="utf-8"))
        assert salida["superficie"] == pytest.approx(1100.0, abs=1e-6) and len(salida["interiores"]) == 1
        assert len(leer()["enclaves"]) == 1
        dlg.deleteLater()


def test_sin_ventana_informa_de_la_superficie_neta():
    with Sesion() as s:
        msp = s.d.doc.modelspace()
        parcela, enclave = (msp.add_lwpolyline(a, close=True) for a in (PARCELA, ENCLAVE))
        s.ctx.prompt = s.ctx.finish = lambda *_a: None
        t = PT.ParcelaTool(s.ctx)
        t.start()
        t.on_selection([parcela, enclave])
        assert any("1100.00 m²" in a and "1 enclave" in a for a in s.avisos)
