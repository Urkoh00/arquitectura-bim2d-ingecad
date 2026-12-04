# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las puertas y el amueblado respetan cota real, planta e identidad del recinto.
import uuid

import pytest

from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo

SPEC = cargar_perfil()


def sesion_niveles(cota=0, doble=False):
    sesion = Sesion(SPEC)
    niveles = modulo("levels")
    catalogo = niveles.load(sesion.document)
    bajo = catalogo["levels"][0]
    destino = bajo
    if cota != 0:
        destino = {
            "id": uuid.uuid4().hex,
            "name": "Planta de ensayo",
            "elevation": cota,
        }
        catalogo["levels"].append(destino)
    if doble:
        destino = {
            "id": uuid.uuid4().hex,
            "name": "Alternativa de ensayo",
            "elevation": cota,
        }
        catalogo["levels"].append(destino)
    catalogo["active"] = destino["id"]
    niveles.apply(sesion.ctx, catalogo)
    return sesion, destino, catalogo


def espacio(sesion, nivel, uso="Cocina", desfase=0, lado=5):
    puntos = [
        (0.15, 0.15),
        (lado - 0.15, 0.15),
        (lado - 0.15, lado - 0.15),
        (0.15, lado - 0.15),
    ]
    orden, _ = modulo("wall_tools").create_space(
        (1, 1),
        {
            "outer": puntos,
            "holes": [],
            "area": (lado - 0.3) ** 2,
            "perimeter": 4 * (lado - 0.3),
        },
        name="Recinto sintético",
        number="1",
        height=2.7,
        base=nivel["elevation"] + desfase,
        level=nivel["name"],
        level_id=nivel["id"],
        use=uso,
        boundary_mode="polyline",
    )
    modulo("transactions").apply_architectural_change(sesion.ctx, orden, kind="space")
    return orden.entity


def puerta(sesion, nivel, mano=0, lado=1, antepecho=0, altura_muro=3):
    pared = sesion.muro(
        (0, 0),
        (5, 0),
        base=nivel["elevation"],
        height=altura_muro,
        level=nivel["name"],
        level_id=nivel["id"],
    )
    cambio = modulo("architectural_v10").create_opening(
        pared, 2, width=0.8, height=2.1, sill=antepecho, hinge=mano, side=lado
    )
    modulo("transactions").apply_architectural_change(
        sesion.ctx, cambio, kind="opening"
    )
    return pared, cambio.entity


@pytest.mark.parametrize(
    "componente,funcion",
    [("muebles_auto", "barridos"), ("bano_distribucion", "barridos_puertas")],
)
@pytest.mark.parametrize("cota", [0, 3, 6])
@pytest.mark.parametrize("mano", [0, 1])
@pytest.mark.parametrize("lado", [-1, 1])
def test_barrido_no_depende_de_la_cota_absoluta(componente, funcion, cota, mano, lado):
    s, n, _ = sesion_niveles(cota)
    puerta(s, n, mano, lado)
    referencia, n0, _ = sesion_niveles(0)
    puerta(referencia, n0, mano, lado)
    obtener = getattr(modulo(componente), funcion)
    assert obtener(s.document.doc, cota) == obtener(referencia.document.doc, 0)
    assert obtener(s.document.doc, cota)


@pytest.mark.parametrize(
    "componente,funcion",
    [("muebles_auto", "barridos"), ("bano_distribucion", "barridos_puertas")],
)
def test_antepecho_se_suma_a_la_base_del_muro(componente, funcion):
    s, n, _ = sesion_niveles(3)
    puerta(s, n, antepecho=0.4)
    obtener = getattr(modulo(componente), funcion)
    assert not obtener(s.document.doc, 3.2)
    assert obtener(s.document.doc, 3.5)
    assert not obtener(s.document.doc, 5.6)


@pytest.mark.parametrize("uso,lado", [("Cocina", 5), ("Aseo accesible", 3.3)])
@pytest.mark.parametrize("desfase", [0, 0.2])
def test_misma_cota_dos_plantas_seleccion_y_un_deshacer(uso, lado, desfase):
    s, n, catalogo = sesion_niveles(3, doble=True)
    otra = next(
        v for v in catalogo["levels"] if v["id"] != n["id"] and v["elevation"] == 3
    )
    ajeno = espacio(s, otra, uso, desfase, lado)
    entidad = espacio(s, n, uso, desfase, lado)
    anterior = modulo("conversion_plan").fingerprint(s.document.doc)
    profundidad = s.history.depth
    informe = modulo("muebles_auto").amueblar(s.ctx, (1.5, 1.5))
    assert informe["recinto_id"] == s.datos(entidad)["id"]
    assert informe["colocadas"]
    assert s.history.depth == profundidad + 1
    muebles = s.entidades("furniture")
    ids = {s.datos(e)["id"] for e in muebles}
    assert all(s.datos(e)["level_id"] == n["id"] for e in muebles)
    assert all(s.datos(e)["space_id"] == s.datos(entidad)["id"] for e in muebles)
    assert all(s.datos(e)["base"] >= 3 + desfase for e in muebles)
    assert s.datos(ajeno)["id"] != informe["recinto_id"]
    s.history.undo()
    assert modulo("conversion_plan").fingerprint(s.document.doc) == anterior
    s.history.redo()
    assert {s.datos(e)["id"] for e in s.entidades("furniture")} == ids


def test_mueble_de_otra_planta_coincidente_no_bloquea():
    s, n, catalogo = sesion_niveles(0, doble=True)
    otra = next(v for v in catalogo["levels"] if v["id"] != n["id"])
    espacio(s, otra)
    entidad = espacio(s, n)
    datos = {
        **modulo("muebles_catalogo").definicion("armario_exento"),
        "width": 4.7,
        "depth": 4.7,
        "height": 2.2,
        "base": 0,
        "level_id": otra["id"],
    }
    modulo("muebles").insertar(s.ctx, (0.15, 4.85), datos)
    propuesta = modulo("muebles_auto").proponer(s.document.doc, entidad)
    assert len(propuesta["colocadas"]) == 4


@pytest.mark.parametrize("uso,lado", [("Cocina", 5), ("Aseo accesible", 3.3)])
@pytest.mark.parametrize("cota", [3, 6])
def test_pilar_de_varias_plantas_sigue_siendo_obstaculo(uso, lado, cota):
    s, n, catalogo = sesion_niveles(cota)
    entidad = espacio(s, n, uso, lado=lado)
    bajo = catalogo["levels"][0]
    valores = {
        **modulo("parameters_arq").load_defaults(s.document)["column"],
        "width": lado,
        "depth": lado,
        "cover": 0,
        "base": 0,
        "height": 9,
        "level": bajo["name"],
        "level_id": bajo["id"],
    }
    modulo("transactions").apply_architectural_change(
        s.ctx,
        modulo("columns").column_command((lado / 2, lado / 2), valores),
        kind="column",
    )
    assert not modulo("muebles_auto").proponer(s.document.doc, entidad)["colocadas"]


def test_hueco_de_muro_multiplanta_se_reserva_en_su_planta():
    s, n, catalogo = sesion_niveles(3)
    bajo = catalogo["levels"][0]
    puerta(s, bajo, antepecho=3, altura_muro=9)
    obtener = modulo("muebles_auto").barridos
    assert obtener(s.document.doc, 3, n["id"], 2.7)
    assert not obtener(s.document.doc, 3, bajo["id"], 2.7)


def test_dos_plantas_coincidentes_la_puerta_hereda_la_identidad_del_muro():
    s, n, _ = sesion_niveles(3, doble=True)
    pared, hueco = puerta(s, n)
    nivel = modulo("level_layers").opening_level(
        s.document.doc, s.datos(hueco), s.datos(pared)
    )
    assert nivel["id"] == n["id"]


def test_puerta_multiplanta_ambigua_se_rechaza_sin_cambios():
    s, _n, catalogo = sesion_niveles(3, doble=True)
    bajo = catalogo["levels"][0]
    pared = s.muro(
        (0, 0), (5, 0), base=0, height=9, level=bajo["name"], level_id=bajo["id"]
    )
    antes = modulo("conversion_plan").fingerprint(s.document.doc)
    cambio = modulo("architectural_v10").create_opening(
        pared, 2, width=0.8, height=2.1, sill=3
    )
    with pytest.raises(ValueError, match="ambigua"):
        modulo("transactions").apply_architectural_change(s.ctx, cambio, kind="opening")
    assert modulo("conversion_plan").fingerprint(s.document.doc) == antes


def test_cambiar_elevacion_conserva_barrido_deshacer_y_rehacer():
    s, n, _ = sesion_niveles(0)
    _pared, hueco = puerta(s, n)
    entidad = espacio(s, n)
    identificador = s.datos(hueco)["id"]
    niveles = modulo("levels")
    auto = modulo("muebles_auto")
    esperado = auto.barridos(s.document.doc, 0)
    anterior = 0
    for cota in (3, 6):
        datos = niveles.load(s.document)
        datos["levels"][0]["elevation"] = cota
        niveles.apply(s.ctx, datos)
        assert auto.barridos(s.document.doc, cota) == esperado
        assert s.datos(entidad)["base"] == cota
        s.history.undo()
        assert auto.barridos(s.document.doc, anterior) == esperado
        s.history.redo()
        assert s.datos(hueco)["id"] == identificador
        assert auto.barridos(s.document.doc, cota) == esperado
        anterior = cota


@pytest.mark.parametrize('uso,lado',[('Cocina',5),('Aseo accesible',4.3)])
@pytest.mark.parametrize('cota',[3,6])
@pytest.mark.parametrize('cara',[-1,1])
def test_ninguna_pieza_propuesta_invade_el_barrido_en_planta_alta(uso,lado,cota,cara):
    s,n,_ = sesion_niveles(cota)
    entidad = espacio(s,n,uso,desfase=0.2,lado=lado)
    pared = s.muro((0,0),(lado,0),base=cota,height=3,level=n['name'],level_id=n['id'])
    cambio = modulo('architectural_v10').create_opening(pared,0.25,width=0.8,height=2.1,side=cara)
    modulo('transactions').apply_architectural_change(s.ctx,cambio,kind='opening')
    componente = modulo('bano_distribucion') if uso=='Aseo accesible' else modulo('muebles_auto')
    obtener = componente.barridos_puertas if uso=='Aseo accesible' else componente.barridos
    reservas = obtener(s.document.doc,cota+0.2)
    assert reservas
    propuesta = modulo('muebles_auto').proponer(s.document.doc,entidad)
    assert propuesta['colocadas']
    poligonos = modulo('geom.polygon')
    for punto,datos in propuesta['colocadas']:
        huella = modulo('muebles').puntos_planta({**datos,'position':punto},modulo('muebles_catalogo').contorno(datos))
        for reserva in reservas:
            assert poligonos.overlap_area(poligonos.convex_parts(huella),poligonos.convex_parts(reserva)) < 1e-7, datos['furniture_type']
