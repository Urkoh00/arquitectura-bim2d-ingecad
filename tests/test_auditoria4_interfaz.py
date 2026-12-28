# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: rótulo breve junto al cursor, amueblado contra la pared, SOLAR y parcelas con enclaves.
import ast
import math
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

import arquitectura_ingecad as arquitectura
from arquitectura_ingecad import architectural as MD
from arquitectura_ingecad import mensajes_cursor, muebles, muebles_auto, muebles_catalogo
from arquitectura_ingecad import parcelario as PA
from arquitectura_ingecad import triangulacion as TR
from arquitectura_ingecad.geom import polygon as P
from tests.escenario_auditoria4 import Sesion

RAIZ = Path(arquitectura.__file__).parent


# ------------------------------------------------------------ junto al cursor

def textos(nodo):
    if isinstance(nodo, ast.Constant):
        return [str(nodo.value)]
    if isinstance(nodo, ast.JoinedStr):
        return ["".join(v.value if isinstance(v, ast.Constant) else "Fachada 1/2 pie 0,30" for v in nodo.values)]
    if isinstance(nodo, ast.IfExp):
        return textos(nodo.body) + textos(nodo.orelse)
    if isinstance(nodo, ast.BinOp):
        return [a + b for a in textos(nodo.left) for b in textos(nodo.right)]
    return []


def mensajes():
    for ruta in sorted(RAIZ.glob("*.py")):
        for nodo in ast.walk(ast.parse(ruta.read_text(encoding="utf-8"))):
            if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Attribute) \
                    and nodo.func.attr == "prompt" and nodo.args:
                yield from ((ruta.name, t) for t in textos(nodo.args[0]) if t)


def test_ningun_mensaje_pasa_de_setenta_caracteres_junto_al_cursor():
    todos = list(mensajes())
    assert len(todos) > 100
    for ruta, texto in todos:
        breve = mensajes_cursor.corto(texto)
        assert len(breve) <= mensajes_cursor.LARGO, (ruta, breve)
        assert breve.split(":")[0].split(" (")[0].split()[0] == texto.split(":")[0].split(" (")[0].split()[0], breve


@pytest.mark.parametrize("texto, esperado", [
    ("Punto final:", "Punto final"),
    ("MURO (Fachada 30): siguiente punto o longitud; "
     "[Tipo/Espesor/Altura/Cota/Referencia/Invertir/iGual/Fin]:",
     "MURO: siguiente punto o longitud [Tipo/Espesor/Altura/Cota/…]"),
    ("CARPINTERIA (Ventana abatible 2 hoja(s) 1,20 x 1,20): clic en la cara del muro hacia la que abre, o escriba "
     "la distancia de la cota activa (1,20, a la derecha; Tab: siguiente) [Puerta/Ventana/Hueco/Fin]:",
     "CARPINTERIA: clic en la cara del muro hacia la que abre [Puerta/…]"),
])
def test_mensaje_breve(texto, esperado):
    assert mensajes_cursor.corto(texto) == esperado


def test_la_linea_de_ordenes_conserva_el_mensaje_entero():
    class Controlador:
        current_prompt = ""

        def __init__(self):
            self.linea = []

        def _on_prompt(self, texto):
            self.current_prompt = texto
            self.linea.append(texto)
    controlador = Controlador()
    clase = arquitectura._spec_kwargs()["tools"]["MURO"]
    herramienta = clase.__new__(clase)
    herramienta.ctx = SimpleNamespace(prompt=controlador._on_prompt)
    entero = "MURO (X): espesor total o primer punto; [" + "/".join(["Tipo", "Fachada", "Partición", "Medianera",
                                                                     "Sótano", "Altura", "Cota", "Fin"]) + "]:"
    herramienta.prompt(entero)
    from arquitectura_ingecad.anfitrion import preparar_opciones
    preparado = preparar_opciones(entero)[0]
    assert controlador.linea == [preparado]
    # Solo se añaden las pistas de los botones: no se recorta la explicación completa.
    assert re.sub(r' \([A-Z]{1,3}\)(?=[/\]])', '', preparado) == entero
    assert len(controlador.current_prompt) <= 70 and controlador.current_prompt.startswith("MURO: espesor")
    herramienta.ctx = SimpleNamespace(prompt=controlador.linea.append)      # otro anfitrión: sin cambios
    herramienta.prompt(entero)
    assert controlador.linea[-1] == preparado


# ----------------------------------------------------------------- amueblado

USOS = {"Dormitorio": (4.0, 3.5), "Salón": (5.0, 4.0), "Baño": (2.4, 2.2), "Cocina": (3.6, 2.8)}


def amueblar(uso, medidas, giro=0.0, o=(0.0, 0.0)):
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))

    def f(p):
        return (c * p[0] - s * p[1] + o[0], s * p[0] + c * p[1] + o[1])
    x, y = medidas
    with Sesion() as sesion:
        puntos = [f(p) for p in ((0, 0), (x, 0), (x, y), (0, y))]
        for a, b in zip(puntos, puntos[1:] + puntos[:1]):
            sesion.muro(a, b, .2, reference="derecha")
        recinto = sesion.recinto(f((x / 2, y / 2)), uso)
        datos = {**MD.metadata(recinto), "use": uso}
        MD._xdata(sesion.d.doc.modelspace(), recinto, datos)
        informe = muebles_auto.proponer(sesion.d.doc, recinto)
        return informe, [tuple(p) for p in recinto.get_points("xy")]


def distancia(p, a, b):
    largo = math.dist(a, b)
    return abs((p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])) / largo


def trasera(punto, datos):
    """Los dos vértices traseros (+Y) de la huella."""
    ancho, fondo = float(datos["width"]), float(datos["depth"])
    huella = muebles.puntos_planta({**datos, "position": punto}, muebles_catalogo.contorno(datos))
    g = math.radians(datos["rotation"])
    atras = (-math.sin(g), math.cos(g))
    orden = sorted(huella, key=lambda p: -(p[0] * atras[0] + p[1] * atras[1]))
    assert ancho > 0 and fondo > 0
    return orden[:2]


@pytest.mark.parametrize("uso", USOS)
@pytest.mark.parametrize("giro, o", [(0, (0, 0)), (27, (0, 0)), (27, (702345.678, 4301234.567))])
def test_los_muebles_dan_la_trasera_a_una_pared(uso, giro, o):
    informe, contorno = amueblar(uso, USOS[uso], giro, o)
    assert not informe["omitidas"], informe["omitidas"]
    assert len(informe["colocadas"]) == len(muebles_auto.receta(uso))
    lados = list(zip(contorno, contorno[1:] + contorno[:1]))
    huellas = []
    for punto, datos in informe["colocadas"]:
        huella = muebles.puntos_planta({**datos, "position": punto}, muebles_catalogo.contorno(datos))
        assert all(not P.overlap_area(P.convex_parts(huella), P.convex_parts(h)) > 1e-7 for h in huellas)
        huellas.append(huella)
        if datos["furniture_type"] == "mesa_centro":
            continue
        separacion = min(max(distancia(p, a, b) for p in trasera(punto, datos)) for a, b in lados)
        assert separacion <= .0501, (datos["furniture_type"], separacion)


@pytest.mark.parametrize("uso", USOS)
def test_la_propuesta_no_depende_del_giro(uso):
    recto, _ = amueblar(uso, USOS[uso])
    girado, _ = amueblar(uso, USOS[uso], 27)
    assert [d["furniture_type"] for _p, d in recto["colocadas"]] == [d["furniture_type"] for _p, d in girado["colocadas"]]


def test_la_mesita_va_junto_a_la_cama_y_la_mesa_ante_el_sofa():
    piezas = {d["furniture_type"]: (p, d) for p, d in amueblar("Dormitorio", (4.5, 4.0))[0]["colocadas"]}
    assert piezas["mesita"][1]["rotation"] == piezas["cama_doble"][1]["rotation"]
    def centro(tipo):
        punto, datos = piezas[tipo]
        h = muebles.puntos_planta({**datos, "position": punto}, muebles_catalogo.contorno(datos))
        return [sum(p[i] for p in h) / len(h) for i in (0, 1)]
    separacion = (piezas["cama_doble"][1]["width"] + piezas["mesita"][1]["width"]) / 2
    g = math.radians(piezas["cama_doble"][1]["rotation"])
    a, b = centro("cama_doble"), centro("mesita")
    assert abs((b[0] - a[0]) * math.cos(g) + (b[1] - a[1]) * math.sin(g)) == pytest.approx(separacion, abs=.08)
    piezas = {d["furniture_type"]: (p, d) for p, d in amueblar("Salón", (5.0, 4.0))[0]["colocadas"]}
    a, b = centro("sofa_2"), centro("mesa_centro")
    assert .6 < math.dist(a, b) < 1.6


def test_un_elemento_danado_impide_amueblar_y_se_nombra():
    with Sesion() as s:
        for a, b in (((0, 0), (4, 0)), ((4, 0), (4, 4)), ((4, 4), (0, 4)), ((0, 4), (0, 0))):
            s.muro(a, b, .2)
        recinto = s.recinto((2, 2), "Dormitorio")
        pilar = s.pilar((1, 1))
        MD._xdata(s.d.doc.modelspace(), recinto, {**MD.metadata(recinto), "use": "Dormitorio"})
        pilar.set_xdata(MD.APPID, [(1000, '{"kind":"column","id":"p-roto","height":NaN}')])
        with pytest.raises(ValueError, match="pilar p-roto"):
            muebles_auto.proponer(s.d.doc, recinto)


# -------------------------------------------------------------- SOLAR y GML

def test_solar_avisa_por_el_angulo_del_vertice_calculado():
    assert TR.triangulo((0, 0), (10, 0), 10, 1)["avisos"] == []          # 5,7° en A, pero 87° en C
    for l1, l2 in ((5.05, 5.05), (30, 30.5)):                              # C muy abierto y muy cerrado
        datos = TR.triangulo((0, 0), (10, 0), l1, l2)
        aviso, = datos["avisos"]
        assert f"{datos['angulos'][2]:.1f}°" in aviso
        c = datos["c"]
        movido = TR.triangulo((0, 0), (10, 0), l1 + .001, l2)["c"]
        factor = float(aviso.split("unos ")[1].split(" cm")[0])
        assert math.dist(c, movido) / .001 == pytest.approx(factor, rel=.15)


def con_enclave():
    texto = PA.escribir_gml([(0, 0), (40, 0), (40, 30), (0, 30)], referencia="1234567AB1234C")
    patio = ("<gml:interior><gml:LinearRing><gml:posList srsDimension=\"2\">10 10 10 20 20 20 20 10 10 10"
             "</gml:posList></gml:LinearRing></gml:interior></gml:PolygonPatch>")
    return texto.replace("</gml:PolygonPatch>", patio)


def test_los_enclaves_de_una_parcela_no_se_pierden_en_silencio():
    parcela, = PA.leer_gml(con_enclave())
    assert len(parcela["anillo"]) == 4 and len(parcela["interiores"]) == 1
    otra, = PA.leer_gml(PA.escribir_gml(parcela["anillo"], interiores=parcela["interiores"]))
    assert otra["interiores"] and otra["superficie"] == 1100.0
    sin, = PA.leer_gml(PA.escribir_gml(parcela["anillo"]))
    assert sin["interiores"] == [] and sin["superficie"] == 1200.0


# ----------------------------------------------------------------- sólidos del mobiliario

def test_los_muebles_girados_en_utm_son_solidos_cerrados():
    """Uno de cada 27 quedaba abierto y bloqueaba la exportación del edificio entero."""
    from arquitectura_ingecad import muebles_catalogo, muebles_modelo
    from arquitectura_ingecad.geom.soldadura import es_estanco
    malos = []
    for tipo in muebles_catalogo.tipos():
        definicion = muebles_catalogo.definicion(tipo)
        if definicion["solo_2d"]:
            continue
        base = {**definicion, "position": (0.0, 0.0), "rotation": 0.0, "base": 0.0}
        volumen = muebles_modelo.solido(base)[1]
        for i in range(3):
            caras, v, _ = muebles_modelo.solido({**base, "rotation": 27.3 + 41.7 * i,
                                                 "position": (702345.12 + i * 1.37, 4301234.56 + i * .91)})
            if not es_estanco(caras)[0] or abs(v - volumen) > 1e-9:
                malos.append((tipo, i))
    assert not malos
