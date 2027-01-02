# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: los callbacks y fases de conversión reciben contextos explícitos, no listas de controles.
import importlib
import inspect

import pytest

FUNCIONES = (
    ("fichas_carpinteria_lectura", "actualizar_carpinteria"),
    ("fichas_carpinteria_lectura", "leer_carpinteria"),
    ("fichas_carpinteria_lectura", "cambiar_clase_carpinteria"),
    ("fichas_carpinteria_lectura", "cambiar_referencia_carpinteria"),
    ("fichas_carpinteria_lectura", "elegir_tipo_carpinteria"),
    ("conversion_plan", "_conversion_emitir"),
    ("conversion_plan", "_conversion_leer_fuentes"),
    ("conversion_plan", "_conversion_detectar_tramos"),
)

# Estas firmas describen interfaces de dominio, no cableado de controles.
# No se concede una excepción por módulo: cada operación tiene su motivo.
EXCEPCIONES = {
    (
        "arquitectura_ingecad/architectural_v10.py",
        "edit_wall",
    ): "Interfaz de edición con opciones de dominio explícitas y consumidores existentes.",
    (
        "arquitectura_ingecad/geom/esqueleto_cubierta.py",
        "_iterar_frentes",
    ): "Estado del algoritmo de frentes; su reestructuración requiere un encargo propio.",
    (
        "arquitectura_ingecad/incendio_instalaciones.py",
        "dotacion",
    ): "Magnitudes independientes de la comprobación normativa, con unidades distintas.",
    (
        "arquitectura_ingecad/muros_recintos.py",
        "create_space",
    ): "Fábrica de recintos con atributos declarados; no transporta controles de una ficha.",
}


@pytest.mark.parametrize("modulo,nombre", FUNCIONES)
def test_fases_y_callbacks_no_reciben_mas_de_doce_parametros(modulo, nombre):
    funcion = getattr(importlib.import_module("arquitectura_ingecad." + modulo), nombre)
    parametros = [
        p
        for p in inspect.signature(funcion).parameters.values()
        if p.kind not in (p.VAR_KEYWORD, p.VAR_POSITIONAL)
    ]
    assert len(parametros) <= 12, (nombre, len(parametros))


def test_solo_quedan_las_cuatro_firmas_justificadas():
    from tests.guardas_arquitectura import inventario

    assert set(inventario()["firmas"]) == set(EXCEPCIONES)
    assert all(EXCEPCIONES.values())
