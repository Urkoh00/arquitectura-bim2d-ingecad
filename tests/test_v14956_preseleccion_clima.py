# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: pruebas de la preselección de soluciones por clima y de BIBLIOTECAHE descargar (v1.49.56).
import gzip
import io
from types import SimpleNamespace

import pytest

from arquitectura_ingecad import biblioteca_termica as B
from arquitectura_ingecad import higrotermia as H
from arquitectura_ingecad import preseleccion_clima as P

#: Catálogo sintético con la forma del de la Herramienta Unificada (no son sus datos).
BDC = '''
"Ladrillo perforado" = MATERIAL
    GROUP = "Fábricas"
    TYPE = PROPERTIES
    CONDUCTIVITY = 0.35
    DENSITY = 1000
    SPECIFIC-HEAT = 1000
    VAPOUR-DIFFUSIVITY-FACTOR = 10
    ..
"Enlucido" = MATERIAL
    GROUP = "Yesos"
    TYPE = PROPERTIES
    CONDUCTIVITY = 0.57
    DENSITY = 1150
    SPECIFIC-HEAT = 1000
    VAPOUR-DIFFUSIVITY-FACTOR = 6
    ..
"AT" = MATERIAL
    GROUP = "Añadidos a la BDC"
    TYPE = PROPERTIES
    CONDUCTIVITY = 0.03
    DENSITY = 30
    SPECIFIC-HEAT = 1000
    VAPOUR-DIFFUSIVITY-FACTOR = 10
    ..
"EPS Poliestireno Expandido [ 0.037 W/[mK]]" = MATERIAL
    GROUP = "Aislantes"
    TYPE = PROPERTIES
    CONDUCTIVITY = 0.037
    DENSITY = 30
    SPECIFIC-HEAT = 1000
    VAPOUR-DIFFUSIVITY-FACTOR = 20
    ..
"Plantilla con aislante" = LAYERS
    GROUP = "Fachadas"
    MATERIAL = ("Ladrillo perforado", "AT", "Enlucido")
    THICKNESS = (0.115, 0.0000001, 0.015)
    ..
"Sin aislante" = LAYERS
    GROUP = "Fachadas"
    MATERIAL = ("Ladrillo perforado", "Enlucido")
    THICKNESS = (0.24, 0.015)
    ..
"Con capa opcional" = LAYERS
    GROUP = "Fachadas"
    MATERIAL = ("Ladrillo perforado", "AT", "Aquí va el aislamiento acústico", "Enlucido")
    THICKNESS = (0.115, 0.0, 0.0, 0.015)
    ..
"Doble 4-12-4" = GLASS-TYPE
    GROUP = "Dobles"
    GLASS-CONDUCTANCE = 2.8
    SHADING-COEF = 0.87
    ..
"Bajo emisivo 4-16-4" = GLASS-TYPE
    GROUP = "Dobles"
    GLASS-CONDUCTANCE = 1.4
    SHADING-COEF = 0.7
    ..
"PVC" = NAME-FRAME
    GROUP = "Plásticos"
    FRAME-CONDUCT = 1.8
    FRAME-ABS = 0.7
    ..
'''


@pytest.fixture()
def termica(tmp_path):
    ruta = tmp_path / "catalogo.bdc"
    ruta.write_text(BDC, encoding="utf-8")
    return B.importar(ruta)


def test_dimensiona_el_aislante_de_la_plantilla_y_descarta_la_que_no_tiene_hueco(termica):
    for zona in ("C", "E"):
        filas = {f["nombre"]: f for f in P.preseleccionar("fachada", zona, termica)}
        plantilla = filas["Plantilla con aislante"]
        assert plantilla["estado"] == P.APTA
        assert plantilla["U"] <= H.u_lim("fachada", zona) + 1e-12
        # Un centímetro menos ya no cumpliría: es el mínimo en escalones de 1 cm.
        menos = [(m, e - 0.01 if m == P.AISLANTE else e) for m, e in plantilla["capas"]]
        assert H.comprobar(termica, menos, "fachada", zona)["U"] > H.u_lim("fachada", zona)
        sin = filas["Sin aislante"]
        assert sin["estado"] == P.DESCARTADA and "no tiene capa de aislante" in sin["motivos"]
        assert filas["Con capa opcional"]["estado"] == P.APTA       # la capa acústica vacía no cuenta
    en_c = {f["nombre"]: f for f in P.preseleccionar("fachada", "C", termica)}
    en_e = {f["nombre"]: f for f in P.preseleccionar("fachada", "E", termica)}
    assert en_e["Plantilla con aislante"]["espesor_aislante"] > en_c["Plantilla con aislante"]["espesor_aislante"]


def test_espesor_maximo_y_orden_de_la_lista(termica):
    filas = P.preseleccionar("fachada", "E", termica, espesor_maximo=0.03)
    assert all(f["estado"] == P.DESCARTADA for f in filas)
    assert any("más de 3 cm" in m for f in filas for m in f["motivos"])
    filas = P.preseleccionar("fachada", "C", termica)
    assert [f["estado"] for f in filas] == sorted((f["estado"] for f in filas),
                                                   key=[P.APTA, P.DESCARTADA, P.SIN_DATOS].index)


def test_huecos_con_fraccion_de_marco(termica):
    filas = {f["nombre"]: f for f in P.preseleccionar("hueco", "D", termica, fraccion_marco=0.3)}
    bajo = filas["Bajo emisivo 4-16-4 + PVC"]
    assert bajo["U"] == pytest.approx(0.7 * 1.4 + 0.3 * 1.8) and bajo["estado"] == P.APTA
    assert filas["Doble 4-12-4 + PVC"]["estado"] == P.DESCARTADA       # 2,50 > 1,80


def test_condensaciones_con_clima(termica):
    clima = {"t": 0.0, "hr": 90.0, "texto": "prueba", "meses": None}
    fila = next(f for f in P.preseleccionar("fachada", "C", termica, clima=clima)
                if f["nombre"] == "Plantilla con aislante")
    assert fila["estado"] in (P.APTA, P.DESCARTADA)
    assert "revisar" not in fila or "sin evaluar" not in fila["revisar"]


def test_tipo_de_muro_desde_una_fila(termica):
    fila = next(f for f in P.preseleccionar("fachada", "C", termica) if f["nombre"] == "Plantilla con aislante")
    tipo = P.tipo_de_muro(fila)
    assert tipo["wall_category"] == "fachada" and tipo["orden_capas"] == "exterior-interior"
    assert [m for _e, m in tipo["layers"]] == ["Ladrillo perforado", P.AISLANTE, "Enlucido"]


def test_errores_claros(termica):
    with pytest.raises(ValueError, match="Zona"):
        P.preseleccionar("fachada", "Z", termica)
    with pytest.raises(ValueError, match="biblioteca térmica"):
        P.preseleccionar("fachada", "C", None)
    with pytest.raises(ValueError, match="aislante"):
        P.preseleccionar("fachada", "C", termica, aislante="Corcho")


def test_orden_de_texto(termica, monkeypatch):
    from arquitectura_ingecad import preseleccion_tools as T

    monkeypatch.setattr(T, "_bibliotecas", lambda: (termica, None))
    salida = []
    ctx = SimpleNamespace(echo=salida.append, document=None, sin_dialogos=True)
    filas = T.preseleccion_he(ctx, "fachada", "zona", "D", "todas")
    assert filas and "zona D" in salida[0] and "2 aptas, 1 descartadas" in salida[0]
    assert any("DESCARTADA" in s for s in salida)
    T.preseleccion_he(ctx, "tejado")
    assert "no entiendo" in salida[-1]


def test_descargar_conserva_los_materiales_anadidos(tmp_path, monkeypatch):
    monkeypatch.setattr(B, "ruta_usuario", lambda: tmp_path / "biblioteca_termica.json")
    anterior = B.importar(_fichero(tmp_path))
    anterior["materiales"]["Mortero del catálogo autonómico"] = {"grupo": "Añadidos (catálogo IVE)",
                                                                  "tipo": "PROPERTIES", "conductividad": 1.0}
    B.guardar(anterior)
    comprimido = gzip.compress(BDC.encode("utf-8"))
    # Catálogo de ensayo: se declara su huella (la descarga real exige la del commit anclado, 1.49.71).
    import hashlib
    monkeypatch.setattr(B, "SHA256_DESCARGA", hashlib.sha256(comprimido).hexdigest())
    bib, copia = B.descargar(abrir=lambda _u: io.BytesIO(comprimido))
    assert copia.is_file() and bib["origen"]["url"] == B.DESCARGA
    assert "Mortero del catálogo autonómico" in bib["materiales"]
    assert "Plantilla con aislante" in bib["composiciones"]

    def falla(_u):
        raise OSError("sin red")
    with pytest.raises(OSError, match="BIBLIOTECAHE importar"):
        B.descargar(abrir=falla)


def _fichero(tmp_path):
    ruta = tmp_path / "otra.bdc"
    ruta.write_text(BDC, encoding="utf-8")
    return ruta


def test_la_ficha_lista_y_crea_el_tipo(termica, monkeypatch):
    from PySide6.QtWidgets import QApplication

    from arquitectura_ingecad import preseleccion_tools as T

    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(T, "_bibliotecas", lambda: (termica, None))
    salida = []
    ctx = SimpleNamespace(echo=salida.append, document=None, services=None)
    dlg = T.construir_ficha(ctx)
    tabla = dlg._arq["tabla"]
    assert tabla.rowCount() == 2 and tabla.item(0, 0).text() == P.APTA
    dlg._arq["todas"].setChecked(True)
    assert tabla.rowCount() == 3 and "aptas" in dlg._arq["resumen"].text()
    dlg._arq["elemento"].setCurrentIndex([k for k, _r in P.ELEMENTOS].index("hueco"))
    assert tabla.rowCount() == 2 and not dlg._arq["crear"].isEnabled()
    assert not dlg.grab().isNull()
    dlg.close()
    app.processEvents()


def test_capa_estanca_al_vapor_no_bloquea(termica):
    termica["materiales"]["Acero"] = {"grupo": "Metales", "tipo": "PROPERTIES", "conductividad": 50.0,
                                      "densidad": 7800.0, "calor_especifico": 450.0, "difusion_vapor": 1e30}
    termica["composiciones"]["Chapa"] = {"grupo": "Cubiertas", "capas": [["Acero", 0.001], ["AT", 0.0],
                                                                          ["Acero", 0.001]]}
    clima = {"t": 0.0, "hr": 90.0, "texto": "prueba", "meses": None}
    fila, = [f for f in P.preseleccionar("cubierta", "C", termica, clima=clima) if f["nombre"] == "Chapa"]
    assert fila["estado"] in (P.APTA, P.DESCARTADA) and fila["U"] is not None


def _solucion(codigo, capas, u=None):
    return {"codigo": codigo, "familia": "PT", "denominacion": "Partición", "espesor": sum(e for _m, e, _p in capas),
            "capas": [{"material": m, "espesor": e, "propiedades": p} for m, e, p in capas],
            "comunes": {"ThermalTransmitance": u} if u else {}}


def test_catalogo_autonomico_con_datos_propios_o_u_declarada(termica):
    """v1.49.57: un material sin equivalente en el Ministerio se evalúa con los datos del
    catálogo; si tampoco trae λ (fábricas con «T»), se juzga con la U que declara."""
    lana = ("M Lana mineral 0,032 W/mK", 0.08, {"ThermalConductivity": 0.032, "MassDensity": 40.0,
                                                 "SpecificHeatCapacity": 1000.0,
                                                 "FactorResistenciaDifusionVaporAgua": 1.0})
    fabrica = ("Fábrica LH cerámico hueco triple de 11,5 cm (11,5-14 cm)", 0.115,
               {"ResistenciaTermica": "T", "MassDensity": 1045.0})
    catalogo = {"soluciones": {
        "PT9a": _solucion("PT9a", [("Enlucido", 0.015, {}), lana, ("Enlucido", 0.015, {})]),
        "PT9b": _solucion("PT9b", [fabrica, lana], u=0.27),
        "PT9c": _solucion("PT9c", [fabrica], u=1.71),
        "PT9d": _solucion("PT9d", [fabrica]),
    }}
    antes = len(termica["materiales"])
    filas = {f["nombre"]: f for f in P.preseleccionar("medianera", "D", termica, catalogo)}
    assert filas["PT9a"]["estado"] == P.APTA and "con datos del catálogo" in filas["PT9a"]["revisar"]
    assert filas["PT9b"]["estado"] == P.APTA and filas["PT9b"]["U"] == pytest.approx(0.27)
    assert "U declarada" in filas["PT9b"]["revisar"]
    assert filas["PT9c"]["estado"] == P.DESCARTADA and "declarada" in filas["PT9c"]["motivos"][0]
    assert filas["PT9d"]["estado"] == P.SIN_DATOS
    assert len(termica["materiales"]) == antes              # la biblioteca del usuario no cambia
