# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: piezas accesibles y sus opciones propias; las áreas libres siguen siendo ayudas sin volumen.
FAMILIA = "Baño accesible"
SUSTITUTOS = {
    "inodoro_accesible": (
        "inodoro_accesible",
        "Inodoro accesible",
        FAMILIA,
        0.40,
        0.75,
        0.80,
        "IfcSanitaryTerminal",
        True,
    ),
}
NUEVOS = (
    (
        "lavabo_accesible",
        "Lavabo accesible sin pedestal",
        FAMILIA,
        0.70,
        0.55,
        1.0,
        "IfcSanitaryTerminal",
        True,
    ),
    (
        "barra_abatible",
        "Barra de apoyo abatible",
        FAMILIA,
        0.10,
        0.70,
        0.75,
        "IfcFurniture",
        False,
    ),
    (
        "barra_fija",
        "Barra de apoyo fija",
        FAMILIA,
        0.70,
        0.10,
        0.75,
        "IfcFurniture",
        False,
    ),
    ("barra_u", "Asidero en U", FAMILIA, 0.70, 0.10, 0.75, "IfcFurniture", False),
    (
        "asidero_vertical",
        "Asidero vertical",
        FAMILIA,
        0.08,
        0.10,
        1.30,
        "IfcFurniture",
        False,
    ),
    (
        "espejo_inclinable",
        "Espejo inclinable",
        FAMILIA,
        0.60,
        0.16,
        1.50,
        "IfcFurniture",
        False,
    ),
    (
        "ducha_accesible",
        "Ducha accesible enrasada",
        FAMILIA,
        1.20,
        0.80,
        0.06,
        "IfcSanitaryTerminal",
        True,
    ),
    (
        "griferia_ducha_accesible",
        "Grifería accesible de ducha con rociador",
        FAMILIA,
        0.20,
        0.15,
        1.80,
        "IfcSanitaryTerminal",
        True,
    ),
    (
        "asiento_abatible",
        "Asiento abatible de ducha",
        FAMILIA,
        0.40,
        0.40,
        0.80,
        "IfcFurniture",
        False,
    ),
    (
        "pulsador_asistencia",
        "Llamada de asistencia con cordón",
        FAMILIA,
        0.08,
        0.04,
        1.00,
        "IfcElectricAppliance",
        False,
    ),
    (
        "senal_accesibilidad",
        "Placa de señalización accesible",
        FAMILIA,
        0.15,
        0.01,
        1.35,
        "IfcFurnishingElement",
        False,
    ),
    (
        "area_inodoro_referencia",
        "Área gráfica de inodoro (referencia)",
        "Accesibilidad gráfica",
        1.6,
        1.5,
        0,
        "IfcAnnotation",
        False,
    ),
    (
        "transferencia_080_120",
        "Transferencia de referencia 0,80 × 1,20",
        "Accesibilidad gráfica",
        0.8,
        1.2,
        0,
        "IfcAnnotation",
        False,
    ),
)
TIPOS = frozenset(SUSTITUTOS) | frozenset(fila[0] for fila in NUEVOS)
SOLO_2D = frozenset(fila[0] for fila in NUEVOS if fila[5] == 0)


def opciones(tipo):
    from .muebles_juveniles import opciones as opciones_juveniles

    salida = opciones_juveniles(tipo)
    if tipo in TIPOS - SOLO_2D:
        salida["ifc_predefined_type"] = {
            "inodoro_accesible": "TOILETPAN",
            "lavabo_accesible": "WASHHANDBASIN",
            "ducha_accesible": "SHOWER",
            "asiento_abatible": "CHAIR",
        }.get(tipo, "USERDEFINED")
        if salida["ifc_predefined_type"] == "USERDEFINED":
            salida["ifc_object_type"] = (
                "GRAB_BAR" if "barra" in tipo or "asidero" in tipo else tipo.upper()
            )
    if tipo == "lavabo_accesible":
        salida["lavabo_altura"] = 0.85
    if tipo in ("inodoro_accesible", "asiento_abatible"):
        salida["asiento_altura"] = 0.47
    if tipo in ("barra_abatible", "barra_fija", "barra_u", "asidero_vertical"):
        salida.update(diametro_barra=0.035, lado="izquierda")
    if tipo in ("ducha_accesible", "asiento_abatible"):
        salida["lado"] = "izquierda"
    if tipo == "espejo_inclinable":
        salida["inclinacion"] = 10.0
    return salida


# Campos compartidos por ficha y variante textual. Las alturas son las del
# equipamiento dentro del objeto, diferentes de su altura total envolvente.
EDITABLES = {
    "asiento_altura": "Altura del asiento (m)",
    "lavabo_altura": "Altura del borde del lavabo (m)",
    "diametro_barra": "Diámetro de agarre (m)",
    "inclinacion": "Inclinación del espejo (°)",
    "lado": "Lado del soporte",
}
