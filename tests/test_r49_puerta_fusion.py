# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la fusión conserva toda la puerta de referencia y añade tapajuntas y manillas enfrentadas.
from collections import Counter
import math
import json
from pathlib import Path
import pytest
from tests.aceptacion_planos2d import cargar_perfil, modulo

cargar_perfil()


@pytest.mark.parametrize("mano", (0, 1))
@pytest.mark.parametrize("lado", (-1, 1))
@pytest.mark.parametrize("giro", (0, 37, 90))
def test_fusion_conserva_puerta_47_y_ambas_manillas_no_se_invierten(mano, lado, giro):
    aberturas = modulo("openings")
    archivo = Path(__file__).parent / "fixtures/r49_puerta_47.json"
    referencia = json.loads(archivo.read_text())["casos"][f"{mano}:{lado}:{giro}"]
    angulo = math.radians(giro)
    muro = modulo("geom.junctions").Wall(
        "m", (0, 0), (4 * math.cos(angulo), 4 * math.sin(angulo)), 0.12
    )
    datos = {
        "type": "door",
        "offset": 1,
        "width": 0.915,
        "height": 2.1,
        "sill": 0,
        "frame_width": 0.045,
        "frame_depth": 0.12,
        "hinge": mano,
        "side": lado,
        "tapajuntas_ancho": 0.07,
        "tapajuntas_caras": "ambas",
    }
    antigua = referencia
    nueva = aberturas.plan_symbol(muro, datos)
    faltan = Counter(map(json.dumps, antigua)) - Counter(map(json.dumps, nueva))
    assert not faltan, faltan
    assert len(nueva) == len(antigua) + 6
    manillas = [
        figura[1]
        for figura in nueva
        if figura[0] == "poly" and not figura[2] and len(figura[1]) == 3
    ]
    assert len(manillas) == 2
    archivo_interior = (
        Path(__file__).parent / "fixtures/r49_manilla_interior_aceptada.json"
    )
    interior = json.loads(archivo_interior.read_text())[f"{mano}:{lado}:{giro}"]
    actual_interior = manillas[1 if lado > 0 else 0]
    # R53 conserva la palanca aceptada. El vástago antiguo apuntaba hacia fuera:
    # ahora alcanza la hoja, y el recorrido se invierte al cambiar la mano.
    assert all(
        min(math.dist(punto, actual) for actual in actual_interior[:2]) < 1e-12
        for punto in interior[:2]
    )
    longitudes = []
    for a, b, c in manillas:
        primer = (b[0] - a[0], b[1] - a[1])
        segundo = (c[0] - b[0], c[1] - b[1])
        assert abs(sum(x * y for x, y in zip(primer, segundo))) < 1e-9
        longitudes.append(math.dist(b, c))
    # En v9.1 la interior quedaba invertida/corta. Las dos caras tienen ahora el mismo vástago.
    assert longitudes[0] == pytest.approx(longitudes[1], abs=1e-9)
    # El criterio del propietario exige reflexión, no dos L paralelas con igual longitud.
    tableros = [
        figura[1]
        for figura in antigua
        if figura[0] == "poly" and figura[2] and len(figura[1]) == 4
    ]
    hoja = max(tableros, key=lambda puntos: math.dist(puntos[0], puntos[1]))
    inicio = tuple((hoja[0][i] + hoja[3][i]) / 2 for i in range(2))
    final = tuple((hoja[1][i] + hoja[2][i]) / 2 for i in range(2))
    largo = math.dist(inicio, final)
    direccion = tuple((final[i] - inicio[i]) / largo for i in range(2))
    for punto, opuesto in zip(manillas[0], manillas[1]):
        abscisa = sum((punto[i] - inicio[i]) * direccion[i] for i in range(2))
        reflejado = tuple(
            2 * (inicio[i] + abscisa * direccion[i]) - punto[i] for i in range(2)
        )
        assert math.dist(reflejado, opuesto) < 1e-9
