# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: mediciones del modelo, lectura de una base BC3 y escritura de las mediciones (v1.49.33).
import datetime
import math
import zipfile
from decimal import Decimal as D

import pytest

from arquitectura_ingecad import bc3
from arquitectura_ingecad import mediciones as M
from arquitectura_ingecad import mediciones_tools as T
from arquitectura_ingecad import parameters_arq as P
from arquitectura_ingecad.exchange import ifc_guid
from tests.escenario_auditoria4 import Sesion
from tests.escenario_v14928 import ascensor, edificio
from tests.escenario_v14931 import bajante, datos, mueble, torre
from tests.test_v14927_unidades import LUGARES

# Base inventada con la estructura de las reales: primer nivel de letras, precios simples y juego ANSI.
BASE = ("~V|Prueba|FIEBDC-3/2020\\01012026|Programa||ANSI||1||||\r\n"
        "~C|RAIZ##||BASE DE PRUEBA|0|010126|0|\r\n~D|RAIZ##|P\\1\\0\\E\\1\\0\\|\r\n"
        "~C|P#||PRECIOS SIMPLES|0|010126|0|\r\n~D|P#|P01\\1\\0\\|\r\n~C|P01|ud|LADRILLO DE FÁBRICA|1|010126|3|\r\n"
        "~C|E#||EDIFICACIÓN|0|010126|0|\r\n~D|E#|E06\\1\\0\\E10\\1\\0\\E01\\1\\0\\|\r\n"
        "~C|E06#||ALBAÑILERÍA|0|010126|0|\r\n~D|E06#|E06A\\1\\0\\|\r\n"
        "~C|E06A#||FÁBRICAS|0|010126|0|\r\n~D|E06A#|E06A010\\1\\0\\E06A020\\1\\0\\E06A030\\1\\0\\|\r\n"
        "~C|E06A010|m2|FÁBRICA DE LADRILLO 1 PIE|10|010126|0|\r\n~D|E06A010|P01\\1\\50\\|\r\n"
        "~T|E06A010|Fábrica de ladrillo.\r\nMedida deduciendo huecos superiores a 2 m2.|\r\n"
        "~C|E06A020|m²|ENFOSCADO MAESTREADO|10|010126|0|\r\n~D|E06A020|P01\\1\\1\\|\r\n~T|E06A020|Medido a cinta corrida.|\r\n"
        "~C|E06A030|h|AYUDAS|10|010126|0|\r\n~D|E06A030|P01\\1\\1\\|\r\n"
        "~C|E10#||PAVIMENTOS|0|010126|0|\r\n~D|E10#|E10A\\1\\0\\|\r\n~C|E10A|m2|SOLADO DE GRES|10|010126|0|\r\n~D|E10A|P01\\1\\1\\|\r\n"
        "~C|E01#||DEMOLICIONES|0|010126|0|\r\n~D|E01#|E01A\\1\\0\\|\r\n"
        "~C|E01A|m2|DEMOLICIÓN DE FÁBRICA DE LADRILLO|10|010126|0|\r\n~D|E01A|P01\\1\\1\\|\r\n").encode("cp1252")


@pytest.fixture(autouse=True)
def _config(tmp_path, monkeypatch):
    monkeypatch.setenv("ARQ_CONFIG_MEDICIONES", str(tmp_path / "config" / "mediciones.json"))


@pytest.fixture
def base(tmp_path):
    ruta = tmp_path / "base.bc3"
    ruta.write_bytes(BASE)
    return M.elegir_base(ruta)


def _grupos(s):
    return {g.clave.split("|")[0] + ("|" + g.clave.split("|")[1] if g.clave[:4] in ("muro", "suel", "pare", "tech") else ""): g
            for g in M.medir(s.d.doc)[0]}


# --- Formato BC3 -----------------------------------------------------------------

def test_lee_capitulos_partidas_y_textos(base):
    assert base.version == "FIEBDC-3/2020"
    assert base.partidas == {"E06A010": "E06", "E06A020": "E06", "E06A030": "E06", "E10A": "E10", "E01A": "E01"}   # sin precios simples
    assert base.conceptos["E06A010"] == bc3.Concepto("E06A010", "m2", "FÁBRICA DE LADRILLO 1 PIE", "0")
    assert base.textos["E06A010"].endswith("superiores a 2 m2.")


def test_busca_sin_tildes_y_ordena(base):
    assert [c.codigo for c in base.buscar("fabrica LADRILLO")] == ["E06A010", "E01A"]
    assert [c.codigo for c in base.buscar("fabrica ladrillo", derribo=True)] == ["E01A", "E06A010"]
    assert [c.codigo for c in base.buscar("e06a", ("m2",))] == ["E06A010", "E06A020", "E06A030"]    # la de horas, al final
    assert [c.codigo for c in base.buscar("cinta corrida")] == ["E06A020"]                          # lo dice su texto
    assert base.buscar("no existe") == []


@pytest.mark.parametrize("escrita,esperada", [("m2", "m2"), ("M²", "m2"), ("ml", "m"), ("Ud", "ud"), ("u", "ud"), ("h", None), ("", None)])
def test_unidades(escrita, esperada):
    assert bc3.unidad(escrita) == esperada


def test_base_en_zip_y_codificaciones(tmp_path):
    ruta = tmp_path / "base.zip"
    with zipfile.ZipFile(ruta, "w") as z:
        z.writestr("carpeta/BASE.BC3", BASE)
    assert bc3.leer(ruta).conceptos["E06"].resumen == "ALBAÑILERÍA"
    dos = tmp_path / "dos.bc3"
    dos.write_bytes(BASE.decode("cp1252").replace("||ANSI||", "||850||").replace("²", "2").encode("cp850"))
    assert bc3.leer(dos).conceptos["E06"].resumen == "ALBAÑILERÍA"


def test_bases_que_no_valen(tmp_path):
    otro = tmp_path / "otro.bc3"
    otro.write_bytes(b"no es una base")
    for ruta in (otro, tmp_path / "nada.bc3"):
        with pytest.raises(ValueError):
            M.elegir_base(ruta)
    vacio = tmp_path / "vacio.zip"
    with zipfile.ZipFile(vacio, "w") as z:
        z.writestr("a.txt", "x")
    with pytest.raises(ValueError, match="un solo fichero"):
        bc3.leer(vacio)
    assert M.ruta_base() == ""


def test_capitulos_de_una_base_sin_primer_nivel_de_letras(tmp_path):
    ruta = tmp_path / "b.bc3"
    ruta.write_bytes(b"~V||FIEBDC-3/2016||ANSI|\r\n~C|X##||B||||\r\n~D|X##|01\\1\\1\\|\r\n~C|01#||UNO||||\r\n~D|01#|0101\\1\\1\\A1\\1\\1\\|\r\n"
                     b"~C|0101#||SUB||||\r\n~D|0101#|A2\\1\\1\\|\r\n~C|A1|m|A||||\r\n~C|A2|m|B||||\r\n")
    assert bc3.leer(ruta).partidas == {"A1": "01", "A2": "01"}


def _linea(**k):
    return bc3.Linea(**{**dict(comentario="Muro", guid="", uds=1, largo=None, ancho=None, alto=None), **k})


def test_el_parcial_usa_las_dimensiones_escritas():
    assert bc3.parcial(_linea(largo=3.3335, alto=2.7)) == D("9.00")                  # 3,334 × 2,700
    assert bc3.parcial(_linea(uds=-1, largo=1.5, alto=1.0)) == D("-1.50")
    assert bc3.total([_linea(largo=0.005), _linea(largo=0.005)]) == D("0.02")        # suma de parciales redondeados


def test_escribe_y_se_vuelve_a_leer(tmp_path):
    capitulos = [bc3.Capitulo("E06", "ALBAÑILERÍA", [bc3.Partida("E06A010", "m2", "Fábrica | con \\ y ~", "Uno\nDos", [
        _linea(comentario="Muro #1", guid="3abc$_", largo=4.0, alto=2.5), _linea(comentario="A deducir", uds=-1, largo=1.0, alto=2.0)])]),
                 bc3.Capitulo("VACIO", "Nada", [])]
    contenido = bc3.escribir("Obra", capitulos, "Prueba", datetime.date(2026, 12, 16)).decode("cp1252")
    assert contenido.startswith("~V|Prueba|FIEBDC-3/2020\\16122026|") and "VACIO" not in contenido
    assert "~C|E06A010|m2|Fábrica - con / y -||161226|0|\r\n" in contenido                        # sin precio
    assert "~D|E06#|E06A010\\1\\8.00\\|" in contenido and "~T|E06A010|Uno\r\nDos|" in contenido
    assert bc3.leer_mediciones(contenido) == {"E06A010": ("E06#", D("8.00"), [
        ("Muro -1", "3abc$_", D("1.00"), D("4.000"), None, D("2.500")), ("A deducir", "", D("-1.00"), D("1.000"), None, D("2.000"))])}
    for malo in ("CON ESPACIO", "X" * 21, "A|B", "A#"):
        with pytest.raises(ValueError, match="no válido"):
            bc3.escribir("O", [bc3.Capitulo("C", "", [bc3.Partida(malo, "m", "", "", [_linea()])])], "P", datetime.date.today())
    with pytest.raises(ValueError, match="repetidos"):
        bc3.escribir("O", [bc3.Capitulo("C", "", [bc3.Partida("A", "m", "", "", [_linea()])] * 2)], "P", datetime.date.today())


# --- Medición --------------------------------------------------------------------

@pytest.mark.parametrize("grados,origen", LUGARES)
def test_muros_sin_contar_dos_veces_las_esquinas(grados, origen):
    with Sesion() as s:
        torre(s, 2, grados, origen)
        g = _grupos(s)
        # Contorno exterior 8,30 × 4,30 e interior 7,70 × 3,70: la media es 24,00 m; tabique, 3,70 m. Dos plantas de 2,70 m.
        assert g["muro|fachada"].cantidad() == D("129.60") and g["muro|particion"].cantidad() == D("19.98")
        assert g["muro|fachada"].cantidad("m3") == D("38.88") and g["muro|fachada"].cantidad("m") == D("48.00")
        assert g["suelo|humeda"].cantidad() == pytest.approx(D("56.24"), abs=D("0.02"))
        assert g["pared|humeda"].cantidad() == D("162.00")       # 2 × (4,80 + 2,80 + 2 × 3,70) × 2,70, en dos plantas


def test_los_huecos_cuadran_con_la_superficie_neta_del_contrato():
    with Sesion() as s:
        edificio(s, 3)
        contrato = s.contrato()
        netas = {}
        for el in contrato["elements"]:
            if el["ifc_class"] == "IfcWall":
                c = el["params"]["wall_category"]
                netas[c] = netas.get(c, 0.0) + el["quantities"]["NetSideArea"]
        g = {}
        for grupo in M.medir(s.d.doc)[0]:
            if grupo.clave.startswith("muro|"):
                c = grupo.clave.split("|")[1]
                g[c] = g.get(c, 0.0) + float(grupo.cantidad())
        assert g == pytest.approx(netas, abs=0.10)


def test_los_huecos_se_descuentan_desde_la_superficie_pedida():
    with Sesion() as s:
        edificio(s, 1)
        muro = _grupos(s)["muro|fachada"]
        areas = sorted({h[2] for m in muro.medidas for h in m.huecos})
        assert areas == pytest.approx([2.10, 2.88])                                # puerta y ventanas
        todos, mayores, ninguno = (muro.cantidad(descuento=d) for d in (0.0, 2.5, M.SIN_DESCONTAR))
        ventanas = sum(1 for m in muro.medidas for h in m.huecos if h[2] > 2.5)
        assert ninguno - mayores == D("2.88") * ventanas and mayores - todos == D("2.10")
        assert muro.cantidad(descuento=2.88) == ninguno                            # justo en el límite no se descuenta


def test_instalaciones_aparatos_y_elevacion():
    with Sesion() as s:
        e = edificio(s, 3)
        ascensor(s, e)
        bajante(s, e["q"]((1.0, 7.0)), rise=9.0)
        g = _grupos(s)
        assert g["ascensor"].cantidad() == 1 and g["ascensor"].capitulo == "ELE"
        assert (g["bajante"].cantidad(), g["bajante"].unidad) == (D("10.30"), "m")
        assert g["rodapie"].unidad == "m" and g["forjado"].unidades == ("m2", "m3", "ud")
    with Sesion() as s:
        torre(s, 1)
        grupos = M.medir(s.d.doc)[0]
        assert {g.resumen.split(" de ")[0] for g in grupos if g.capitulo == "APA"} == {"Inodoro", "Lavabo", "Plato", "Fregadero"}


def test_todo_elemento_del_contrato_se_mide_una_vez():
    with Sesion() as s:
        e = edificio(s, 3)
        ascensor(s, e)
        esperados = sorted(x["guid"] for x in s.contrato()["elements"] if x["ifc_class"] != "IfcSpace")
        medidos = sorted(m.guid for g in M.medir(s.d.doc)[0] for m in g.medidas
                         if g.clave.split("|")[0] not in ("suelo", "pared", "techo", "rodapie"))
        assert medidos == esperados


def test_reforma_lo_existente_no_se_mide_y_lo_derribado_va_aparte():
    from arquitectura_ingecad.architectural import _xdata

    with Sesion() as s:
        torre(s, 1, aparatos=())
        muros = [e for e in s.entidades() if (datos(e) or {}).get("kind") == "wall"]
        for entidad in muros:
            fase = "demoler" if datos(entidad)["wall_category"] == "particion" else "existente"
            _xdata(s.d.doc.modelspace(), entidad, {**datos(entidad), "fase": fase})
        g = [x for x in M.medir(s.d.doc)[0] if x.capitulo in ("MUR", "DEM")]
        assert [(x.capitulo, x.resumen, x.cantidad()) for x in g] == [("DEM", "Demolición: Partición de 0,10 m", D("9.99"))]


def test_particion_virtual_no_lleva_revestimiento():
    from arquitectura_ingecad import particiones_virtuales as VP

    with Sesion() as s:
        for a, b in (((0, 0), (6, 0)), ((6, 0), (6, 4)), ((6, 4), (0, 4)), ((0, 4), (0, 0))):
            s.muro(a, b)
        s.aplicar(VP.create([(3, 0.1), (3, 3.9)]))
        s.recinto((1, 1), "Salón")
        largo = _grupos(s)["pared|seca"].medidas[0].medidas["m2"][0]
        recinto = next(x for x in s.contrato()["elements"] if x["ifc_class"] == "IfcSpace")["quantities"]["NetPerimeter"]
        assert recinto - largo == pytest.approx(math.dist((3, 0.1), (3, 3.9)), abs=0.11)


def test_codigo_propio_estable_y_valido():
    with Sesion() as s:
        edificio(s, 1)
        uno = {g.clave: g.codigo for g in M.medir(s.d.doc)[0]}
        assert len(set(uno.values())) == len(uno) and all(bc3._CODIGO.fullmatch(c) for c in uno.values())
        mueble(s, "inodoro", (2, 2))
        dos = {g.clave: g.codigo for g in M.medir(s.d.doc)[0]}
        assert uno.items() <= dos.items()


# --- Partidas --------------------------------------------------------------------

@pytest.mark.parametrize("texto,m2", [
    ("medido deduciendo los huecos de superficie mayor de 2 m2", 2.0), ("MEDIDO EN SUPERFICIE DEDUCIENDO HUECOS SUPERIORES A 1,5 m².", 1.5),
    ("medida deduciendo superiores a 2 m2", 2.0), ("medido deduciendo huecos.", 0.0), ("descontando huecos", 0.0),
    ("según línea exterior sin descontar huecos menores de 5 m2", 5.0), ("sin dedudir huecos en compensación de jambas", M.SIN_DESCONTAR),
    ("realizada sin deducción de huecos", M.SIN_DESCONTAR), ("medido a cinta corrida", M.SIN_DESCONTAR),
    ("medido a cinta corrida deduciendo 50% de la superficie de los huecos entre 2 y 4 m2", None),
    ("fábrica de bloques huecos de 40x20x20 cm", None), ("", None)])
def test_criterio_de_huecos_de_la_partida(texto, m2):
    assert M.criterio_huecos(texto) == m2


def test_asignar_varias_partidas_con_su_criterio_y_sus_veces(base):
    with Sesion() as s:
        edificio(s, 1)
        g = _grupos(s)
        muro, valores = g["muro|fachada"], P.load_defaults(s.d)
        valores = M.asignar(valores, muro, M.partida(base, "E06A010"))
        valores = M.asignar(valores, muro, M.partida(base, "E06A020", 2))
        valores = M.asignar(valores, g["suelo|seca"], M.partida(base, "E10A"))
        P.guardar_parametros(s.ctx, valores)
        lista, avisos = M.capitulos(M.medir(s.d.doc)[0], M.config(P.load_defaults(s.d)["general"]), base.textos)
        assert not avisos and [c.codigo for c in lista][:2] == ["E06", "E10"]
        fabrica, enfoscado = lista[0].partidas
        assert bc3.total(fabrica.lineas) == muro.cantidad(descuento=2.0) and "deduciendo" in fabrica.texto
        assert bc3.total(enfoscado.lineas) == 2 * muro.cantidad(descuento=M.SIN_DESCONTAR)
        assert all(not c.codigo.startswith("ARQMUR") or muro.codigo not in [p.codigo for p in c.partidas] for c in lista)


def test_una_partida_en_dos_grupos_sale_una_vez(base):
    with Sesion() as s:
        edificio(s, 1)
        g, valores = _grupos(s), P.load_defaults(s.d)
        for clave in ("suelo|seca", "suelo|humeda"):
            valores = M.asignar(valores, g[clave], M.partida(base, "E10A"))
        lista, _avisos = M.capitulos(M.medir(s.d.doc)[0], M.config(valores["general"]))
        partida = next(c for c in lista if c.codigo == "E10").partidas
        assert len(partida) == 1 and bc3.total(partida[0].lineas) == g["suelo|seca"].cantidad() + g["suelo|humeda"].cantidad()


def test_unidades_que_no_casan_y_codigos_que_no_son_partida(base):
    with Sesion() as s:
        edificio(s, 1)
        g, valores = _grupos(s), P.load_defaults(s.d)
        with pytest.raises(ValueError, match="se mide en m2"):
            M.asignar(valores, g["rodapie"], M.partida(base, "E10A"))
        for codigo, motivo in (("E06A030", "no tiene esa medida"), ("P01", "no es una partida"), ("E06", "no es una partida"), ("X", "no es")):
            with pytest.raises(ValueError, match=motivo):
                M.partida(base, codigo)


def test_datos_guardados_no_validos(base):
    buena = M.partida(base, "E06A010")
    M.validar({"asignaciones": {"a": [buena]}})
    for malo in ({"otro": 1}, {"descuento": -1}, {"descuento": True}, {"asignaciones": []}, {"asignaciones": {"a": [{**buena, "factor": 0}]}},
                 {"asignaciones": {"a": [buena, buena]}}, {"asignaciones": {"a": [{**buena, "unidad": "h"}]}},
                 {"asignaciones": {"a": [{**buena, "huecos": -1}]}}):
        with pytest.raises(ValueError):
            M.validar(malo)


@pytest.mark.parametrize("grados,origen", LUGARES)
def test_exportar_y_volver_a_leer(base, tmp_path, grados, origen):
    with Sesion() as s:
        e = edificio(s, 3, grados=grados, origen=origen)
        g = _grupos(s)
        P.guardar_parametros(s.ctx, M.asignar(P.load_defaults(s.d), g["muro|fachada"], M.partida(base, "E06A010")))
        hecho = M.exportar(s.d, tmp_path / "obra.bc3")
        assert not hecho["avisos"] and "Forjado 30 cm" in hecho["sin_base"]
        contenido = (tmp_path / "obra.bc3").read_bytes().decode("cp1252")
        medidas = bc3.leer_mediciones(contenido)
        assert len(medidas) == hecho["partidas"] == len(bc3.leer(tmp_path / "obra.bc3").partidas)
        for _padre, suma, lineas in medidas.values():
            assert suma == sum(bc3.parcial(bc3.Linea(*x)) for x in lineas)
        assert medidas["E06A010"][1] == g["muro|fachada"].cantidad(descuento=2.0)
        assert ifc_guid(datos(e["muros"]["sur", 0.0])["id"]) in {x[1] for x in medidas["E06A010"][2]}
        assert not list(tmp_path.glob(".*tmp"))


def test_sin_la_base_se_exporta_sin_texto_largo(base, tmp_path):
    with Sesion() as s:
        edificio(s, 1)
        P.guardar_parametros(s.ctx, M.asignar(P.load_defaults(s.d), _grupos(s)["muro|fachada"], M.partida(base, "E06A010")))
        (tmp_path / "base.bc3").unlink()
        hecho = M.exportar(s.d, tmp_path / "obra.bc3")
        assert "sin su texto largo" in hecho["avisos"][0]
        assert b"~C|E06A010|m2|" in (tmp_path / "obra.bc3").read_bytes()
    with Sesion() as s, pytest.raises(ValueError, match="nada que medir"):
        M.exportar(s.d, tmp_path / "vacio.bc3")


# --- Órdenes ---------------------------------------------------------------------

def _orden(s):
    s.ctx.prompt, s.ctx.finish = s.avisos.append, lambda: s.avisos.append("FIN")
    orden = T.MedicionesTexto(s.ctx)
    orden.start()
    return orden


def test_por_linea_de_ordenes(tmp_path):
    ruta = tmp_path / "base.bc3"
    ruta.write_bytes(BASE)
    with Sesion() as s:
        edificio(s, 1)
        orden, pasos = _orden(s), s.h.depth
        for respuesta in ("Base", str(tmp_path / "no.bc3"), str(ruta)):
            orden.on_option(respuesta)
        numero = 1 + next(i for i, g in enumerate(orden.grupos) if g.clave.startswith("muro|fachada"))
        for respuesta in ("Partida", str(numero), "ladrillo", "1", "Lo que diga la partida", "E06A010", "1", "Lo que diga la partida"):
            orden.on_option(respuesta)
        assert any("E06A010 · m2" in a for a in s.avisos) and s.h.depth == pasos + 1
        guardado = M.config(P.load_defaults(s.d)["general"])["asignaciones"][orden.grupos[numero - 1].clave]
        assert [(p["codigo"], p["huecos"]) for p in guardado] == [("E06A010", 2.0)]
        for respuesta in ("Exportar", str(tmp_path / "salida")):
            orden.on_option(respuesta)
        assert (tmp_path / "salida.bc3").is_file()
        for respuesta in ("Quitar", str(numero)):
            orden.on_option(respuesta)
        orden.on_enter()
        assert M.config(P.load_defaults(s.d)["general"])["asignaciones"] == {}
        s.h.undo()
        assert M.config(P.load_defaults(s.d)["general"])["asignaciones"]


def test_la_ficha_asigna_guarda_y_cancela_sin_tocar(base):
    from PySide6.QtWidgets import QApplication

    _app = QApplication.instance() or QApplication([])
    with Sesion() as s:
        edificio(s, 1)
        ficha = T.formulario(s.ctx, P.load_defaults(s.d))
        a, pasos = ficha._arq, s.h.depth
        for i in range(a["elementos"].topLevelItemCount()):
            item = a["elementos"].topLevelItem(i)
            item.setSelected("Solado" in item.text(1))                              # dos elementos a la vez
        a["busqueda"].setText("gres")
        a["buscar"]()
        a["resultados"].setCurrentItem(a["resultados"].topLevelItem(0))
        a["asignar"]()
        assert s.h.depth == pasos                                                   # nada se guarda hasta pulsar Guardar
        assert a["guardar"]() and s.h.depth == pasos + 1
        assert len(M.config(P.load_defaults(s.d)["general"])["asignaciones"]) == 2
        # Una partida asignada vuelve a los controles para cambiarle las veces o los huecos.
        a["elementos"].clearSelection()
        muro = next(a["elementos"].topLevelItem(i) for i in range(a["elementos"].topLevelItemCount())
                    if "fachada" in a["elementos"].topLevelItem(i).text(1))
        muro.setSelected(True)
        a["busqueda"].setText("E06A010")
        a["buscar"]()
        a["resultados"].setCurrentItem(a["resultados"].topLevelItem(0))
        a["asignar"]()
        assert a["asignadas"].topLevelItem(0).text(3) == "> 2,00 m²"
        a["traer"](a["asignadas"].topLevelItem(0))
        a["veces"].setValue(3)
        a["huecos"].setCurrentIndex(a["huecos"].count() - 1)
        a["asignar"]()
        fila = a["asignadas"].topLevelItem(0)
        assert a["asignadas"].topLevelItemCount() == 1 and (fila.text(3), fila.text(4)) == ("ninguno", "3,00") and a["veces"].value() == 1


@pytest.mark.parametrize("bulge", (0.0, 0.4, -0.7))
def test_muro_curvo_y_pilar(bulge):
    from arquitectura_ingecad import architectural_v10 as A

    with Sesion() as s:
        curvo = s.aplicar(A.create_wall((0, 0), (6, 0), 0.3, 2.7, bulge=bulge, reference="eje"))
        s.aplicar(A.create_opening(curvo, 1.5, 1.2, 0.9, 1.2, kind="window"))
        s.aplicar(A.create_opening(curvo, 3.5, 1.0, 0.0, 2.1, kind="gap"))
        s.pilar((10, 10))
        contrato = s.contrato()["elements"]
        muro = next(x for x in contrato if x["ifc_class"] == "IfcWall")["quantities"]
        g = _grupos(s)
        medido = next(x for c, x in g.items() if c.startswith("muro|"))
        assert float(medido.cantidad()) == pytest.approx(muro["NetSideArea"], abs=0.02)
        assert float(medido.cantidad("m3")) == pytest.approx(muro["NetVolume"], abs=0.02)
        pilar = next(x for x in contrato if x["ifc_class"] == "IfcColumn")["quantities"]
        assert float(g["pilar"].cantidad("m3")) == pytest.approx(pilar["Length"] * pilar["CrossSectionArea"], abs=0.006)


@pytest.mark.parametrize("modo,superficie,volumen", [
    ("nicho", 16.20, 0.2 * 16.20 - 0.1 * 1.2 * 2.1), ("adosado", 16.20, 0.2 * 16.20),
    ("tabique", 6.0 * 0.6, 0.2 * 6.0 * 0.6)])            # ocupa el tabique entero, hasta 2,10 m
def test_armarios_segun_lo_que_quitan_al_muro(modo, superficie, volumen):
    from arquitectura_ingecad import architectural_v10 as A

    with Sesion() as s:
        muro = s.aplicar(A.create_wall((0, 0), (6, 0), 0.2, 2.7, reference="eje"))
        s.aplicar(A.create_opening(muro, 2.0, 1.2, 0.0, 2.1, kind="door", cabinet=True, cabinet_mode=modo, leaves=2,
                                   operation="SLIDING", niche_depth=0.1))
        g = M.medir(s.d.doc)[0]
        pared = next(x for x in g if x.capitulo == "MUR")
        assert float(pared.cantidad()) == pytest.approx(superficie, abs=0.011)
        assert float(pared.cantidad("m3")) == pytest.approx(volumen, abs=0.011)
        armario = [x for x in g if x.capitulo == "CAR"]
        assert len(armario) == 1 and armario[0].cantidad() == 1 and armario[0].resumen.startswith("Armario")
