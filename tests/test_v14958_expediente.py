# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: EXPEDIENTEARQ — contrato .arqexp v1 que lee MEMORIAS-CTEX (1.49.58).
import json
import types

import pytest

from arquitectura_ingecad import architectural as arq
from arquitectura_ingecad import expediente as E
from tests.test_v14903_he_global import _general, biblioteca  # noqa: F401
from tests.test_v14905_cumplimiento import caja


def _documento(doc, ruta=None):
    return types.SimpleNamespace(doc=doc, dirty=False, path=ruta)


def test_sin_datos_nada_se_presume_y_los_elementos_van_por_identidad():
    doc, ids = caja()
    exp = E.construir(_documento(doc))
    assert exp["esquema"] == E.ESQUEMA and exp["generador"]["programa"] == "ARQBIM-CTEX"
    assert E.validar(exp) == []
    filas = {c["clave"]: c for c in exp["comprobaciones"]}
    assert filas["hr"]["estado"] == "NO COMPROBADO" and filas["se"]["estado"] == "NO COMPROBADO"
    assert exp["resumen"]["estado"] == "PENDIENTE"
    assert "zona climática de invierno sin fijar" in exp["proyecto"]["pendientes"]
    # Ningún manejador del DXF: los detalles citan la identidad BIM, que sobrevive a guardar y abrir.
    handles = {e.dxf.handle for e in doc.modelspace()}
    texto = json.dumps(exp, ensure_ascii=False)
    for c in exp["comprobaciones"]:
        for d in c["detalle"]:
            assert "handles" not in d and set(d["elementos"]) <= set(ids) | {r for r in E._ids(doc)}
    assert not any(f'"{h}"' in texto for h in handles if len(h) > 2 and h not in ids)
    # Todo es JSON sin conversiones perdidas.
    assert json.loads(texto) == exp


def test_cada_comprobacion_declara_su_origen_y_la_edicion_de_su_norma():
    doc, _ids = caja()
    _general(doc, u_suelo_terreno=0.5, u_cubierta=0.35,
             psi={f: 1 for f in ("jamba", "dintel", "alfeizar", "cubierta", "solera")})
    exp = E.construir(_documento(doc))
    opacos = next(c for c in exp["comprobaciones"] if c["clave"] == "he1_u_opacos")
    assert opacos["estado"] == "CUMPLE" and opacos["origen"] == "calculo"
    assert any(n["documento"] == "DB-HE" and "articulado" in n["edicion"] for n in exp["normativa"])
    # Cada documento citado tiene su fila; sin edición registrada, null con el motivo.
    normativa = {n["documento"]: n for n in exp["normativa"]}
    assert {c["documento"] for c in exp["comprobaciones"]} == set(normativa)
    # La norma autonómica declara la edición, pero no presume un cotejo completo.
    assert "20-12-2019" in normativa["DB-SE"]["edicion"] and "motivo" not in normativa["DB-SE"]
    assert "Decreto 10/2019" in normativa["Habitabilidad"]["edicion"]
    assert normativa["Habitabilidad"]["revisado"] is None
    assert "07-11-2026" in normativa["Habitabilidad"]["motivo"]
    roto = dict(exp, normativa=[n for n in exp["normativa"] if n["documento"] != "DB-SE"])
    assert any("DB-SE" in e for e in E.validar(roto))
    assert exp["proyecto"]["zona"]["invierno"] == "C"
    # La envolvente lleva la U de cada elemento y su límite, con la identidad del elemento.
    assert exp["envolvente"] and all("id" in f and "U_W_m2K" in f for f in exp["envolvente"])
    assert any(t["nombre"] for t in exp["soluciones"]["muros"])


def test_la_huella_cambia_con_el_modelo_y_no_con_la_fecha():
    doc, ids = caja()
    a = E.construir(_documento(doc))
    b = E.construir(_documento(doc))
    assert a["huella_modelo"] == b["huella_modelo"] and len(a["huella_modelo"]) == 64
    muro = next(e for e in doc.modelspace() if (arq.metadata(e) or {}).get("id") == ids[0])
    registro = arq.metadata(muro)
    registro["height"] = float(registro.get("height") or 2.7) + 0.5
    arq._xdata(doc.modelspace(), muro, registro)
    assert E.construir(_documento(doc))["huella_modelo"] != a["huella_modelo"]


def test_un_bloque_que_no_se_puede_leer_queda_declarado_y_el_resto_sigue(monkeypatch):
    doc, _ids = caja()
    from arquitectura_ingecad import superficies

    def falla(*_a, **_k):
        raise ValueError("recinto dañado")
    monkeypatch.setattr(superficies, "table", falla)
    exp = E.construir(_documento(doc))
    assert exp["superficies"] is None
    assert {"bloque": "superficies", "motivo": "recinto dañado"} in exp["incompletos"]
    assert exp["comprobaciones"] and E.validar(exp) == []


def test_escribir_junto_al_dibujo_y_validar(tmp_path):
    doc, _ids = caja()
    ruta = E.ruta_sugerida(_documento(doc, str(tmp_path / "casa.dxf")))
    assert ruta == tmp_path / "casa.arqexp"
    hecho = E.escribir(_documento(doc), tmp_path / "otro")
    assert hecho["ruta"].suffix == ".arqexp"
    leido = json.loads(hecho["ruta"].read_text(encoding="utf-8"))
    assert E.validar(leido) == [] and leido["esquema"] == "arqbim-ctex.expediente/1"
    roto = dict(leido, esquema="otra-cosa/9")
    roto["comprobaciones"] = [dict(leido["comprobaciones"][0], estado="APROBADO")]
    errores = E.validar(roto)
    assert any("esquema" in e for e in errores) and any("APROBADO" in e for e in errores)


def test_la_orden_y_su_variante_de_texto(tmp_path):
    doc, _ids = caja()
    mensajes = []
    documento = _documento(doc, str(tmp_path / "casa.dxf"))
    ctx = types.SimpleNamespace(echo=mensajes.append, document=documento, doc=documento)
    from arquitectura_ingecad import expediente_tools as T
    T.orden(ctx)
    assert (tmp_path / "casa.arqexp").is_file()
    assert any("EXPEDIENTEARQ" in m and "casa.arqexp" in m for m in mensajes)
    T.orden_texto(ctx, str(tmp_path / "b.arqexp"))
    assert (tmp_path / "b.arqexp").is_file()


def test_el_documento_del_contrato_describe_lo_mismo_que_el_codigo():
    from pathlib import Path

    texto = (Path(__file__).resolve().parents[1] / "docs" / "CONTRATO_ARQEXP_v1.md").read_text(encoding="utf-8")
    assert E.ESQUEMA in texto and E.EXTENSION in texto
    assert all(f"`{clave}`" in texto for clave in E.CLAVES)
    assert all(f"`{estado}`" in texto for estado in E.ESTADOS)


def test_prestaciones_masa_calculada_o_declarada_y_ra_solo_declarado():
    termica = {"materiales": {"Ladrillo": {"tipo": "PROPERTIES", "densidad": 1000},
                              "Cámara": {"tipo": "RESISTANCE", "resistencia": 0.18},
                              "Sin densidad": {"tipo": "PROPERTIES"}}}
    muro = {"name": "M", "layers": [[0.115, "Ladrillo"], [0.05, "Cámara"], [0.07, "Ladrillo"]],
            "catalogo": {"codigo": "FC01", "fuente": "IVE", "masa_kg_m2": 190.0, "RA_dBA": 48.0}}
    p = E._prestaciones(muro, termica, "muros")
    assert p["masa_kg_m2"] == pytest.approx(185.0) and p["masa_origen"] == "calculo"
    assert p["masa_catalogo_kg_m2"] == 190.0
    assert p["RA_dBA"] == 48.0 and p["RA_origen"] == "catalogo"
    # Sin densidad: la del catálogo; sin catálogo: null con su motivo. El RA nunca se inventa.
    raro = {"name": "R", "layers": [[0.1, "Sin densidad"]], "catalogo": {"codigo": "X", "masa_kg_m2": 120}}
    assert E._prestaciones(raro, termica, "muros")["masa_origen"] == "catalogo"
    nada = E._prestaciones({"name": "N", "layers": [[0.1, "Sin densidad"]]}, termica, "muros")
    assert nada["masa_kg_m2"] is None and "Sin densidad" in nada["masa_motivo"]
    assert nada["RA_dBA"] is None and nada["RA_motivo"] == E.SIN_RA
    assert E._prestaciones({"name": "P"}, termica, "pilares")["masa_motivo"] == "el tipo no tiene capas"


def test_el_tipo_de_muro_del_catalogo_conserva_masa_y_ra():
    from arquitectura_ingecad.catalogo_constructivo import tipo_de_muro
    from arquitectura_ingecad.parameters_arq import normalise_type

    sol = {"codigo": "FC 1.1", "familia": "FC", "nombre": "Fachada",
           "capas": [{"espesor": 0.115, "material": "Ladrillo"}],
           "prestaciones": {"MasaSuperficial": 210.0, "IndiceGlobalReduccionAcustica": 51.0}, "comunes": {}}
    tipo = tipo_de_muro(sol)
    assert tipo["catalogo"]["masa_kg_m2"] == 210.0 and tipo["catalogo"]["RA_dBA"] == 51.0
    assert normalise_type(tipo)["catalogo"]["RA_dBA"] == 51.0          # sobrevive a guardar y leer


def test_cada_solucion_del_expediente_lleva_sus_prestaciones():
    doc, _ids = caja()
    exp = E.construir(_documento(doc))
    for familia in exp["soluciones"].values():
        for tipo in familia:
            p = tipo["prestaciones"]
            assert {"masa_kg_m2", "masa_origen", "RA_dBA", "RA_origen"} <= set(p)
            assert (p["masa_kg_m2"] is None) == ("masa_motivo" in p)
