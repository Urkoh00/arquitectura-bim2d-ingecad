# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: DB-HR por la opción simplificada (v1.49.65): tablas, datos acústicos de las tipologías y filas del panel.
from copy import deepcopy

import pytest

from arquitectura_ingecad import acustica as AC
from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import cumplimiento as C
from arquitectura_ingecad import datos_cte as D
from arquitectura_ingecad import expediente as E
from arquitectura_ingecad import normativa_fuentes as NF
from arquitectura_ingecad import parameters_arq as PA
from arquitectura_ingecad import ruido_hr as R
from arquitectura_ingecad import tipologias as T
from arquitectura_ingecad import tipologias_tools as TT
from arquitectura_ingecad import unidades_tools as U
from tests.escenario_auditoria4 import Sesion


# --- Tablas -------------------------------------------------------------------------

@pytest.mark.parametrize("ld, columna, esperado", [
    (58, "residencial_dormitorio", 30), (60, "residencial_dormitorio", 30), (62, "residencial_dormitorio", 32),
    (65, "residencial_dormitorio", 32), (65.1, "residencial_dormitorio", 37), (76, "residencial_dormitorio", 47),
    (62, "residencial_estancia", 30), (72, "residencial_estancia", 37), (62, "otros_estancia", 32),
    (62, "otros_aula", 30)])
def test_tabla_2_1_por_tramo_de_ld_y_recinto(ld, columna, esperado):
    assert R.exigencia_fachada(ld, False, columna) == esperado


def test_aeronaves_suman_4_dba_y_existen_en_la_tabla_3_4():
    assert R.exigencia_fachada(62, True, "residencial_dormitorio") == 36
    for columna in R.D2M.values():
        for valor in columna:
            assert valor in R.FACHADAS and valor + R.AERONAVES in R.FACHADAS


@pytest.mark.parametrize("sistema, masa, ra, estado", [
    ("fabrica", 72, 36, "CUMPLE"), ("fabrica", 69, 40, "INCUMPLE"), ("fabrica_bandas", 65, 33, "CUMPLE"),
    ("entramado", 30, 42, "INCUMPLE"), ("entramado", 25, 43, "CUMPLE")])
def test_tabla_3_1_tabiqueria(sistema, masa, ra, estado):
    assert R.tabiqueria(sistema, masa, ra)[0] == estado


def test_tabla_3_2_tipo_1_con_trasdosado():
    assert R.separacion_vertical("fabrica", 180, 45, 13, {"fabrica"})[0] == "CUMPLE"
    estado, texto = R.separacion_vertical("fabrica", 180, 45, 12, {"fabrica"})
    assert estado == "INCUMPLE" and "13 dBA" in texto
    # 9 dBA con entramado vale con la nota (11): sin saberla, a revisar; sabiendo que se cumple, cumple
    assert R.separacion_vertical("fabrica", 180, 45, 9, {"entramado"})[0] == "REVISAR"
    assert R.separacion_vertical("fabrica", 180, 45, 9, {"entramado"}, {"11": True})[0] == "CUMPLE"
    assert R.separacion_vertical("fabrica", 180, 45, 9, {"entramado"}, {"11": False})[0] == "INCUMPLE"
    # de dos opciones de la casilla, la que no tiene nota decide sin condiciones
    assert R.separacion_vertical("fabrica", 350, 55, 8, {"fabrica"})[0] == "CUMPLE"
    # una hoja ligera con tabiquería de fábrica es inadecuada
    assert R.separacion_vertical("fabrica", 67, 33, 20, {"fabrica"})[0] == "INCUMPLE"
    # sin trasdosado solo vale la fila de 300 kg/m² y 55 dBA, con bandas en los encuentros (nota 7)
    estado, texto = R.separacion_vertical("fabrica", 300, 55, None, {"fabrica"})
    assert estado == "REVISAR" and "nota (7)" in texto
    # con las dos tabiquerías decide la peor
    assert R.separacion_vertical("fabrica", 180, 45, 9, {"fabrica", "entramado"}, {"11": True})[0] == "INCUMPLE"


def test_tabla_3_2_tipos_2_y_3():
    assert R.separacion_vertical("fabrica_bandas", 140, 54, None, {"fabrica"})[0] == "REVISAR"
    assert R.separacion_vertical("fabrica_bandas", 120, 54, None, {"fabrica"})[0] == "INCUMPLE"
    assert R.separacion_vertical("entramado", 44, 58, None, {"entramado"}, {"12": True})[0] == "CUMPLE"
    assert R.separacion_vertical("entramado", 44, 57, None, {"entramado"})[0] == "INCUMPLE"


def test_tabla_3_4_fachadas():
    assert R.fachada(32, 45, 20, 29)[0] == "CUMPLE"
    assert R.fachada(32, 45, 20, 28)[0] == "INCUMPLE"
    estado, texto = R.fachada(32, 42, 20, 30)                 # parte ciega de 42: se toma la fila de 40
    assert estado == "CUMPLE" and "≥ 40" in texto and "≥ 30" in texto
    assert R.fachada(32, 33, 20, 40)[0] == "INCUMPLE"          # parte ciega por debajo de 35
    assert R.fachada(32, 35, 0, None)[0] == "CUMPLE"           # sin huecos, la parte ciega del 100 %
    assert R.fachada(32, 34, 0, None)[0] == "INCUMPLE"
    assert "≥ 35" in R.fachada(32, 45, 85, 35)[1]               # de 81 a 100 %, una sola cifra
    assert R.fachada(30, 35, 15.0, 26)[0] == "CUMPLE"          # hasta el 15 % incluido
    assert R.fachada(30, 35, 15.2, 26)[0] == "INCUMPLE"        # por encima, la columna siguiente: 29


def test_medianeria_y_puertas():
    assert R.medianeria(45)[0] == "CUMPLE" and R.medianeria(44)[0] == "INCUMPLE"
    assert R.puerta_exigida("Protegido (Estancia)", "Habitable", "residencial") == 30
    assert R.puerta_exigida("Habitable", "Habitable (Zona común)", "residencial") == 20
    assert R.puerta_exigida("Habitable", "De instalaciones", "otros") == 30
    assert R.puerta_exigida("Habitable", "Habitable", "otros") is None


def test_tablas_registradas_y_sin_cifras_de_las_notas():
    codigos = {t.codigo for t in NF.TABLAS if t.documento == "DB-HR"}
    assert {"ruido_hr:D2M", "ruido_hr:TABIQUERIA", "ruido_hr:TIPO1", "ruido_hr:FACHADAS", "ruido_hr:MEDIANERIA",
            "ruido_hr:PUERTAS"} <= codigos
    # las notas van como texto: no entran en el cotejo de cifras
    assert NF.numeros(R.TIPO1) == {67, 33, 16, 120, 38, 14, 150, 41, 13, 180, 45, 9, 200, 46, 11, 10, 250, 51, 6, 4,
                                   300, 52, 3, 8, 55, 350, 5, 0, 400, 57, 2}


# --- Datos acústicos de las tipologías ------------------------------------------------

def test_normalizar_datos_acusticos():
    assert AC.normalizar("muro", {"sistema": "fabrica", "masa_kg_m2": 180, "RA_dBA": 45, "mejora_RA_dBA": None,
                                  "referencia": "  CEC  "}) == {"sistema": "fabrica", "masa_kg_m2": 180.0,
                                                                "RA_dBA": 45.0, "referencia": "CEC"}
    for malo in ({"sistema": "piedra"}, {"RA_dBA": -1}, {"RA_dBA": True}, {"Lnw_dB": 60}, {"RA_dBA": float("nan")}):
        with pytest.raises(ValueError):
            AC.normalizar("muro", malo, "M")
    with pytest.raises(ValueError):
        AC.normalizar("hueco", {"mejora_RA_dBA": 5}, "V")
    assert AC.normalizar("forjado", {"mejora_Lw_dB": 20}) == {"mejora_Lw_dB": 20.0}


def test_prestaciones_lo_declarado_prevalece_sobre_el_catalogo():
    tipo = {"name": "M", "layers": [[0.2, "Sin densidad"]], "catalogo": {"codigo": "X", "RA_dBA": 40.0,
                                                                         "masa_kg_m2": 150.0},
            "acustica": {"RA_dBA": 46.0, "masa_kg_m2": 190.0, "RA_tr_dBA": 44.0, "sistema": "fabrica",
                         "mejora_RA_dBA": 11.0, "referencia": "ensayo"}}
    p = AC.prestaciones(tipo, None, "muros")
    assert (p["RA_dBA"], p["RA_origen"], p["masa_kg_m2"], p["masa_origen"]) == (46.0, "declarado", 190.0, "declarado")
    assert (p["RA_tr_dBA"], p["sistema_acustico"], p["mejora_RA_dBA"], p["referencia_acustica"]) == (
        44.0, "fabrica", 11.0, "ensayo")
    assert p["masa_catalogo_kg_m2"] == 150.0
    sin = AC.prestaciones({"name": "V"}, None, "huecos")
    assert sin["RA_tr_dBA"] is None and sin["RA_tr_motivo"] == AC.SIN_RA_TR
    forjado = AC.prestaciones({"name": "F", "acustica": {"mejora_Lw_dB": 22.0}}, None, "forjados")
    assert forjado["mejora_Lw_dB"] == 22.0 and forjado["mejora_RA_techo_dBA"] is None
    assert E._prestaciones(tipo, None, "muros") == p


def test_tipologias_conservan_y_editan_los_datos_acusticos():
    muro = T.normalizar("muro", {"name": "Separación", "wall_category": "particion", "layers": [[0.24, "Ladrillo"]],
                                 "acustica": {"sistema": "fabrica", "RA_dBA": 45}})
    assert muro["acustica"] == {"sistema": "fabrica", "RA_dBA": 45.0}
    campos = {c.clave: c for c in TT.campos_familia("muro")}
    claves = set(campos)
    assert not campos["ac_RA_dBA"].visible({"ac_declarar": False}) and campos["ac_RA_dBA"].visible({"ac_declarar": True})
    assert {"ac_declarar", "ac_sistema", "ac_masa_kg_m2", "ac_RA_dBA", "ac_mejora_RA_dBA", "ac_RA_tr_dBA", "ac_referencia"} <= claves
    assert {"ac_RA_dBA", "ac_RA_tr_dBA"} <= {c.clave for c in TT.campos_familia("hueco")}
    planos = TT.planos_de("muro", muro)
    assert planos["ac_declarar"] is True and planos["ac_sistema"] == "fabrica" and planos["ac_RA_dBA"] == 45.0 and planos["ac_RA_tr_dBA"] is None
    planos.update(ac_RA_dBA=None, ac_mejora_RA_dBA=13.0)
    nuevo = TT.tipo_de("muro", planos, muro)
    assert nuevo["acustica"] == {"sistema": "fabrica", "mejora_RA_dBA": 13.0}
    # sin marcar «Declarar datos acústicos» no se tocan
    assert TT.tipo_de("muro", {**planos, "ac_declarar": False, "ac_sistema": ""}, nuevo)["acustica"] == nuevo["acustica"]
    assert "acustica" not in TT.tipo_de("muro", {**TT.planos_de("muro", {"name": "T", "layers": [[0.1, "L"]]}),
                                                 "name": "T", "capas": "0,1 L"})
    assert PA.normalise_type({"name": "Separación", "layers": [[0.24, "Ladrillo"]],
                              "acustica": {"RA_tr_dBA": 50}})["acustica"] == {"RA_tr_dBA": 50.0}
    with pytest.raises(ValueError):
        T.normalizar("hueco", {"name": "V", "type": "window", "acustica": {"sistema": "fabrica"}})


def test_datoscte_ruido():
    general = {"datos_cte": {}}
    assert D.config(general)["ruido"] == {"origen_ld": "", "ld": None, "aeronaves": "", "referencia": ""}
    assert [c.clave for c in D.campos("ruido", general)] == ["origen_ld", "ld", "aeronaves", "referencia"]
    datos = D.config(general)
    datos["ruido"].update(origen_ld="mapa", ld=63.0, aeronaves="no")
    assert D.validar(datos)["ruido"]["ld"] == 63.0
    datos["ruido"]["origen_ld"] = "plano"
    with pytest.raises(ValueError):
        D.validar(datos)
    assert R.ld_de({"origen_ld": "residencial", "ld": None})[0] == 60.0
    assert R.ld_de({"origen_ld": "mapa", "ld": None})[0] is None
    assert D.apartado_de("hr_fachadas") == "ruido"


# --- Modelo -------------------------------------------------------------------------

TIPOS_MURO = [
    {"name": "Fachada", "wall_category": "fachada", "layers": [[0.30, "Ladrillo"]],
     "acustica": {"RA_tr_dBA": 45.0, "masa_kg_m2": 300.0, "RA_dBA": 50.0}},
    {"name": "Medianera", "wall_category": "medianera", "layers": [[0.30, "Ladrillo"]], "acustica": {"RA_dBA": 50.0}},
    {"name": "Separación", "wall_category": "particion", "layers": [[0.24, "Ladrillo"]],
     "acustica": {"sistema": "fabrica", "masa_kg_m2": 180.0, "RA_dBA": 45.0, "mejora_RA_dBA": 13.0}},
    {"name": "Tabique", "wall_category": "particion", "layers": [[0.10, "Ladrillo"]],
     "acustica": {"sistema": "fabrica", "masa_kg_m2": 75.0, "RA_dBA": 36.0}},
]
TIPOS_HUECO = [
    {"name": "Ventana", "type": "window", "values": {}, "acustica": {"RA_tr_dBA": 32.0}},
    {"name": "Puerta", "type": "door", "values": {}, "acustica": {"RA_dBA": 30.0}},
]


def _bloque(s, ruido=None, tipos_muro=TIPOS_MURO):
    valores = deepcopy(PA.load_defaults(s.d))
    valores["wall_types"] = deepcopy(tipos_muro)
    valores["opening_types"] = deepcopy(TIPOS_HUECO)
    valores["usos"].update(tipo_edificio_cee="BloqueDeViviendaCompleto", uso_dbsi="Residencial Vivienda")
    if ruido:
        datos = D.config(valores["general"])
        datos["ruido"].update(ruido)
        valores["general"]["datos_cte"] = D.validar(datos)
    PA.guardar_parametros(s.ctx, valores)

    def muro(a, b, tipo, categoria, espesor=0.25):
        return s.muro(a, b, espesor, base=0.0, reference="eje", wall_category=categoria, type_name=tipo)

    def hueco(m, x, ancho, antepecho, alto, tipo, nombre):
        s.aplicar(A.create_opening(m, x, ancho, antepecho, alto, kind=tipo, type_name=nombre), kind="opening")
    sur = muro((0, 0), (12, 0), "Fachada", "fachada")
    muro((12, 0), (12, 6), "Fachada", "fachada")
    norte = muro((12, 6), (0, 6), "Fachada", "fachada")
    muro((0, 6), (0, 0), "Medianera", "medianera")
    separacion = muro((6, 0), (6, 6), "Separación", "particion")
    for a, b in (((0, 3), (6, 3)), ((6, 3), (12, 3))):
        hueco(muro(a, b, "Tabique", "particion", 0.1), 2, 0.8, 0, 2.0, "door", "Puerta")
    hueco(separacion, 1, 0.8, 0, 2.0, "door", "Puerta")
    hueco(sur, 1.5, 1.5, 0.9, 1.2, "window", "Ventana")
    hueco(sur, 8, 1.5, 0.9, 1.2, "window", "Ventana")
    hueco(norte, 2, 1.2, 0.9, 1.2, "window", "Ventana")
    hueco(norte, 8, 1.2, 0.9, 1.2, "window", "Ventana")
    recintos = {clave: s.recinto(punto, nombre) for clave, nombre, punto in (
        ("salon_a", "Salón", (2, 1.5)), ("dorm_a", "Dormitorio", (2, 4.5)),
        ("salon_b", "Salón", (9, 1.5)), ("dorm_b", "Dormitorio", (9, 4.5)))}
    for letra in "ab":
        U.asignar(s.ctx, [recintos["salon_" + letra], recintos["dorm_" + letra]], "vivienda", letra.upper())
    return recintos


def _filas(s):
    return {f["clave"]: f for f in C.evaluar(s.d)}


def test_bloque_de_dos_viviendas_cumple_por_la_opcion_simplificada():
    with Sesion() as s:
        _bloque(s, {"origen_ld": "mapa", "ld": 62.0, "aeronaves": "no"})
        filas = _filas(s)
    assert filas["hr_tabiqueria"]["estado"] == "CUMPLE", filas["hr_tabiqueria"]
    assert filas["hr_separacion_vertical"]["estado"] == "CUMPLE", filas["hr_separacion_vertical"]
    assert "entre A / B" in filas["hr_separacion_vertical"]["detalle"][0]["texto"]
    assert filas["hr_medianerias"]["estado"] == "CUMPLE"
    assert filas["hr_puertas"]["estado"] == "CUMPLE", filas["hr_puertas"]
    fachadas = filas["hr_fachadas"]
    assert fachadas["estado"] == "CUMPLE", fachadas
    textos = [d["texto"] for d in fachadas["detalle"]]
    assert len(textos) == 4 and sum("D2m,nT,Atr ≥ 32 dBA" in t for t in textos) == 2      # dormitorios
    assert sum("D2m,nT,Atr ≥ 30 dBA" in t for t in textos) == 2                           # salones
    assert all("deducida del uso" in t for t in textos)
    assert sum(t.startswith("Dormitorio (B; Protegido (Dormitorio)") for t in textos) == 1
    assert "62 dBA" in fachadas["alcance"] and filas["hr"]["estado"] == "NO COMPROBADO"


def test_sin_ld_pendiente_y_con_ld_alto_la_fachada_no_basta():
    with Sesion() as s:
        _bloque(s)
        assert _filas(s)["hr_fachadas"]["estado"] == "PENDIENTE"
        valores = deepcopy(PA.load_defaults(s.d))
        valores["general"] = D.aplicar(valores, "ruido", {"origen_ld": "mapa", "ld": 72.0, "aeronaves": "no"})["general"]
        PA.guardar_parametros(s.ctx, valores)
        fachadas = _filas(s)["hr_fachadas"]
    assert fachadas["estado"] == "INCUMPLE"
    malos = [d["texto"] for d in fachadas["detalle"] if d["estado"] == "INCUMPLE"]
    assert len(malos) == 2 and all("Dormitorio" in t and "pide al menos 50 dBA" in t for t in malos)
    assert fachadas["valor"] == "42 dBA"


def test_datos_que_faltan_quedan_pendientes_con_su_motivo():
    tipos = deepcopy(TIPOS_MURO)
    tipos[2]["acustica"].pop("masa_kg_m2")            # con trasdosado hace falta la masa del elemento base
    tipos[3]["acustica"].pop("sistema")
    tipos[1]["acustica"] = {}
    with Sesion() as s:
        _bloque(s, {"origen_ld": "residencial", "aeronaves": "si"}, tipos)
        filas = _filas(s)
    assert filas["hr_tabiqueria"]["estado"] == "PENDIENTE"
    assert "sistema acústico" in filas["hr_tabiqueria"]["detalle"][0]["texto"]
    separacion = filas["hr_separacion_vertical"]
    assert separacion["estado"] == "PENDIENTE"
    assert "masa del elemento base" in separacion["detalle"][0]["texto"] or "masa" in separacion["detalle"][0]["texto"]
    assert filas["hr_medianerias"]["estado"] == "PENDIENTE"
    assert "aeronaves" in filas["hr_fachadas"]["alcance"]
    assert any("≥ 34 dBA" in d["texto"] for d in filas["hr_fachadas"]["detalle"])       # 60 + aeronaves, salones


def test_uso_no_regulado_no_aplica():
    with Sesion() as s:
        valores = deepcopy(PA.load_defaults(s.d))
        valores["usos"].update(tipo_edificio_cee="EdificioUsoTerciario", uso_dbsi="Comercial",
                               uso_dbhe="otros usos", carga_dbhe="media", horario_dbhe="12")
        PA.guardar_parametros(s.ctx, valores)
        filas = _filas(s)
    assert filas["hr_simplificada"]["estado"] == "NO APLICA"


def test_el_expediente_lleva_los_datos_acusticos_de_cada_solucion():
    with Sesion() as s:
        _bloque(s, {"origen_ld": "mapa", "ld": 62.0, "aeronaves": "no"})
        expediente = E.construir(s.d)
    muros = {t["nombre"]: t["prestaciones"] for t in expediente["soluciones"]["muros"]}
    assert muros["Fachada"]["RA_tr_dBA"] == 45.0 and muros["Separación"]["mejora_RA_dBA"] == 13.0
    huecos = {t["nombre"]: t["prestaciones"] for t in expediente["soluciones"]["huecos"]}
    assert huecos["Ventana"]["RA_tr_dBA"] == 32.0
    claves = {c["clave"] for c in expediente["comprobaciones"]}
    assert {"hr_tabiqueria", "hr_separacion_vertical", "hr_puertas", "hr_medianerias", "hr_fachadas"} <= claves
    assert E.validar(expediente) == []


def test_editor_de_tipologia_pliega_los_datos_acusticos(monkeypatch):
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication, QCheckBox, QDialog, QFormLayout, QLineEdit

    QApplication.instance() or QApplication([])
    vistos = {}

    def aceptar(cuadro):
        forma = cuadro.findChild(QFormLayout)
        casilla = cuadro.findChild(QCheckBox)
        vistos["antes"] = forma.isRowVisible(cuadro.findChildren(QLineEdit)[-1])
        casilla.setChecked(True)
        vistos["despues"] = forma.isRowVisible(cuadro.findChildren(QLineEdit)[-1])
        cuadro.findChildren(QLineEdit)[-2].setText("48")          # RA,tr de la parte ciega
        return QDialog.Accepted
    monkeypatch.setattr(QDialog, "exec", aceptar)
    planos = TT.planos_de("muro", {"name": "Fachada", "layers": [[0.3, "Ladrillo"]], "wall_category": "fachada"})
    salida = TT._formulario_tipo(None, "muro", planos)
    assert vistos == {"antes": False, "despues": True}
    assert salida["ac_declarar"] is True and salida["ac_RA_tr_dBA"] == 48.0
    assert TT.tipo_de("muro", salida)["acustica"] == {"RA_tr_dBA": 48.0}
