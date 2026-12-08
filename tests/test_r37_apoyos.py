# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: exige contacto con material resistente real, también en desniveles y huecos.
from copy import deepcopy

from arquitectura_ingecad import cubiertas_estructura as E
from arquitectura_ingecad import estructura_apoyos as apoyos
from arquitectura_ingecad import estructura_modelo as verificacion
from arquitectura_ingecad.geom.solids import prism_solid
from tests.test_r37_modelo import modelo


def pilar(identificador, punto, alto):
    x, y = punto[:2]
    caras, _volumen = prism_solid(
        [
            (x - 0.2, y - 0.2),
            (x + 0.2, y - 0.2),
            (x + 0.2, y + 0.2),
            (x - 0.2, y + 0.2),
        ],
        -1,
        alto,
    )
    return {
        "id": identificador,
        "ifc_class": "IfcColumn",
        "faces": [{"outer": a, "holes": h} for a, h in caras],
    }


def test_cumbrera_sobre_dos_pilares_verifica_y_uno_bajo_o_movido_no_acredita():
    fuente = modelo(7)
    cumbrera = next(p for p in E.generar(fuente) if p["role"] == "cumbrera")
    elementos = [
        pilar("pilar-" + str(i), punto, punto[2] + 2)
        for i, punto in enumerate((cumbrera["a"], cumbrera["b"]))
    ]
    resolver = apoyos.desde_elementos(fuente, 0, elementos)
    assert all(resolver(cumbrera))
    informe = verificacion.verificar(fuente, resolver)
    assert (
        next(g["estado"] for g in informe["grupos"] if g["papel"] == "cumbrera")
        != "SIN DATOS"
    )
    movido = deepcopy(elementos)
    for cara in movido[1]["faces"]:
        cara["outer"] = [[punto[0] + 1, punto[1], punto[2]] for punto in cara["outer"]]
    assert not all(apoyos.desde_elementos(fuente, 0, movido)(cumbrera))
    bajos = [
        pilar("bajo-" + str(i), punto, 1)
        for i, punto in enumerate((cumbrera["a"], cumbrera["b"]))
    ]
    assert not any(apoyos.desde_elementos(fuente, 0, bajos)(cumbrera))


def test_no_se_confunde_un_vano_en_el_hastial_con_material_de_apoyo():
    elemento = {
        "faces": [
            {
                "outer": [[-2, -2, z], [2, -2, z], [2, 2, z], [-2, 2, z]],
                "holes": [[[-1, -1, z], [-1, 1, z], [1, 1, z], [1, -1, z]]],
            }
            for z in (0, 5)
        ]
    }
    assert apoyos._cotas_material(elemento, [0, 0, 2]) == []
    assert apoyos._cotas_material(elemento, [1.5, 0, 2]) == [0, 5]
