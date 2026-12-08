# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: los forjados del catálogo del IVE se convierten en tipologías de
#   forjado con los materiales de la biblioteca térmica del Ministerio
#   (equivalencias escritas, canto interpolado, complemento de CALENER-GT).
"""Forjados del IVE contrastados con HULC (v1.49.15).

IFC y catálogos sintéticos: los reales no se distribuyen. Con ``ARQ_CEC_PRUEBA``
(carpeta de IFC del IVE) y ``ARQ_BDC_PRUEBA`` (BDCatalogo.bdc) se comprueba
además que la U calculada con el Ministerio reproduce la declarada.
"""
import math
import os
from importlib import import_module
from pathlib import Path

import pytest

from tests.test_catalogo_constructivo import CABECERA, PIE, _escribir, _termica
from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_recintos import _cmd_ctx
from tests.test_wall_tools import Session

FORJADO = """
#10=IFCPROPERTYSINGLEVALUE('MasaSuperficial',$,IFCREAL(537.7),$);
#11=IFCPROPERTYSINGLEVALUE('TransmitanciaTermicaEspacioExteriorFlujoDescendente',$,IFCREAL(0.92),$);
#12=IFCPROPERTYSINGLEVALUE('TransmitanciaTermicaEspacioNoHabitableFlujoAscendente',$,IFCREAL(0.93),$);
#13=IFCPROPERTYSINGLEVALUE('TransmitanciaTermicaEspacioNoHabitableFlujoDescendente',$,IFCREAL(0.82),$);
#14=IFCPROPERTYSINGLEVALUE('Canto',$,IFCREAL(270),$);
#15=IFCPROPERTYSET('p1',#2,'IVE_Prestaciones',$,(#10,#11,#12,#13,#14));
#20=IFCSLABTYPE('t1',#2,'Forjado FJ0127CE1T0E',$,$,(#15),$,$,$,.FLOOR.);
#30=IFCMATERIAL('Hormig\\S\\sn armado',$,'Hormigones');
#31=IFCMATERIALLAYER(#30,0.05,$,$,$,$,$);
#32=IFCPROPERTYSINGLEVALUE('ThermalConductivity',$,IFCREAL(2.3),$);
#33=IFCMATERIALPROPERTIES('Pset_MaterialThermal',$,(#32),#30);
#40=IFCMATERIAL('Lana mineral. Impacto 0,032 W/mK',$,'Aislantes');
#41=IFCMATERIALLAYER(#40,0.015,$,$,$,$,$);
#42=IFCPROPERTYSINGLEVALUE('ThermalConductivity',$,IFCREAL(0.032),$);
#43=IFCMATERIALPROPERTIES('Pset_MaterialThermal',$,(#42),#40);
#50=IFCMATERIAL('FU entrevigado cer\\S\\amico 270 mm',$,'Forjados unidireccionales');
#51=IFCMATERIALLAYER(#50,0.27,$,$,$,$,$);
#60=IFCMATERIAL('FR entrevigado de pic\\S\\sn 300 mm',$,'Forjados reticulares');
#61=IFCMATERIALLAYER(#60,0.30,$,$,$,$,$);
#70=IFCMATERIALLAYERSET((#31,#41,#51),'FJ0127CE1T0E');
#71=IFCRELASSOCIATESMATERIAL('r1',#2,$,$,(#20),#70);
#80=IFCSLABTYPE('t2',#2,'Forjado FJ0230HP1T0E',$,$,$,$,$,$,.FLOOR.);
#81=IFCMATERIALLAYERSET((#31,#61),'FJ0230HP1T0E');
#82=IFCRELASSOCIATESMATERIAL('r2',#2,$,$,(#80),#81);
"""

MINISTERIO = {"Hormigón armado 2300 < d < 2500": 2.3,
              "FU Entrevigado cerámico -Canto 250 mm": 0.908,
              "FU Entrevigado cerámico -Canto 300 mm": 0.846}
R_270 = 0.25 / 0.908 + (0.30 / 0.846 - 0.25 / 0.908) * 0.4


@pytest.fixture
def C(plugin, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setenv("ARQ_CATALOGO_CONSTRUCTIVO", str(tmp_path / "usuario" / "cec.json"))
    monkeypatch.setenv("ARQ_BIBLIOTECA_TERMICA", str(tmp_path / "usuario" / "bib.json"))
    monkeypatch.setenv("ARQ_BIBLIOTECA_TIPOLOGIAS", str(tmp_path / "usuario" / "tipologias.json"))
    return import_module(plugin.commands["CATALOGOEC"].__module__)


def _B(C):
    return import_module(C.__name__.rsplit(".", 1)[0] + ".biblioteca_termica")


def _forjado(C, tmp_path, codigo="FJ0127CE1T0E"):
    bib = C.importar(_escribir(tmp_path / "fj.ifc", CABECERA + FORJADO + PIE))
    return bib["soluciones"][codigo]


def test_equivalencias_escritas_con_su_via_y_su_motivo(C):
    termica = _termica({"Hormigón armado 2300 < d < 2500": 2.3, "LosaMa200": 2.5,
                        "Hormigón armado d > 2500": 2.5, "LosaAlv250CC": 1.2,
                        "Piedra artificial": 1.3, "Lana mineral MW32": 0.032,
                        "Mortero de cemento 1800 < d < 2000": 1.3,
                        "FR Entrevigado de EPS moldeado enrasado -Canto 350 mm": 1.065})
    casos = {
        "Hormigón armado": ("Hormigón armado 2300 < d < 2500", "tabla"),
        "Losa HA 200 mm": ("LosaMa200", "tabla"),
        "Losa HA 150 mm": ("Hormigón armado d > 2500", "tabla"),
        "Losa alveolar 250 mm": ("LosaAlv250CC", "tabla"),
        "Pavimento baldosa terrazo": ("Piedra artificial", "tabla"),
        "Lana mineral. Impacto 0,032 W/mK": ("Lana mineral MW32", "tabla"),
        "Mortero de cemento 1800 menor que d menor que 2000 kg/m3":
            ("Mortero de cemento 1800 < d < 2000", "notación"),
        "FR entrevigado EPS moldeado enrasado 350 mm":
            ("FR Entrevigado de EPS moldeado enrasado -Canto 350 mm", "tabla"),
        "Piedra Artificial": ("Piedra artificial", "nombre"),
    }
    for material, (nombre, via) in casos.items():
        hallado, v, motivo = C.equivalente(material, termica)
        assert (hallado, v) == (nombre, via), material
        assert motivo
    assert C.equivalente("Material inventado", termica)[0] is None
    assert C.equivalente("Hormigón armado", None) == (None, None, "sin biblioteca del Ministerio")


def test_dos_materiales_del_mismo_nombre_no_se_eligen(C):
    termica = _termica({"Piedra artificial": 1.3, "PIEDRA ARTIFICIAL": 1.4})
    assert C.equivalente("Piedra artificial", termica)[0] is None


def test_canto_intermedio_interpolado_entre_los_vecinos(C):
    nombre, datos, motivo = C.interpolacion("FU entrevigado cerámico 270 mm", _termica(MINISTERIO))
    assert nombre == "FU Entrevigado cerámico -Canto 270 mm (interpolado)"
    assert 0.27 / datos["conductividad"] == pytest.approx(R_270, abs=1e-9)
    assert datos["interpolado"] == ["FU Entrevigado cerámico -Canto 250 mm",
                                    "FU Entrevigado cerámico -Canto 300 mm"]
    assert "250" in motivo and "300" in motivo
    # sin vecino por encima no se extrapola; un canto existente no se interpola
    assert C.interpolacion("FU entrevigado cerámico 350 mm", _termica(MINISTERIO)) is None
    assert C.interpolacion("FU entrevigado cerámico 250 mm", _termica(MINISTERIO)) is None
    assert C.interpolacion("Hormigón armado", _termica(MINISTERIO)) is None


def test_u_del_forjado_en_las_tres_condiciones(C, tmp_path):
    sol = _forjado(C, tmp_path)
    c = C.contrastar(sol, _termica({**MINISTERIO, "Lana mineral MW32": 0.032}))
    r = math.fsum((0.05 / 2.3, 0.015 / 0.032, R_270))
    esperadas = {"exterior, flujo descendente": 1 / (0.21 + r),
                 "no habitable, flujo ascendente": 1 / (0.20 + r),
                 "no habitable, flujo descendente": 1 / (0.34 + r)}
    for condicion, u in esperadas.items():
        assert c["u_forjado"][condicion]["calculada"] == pytest.approx(u, abs=1e-9)
    assert c["u_forjado"]["exterior, flujo descendente"]["declarada"] == 0.92
    assert [f["via"] for f in c["capas"]] == ["tabla", "tabla", "interpolación"]
    assert any("interpolado" in a for a in c["avisos"])


def test_sin_equivalente_se_usa_la_conductividad_del_catalogo_y_se_avisa(C, tmp_path):
    c = C.contrastar(_forjado(C, tmp_path), _termica(MINISTERIO))
    assert c["capas"][1]["ministerio"] is None
    assert any("conductividad del catálogo" in a and "Lana mineral" in a for a in c["avisos"])
    assert c["u_forjado"]


def test_sin_datos_termicos_la_u_no_se_calcula(C, tmp_path):
    c = C.contrastar(_forjado(C, tmp_path, "FJ0230HP1T0E"), _termica(MINISTERIO))
    assert c["u_forjado"] == {}
    assert any("no calculable" in a for a in c["avisos"])


def test_la_tipologia_de_forjado_lleva_los_nombres_del_ministerio(C, tmp_path):
    tipo, faltan = C.tipo_de_forjado(_forjado(C, tmp_path), _termica(MINISTERIO), "Cerámico 27")
    assert tipo["name"] == "Cerámico 27" and tipo["slab_kind"] == "forjado"
    assert tipo["layers"] == [[0.05, "Hormigón armado 2300 < d < 2500"],
                              [0.015, "Lana mineral. Impacto 0,032 W/mK"],
                              [0.27, "FU Entrevigado cerámico -Canto 270 mm (interpolado)"]]
    assert tipo["thickness"] == pytest.approx(0.335)
    assert tipo["material"] == "FU Entrevigado cerámico -Canto 270 mm (interpolado)"
    assert tipo["orden_capas"] == "superior-inferior"
    cat = tipo["catalogo"]
    assert cat["codigo"] == "FJ0127CE1T0E" and cat["canto_mm"] == 270
    assert cat["U_declarada"]["no habitable, flujo ascendente"] == 0.93
    assert faltan["Lana mineral. Impacto 0,032 W/mK"]["conductividad"] == 0.032
    assert faltan["Lana mineral. Impacto 0,032 W/mK"]["grupo"] == "Añadidos (catálogo IVE)"
    assert "interpolado" in faltan["FU Entrevigado cerámico -Canto 270 mm (interpolado)"]
    with pytest.raises(ValueError):
        C.tipo_de_muro(_forjado(C, tmp_path))


def test_complementar_con_calener_no_toca_el_catalogo_principal(C, tmp_path):
    B = _B(C)
    principal = tmp_path / "BDCatalogo.bdc"
    principal.write_bytes((
        '"Hormigón convencional d 2400" = MATERIAL\n  TYPE = PROPERTIES\n'
        '  CONDUCTIVITY = 2.0\n  DENSITY = 2400\n  ..\n').encode("latin-1"))
    otra = tmp_path / "LibreriaMatCALENERGT.bdc"
    otra.write_bytes((
        '"Hormigón convencional  d 2400" = MATERIAL\n  TYPE = PROPERTIES\n'
        '  CONDUCTIVITY = 9.9\n  ..\n'
        '"Lana mineral MW32" = MATERIAL\n  TYPE = PROPERTIES\n  CONDUCTIVITY = 0.032\n'
        '  DENSITY = 50\n  ..\n').encode("latin-1"))
    bib = B.importar(principal)
    bib, nuevos = B.complementar(bib, otra)
    assert nuevos == ["Lana mineral MW32"]
    assert bib["materiales"]["Hormigón convencional d 2400"]["conductividad"] == 2.0
    lana = bib["materiales"]["Lana mineral MW32"]
    assert lana["complemento"] == "LibreriaMatCALENERGT.bdc" and lana["conductividad"] == 0.032
    assert bib["complementos"][-1]["materiales"] == 1
    bib, nuevos = B.complementar(bib, otra)          # repetir no duplica
    assert nuevos == [] and len(bib["complementos"]) == 1


def test_bibliotecahe_complementar(C, plugin, tmp_path):  # noqa: F811
    B = _B(C)
    s = Session(plugin)
    ctx = _cmd_ctx(s)
    orden = plugin.commands["BIBLIOTECAHE"]
    B.guardar(_termica(MINISTERIO))
    otra = tmp_path / "calener.bdc"
    otra.write_bytes(b'"Lana mineral MW32" = MATERIAL\n  TYPE = PROPERTIES\n'
                     b'  CONDUCTIVITY = 0.032\n  ..\n')
    assert orden(ctx, "complementar", str(otra)) == ["Lana mineral MW32"]
    assert "Lana mineral MW32" in B.cargar()["materiales"]
    assert orden(ctx) is not None and any("Complemento: calener.bdc" in x for x in s.out)
    assert orden(ctx, "complementar") is None and "indique el fichero" in s.out[-1]


def test_catalogoec_forjados_al_dibujo_y_a_la_biblioteca(C, plugin, tmp_path):  # noqa: F811
    B = _B(C)
    T = import_module(C.__name__.rsplit(".", 1)[0] + ".tipologias")
    B.guardar(_termica(MINISTERIO))
    s = Session(plugin)
    ctx = _cmd_ctx(s)
    orden = plugin.commands["CATALOGOEC"]
    orden(ctx, "importar", str(_escribir(tmp_path / "fj.ifc", CABECERA + FORJADO + PIE)))
    pa = import_module(plugin.commands["PARAMETROSARQ"].__module__)
    antes = pa.load_defaults(s.document)["slab_types"]
    tipos = orden(ctx, "forjados")
    assert [t["name"] for t in tipos] == ["FJ0127CE1T0E", "FJ0230HP1T0E"]
    assert [t["name"] for t in pa.load_defaults(s.document)["slab_types"]][-2:] == [
        "FJ0127CE1T0E", "FJ0230HP1T0E"]
    # materiales que faltaban, a la biblioteca térmica; el picón no tiene datos
    materiales = B.cargar()["materiales"]
    assert "FU Entrevigado cerámico -Canto 270 mm (interpolado)" in materiales
    assert "Lana mineral. Impacto 0,032 W/mK" in materiales
    assert any("Sin datos térmicos" in x and "picón" in x for x in s.out)
    s.history.undo()                                  # una sola acción
    assert pa.load_defaults(s.document)["slab_types"] == antes
    # a la biblioteca de tipologías del usuario; repetir sustituye
    orden(ctx, "forjados", "biblioteca")
    orden(ctx, "forjados", "biblioteca")
    assert any("0 forjados añadidos y 2 sustituidos" in x for x in s.out)
    assert [t["name"] for t in T.leer_biblioteca()["forjado"]] == ["FJ0127CE1T0E", "FJ0230HP1T0E"]
    assert orden(ctx, "forjados", "otra") is None and "use «CATALOGOEC forjados" in s.out[-1]
    vista = orden(ctx, "ver", "FJ0127CE1T0E")
    assert vista["contraste"]["u_forjado"]
    assert any("(interpolación:" in x for x in s.out)


@pytest.mark.skipif(not (os.environ.get("ARQ_CEC_PRUEBA") and os.environ.get("ARQ_BDC_PRUEBA")),
                    reason="sin IFC del IVE ni BDCatalogo reales")
def test_forjados_reales_reproducen_la_u_declarada(C):
    termica = _B(C).importar(Path(os.environ["ARQ_BDC_PRUEBA"]))
    bib = C.importar(os.environ["ARQ_CEC_PRUEBA"])
    forjados = [s for s in bib["soluciones"].values() if s["familia"] == "FJ"]
    assert forjados
    cuadran = 0
    for sol in forjados:
        for u in C.contrastar(sol, termica)["u_forjado"].values():
            cuadran += abs(u["calculada"] - u["declarada"]) <= 0.0051
    assert cuadran >= len(forjados)
