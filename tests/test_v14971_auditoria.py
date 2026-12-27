# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: hallazgos confirmados de la auditoría de la v1.49.70: lecturas acotadas, descarga anclada, ARQPARCELA troceado y escrituras atómicas.
import gzip
import hashlib
import io
import json
import os
import zipfile
from pathlib import Path

import ezdxf
import pytest

from arquitectura_ingecad import lectura_acotada as LA

MIB = 1024 * 1024


def _gzip(datos):
    return gzip.compress(datos, compresslevel=1)


def _zip(miembros, ruta=None):
    salida = io.BytesIO() if ruta is None else ruta
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
        for nombre, datos in miembros.items():
            z.writestr(nombre, datos)
    return salida.getvalue() if ruta is None else ruta


# --- ayuda común -------------------------------------------------------------------


def test_fichero_mayor_que_el_tope_no_se_lee(tmp_path):
    ruta = tmp_path / "grande.bin"
    ruta.write_bytes(b"x" * 2048)
    with pytest.raises(ValueError, match="supera"):
        LA.leer_fichero(ruta, 1024)
    assert LA.leer_fichero(ruta, 4096) == b"x" * 2048


def test_gzip_se_descomprime_con_tope_de_salida():
    bomba = _gzip(b"\0" * (2 * MIB))
    assert len(bomba) < 64 * 1024
    with pytest.raises(ValueError, match="supera"):
        LA.descomprimir_gzip(bomba, MIB)
    assert LA.descomprimir_gzip(_gzip(b"abc"), MIB) == b"abc"


def test_gzip_danado_es_error_de_datos():
    with pytest.raises(ValueError):
        LA.descomprimir_gzip(b"\x1f\x8b\x08\x00roto", MIB)


def test_miembro_zip_se_rechaza_por_tamano_y_por_razon():
    datos = _zip({"a.ifc": b"\0" * (2 * MIB), "b.ifc": b"texto normal de un IFC " * 10})
    with zipfile.ZipFile(io.BytesIO(datos)) as z:
        with pytest.raises(ValueError, match="supera"):
            LA.leer_miembro(z, "a.ifc", MIB)
        with pytest.raises(ValueError, match="razón de compresión"):
            LA.leer_miembro(z, "a.ifc", 8 * MIB)
        assert LA.leer_miembro(z, "b.ifc", MIB).startswith(b"texto")


def test_respuesta_de_red_se_lee_con_tope():
    with pytest.raises(ValueError, match="supera"):
        LA.leer_respuesta(io.BytesIO(b"x" * 2048), 1024)
    assert LA.leer_respuesta(io.BytesIO(b"abc"), 1024) == b"abc"


@pytest.mark.parametrize("texto", ["NaN", '{"a": Infinity}', '[-Infinity]', "[" * 100000 + "]" * 100000],
                         ids=["nan", "infinito", "menos-infinito", "anidamiento"])  # Windows limita el nombre a 32767
def test_json_acotado_rechaza_no_finitos_y_anidamiento(texto):
    with pytest.raises(ValueError):
        LA.json_acotado(texto)


def test_json_acotado_rechaza_claves_duplicadas_y_admite_lo_normal():
    with pytest.raises(ValueError, match="duplicada"):
        LA.json_acotado('{"a": 1, "a": 2}')
    assert LA.json_acotado('{"a": [1, 2.5, "x"]}') == {"a": [1, 2.5, "x"]}


# --- catálogo térmico ----------------------------------------------------------------


def test_catalogo_termico_gzip_bomba(tmp_path, monkeypatch):
    from arquitectura_ingecad import biblioteca_termica as B

    monkeypatch.setattr(B, "MAXIMO_CATALOGO", MIB)
    ruta = tmp_path / "BDCatalogo.bdc.utf8.gz"
    ruta.write_bytes(_gzip(b"\0" * (2 * MIB)))
    with pytest.raises(ValueError, match="supera"):
        B.leer_bytes(ruta)


def test_catalogo_termico_zip_con_gzip_dentro(tmp_path, monkeypatch):
    from arquitectura_ingecad import biblioteca_termica as B

    monkeypatch.setattr(B, "MAXIMO_CATALOGO", MIB)
    ruta = tmp_path / "catalogo.zip"
    _zip({"BDCatalogo.bdc.utf8.gz": _gzip(b"\0" * (2 * MIB))}, ruta)
    with pytest.raises(ValueError, match="supera"):
        B.leer_bytes(ruta)
    _zip({"BDCatalogo.bdc.utf8.gz": _gzip(b"hola")}, ruta)
    assert B.leer_bytes(ruta) == (b"hola", "catalogo.zip/BDCatalogo.bdc.utf8.gz")


def test_descarga_anclada_a_un_commit():
    from arquitectura_ingecad import biblioteca_termica as B

    assert "/master/" not in B.DESCARGA
    assert B.COMMIT_DESCARGA in B.DESCARGA
    assert len(B.COMMIT_DESCARGA) == 40 and len(B.SHA256_DESCARGA) == 64


class _Respuesta(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def test_descarga_con_otra_huella_no_toca_el_disco(tmp_path, monkeypatch):
    from arquitectura_ingecad import biblioteca_termica as B

    monkeypatch.setattr(B, "ruta_usuario", lambda: tmp_path / "biblioteca.json")
    copia = tmp_path / "BDCatalogo.bdc.utf8.gz"
    copia.write_bytes(b"anterior")
    with pytest.raises(ValueError, match="SHA-256"):
        B.descargar(abrir=lambda _u: _Respuesta(_gzip(b"alterado")))
    assert copia.read_bytes() == b"anterior"
    assert [p.name for p in tmp_path.iterdir()] == ["BDCatalogo.bdc.utf8.gz"]


def test_descarga_mayor_que_el_tope_se_rechaza(tmp_path, monkeypatch):
    from arquitectura_ingecad import biblioteca_termica as B

    monkeypatch.setattr(B, "ruta_usuario", lambda: tmp_path / "biblioteca.json")
    monkeypatch.setattr(B, "MAXIMO_DESCARGA", 1024)
    with pytest.raises(ValueError, match="supera"):
        B.descargar(abrir=lambda _u: _Respuesta(b"x" * 4096))
    assert not any(tmp_path.iterdir())


def test_descarga_con_la_huella_esperada_se_escribe(tmp_path, monkeypatch):
    from arquitectura_ingecad import biblioteca_termica as B

    datos = _gzip(b"")
    monkeypatch.setattr(B, "ruta_usuario", lambda: tmp_path / "biblioteca.json")
    monkeypatch.setattr(B, "SHA256_DESCARGA", hashlib.sha256(datos).hexdigest())
    monkeypatch.setattr(B, "importar", lambda ruta: {"origen": {}, "materiales": {}})
    monkeypatch.setattr(B, "cargar", lambda: {})
    bib, copia = B.descargar(abrir=lambda _u: _Respuesta(datos))
    assert copia.read_bytes() == datos and bib["origen"]["sha256"] == hashlib.sha256(datos).hexdigest()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["BDCatalogo.bdc.utf8.gz"]


# --- catálogo constructivo -----------------------------------------------------------


def test_catalogo_constructivo_bomba_zip_y_suma(tmp_path, monkeypatch):
    from arquitectura_ingecad import catalogo_constructivo as C

    ruta = tmp_path / "cat.zip"
    _zip({"a.ifc": b"\0" * (2 * MIB)}, ruta)
    with pytest.raises(ValueError, match="razón de compresión"):
        list(C._ficheros(ruta))
    monkeypatch.setattr(C, "MAXIMO_TOTAL", 300)
    _zip({"a.ifc": os.urandom(200), "b.ifc": os.urandom(200)}, ruta)
    with pytest.raises(ValueError, match="en total"):
        list(C._ficheros(ruta))


def test_catalogo_constructivo_no_sigue_enlaces(tmp_path):
    from arquitectura_ingecad import catalogo_constructivo as C

    (tmp_path / "dentro").mkdir()
    (tmp_path / "dentro" / "a.ifc").write_bytes(b"ISO-10303-21;")
    fuera = tmp_path.parent / (tmp_path.name + "_fuera")
    fuera.mkdir()
    (fuera / "b.ifc").write_bytes(b"ISO-10303-21;")
    try:
        os.symlink(fuera, tmp_path / "enlace")
        os.symlink(fuera / "b.ifc", tmp_path / "c.ifc")
    except (OSError, NotImplementedError):
        pytest.skip("el sistema no permite enlaces simbólicos")
    assert [n for n, _d in C._ficheros(tmp_path)] == ["a.ifc"]


# --- BC3 ---------------------------------------------------------------------------


def test_bc3_en_zip_con_razon_excesiva(tmp_path):
    from arquitectura_ingecad import bc3

    ruta = tmp_path / "base.zip"
    _zip({"base.bc3": b"~C|" + b" " * (4 * MIB)}, ruta)
    with pytest.raises(ValueError, match="razón de compresión"):
        bc3.leer(ruta)


# --- lectores JSON ---------------------------------------------------------------------


def test_tipologias_rechaza_no_finitos_anidamiento_y_tamano(tmp_path, monkeypatch):
    from arquitectura_ingecad import tipologias as T

    ruta = tmp_path / "tipologias.json"
    for texto in ('{"formato": NaN}', "[" * 100000 + "]" * 100000):
        ruta.write_text(texto, encoding="utf-8")
        with pytest.raises(ValueError):
            T.leer_biblioteca(ruta)
    monkeypatch.setattr(T, "MAXIMO_BIBLIOTECA", 10)
    ruta.write_text('{"formato": "x", "familias": {}}', encoding="utf-8")
    with pytest.raises(ValueError, match="supera"):
        T.leer_biblioteca(ruta)


def test_plantagen_avisa_de_anidamiento_y_tamano(tmp_path, monkeypatch):
    from arquitectura_ingecad import plantagen_lectura as PL

    ruta = tmp_path / "planta.json"
    ruta.write_text("[" * 100000 + "]" * 100000, encoding="utf-8")
    assert PL.leer(ruta).avisos
    monkeypatch.setattr(PL, "MAXIMO_JSON", 10)
    ruta.write_text('{"a": 1, "b": 2, "c": 3}', encoding="utf-8")
    assert "supera" in PL.leer(ruta).avisos[0]


def test_roundtrip_rechaza_no_finitos_y_anidamiento(tmp_path):
    from arquitectura_ingecad import roundtrip

    dibujo = ezdxf.new()
    ruta = tmp_path / "c.arqcambios"
    for texto in ('{"schema": NaN}', "[" * 100000 + "]" * 100000):
        ruta.write_text(texto, encoding="utf-8")
        with pytest.raises(ValueError):
            roundtrip.leer_cambios(ruta, dibujo)


# --- ARQPARCELA ---------------------------------------------------------------------


class _Doc:
    def __init__(self):
        self.doc = ezdxf.new()
        self.dirty = False


def test_arqparcela_se_trocea_y_se_lee_igual():
    from arquitectura_ingecad import parcelario_tools as PT

    documento = _Doc()
    datos = {"referencia": "9872023VH5797S0001WX", "sistema": "EPSG:25830",
             "notas": "Parcela en la calle Ñandú, esquina con Peñíscola · " * 20}
    orden = PT.GuardarParcela(None, [(0, 0), (10, 0), (10, 10), (0, 10)], datos)
    orden.do(documento)
    etiquetas = list(orden.entidad.get_xdata(PT.APPID))
    assert len(etiquetas) > 1
    assert all(t.code == 1000 and len(t.value.encode("utf-8")) <= 255 for t in etiquetas)
    assert PT.datos_de(orden.entidad) == datos
    salida = io.StringIO()
    documento.doc.write(salida)
    leido = ezdxf.read(io.StringIO(salida.getvalue()))
    entidad = next(e for e in leido.modelspace() if e.has_xdata(PT.APPID))
    assert PT.datos_de(entidad) == datos


def test_arqparcela_del_formato_anterior_no_se_lee():
    from arquitectura_ingecad import parcelario_tools as PT

    dibujo = ezdxf.new()
    dibujo.appids.new(PT.APPID)
    entidad = dibujo.modelspace().add_lwpolyline([(0, 0), (1, 0), (1, 1)], close=True)
    entidad.set_xdata(PT.APPID, [(1000, json.dumps({"referencia": "ÁB"}, ensure_ascii=False))])
    assert PT.datos_de(entidad) == {}
    entidad.set_xdata(PT.APPID, [(1000, json.dumps({"notas": "x" * 300}))])
    assert PT.datos_de(entidad) == {}


# --- escrituras atómicas -------------------------------------------------------------


def test_gml_se_escribe_de_forma_atomica(tmp_path, monkeypatch):
    from arquitectura_ingecad import parcelario_ficha as PF

    ruta = tmp_path / "parcela.gml"
    ruta.write_text("anterior", encoding="utf-8")

    def falla(*_a, **_k):
        raise OSError("disco lleno")

    monkeypatch.setattr(os, "replace", falla)
    with pytest.raises(OSError):
        PF.escribir_gml(ruta, "<gml/>")
    assert ruta.read_text(encoding="utf-8") == "anterior"
    assert [p.name for p in tmp_path.iterdir()] == ["parcela.gml"]
    monkeypatch.undo()
    PF.escribir_gml(ruta, "<gml/>")
    assert ruta.read_text(encoding="utf-8") == "<gml/>"


def test_arqcambios_no_usa_un_temporal_predecible():
    texto = (Path(__file__).parents[1] / "arquitectura_ingetrazo" / "_arq_edit.py").read_text(encoding="utf-8")
    assert "with_suffix(path.suffix+'.tmp')" not in texto
    assert "abrir_atomico" in texto


def test_escritura_binaria_atomica(tmp_path):
    from arquitectura_ingecad.escritura import abrir_atomico

    ruta = tmp_path / "m.bc3"
    with abrir_atomico(ruta, binario=True) as fichero:
        fichero.write(b"\x80~V|")
    assert ruta.read_bytes() == b"\x80~V|"
    assert [p.name for p in tmp_path.iterdir()] == ["m.bc3"]


# --- textos y erratas ------------------------------------------------------------------


def test_textos_corregidos():
    raiz = Path(__file__).parents[1]
    paquete = raiz / "arquitectura_ingecad"
    import arquitectura_ingecad.datos_cte as D

    assert f"{len(D.APARTADOS)} apartados" in (paquete / "datos_cte_tools.py").read_text(encoding="utf-8") \
        or "diez apartados" in (paquete / "datos_cte_tools.py").read_text(encoding="utf-8")
    assert '("o", "total", "total")' not in (paquete / "cotas.py").read_text(encoding="utf-8")
    cabecera = (paquete / "ruido_hr.py").read_text(encoding="utf-8").split('"""')[1]
    assert "separaciones horizontales (tabla 3.3), cubiertas" not in cabecera
    guia = (raiz / "docs" / "GUIA_DEL_CODIGO.md").read_text(encoding="utf-8")
    assert "sobreviven,+nunca" not in guia
    assert 'No cambian `DATA_KEY = "arquitectura"`' not in guia
    exportar = (paquete / "bim_export.py").read_text(encoding="utf-8")
    assert "setEnabled(bool(texto))\n" not in exportar
