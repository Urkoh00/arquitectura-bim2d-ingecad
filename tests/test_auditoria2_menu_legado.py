# SPDX-License-Identifier: GPL-3.0-or-later
"""Auditoría 2 (mejora #5): las órdenes heredadas que la ayuda marca «todavía no»
salen del menú visible, pero siguen registradas para no romper scripts."""
from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)

RETIRADAS_DEL_MENU = {"ELEMENTOS", "SELATRIB", "HIPERVINCULO", "LISTATEXTOS", "ARMARIO"}


def _comandos_de_menu(entradas):
    encontrados = set()
    for item in entradas or ():
        if item is None:
            continue
        sub = getattr(item, "items", None)
        if sub:
            encontrados |= _comandos_de_menu(sub)
        cmd = getattr(item, "command", None)
        if cmd:
            encontrados.add(cmd)
    return encontrados


def test_heredadas_incompletas_no_estan_en_el_menu(plugin):
    en_menu = _comandos_de_menu(plugin.menu)
    siguen = RETIRADAS_DEL_MENU & en_menu
    assert not siguen, f"siguen en el menú visible: {sorted(siguen)}"


def test_heredadas_siguen_registradas_como_ordenes(plugin):
    registradas = set(plugin.commands) | set(plugin.tools)
    for orden in RETIRADAS_DEL_MENU:
        assert orden in registradas, f"{orden} debe seguir invocable por su nombre"
