# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: radón (DB-HS 6): municipio, zona y solución declarada (v1.49.29). Cifras tomadas del PDF oficial.
import pytest

from arquitectura_ingecad import datos_cte as D
from arquitectura_ingecad import radon_hs6 as R
from arquitectura_ingecad import zonas_climaticas as Z
from arquitectura_ingecad.parameters_arq import DEFAULTS, validate_defaults
from arquitectura_ingecad.radon_municipios import MUNICIPIOS

MODELO = {"recintos": [{"registro": {"height": 2.5}, "interior": True}]}


def _general(provincia, municipio, **radon):
    valores = {**DEFAULTS, "general": {**DEFAULTS["general"], "emplazamiento": {
        "provincia": provincia, "municipio": municipio, "altitud": 200, "origen_zona": "manual"}}}
    return D.aplicar(valores, "radon", radon)["general"]


def _fila(provincia, municipio, **radon):
    general = _general(provincia, municipio, **radon)
    fila, = R.filas(MODELO, general, D.config(general)["radon"])
    return fila


# --- la lista del apéndice B ---------------------------------------------------------


def test_lista_completa_por_provincias():
    uno, dos = (sum(len(v[z].split("|")) for v in MUNICIPIOS.values() if v[z]) for z in (0, 1))
    assert (len(MUNICIPIOS), uno, dos) == (49, 2403, 1646)
    assert set(MUNICIPIOS) <= set(Z.provincias())
    assert set(Z.provincias()) - set(MUNICIPIOS) == {"Alicante/Alacant", "Cádiz", "Melilla"}


# Leídos en las páginas 156, 177, 179 y 181 del DB-HS.
@pytest.mark.parametrize("provincia,municipio,zona", [
    ("Badajoz", "Badajoz", "I"), ("Badajoz", "Mérida", "II"), ("Badajoz", "Oliva de la Frontera", "I"),
    ("Badajoz", "Puebla de Alcocer", "II"), ("Almería", "Abla", "I"), ("Almería", "Abrucena", "II"), ("Ceuta", "Ceuta", "II"),
    ("Madrid", "Gargantilla del Lozoya y Pinilla de Buitrago", "II"), ("Madrid", "Aranjuez", "I"),
    ("Girona", "Cruïlles, Monells i Sant Sadurní de l'Heura", "I"), ("Navarra", "Zugarramurdi", "I")])
def test_zonas_leidas_en_el_documento(provincia, municipio, zona):
    assert R.buscar(provincia, municipio) == (municipio, zona)


@pytest.mark.parametrize("escrito,nombre", [
    ("merida", "Mérida"), ("MÉRIDA ", "Mérida"), ("Zarza, La", "La Zarza"), ("la  zarza", "La Zarza"),
    ("Sancti Spiritus", "Sancti-Spíritus")])
def test_el_nombre_no_depende_de_como_se_escriba(escrito, nombre):
    assert R.buscar("Badajoz", escrito)[0] == nombre


def test_vale_cualquiera_de_las_dos_formas_oficiales():
    assert R.buscar("Valencia/València", "Sagunt") == R.buscar("Valencia/València", "Sagunto") == ("Sagunto/Sagunt", "I")


def test_homonimos_se_distinguen_por_la_provincia():
    assert R.buscar("Asturias", "Mieres")[1] == R.buscar("Girona", "Mieres")[1] == "I"
    assert R.buscar("Badajoz", "Mieres")[0] is None


# --- la fila del panel ---------------------------------------------------------------


def test_un_municipio_mal_escrito_no_queda_exento():
    fila = _fila("Badajoz", "Meridda")
    assert fila["estado"] == "PENDIENTE" and "Mérida" in fila["detalle"][0]["texto"]


def test_sin_municipio_o_sin_provincia_queda_pendiente():
    assert _fila("Badajoz", "")["estado"] == _fila("", "Mérida")["estado"] == "PENDIENTE"


def test_la_confirmacion_vale_para_ese_municipio_y_no_para_otro():
    general = _general("Cádiz", "Cádiz", no_figura=True)
    datos = D.config(general)["radon"]
    assert R.filas(MODELO, general, datos)[0]["estado"] == "NO APLICA"
    general["emplazamiento"] = {**general["emplazamiento"], "municipio": "Jerez de la Frontera"}
    assert R.filas(MODELO, general, datos)[0]["estado"] == "PENDIENTE"
    assert D.planos("radon", general)["no_figura"] is False
    # Confirmar no exime a un municipio que sí figura.
    assert _fila("Badajoz", "Mérida", no_figura=True)["estado"] == "PENDIENTE"


LAMINA = {"barrera": "lamina", "difusion": 5.0, "espesor": 2.0}


@pytest.mark.parametrize("municipio,datos,estado", [
    ("Badajoz", {}, "PENDIENTE"), ("Badajoz", LAMINA, "CUMPLE"), ("Badajoz", {**LAMINA, "difusion": 10.0}, "INCUMPLE"),
    ("Badajoz", {**LAMINA, "espesor": 1.9}, "INCUMPLE"), ("Badajoz", {"barrera": "lamina"}, "PENDIENTE"),
    ("Badajoz", {"barrera": "no", "sistema": "camara", "aberturas": 10.0}, "CUMPLE"),
    ("Badajoz", {"barrera": "no", "sistema": "camara", "aberturas": 9.9}, "INCUMPLE"),
    ("Badajoz", {"barrera": "no"}, "PENDIENTE"), ("Badajoz", {"barrera": "no", "sistema": "no"}, "INCUMPLE"),
    ("Badajoz", {"barrera": "no", "sistema": "despresurizacion"}, "REVISAR"),
    ("Mérida", LAMINA, "PENDIENTE"), ("Mérida", {**LAMINA, "sistema": "no"}, "INCUMPLE"),
    ("Mérida", {**LAMINA, "sistema": "despresurizacion"}, "CUMPLE"),
    ("Mérida", {**LAMINA, "sistema": "camara", "aberturas": 12.0}, "CUMPLE"), ("Mérida", {**LAMINA, "sistema": "local"}, "CUMPLE"),
    ("Mérida", {"barrera": "no", "sistema": "camara", "aberturas": 12.0}, "INCUMPLE"),
    ("Mérida", {"separado": True}, "NO APLICA")])
def test_soluciones_de_cada_zona(municipio, datos, estado):
    assert _fila("Badajoz", municipio, **datos)["estado"] == estado


def test_exhalacion_calculada_a_mano():
    # D = 1·10⁻¹¹ m²/s, d = 2 mm: l = √(3,6·10⁻⁸ / 7,56·10⁻³) = 2,1822 mm; sinh(0,91652) = 1,05040
    assert R.exhalacion(1e-11, 2.0) == pytest.approx(3e5 * 7.56e-3 * 2.1822e-3 / 1.05040, rel=1e-3)
    assert R.exhalacion_limite(0.25) == pytest.approx(7.5)          # 30 Bq/m³ · 0,1 h⁻¹ · 2,50 m
    assert R.exhalacion(1e-14, 500.0) == 0.0                         # sin desbordar


def test_barrera_calculada():
    calculada = {"barrera": "calculada", "difusion": 10.0, "espesor": 2.0}
    assert _fila("Badajoz", "Badajoz", **calculada)["estado"] == "CUMPLE"               # 4,7 < 7,5
    assert _fila("Badajoz", "Badajoz", **calculada, caudal=0.1)["estado"] == "INCUMPLE"  # 4,7 > 3,0


def test_edificio_existente_con_mediciones():
    def estado(medido, **datos):
        general = _general("Badajoz", "Mérida", medido=medido, **datos)
        general["he_global"] = {**general["he_global"], "intervencion": "cambio_uso_reforma"}
        return R.filas(MODELO, general, D.config(general)["radon"])[0]["estado"]
    assert estado(300) == "CUMPLE" and estado(301, **LAMINA) == estado(600, **LAMINA) == "CUMPLE"
    assert estado(601, **LAMINA) == "PENDIENTE"
    assert estado(601, barrera="no", sistema="no") == "REVISAR"      # soluciones alternativas (3.3)
    # En obra nueva no hay medición que valga.
    assert _fila("Badajoz", "Mérida", medido=10)["estado"] == "PENDIENTE"


def test_los_datos_se_validan_y_los_proyectos_anteriores_abren():
    import copy
    valores = copy.deepcopy(DEFAULTS)
    valores["general"].pop("datos_cte")
    validate_defaults(valores)
    for malo in ({"radon": {"barrera": "otra"}}, {"otro": {}}, {"radon": {"espesor": "2"}}, {"fachadas": {"reaccion": "B"}},
                 {"radon": {"difusion": 0}}, {"radon": {"separado": 1}}, {"bomberos": {"vial_ancho": float("nan")}}):
        with pytest.raises(ValueError):
            D.validar(malo)
