# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: clases físicas concretas del catálogo admitidas por el IngeTrazo ensayado (VERSION_ENSAYADA).
CLASES_MOBILIARIO = frozenset({
    'IfcFurniture', 'IfcSystemFurnitureElement', 'IfcSanitaryTerminal',
    'IfcElectricAppliance', 'IfcElectricDistributionBoard', 'IfcSpaceHeater',
    'IfcUnitaryEquipment', 'IfcBoiler', 'IfcDiscreteAccessory', 'IfcGeographicElement',
})


def clase_exportable(declarada):
    """Una clase abstracta o una anotación nunca se presenta como un sólido IFC concreto."""
    return declarada if declarada in CLASES_MOBILIARIO else 'IfcBuildingElementProxy'
