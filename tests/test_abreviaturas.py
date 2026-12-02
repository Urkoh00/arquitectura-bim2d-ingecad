# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las abreviaturas de orden del plugin (mesa del PGP de IngeCAD) resuelven
#   a órdenes reales, no chocan con los alias de IngeCAD (si chocaran, el anfitrión
#   las ignora) y se comportan como el PGP: el alias del usuario manda sobre el
#   nuestro. Solo las órdenes más usadas llevan abreviatura.
from tests.test_ingecad_integration import plugin  # noqa: F401
from core import aliases as host_aliases


def _disponibles(plugin):
    # commands y tools son diccionarios keyed por el nombre de la orden.
    return set(plugin.commands) | set(plugin.tools)


def test_cada_abreviatura_resuelve_a_una_orden(plugin):
    disponibles = _disponibles(plugin)
    assert plugin.aliases, "el plugin ofrece abreviaturas por defecto"
    for alias, orden in plugin.aliases.items():
        assert orden in disponibles, f"{alias}->{orden} no es una orden disponible"


def test_no_chocan_con_los_alias_de_ingecad(plugin):
    reservadas = {a.upper() for a in host_aliases.DEFAULT_ALIASES}
    chocan = sorted(a for a in plugin.aliases if a.upper() in reservadas)
    assert not chocan, f"abreviaturas que IngeCAD ya usa y se perderían: {chocan}"


def test_cubren_las_ordenes_mas_usadas_pero_no_todas(plugin):
    # Órdenes de dibujo disponibles en todos los perfiles (también «planos»),
    # para que la prueba no dependa del perfil activo.
    esperadas = {
        "MU": "MURO", "PI": "PILAR", "CA": "CARPINTERIA", "RC": "RECINTO",
        "UA": "UNIONESARQ", "CM": "CURVAMURO", "EM": "ESTIRAMURO",
        "CT": "COTAMUROS",
    }
    for alias, orden in esperadas.items():
        assert plugin.aliases.get(alias) == orden, f"falta o cambió {alias}->{orden}"
    # No todas las órdenes llevan abreviatura: solo las más usadas.
    assert len(plugin.aliases) < len(_disponibles(plugin))


def test_abreviaturas_apuntan_a_ordenes_bim(plugin):
    # Las abreviaturas de las más usadas deben lanzar la orden BIM, no la
    # heredada que no entra en el .arqbim (auditoría 2-12).
    assert plugin.aliases.get("PT") == "PUERTAARQ"     # no PUERTA (bloque sin datos)
    assert plugin.aliases.get("SU") == "SUPERFICIES"   # no SUPERFICIE (etiqueta suelta)
    # ES se retira hasta que exista una escalera con datos BIM.
    assert "ES" not in plugin.aliases
    disponibles = _disponibles(plugin)
    assert "PUERTAARQ" in disponibles and "SUPERFICIES" in disponibles


def test_semantica_pgp_el_usuario_manda(plugin):
    # Igual que en IngeCAD: por defecto + plugin, y el PGP del usuario sobrescribe.
    tabla = dict(host_aliases.DEFAULT_ALIASES)
    tabla.update(plugin.aliases)
    assert host_aliases.resolve("mu", tabla) == "MURO"      # minúsculas valen
    assert host_aliases.resolve("MURO", tabla) == "MURO"    # el nombre completo pasa igual
    tabla.update({"MU": "OTRAORDEN"})                        # el usuario redefine MU
    assert host_aliases.resolve("MU", tabla) == "OTRAORDEN"  # gana el del usuario
