# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el plugin ofrece alias cortos de dos letras para las órdenes más
#   usadas, y cada alias apunta a una orden o herramienta que existe.
from tests.test_ingecad_integration import plugin  # noqa: F401


def test_alias_cortos_apuntan_a_ordenes_reales(plugin):
    al = plugin.aliases
    assert al, "el plugin debe ofrecer alias cortos de órdenes"
    # Mapeos esperados de las órdenes de dibujo más usadas.
    assert al.get("MU") == "MURO"
    assert al.get("MP") == "MUROPARALELO"
    assert al.get("EM") == "ESTIRAMURO"
    assert al.get("UA") == "UNIONESARQ"
    # Cada alias apunta a una orden o herramienta realmente registrada.
    disponibles = set(plugin.tools) | set(plugin.commands)
    for a, c in al.items():
        assert c in disponibles, f"alias {a}->{c} apunta a una orden inexistente"
