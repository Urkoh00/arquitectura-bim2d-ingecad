# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: compara la biblioteca con la base y prueba edición, escala, plantas y persistencia de R51.
import hashlib
import json
from copy import deepcopy
from pathlib import Path

import ezdxf
import pytest

from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo
from tests.firma_solidos import firma_solido
from tests.test_r46_edicion import reactores  # noqa: F401

SPEC = cargar_perfil()
CATALOGO = modulo("muebles_catalogo")
OBJETIVOS = (
    "ducha",
    "panel_ducha",
    "mampara",
    "split",
    "cuadro_electrico",
    "contadores",
    "electrodomestico",
)
CORREGIDOS_P6 = {"mesa_comedor", "mesa_redonda", "mesa_ovalada"}
RETIRADOS_R53 = {"coche", "coche_compacto", "moto", "bicicleta"}
# 1.49.13: plantas corregidas (camas con colcha cerrada, canapé con arcón, litera
# con escalera, cuna sin almohada, asientos simétricos y sin brazos en sillas,
# mesas y bancos sin tiradores, tocador con espejo). Sus piezas 3D se toman de
# los mismos trazos, así que solo se exige que la planta haya cambiado.
CORREGIDOS_V14913 = {"cama_individual", "cama_doble", "cama_juvenil", "canape", "litera", "cuna",
                     "sillon", "sofa_2", "sofa_3", "silla", "asiento_ducha", "puf", "mesa_centro",
                     "mesa_jardin", "banco_jardin", "consola", "escritorio", "tocador"}
BASE = json.loads((Path(__file__).parent / "fixtures/r51_base_14851.json").read_text(encoding="utf-8"))

SOLIDOS = json.loads((Path(__file__).parent / "fixtures/solidos_mobiliario_14925.json").read_text(encoding="utf-8"))
VACIO = firma_solido(([], 0.0, []))
# Piezas con círculos: math.cos y math.sin difieren en el último bit entre la biblioteca
# matemática de Windows y la de Linux, y la huella de la planta incluye todos los decimales.
# Aquí está la planta completa que da cada huella sellada, para comparar cota a cota.
CIRCULARES = json.loads(
    (Path(__file__).parent / "fixtures/r51_geometrias_circulares.json").read_text(encoding="utf-8")
)
TOLERANCIA_CIRCULOS = 1e-12  # metros: muy por debajo de cualquier cambio de diseño


def firma(valor):
    return hashlib.sha256(
        json.dumps(valor, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def misma_planta(geometria, referencia):
    """Mismas claves, textos y número de puntos; las cotas, con TOLERANCIA_CIRCULOS."""
    if isinstance(referencia, dict):
        return isinstance(geometria, dict) and geometria.keys() == referencia.keys() and all(
            misma_planta(geometria[c], referencia[c]) for c in referencia)
    if isinstance(referencia, list):
        return isinstance(geometria, (list, tuple)) and len(geometria) == len(referencia) and all(
            map(misma_planta, geometria, referencia))
    if isinstance(referencia, float):
        return isinstance(geometria, float) and abs(geometria - referencia) <= TOLERANCIA_CIRCULOS
    return geometria == referencia


# R52 convierte intencionadamente la ayuda de inodoro en aparato físico.
# Los tipos añadidos tienen sus propias pruebas; se mantiene sellada la base R51.
@pytest.mark.parametrize("tipo", tuple(t for t in BASE if t != "inodoro_accesible"))
def test_catalogo_identico_y_solo_cambian_las_siete_geometrias(tipo):
    # La instantánea R51 permanece sellada; R53 retira expresamente estos tipos.
    # Se comprueba su rechazo en lugar de exigir su resurrección o saltar el caso.
    if tipo in RETIRADOS_R53:
        with pytest.raises(ValueError, match="Tipo de mobiliario desconocido"):
            CATALOGO.definicion(tipo)
        return
    datos = CATALOGO.definicion(tipo)
    assert datos == BASE[tipo]["datos"]
    geometria = CATALOGO.geometria(datos)
    solido = modulo("muebles_modelo").solido(
        {**datos, "position": (0, 0), "mirrored": False}
    )
    # La instantánea sigue sellada: Parte 6 corrige solo las tres mesas con sillas.
    if tipo in CORREGIDOS_V14913:
        assert firma(geometria) != BASE[tipo]["geometria_sha256"]
    elif tipo in OBJETIVOS or tipo in CORREGIDOS_P6:
        assert firma(geometria) != BASE[tipo]["geometria_sha256"]
        assert firma(solido) != BASE[tipo]["solido_sha256"]
    else:
        if tipo in CIRCULARES:
            # la referencia vale porque da la huella sellada, que no se ha tocado
            assert firma(CIRCULARES[tipo]) == BASE[tipo]["geometria_sha256"]
            assert misma_planta(geometria, CIRCULARES[tipo])
        else:
            assert firma(geometria) == BASE[tipo]["geometria_sha256"]
        # Mismas caras, vértices, volumen y partes que en la v1.49.25, cuyo sólido
        # coincidía con la base sellada; el orden de las caras no forma parte de él.
        assert firma_solido(solido) == SOLIDOS.get(tipo, VACIO)


def test_la_comparacion_de_circulos_solo_admite_el_ultimo_decimal():
    def desplazada(cuanto):
        copia = deepcopy(CIRCULARES["placa"])
        copia["piezas"][0]["perfil"][0][0] += cuanto
        return copia

    assert misma_planta(desplazada(1e-15), CIRCULARES["placa"])
    assert not misma_planta(desplazada(1e-9), CIRCULARES["placa"])
    sin_pieza = deepcopy(CIRCULARES["placa"])
    sin_pieza["piezas"].pop()
    assert not misma_planta(sin_pieza, CIRCULARES["placa"])


@pytest.mark.parametrize("tipo", OBJETIVOS)
@pytest.mark.parametrize("factor", (0.55, 2.4))
def test_detalles_escalados_conservan_volumen_y_estanqueidad(tipo, factor):
    datos = {**CATALOGO.definicion(tipo), "position": (0, 0), "mirrored": False}
    _caras, volumen, _partes = modulo("muebles_modelo").solido(datos)
    escalada = {
        **datos,
        **{c: datos[c] * factor for c in ("width", "depth", "height")},
        "detalle_escala": [factor] * 3,
        "position": (700006.935, 4300000.125),
        "rotation": 33,
        "mirrored": True,
        "base": 3.2,
    }
    caras, nuevo, _partes = modulo("muebles_modelo").solido(escalada)
    assert nuevo == pytest.approx(volumen * factor**3, rel=1e-8)
    assert modulo("geom.solids").face_volume(caras) == pytest.approx(nuevo, rel=1e-6)
    assert sum(len(t["points"]) for t in CATALOGO.simbolo(escalada)) <= 80


@pytest.mark.parametrize("tipo", OBJETIVOS)
@pytest.mark.usefixtures("reactores")
def test_ordenes_nativas_deshacer_y_dxf_no_pierden_identidad_ni_planta(tipo, tmp_path):
    from core import actions

    from tests.test_r49_anclaje_plantas_frentes import plantas

    sesion = Sesion(SPEC)
    plantas(sesion)
    datos = {**CATALOGO.definicion(tipo), "level_id": "primera_r49", "base": 3.0}
    entidad = modulo("muebles").insertar(sesion.ctx, (2, 3), datos).entity
    original = deepcopy(sesion.datos(entidad))
    elemento_original = modulo("exchange").build(sesion.document.doc)["elements"][0]
    for crear_orden in (
        lambda: actions.move_entities([entidad], 1, 2),
        lambda: actions.rotate_entities([entidad], (2, 3), 30),
        lambda: actions.scale_entities([entidad], (2, 3), 2),
    ):
        sesion.history.execute(crear_orden())
        nuevo = deepcopy(sesion.datos(entidad))
        elemento = modulo("exchange").build(sesion.document.doc)["elements"][0]
        assert nuevo["id"] == original["id"] and nuevo["level_id"] == "primera_r49"
        assert entidad.dxf.insert.z == 3
        assert elemento["id"] == elemento_original["id"]
        assert elemento["ifc_class"] == elemento_original["ifc_class"]
        assert set(elemento) == set(elemento_original)
        sesion.history.undo()
        assert sesion.datos(entidad) == original
        assert (
            modulo("exchange").build(sesion.document.doc)["elements"][0]
            == elemento_original
        )
        sesion.history.redo()
        assert sesion.datos(entidad) == nuevo
        sesion.history.undo()
    ruta = tmp_path / (tipo + ".dxf")
    sesion.document.doc.saveas(ruta)
    dibujo = ezdxf.readfile(ruta)
    registro = modulo("architectural").metadata(next(iter(dibujo.modelspace())))
    assert registro == original
    assert modulo("exchange").build(dibujo)["elements"][0] == elemento_original


def test_todo_el_mobiliario_conserva_el_solido_de_la_v14925():
    for tipo, esperada in SOLIDOS.items():
        datos = {**CATALOGO.definicion(tipo), "position": (0, 0), "mirrored": False}
        assert firma_solido(modulo("muebles_modelo").solido(datos)) == esperada, tipo
