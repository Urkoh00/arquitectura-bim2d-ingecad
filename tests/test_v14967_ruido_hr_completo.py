# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: DB-HR completo por la opción simplificada (v1.49.67): forjados (tabla 3.3), cubiertas, suelos al exterior, patios y trasdosado por una cara.
from copy import deepcopy

from arquitectura_ingecad import acustica as AC
from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import slabs, wall_tools
from arquitectura_ingecad import cumplimiento as C
from arquitectura_ingecad import datos_cte as D
from arquitectura_ingecad import normativa_fuentes as NF
from arquitectura_ingecad import parameters_arq as PA
from arquitectura_ingecad import ruido_hr as R
from arquitectura_ingecad import unidades_tools as U
from arquitectura_ingecad.exchange import read_model
from arquitectura_ingecad.geom import bands, spaces
from tests.escenario_auditoria4 import Sesion
from tests.test_v14965_ruido_hr import TIPOS_HUECO, TIPOS_MURO

TODAS = {"1H", "2H"}


# --- Tabla 3.3 ------------------------------------------------------------------------

def test_tabla_3_3_forjado_con_tabiqueria_de_fabrica_y_entrevigado():
    # 300/52 con tabiquería de fábrica: ΔLw 18, y 4 dB más si el entrevigado es de poliestireno (nota 4)
    assert R.separacion_horizontal(320, 53, 8, 5, 22, {"fabrica"}, TODAS, True)[0] == "CUMPLE"
    estado, texto = R.separacion_horizontal(320, 53, 8, 5, 20, {"fabrica"}, TODAS, True)
    assert estado == "INCUMPLE" and "ΔLw 22 dB" in texto
    assert R.separacion_horizontal(320, 53, 8, 5, 20, {"fabrica"}, TODAS, True, eps=False)[0] == "CUMPLE"
    # sin recinto protegido debajo no se pide ΔLw
    assert R.separacion_horizontal(320, 53, 8, 5, 0, {"fabrica"}, TODAS, False)[0] == "CUMPLE"
    # por debajo de 300 kg/m² la tabiquería de fábrica con apoyo directo es inadecuada
    estado, texto = R.separacion_horizontal(260, 50, 20, 20, 30, {"fabrica"}, TODAS, True)
    assert estado == "INCUMPLE" and "no vale" in texto


def test_tabla_3_3_bandas_y_entramado_con_condicion_de_fachada():
    assert R.separacion_horizontal(180, 44, 3, 15, 26, {"fabrica_bandas"}, TODAS, True)[0] == "CUMPLE"
    assert R.separacion_horizontal(180, 44, 3, 14, 26, {"fabrica_bandas"}, TODAS, True)[0] == "INCUMPLE"
    # 250/49 con entramado: 2H vale con ΔRA 2 y 0; 1H pide 9 y 0, 2 y 5 o 0 y 9
    assert R.separacion_horizontal(250, 49, 2, 0, 21, {"entramado"}, {"2H"}, True)[0] == "CUMPLE"
    assert R.separacion_horizontal(250, 49, 2, 0, 21, {"entramado"}, {"1H"}, True)[0] == "INCUMPLE"
    assert R.separacion_horizontal(250, 49, 2, 0, 21, {"entramado"}, TODAS, True)[0] == "INCUMPLE"
    # un forjado mejor toma la fila que más le favorece
    assert R.separacion_horizontal(520, 61, 0, 0, 10, {"fabrica_bandas"}, TODAS, True)[0] == "CUMPLE"


def test_trasdosado_por_una_cara_pide_4_dba_mas():
    assert R.separacion_vertical("fabrica", 180, 45, 13, {"fabrica"})[0] == "CUMPLE"
    estado, texto = R.separacion_vertical("fabrica", 180, 45, 13, {"fabrica"}, una_cara=True)
    assert estado == "INCUMPLE" and "por una cara" in texto
    assert R.separacion_vertical("fabrica", 180, 45, 17, {"fabrica"}, una_cara=True)[0] == "CUMPLE"


def test_tablas_nuevas_registradas():
    codigos = {t.codigo for t in NF.TABLAS if t.documento == "DB-HR"}
    assert {"ruido_hr:TIPO_HORIZONTAL", "ruido_hr:EPS", "ruido_hr:PATIO", "ruido_hr:UNA_CARA"} <= codigos


def test_nuevos_datos_acusticos():
    assert AC.normalizar("muro", {"condicion_fachada": "1H", "trasdosado_una_cara": "una"}) == {
        "condicion_fachada": "1H", "trasdosado_una_cara": "una"}
    assert AC.normalizar("forjado", {"entrevigado_eps": "no", "RA_tr_dBA": 50}) == {"entrevigado_eps": "no",
                                                                                    "RA_tr_dBA": 50.0}
    p = AC.prestaciones({"name": "F", "acustica": {"entrevigado_eps": "no"}}, None, "forjados")
    assert p["entrevigado_eps"] is False and p["RA_tr_dBA"] is None
    assert AC.prestaciones({"name": "C", "acustica": {"RA_tr_huecos_dBA": 33}}, None, "cubiertas")["RA_tr_huecos_dBA"] == 33


# --- Edificio de dos plantas --------------------------------------------------------------

TIPO_FORJADO = {"name": "Forjado HR", "slab_kind": "forjado", "thickness": 0.3,
                "acustica": {"masa_kg_m2": 320.0, "RA_dBA": 54.0, "mejora_RA_suelo_dBA": 8.0, "mejora_RA_techo_dBA": 5.0,
                             "mejora_Lw_dB": 22.0}}
TIPO_CUBIERTA = {"name": "Cubierta HR", "slab_kind": "cubierta", "thickness": 0.3, "acustica": {"RA_tr_dBA": 50.0}}


def _planta(s, z, letras, ventanas=True, garaje=False):
    from tests.escenario_v14928 import nombre_de_planta

    planta = nombre_de_planta(z)

    def muro(a, b, tipo, categoria, espesor=0.25):
        return s.muro(a, b, espesor, base=z, reference="eje", wall_category=categoria, type_name=tipo, level=planta)

    def hueco(m, x, ancho, antepecho, alto, clase, nombre):
        s.aplicar(A.create_opening(m, x, ancho, antepecho, alto, kind=clase, type_name=nombre), kind="opening")
    sur = muro((0, 0), (12, 0), "Fachada", "fachada")
    muro((12, 0), (12, 6), "Fachada", "fachada")
    norte = muro((12, 6), (0, 6), "Fachada", "fachada")
    muro((0, 6), (0, 0), "Medianera", "medianera")
    muro((6, 0), (6, 6), "Separación", "particion")
    for a, b in (((0, 3), (6, 3)), ((6, 3), (12, 3))):
        hueco(muro(a, b, "Tabique", "particion", 0.1), 2, 0.8, 0, 2.0, "door", "Puerta")
    if ventanas:
        for m, x in ((sur, 1.5), (sur, 8), (norte, 2), (norte, 8)):
            hueco(m, x, 1.2, 0.9, 1.2, "window", "Ventana")
    muros, pilares, _h, _a = read_model(s.d.doc)
    red = bands.solve_records(muros, pilares)
    recintos = {}
    for letra, x in zip(letras, (2, 9)):
        for nombre, y in ((("Garaje", 1.5), ("Garaje", 4.5)) if garaje else (("Salón", 1.5), ("Dormitorio", 4.5))):
            sala, motivo = spaces.space_at(spaces.network_at(red, z), (x, y))
            assert sala, motivo
            orden, _ = wall_tools.create_space((x, y), sala, name=nombre, number=1, height=2.5, base=z, level=planta)
            recintos[letra, y] = s.aplicar(orden, kind="space")
    if garaje:
        U.asignar(s.ctx, list(recintos.values()), "comun", "Garaje")
        return recintos
    for letra in letras:
        U.asignar(s.ctx, [recintos[letra, 1.5], recintos[letra, 4.5]], "vivienda", letra)
    return recintos


def _losa(s, top, tipo_id, clase="forjado", planta="Planta 1"):
    contorno = [(-0.125, -0.125), (12.125, -0.125), (12.125, 6.125), (-0.125, 6.125)]
    entidad = s.aplicar(slabs.create(contorno, thickness=0.3, top=top, slab_kind=clase, level=planta), kind="slab")
    registro = slabs.read(entidad)
    registro["tipologia"] = tipo_id
    slabs.EditSlab(entidad, registro).do(s.d)
    return entidad


def _edificio(s, forjado=TIPO_FORJADO, cubierta=TIPO_CUBIERTA, ruido=None, garaje=False):
    valores = deepcopy(PA.load_defaults(s.d))
    valores["wall_types"] = deepcopy(TIPOS_MURO)
    valores["opening_types"] = deepcopy(TIPOS_HUECO)
    valores["slab_types"] = [dict(deepcopy(forjado), id="f1"), dict(deepcopy(cubierta), id="c1")]
    valores["usos"].update(tipo_edificio_cee="BloqueDeViviendaCompleto", uso_dbsi="Residencial Vivienda")
    datos = D.config(valores["general"])
    datos["ruido"].update(ruido or {"origen_ld": "mapa", "ld": 62.0, "aeronaves": "no"})
    valores["general"]["datos_cte"] = D.validar(datos)
    PA.guardar_parametros(s.ctx, valores)
    from tests.escenario_v14928 import niveles

    niveles(s, 2)                                   # planta baja y planta 1: cada elemento, en la suya
    _planta(s, 0.0, "AB", garaje=garaje)
    _losa(s, 3.0, "f1")
    _planta(s, 3.0, "CD")
    _losa(s, 6.0, "c1", "cubierta")


def _filas(s):
    return {f["clave"]: f for f in C.evaluar(s.d)}


def test_forjado_entre_viviendas_y_cubierta_plana():
    with Sesion() as s:
        _edificio(s)
        filas = _filas(s)
    horizontal = filas["hr_separacion_horizontal"]
    assert horizontal["estado"] == "CUMPLE", horizontal
    texto = horizontal["detalle"][0]["texto"]
    assert "C sobre A" in texto and "D sobre B" in texto and "ΔLw ≥ 22 dB" in texto
    assert "se supone de poliestireno" in texto
    techos = filas["hr_cubiertas_suelos"]
    assert techos["estado"] == "CUMPLE", techos
    assert {d["texto"].split(" (")[0] for d in techos["detalle"]} == {"Salón", "Dormitorio"}
    assert len(techos["detalle"]) == 4 and all("cubierta plana" in d["texto"] for d in techos["detalle"])


def test_forjado_insuficiente_y_datos_que_faltan():
    flojo = deepcopy(TIPO_FORJADO)
    flojo["acustica"]["mejora_Lw_dB"] = 18.0              # con poliestireno supuesto la tabla pide 22
    with Sesion() as s:
        _edificio(s, forjado=flojo)
        assert _filas(s)["hr_separacion_horizontal"]["estado"] == "INCUMPLE"
    sin = deepcopy(TIPO_FORJADO)
    sin["acustica"].pop("masa_kg_m2")
    sin_tr = deepcopy(TIPO_CUBIERTA)
    sin_tr["acustica"] = {}
    with Sesion() as s:
        _edificio(s, forjado=sin, cubierta=sin_tr)
        filas = _filas(s)
    assert filas["hr_separacion_horizontal"]["estado"] == "PENDIENTE"
    assert "masa y el RA del forjado" in filas["hr_separacion_horizontal"]["detalle"][0]["texto"]
    assert filas["hr_cubiertas_suelos"]["estado"] == "PENDIENTE"


def test_la_fila_hr_solo_queda_para_las_instalaciones():
    with Sesion() as s:
        _edificio(s)
        resto = _filas(s)["hr"]
    assert resto["estado"] == "NO COMPROBADO"
    falta = resto["alcance"].split("; no ")[1]
    assert "cubiertas" not in falta and "horizontales" not in falta
    assert "vibraciones de las instalaciones" in falta and "reverberación" not in falta


def _base(s, tipos_cubierta=()):
    valores = deepcopy(PA.load_defaults(s.d))
    valores["wall_types"] = deepcopy(TIPOS_MURO)
    valores["opening_types"] = deepcopy(TIPOS_HUECO)
    valores["roof_types"] = deepcopy(list(tipos_cubierta))
    valores["usos"].update(tipo_edificio_cee="BloqueDeViviendaCompleto", uso_dbsi="Residencial Vivienda")
    datos = D.config(valores["general"])
    datos["ruido"].update(origen_ld="mapa", ld=62.0, aeronaves="no")
    valores["general"]["datos_cte"] = D.validar(datos)
    PA.guardar_parametros(s.ctx, valores)


def test_cubierta_inclinada_con_ventana_de_tejado():
    from arquitectura_ingecad import cubiertas_cad as CAD
    from arquitectura_ingecad import levels as L
    from tests.test_v14938_tejado import VENTANA, _con, _modelo_cubierta

    with Sesion() as s:
        _base(s, [{"id": "c2", "name": "Teja HR", "thickness": 0.25, "acustica": {"RA_tr_dBA": 48.0, "RA_tr_huecos_dBA": 30.0}}])
        _planta(s, 0.0, "AB")
        modelo, girar = _modelo_cubierta(nivel=L.load(s.d)["active"])
        modelo["tipologia"] = "c2"
        s.aplicar(CAD.crear(_con(modelo, girar, VENTANA)), kind="roof")
        techos = _filas(s)["hr_cubiertas_suelos"]
    assert techos["estado"] == "CUMPLE", techos
    textos = [d["texto"] for d in techos["detalle"]]
    assert len(textos) == 4 and all("cubierta Teja HR" in t for t in textos)
    con_ventana = [t for t in textos if "huecos RA,tr 30" in t]
    assert len(con_ventana) == 1 and con_ventana[0].startswith("Salón (B")
    assert sum("sin huecos: parte ciega RA,tr 48" in t for t in textos) == 3


def test_ventana_de_tejado_sin_ra_tr_queda_pendiente():
    from arquitectura_ingecad import cubiertas_cad as CAD
    from arquitectura_ingecad import levels as L
    from tests.test_v14938_tejado import VENTANA, _con, _modelo_cubierta

    with Sesion() as s:
        _base(s, [{"id": "c2", "name": "Teja HR", "thickness": 0.25, "acustica": {"RA_tr_dBA": 48.0}}])
        _planta(s, 0.0, "AB")
        modelo, girar = _modelo_cubierta(nivel=L.load(s.d)["active"])
        modelo["tipologia"] = "c2"
        s.aplicar(CAD.crear(_con(modelo, girar, VENTANA)), kind="roof")
        techos = _filas(s)["hr_cubiertas_suelos"]
    assert techos["estado"] == "PENDIENTE"
    assert any("ventanas de cubierta" in d["texto"] for d in techos["detalle"])


def test_fachada_a_patio_resta_10_dba_al_ld():
    with Sesion() as s:
        _base(s)
        recintos = _planta(s, 0.0, "AB")
        for a, b in (((0, 6), (0, 9)), ((0, 9), (12, 9)), ((12, 9), (12, 6))):
            s.muro(a, b, 0.25, base=0.0, reference="eje", wall_category="medianera", type_name="Medianera")
        muros, pilares, _h, _a = read_model(s.d.doc)
        sala, motivo = spaces.space_at(spaces.network_at(bands.solve_records(muros, pilares), 0.0), (6, 7.5))
        assert sala, motivo
        orden, _ = wall_tools.create_space((6, 7.5), sala, name="Patio", number=1, height=2.5,
                                           enclosure="exterior_descubierto")
        s.aplicar(orden, kind="space")
        assert recintos
        fachadas = _filas(s)["hr_fachadas"]
    textos = {d["texto"].split(":")[0]: d["texto"] for d in fachadas["detalle"]}
    dormitorio_a = next(t for t in textos.values() if t.startswith("Dormitorio (A"))
    dormitorio_b = next(t for t in textos.values() if t.startswith("Dormitorio (B"))
    assert "a patio: Ld 52 dBA" in dormitorio_a and "≥ 30 dBA" in dormitorio_a
    assert "a patio" not in dormitorio_b and "≥ 32 dBA" in dormitorio_b     # también da a la calle por el este


# --- Recintos de instalaciones, de actividad y garajes (valores entre paréntesis) ----------------

def test_tabla_3_2_entre_parentesis():
    # 180/45 con tabiquería de fábrica no vale junto a un recinto de actividad; con entramado, 12 dBA (nota 11)
    assert R.separacion_vertical("fabrica", 180, 45, 20, {"fabrica"}, actividad=True)[0] == "INCUMPLE"
    estado, texto = R.separacion_vertical("fabrica", 180, 45, 12, {"entramado"}, {"11": True}, actividad=True)
    assert estado == "CUMPLE" and texto.startswith("con recinto de instalaciones")
    assert R.separacion_vertical("fabrica", 300, 52, 9, {"fabrica"}, actividad=True)[0] == "CUMPLE"
    assert R.separacion_vertical("fabrica", 300, 52, 8, {"fabrica"}, actividad=True)[0] == "INCUMPLE"
    assert R.separacion_vertical("entramado", 60, 68, None, {"entramado"}, {"10": True}, actividad=True)[0] == "CUMPLE"
    assert R.separacion_vertical("fabrica_bandas", 200, 61, None, {"fabrica"}, actividad=True)[0] == "REVISAR"


def test_tabla_3_3_entre_parentesis_y_garajes():
    # 500/60 con fábrica: solo entre paréntesis, ΔLw 17 y ΔRA 4/7 o 5/5
    assert R.separacion_horizontal(520, 61, 5, 5, 17, {"fabrica"}, TODAS, True, actividad="actividad")[0] == "CUMPLE"
    assert R.separacion_horizontal(450, 58, 20, 20, 30, {"fabrica"}, TODAS, True, actividad="actividad")[0] == "INCUMPLE"
    # 300/52 con entramado y fachada 2H: la pareja 10/0 solo vale para garajes (nota 7)
    assert R.separacion_horizontal(310, 53, 10, 0, 0, {"entramado"}, {"2H"}, False, actividad="garaje")[0] == "CUMPLE"
    assert R.separacion_horizontal(310, 53, 4, 0, 0, {"entramado"}, {"2H"}, False, actividad="garaje")[0] == "INCUMPLE"
    assert R.separacion_horizontal(310, 53, 5, 0, 0, {"entramado"}, {"2H"}, False, actividad="actividad")[0] == "CUMPLE"
    texto = R.separacion_horizontal(310, 53, 10, 0, 0, {"entramado"}, {"2H"}, False, actividad="garaje")[1]
    assert texto.startswith("con garaje")


def test_garaje_bajo_viviendas_usa_los_valores_entre_parentesis():
    with Sesion() as s:
        _edificio(s, garaje=True)
        filas = _filas(s)
    horizontal = filas["hr_separacion_horizontal"]
    textos = [d["texto"] for d in horizontal["detalle"]]
    assert len(textos) == 1 and "con garaje (valores entre paréntesis)" in textos[0], textos
    # con tabiquería de fábrica con apoyo directo, solo un forjado de 500 kg/m² vale junto a un garaje
    assert horizontal["estado"] == "INCUMPLE" and "no vale" in textos[0]
    assert "sin ΔLw" not in textos[0] and "ΔLw" in textos[0]


# --- Tiempo de reverberación ---------------------------------------------------------------

def test_techo_absorbente_por_el_metodo_simplificado():
    assert abs(R.techo_absorbente("aula", 3.0, 50.0) - 3.0 * (0.23 - 0.12 / 50 ** 0.5)) < 1e-12
    assert abs(R.techo_absorbente("aula_butacas", 3.0, 50.0) - (3.0 * (0.32 - 0.12 / 50 ** 0.5) - 0.26)) < 1e-12
    assert abs(R.techo_absorbente("restaurante", 3.0, 100.0) - 3.0 * (0.18 - 0.012)) < 1e-12


def test_aula_y_pasillo_de_un_colegio():
    with Sesion() as s:
        valores = deepcopy(PA.load_defaults(s.d))
        valores["usos"].update(tipo_edificio_cee="EdificioUsoTerciario", uso_dbsi="Docente", uso_dbhe="otros usos",
                               carga_dbhe="media", horario_dbhe="12")
        PA.guardar_parametros(s.ctx, valores)
        for a, b in (((0, 0), (10, 0)), ((10, 0), (10, 9)), ((10, 9), (0, 9)), ((0, 9), (0, 0))):
            s.muro(a, b, 0.25, base=0.0, reference="eje", wall_category="fachada")
        tabique = s.muro((0, 7), (10, 7), 0.1, base=0.0, reference="eje", wall_category="particion")
        s.aplicar(A.create_opening(tabique, 4, 0.9, 0, 2.1, kind="door"), kind="opening")
        muros, pilares, _h, _a = read_model(s.d.doc)
        red = spaces.network_at(bands.solve_records(muros, pilares), 0.0)
        for punto, nombre, clase in (((5, 3), "Aula 1", "Protegido (Aula)"), ((5, 8), "Pasillo", "Habitable (Zona común)")):
            sala, motivo = spaces.space_at(red, punto)
            assert sala, motivo
            orden, _ = wall_tools.create_space(punto, sala, name=nombre, number=1, height=3.0, cte={"HR": clase})
            s.aplicar(orden, kind="space")
        fila = _filas(s)["hr_reverberacion"]
    assert fila["estado"] == "REVISAR"
    textos = {d["texto"].split(" (")[0]: d["texto"] for d in fila["detalle"]}
    assert "sin butacas: techo con αm ≥" in textos["Aula 1"] and "con butacas tapizadas" in textos["Aula 1"]
    assert "absorción A ≥" in textos["Pasillo"]
