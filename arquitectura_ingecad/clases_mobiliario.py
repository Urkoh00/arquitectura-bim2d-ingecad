# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: clases físicas concretas del catálogo admitidas por IngeTrazo 0.6.5.1.
CLASES_MOBILIARIO = frozenset({
    'IfcFurniture', 'IfcSystemFurnitureElement', 'IfcSanitaryTerminal',
    'IfcElectricAppliance', 'IfcElectricDistributionBoard', 'IfcSpaceHeater',
    'IfcUnitaryEquipment', 'IfcBoiler', 'IfcDiscreteAccessory', 'IfcGeographicElement',
})


def clase_exportable(declarada):
    """Una clase abstracta o una anotación nunca se presenta como un sólido IFC concreto."""
    return declarada if declarada in CLASES_MOBILIARIO else 'IfcBuildingElementProxy'
