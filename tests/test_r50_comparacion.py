# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el metrado nativo se contrasta por identidad sin confundir ausencia, unidad o copia.
import copy
import csv

import pytest

from arquitectura_ingetrazo import _arq_metrado as revision


def test_la_superficie_de_recubrimiento_distinta_se_informa_sin_reescribirla():
    referencia = {"NetArea": 6.48, "NetVolume": 0.3948}
    nativas = {
        "NetArea": {"value": 11.5432, "unit": "m2"},
        "NetVolume": {"value": 0.3948, "unit": "m3"},
    }
    original = copy.deepcopy((referencia, nativas))
    filas = revision.comparar_cantidades(referencia, nativas)
    por_nombre = {f["cantidad"]: f for f in filas}
    assert por_nombre["NetArea"]["estado"] == "diferente"
    assert por_nombre["NetArea"]["diferencia"] == pytest.approx(5.0632)
    assert por_nombre["NetVolume"]["estado"] == "coincide"
    assert (referencia, nativas) == original


def test_una_cantidad_ausente_no_se_convierte_en_cero():
    fila = revision.comparar_cantidades({"Length": 4}, {})[0]
    assert fila["estado"] == "sin_medida_nativa"
    assert fila["nativo"] is None and fila["diferencia"] is None


def test_no_se_comparan_medidas_con_unidades_distintas():
    fila = revision.comparar_cantidades(
        {"NetArea": 6.48}, {"NetArea": {"value": 6.48, "unit": "m"}}
    )[0]
    assert fila["estado"] == "unidad_distinta" and fila["diferencia"] is None


def test_la_tolerancia_se_muestra_y_no_redondea_medidas():
    datos = {"Length": {"value": 2.000004, "unit": "m"}}
    fila = revision.comparar_cantidades({"Length": 2}, datos)[0]
    assert fila["estado"] == "coincide"
    assert fila["nativo"] == 2.000004
    assert fila["tolerancia"] >= 4e-6


@pytest.mark.parametrize("valor", [True, float("nan"), float("inf"), -1, "3"])
def test_una_referencia_invalida_se_identifica(valor):
    fila = revision.comparar_cantidades({"Length": valor}, {})[0]
    assert fila["estado"] == "referencia_no_valida"


def test_una_medida_no_declarada_no_recibe_unidades_inventadas():
    fila = revision.comparar_cantidades(
        {"CampoAjeno": 2}, {"CampoAjeno": {"value": 2, "unit": "m"}}
    )[0]
    assert fila["estado"] == "cantidad_no_comparable"


def test_csv_conserva_identidades_y_distingue_ausencia_y_cero(tmp_path):
    filas = revision.comparar_cantidades({"Length": 4}, {})
    filas[0].update(
        global_id="GUID-nativo",
        source_id="origen-1",
        modelo="Modelo",
        nombre="=nombre",
        planta="Primera",
        clase="IfcBeam",
    )
    ruta = tmp_path / "comparacion.csv"
    revision.guardar_csv({"filas": filas}, ruta)
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        fila = next(csv.DictReader(f))
    assert fila["global_id"] == "GUID-nativo" and fila["source_id"] == "origen-1"
    assert fila["nativo"] == "" and fila["diferencia"] == ""
    assert fila["nombre"] == "'=nombre"


def test_un_fallo_de_csv_conserva_el_informe_anterior(tmp_path, monkeypatch):
    ruta = tmp_path / "comparacion.csv"
    ruta.write_text("Informe anterior", encoding="utf-8")
    anterior = csv.DictWriter.writerow

    def escribir(escritor, fila):
        if fila.get("source_id") == "origen-fallo":
            raise OSError("Fallo simulado de escritura")
        return anterior(escritor, fila)

    monkeypatch.setattr(csv.DictWriter, "writerow", escribir)
    with pytest.raises(OSError, match="Fallo simulado"):
        revision.guardar_csv({"filas": [{"source_id": "origen-fallo"}]}, ruta)
    assert ruta.read_text(encoding="utf-8") == "Informe anterior"


@pytest.mark.parametrize(
    "perfil,ofrece", [("planos", False), ("bim", True), ("termico", True)]
)
def test_el_menu_de_comparacion_respeta_el_perfil(perfil, ofrece, monkeypatch):
    from arquitectura_ingetrazo import arquitectura_bim as extension

    class App:
        def __init__(self):
            self.acciones = []

        def add_file_opener(self, *_args):
            pass

        def add_menu_action(self, texto, _accion):
            self.acciones.append(texto)

        def document_data(self, _defecto):
            raise AssertionError("Montar el menú no debe leer o cambiar el modelo")

    monkeypatch.setenv("ARQ_PERFIL", perfil)
    app = App()
    extension.setup(app)
    assert ("Comparar cantidades de Arquitectura…" in app.acciones) is ofrece


def test_el_area_de_seccion_ifc_se_compara_en_metros_cuadrados():
    fila = revision.comparar_cantidades(
        {"CrossSectionArea": 0.09}, {"CrossSectionArea": {"value": 0.09, "unit": "m2"}}
    )[0]
    assert fila["estado"] == "coincide" and fila["unidad"] == "m2"


def test_el_csv_incluye_las_advertencias_aunque_las_cantidades_coincidan(tmp_path):
    ruta = tmp_path / "comparacion.csv"
    informe = {
        "filas": [],
        "incidencias": [
            {
                "modelo": "Edificio",
                "source_id": "muro-1",
                "global_id": "GUID-1",
                "estado": "sincronizacion_pendiente",
                "detalle": "Geometría pendiente de sincronizar",
            }
        ],
    }
    revision.guardar_csv(informe, ruta)
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    assert len(filas) == 1
    assert filas[0]["estado"] == "sincronizacion_pendiente"
    assert filas[0]["global_id"] == "GUID-1" and filas[0]["nativo"] == ""


@pytest.mark.parametrize(
    "nombre,unidad",
    [
        ("GrossFootprintArea", "m2"),
        ("NetFootprintArea", "m2"),
        ("Diameter", "m"),
        ("OuterDiameter", "m"),
    ],
)
def test_cantidades_geometricas_ifc_con_unidad_declarada(nombre, unidad):
    fila = revision.comparar_cantidades(
        {nombre: 0.3}, {nombre: {"value": 0.3, "unit": unidad}}
    )[0]
    assert fila["estado"] == "coincide" and fila["unidad"] == unidad
