# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: tabla del esquema IFC4 que necesita ifc_directo.py: atributos, enumerados, tipos, cantidades y propiedades normalizadas.
"""Datos del esquema IFC4, sin lógica. Se contrastan con IfcOpenShell en las pruebas."""

#: {clase: (atributos propios, {atributo: valores}, clase de tipo, atributos propios del tipo)}
CLASES = {
    "IfcWall": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "MOVABLE PARAPET PARTITIONING PLUMBINGWALL SHEAR SOLIDWALL STANDARD POLYGONAL ELEMENTEDWALL "
                "USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcWallType", ("PredefinedType",)),
    "IfcColumn": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "COLUMN PILASTER USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcColumnType", ("PredefinedType",)),
    "IfcBeam": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "BEAM JOIST HOLLOWCORE LINTEL SPANDREL T_BEAM USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcBeamType", ("PredefinedType",)),
    "IfcMember": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "BRACE CHORD COLLAR MEMBER MULLION PLATE POST PURLIN RAFTER STRINGER STRUT STUD USERDEFINED "
                "NOTDEFINED "
            ).split()),
        },
        "IfcMemberType", ("PredefinedType",)),
    "IfcSlab": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "FLOOR ROOF LANDING BASESLAB USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcSlabType", ("PredefinedType",)),
    "IfcRoof": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "FLAT_ROOF SHED_ROOF GABLE_ROOF HIP_ROOF HIPPED_GABLE_ROOF GAMBREL_ROOF MANSARD_ROOF BARREL_ROOF "
                "RAINBOW_ROOF BUTTERFLY_ROOF PAVILION_ROOF DOME_ROOF FREEFORM USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcRoofType", ("PredefinedType",)),
    "IfcStair": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "STRAIGHT_RUN_STAIR TWO_STRAIGHT_RUN_STAIR QUARTER_WINDING_STAIR QUARTER_TURN_STAIR "
                "HALF_WINDING_STAIR HALF_TURN_STAIR TWO_QUARTER_WINDING_STAIR TWO_QUARTER_TURN_STAIR "
                "THREE_QUARTER_WINDING_STAIR THREE_QUARTER_TURN_STAIR SPIRAL_STAIR DOUBLE_RETURN_STAIR "
                "CURVED_RUN_STAIR TWO_CURVED_RUN_STAIR USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcStairType", ("PredefinedType",)),
    "IfcRamp": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "STRAIGHT_RUN_RAMP TWO_STRAIGHT_RUN_RAMP QUARTER_TURN_RAMP TWO_QUARTER_TURN_RAMP HALF_TURN_RAMP "
                "SPIRAL_RAMP USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcRampType", ("PredefinedType",)),
    "IfcRailing": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "HANDRAIL GUARDRAIL BALUSTRADE USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcRailingType", ("PredefinedType",)),
    "IfcCovering": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "CEILING FLOORING CLADDING ROOFING MOLDING SKIRTINGBOARD INSULATION MEMBRANE SLEEVING WRAPPING "
                "USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcCoveringType", ("PredefinedType",)),
    "IfcBuildingElementProxy": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "COMPLEX ELEMENT PARTIAL PROVISIONFORVOID PROVISIONFORSPACE USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcBuildingElementProxyType", ("PredefinedType",)),
    "IfcDoor": (
        ("OverallHeight", "OverallWidth", "PredefinedType", "OperationType", "UserDefinedOperationType"),
        {
            "PredefinedType": frozenset((
                "DOOR GATE TRAPDOOR USERDEFINED NOTDEFINED "
            ).split()),
            "OperationType": frozenset((
                "SINGLE_SWING_LEFT SINGLE_SWING_RIGHT DOUBLE_DOOR_SINGLE_SWING DOUBLE_DOOR_SINGLE_SWING_OPPOSITE_LEFT "
                "DOUBLE_DOOR_SINGLE_SWING_OPPOSITE_RIGHT DOUBLE_SWING_LEFT DOUBLE_SWING_RIGHT "
                "DOUBLE_DOOR_DOUBLE_SWING SLIDING_TO_LEFT SLIDING_TO_RIGHT DOUBLE_DOOR_SLIDING FOLDING_TO_LEFT "
                "FOLDING_TO_RIGHT DOUBLE_DOOR_FOLDING REVOLVING ROLLINGUP SWING_FIXED_LEFT SWING_FIXED_RIGHT "
                "USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcDoorType", ("PredefinedType", "OperationType", "ParameterTakesPrecedence", "UserDefinedOperationType")),
    "IfcWindow": (
        ("OverallHeight", "OverallWidth", "PredefinedType", "PartitioningType", "UserDefinedPartitioningType"),
        {
            "PredefinedType": frozenset((
                "WINDOW SKYLIGHT LIGHTDOME USERDEFINED NOTDEFINED "
            ).split()),
            "PartitioningType": frozenset((
                "SINGLE_PANEL DOUBLE_PANEL_VERTICAL DOUBLE_PANEL_HORIZONTAL TRIPLE_PANEL_VERTICAL TRIPLE_PANEL_BOTTOM "
                "TRIPLE_PANEL_TOP TRIPLE_PANEL_LEFT TRIPLE_PANEL_RIGHT TRIPLE_PANEL_HORIZONTAL USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcWindowType", ("PredefinedType", "PartitioningType", "ParameterTakesPrecedence", "UserDefinedPartitioningType")),
    "IfcSpace": (
        ("LongName", "CompositionType", "PredefinedType", "ElevationWithFlooring"),
        {
            "CompositionType": frozenset((
                "COMPLEX ELEMENT PARTIAL "
            ).split()),
            "PredefinedType": frozenset((
                "SPACE PARKING GFA INTERNAL EXTERNAL USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcSpaceType", ("PredefinedType", "LongName")),
    "IfcFurniture": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "CHAIR TABLE DESK BED FILECABINET SHELF SOFA USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcFurnitureType", ("AssemblyPlace", "PredefinedType")),
    "IfcSystemFurnitureElement": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "PANEL WORKSURFACE USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcSystemFurnitureElementType", ("PredefinedType",)),
    "IfcFurnishingElement": (
        (),
        {},
        "IfcFurnishingElementType", ()),
    "IfcSanitaryTerminal": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "BATH BIDET CISTERN SHOWER SINK SANITARYFOUNTAIN TOILETPAN URINAL WASHHANDBASIN WCSEAT USERDEFINED "
                "NOTDEFINED "
            ).split()),
        },
        "IfcSanitaryTerminalType", ("PredefinedType",)),
    "IfcElectricAppliance": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "DISHWASHER ELECTRICCOOKER FREESTANDINGELECTRICHEATER FREESTANDINGFAN FREESTANDINGWATERHEATER "
                "FREESTANDINGWATERCOOLER FREEZER FRIDGE_FREEZER HANDDRYER KITCHENMACHINE MICROWAVE PHOTOCOPIER "
                "REFRIGERATOR TUMBLEDRYER VENDINGMACHINE WASHINGMACHINE USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcElectricApplianceType", ("PredefinedType",)),
    "IfcElectricDistributionBoard": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "CONSUMERUNIT DISTRIBUTIONBOARD MOTORCONTROLCENTRE SWITCHBOARD USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcElectricDistributionBoardType", ("PredefinedType",)),
    "IfcBoiler": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "WATER STEAM USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcBoilerType", ("PredefinedType",)),
    "IfcSpaceHeater": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "CONVECTOR RADIATOR USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcSpaceHeaterType", ("PredefinedType",)),
    "IfcUnitaryEquipment": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "AIRHANDLER AIRCONDITIONINGUNIT DEHUMIDIFIER SPLITSYSTEM ROOFTOPUNIT USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcUnitaryEquipmentType", ("PredefinedType",)),
    "IfcPipeSegment": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "CULVERT FLEXIBLESEGMENT RIGIDSEGMENT GUTTER SPOOL USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcPipeSegmentType", ("PredefinedType",)),
    "IfcTransportElement": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "ELEVATOR ESCALATOR MOVINGWALKWAY CRANEWAY LIFTINGGEAR USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcTransportElementType", ("PredefinedType",)),
    "IfcGeographicElement": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "TERRAIN USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcGeographicElementType", ("PredefinedType",)),
    "IfcDiscreteAccessory": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "ANCHORPLATE BRACKET SHOE USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcDiscreteAccessoryType", ("PredefinedType",)),
    "IfcOpeningElement": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "OPENING RECESS USERDEFINED NOTDEFINED "
            ).split()),
        },
        None, ()),
    "IfcVirtualElement": (
        (),
        {},
        None, ()),
    "IfcShadingDevice": (
        ("PredefinedType",),
        {
            "PredefinedType": frozenset((
                "JALOUSIE SHUTTER AWNING USERDEFINED NOTDEFINED "
            ).split()),
        },
        "IfcShadingDeviceType", ("PredefinedType",)),
}

#: {clase: (conjunto normalizado, cantidades que admite)}; el resto va a ARQ_Cantidades
CANTIDADES = {
    "IfcWall": ("Qto_WallBaseQuantities", frozenset((
        "GrossFootprintArea GrossSideArea GrossVolume GrossWeight Height Length NetFootprintArea NetSideArea "
        "NetVolume NetWeight Width "
    ).split())),
    "IfcColumn": ("Qto_ColumnBaseQuantities", frozenset((
        "CrossSectionArea GrossSurfaceArea GrossVolume GrossWeight Length NetSurfaceArea NetVolume NetWeight "
        "OuterSurfaceArea "
    ).split())),
    "IfcBeam": ("Qto_BeamBaseQuantities", frozenset((
        "CrossSectionArea GrossSurfaceArea GrossVolume GrossWeight Length NetSurfaceArea NetVolume NetWeight "
        "OuterSurfaceArea "
    ).split())),
    "IfcMember": ("Qto_MemberBaseQuantities", frozenset((
        "CrossSectionArea GrossSurfaceArea GrossVolume GrossWeight Length NetSurfaceArea NetVolume NetWeight "
        "OuterSurfaceArea "
    ).split())),
    "IfcSlab": ("Qto_SlabBaseQuantities", frozenset((
        "Depth GrossArea GrossVolume GrossWeight Length NetArea NetVolume NetWeight Perimeter Width "
    ).split())),
    "IfcRoof": ("Qto_RoofBaseQuantities", frozenset((
        "GrossArea NetArea ProjectedArea "
    ).split())),
    "IfcRailing": ("Qto_RailingBaseQuantities", frozenset((
        "Length "
    ).split())),
    "IfcCovering": ("Qto_CoveringBaseQuantities", frozenset((
        "GrossArea NetArea Width "
    ).split())),
    "IfcBuildingElementProxy": ("Qto_BuildingElementProxyQuantities", frozenset((
        "NetSurfaceArea NetVolume "
    ).split())),
    "IfcDoor": ("Qto_DoorBaseQuantities", frozenset((
        "Area Height Perimeter Width "
    ).split())),
    "IfcWindow": ("Qto_WindowBaseQuantities", frozenset((
        "Area Height Perimeter Width "
    ).split())),
    "IfcSpace": ("Qto_SpaceBaseQuantities", frozenset((
        "FinishCeilingHeight FinishFloorHeight GrossCeilingArea GrossFloorArea GrossPerimeter GrossVolume "
        "GrossWallArea Height NetCeilingArea NetFloorArea NetPerimeter NetVolume NetWallArea "
    ).split())),
    "IfcSanitaryTerminal": ("Qto_SanitaryTerminalBaseQuantities", frozenset((
        "GrossWeight "
    ).split())),
    "IfcElectricAppliance": ("Qto_ElectricApplianceBaseQuantities", frozenset((
        "GrossWeight "
    ).split())),
    "IfcElectricDistributionBoard": ("Qto_ElectricDistributionBoardBaseQuantities", frozenset((
        "GrossWeight NumberOfCircuits "
    ).split())),
    "IfcBoiler": ("Qto_BoilerBaseQuantities", frozenset((
        "GrossWeight NetWeight TotalSurfaceArea "
    ).split())),
    "IfcSpaceHeater": ("Qto_SpaceHeaterBaseQuantities", frozenset((
        "GrossWeight Length NetWeight "
    ).split())),
    "IfcUnitaryEquipment": ("Qto_UnitaryEquipmentBaseQuantities", frozenset((
        "GrossWeight "
    ).split())),
    "IfcPipeSegment": ("Qto_PipeSegmentBaseQuantities", frozenset((
        "GrossCrossSectionArea GrossWeight Length NetCrossSectionArea NetWeight OuterSurfaceArea "
    ).split())),
    "IfcOpeningElement": ("Qto_OpeningElementBaseQuantities", frozenset((
        "Area Depth Height Volume Width "
    ).split())),
}

#: medida de cada propiedad normalizada; «ENUM»: enumerado
PROPIEDADES = {
    "Pset_WallCommon": {
        "Reference": "IfcIdentifier", "Status": "ENUM", "AcousticRating": "IfcLabel", "FireRating": "IfcLabel",
        "Combustible": "IfcBoolean", "SurfaceSpreadOfFlame": "IfcLabel",
        "ThermalTransmittance": "IfcThermalTransmittanceMeasure", "IsExternal": "IfcBoolean",
        "LoadBearing": "IfcBoolean", "ExtendToStructure": "IfcBoolean", "Compartmentation": "IfcBoolean",
    },
    "Pset_ColumnCommon": {
        "Reference": "IfcIdentifier", "Status": "ENUM", "Slope": "IfcPlaneAngleMeasure",
        "Roll": "IfcPlaneAngleMeasure", "IsExternal": "IfcBoolean",
        "ThermalTransmittance": "IfcThermalTransmittanceMeasure", "LoadBearing": "IfcBoolean",
        "FireRating": "IfcLabel",
    },
    "Pset_BeamCommon": {
        "Reference": "IfcIdentifier", "Status": "ENUM", "Span": "IfcPositiveLengthMeasure",
        "Slope": "IfcPlaneAngleMeasure", "Roll": "IfcPlaneAngleMeasure", "IsExternal": "IfcBoolean",
        "ThermalTransmittance": "IfcThermalTransmittanceMeasure", "LoadBearing": "IfcBoolean",
        "FireRating": "IfcLabel",
    },
    "Pset_MemberCommon": {
        "Reference": "IfcIdentifier", "Status": "ENUM", "Span": "IfcPositiveLengthMeasure",
        "Slope": "IfcPlaneAngleMeasure", "Roll": "IfcPlaneAngleMeasure", "IsExternal": "IfcBoolean",
        "ThermalTransmittance": "IfcThermalTransmittanceMeasure", "LoadBearing": "IfcBoolean",
        "FireRating": "IfcLabel",
    },
    "Pset_SlabCommon": {
        "Reference": "IfcIdentifier", "Status": "ENUM", "AcousticRating": "IfcLabel", "FireRating": "IfcLabel",
        "PitchAngle": "IfcPlaneAngleMeasure", "Combustible": "IfcBoolean", "SurfaceSpreadOfFlame": "IfcLabel",
        "Compartmentation": "IfcBoolean", "IsExternal": "IfcBoolean",
        "ThermalTransmittance": "IfcThermalTransmittanceMeasure", "LoadBearing": "IfcBoolean",
    },
    "Pset_RoofCommon": {
        "Reference": "IfcIdentifier", "Status": "ENUM", "AcousticRating": "IfcLabel", "IsExternal": "IfcBoolean",
        "ThermalTransmittance": "IfcThermalTransmittanceMeasure", "FireRating": "IfcLabel",
    },
    "Pset_StairCommon": {
        "Reference": "IfcIdentifier", "Status": "ENUM", "NumberOfRiser": "IfcCountMeasure",
        "NumberOfTreads": "IfcCountMeasure", "RiserHeight": "IfcPositiveLengthMeasure",
        "TreadLength": "IfcPositiveLengthMeasure", "NosingLength": "IfcLengthMeasure",
        "WalkingLineOffset": "IfcPositiveLengthMeasure", "TreadLengthAtOffset": "IfcPositiveLengthMeasure",
        "TreadLengthAtInnerSide": "IfcPositiveLengthMeasure", "WaistThickness": "IfcPositiveLengthMeasure",
        "RequiredHeadroom": "IfcPositiveLengthMeasure", "HandicapAccessible": "IfcBoolean",
        "HasNonSkidSurface": "IfcBoolean", "IsExternal": "IfcBoolean",
        "ThermalTransmittance": "IfcThermalTransmittanceMeasure", "FireRating": "IfcLabel", "FireExit": "IfcBoolean",
    },
    "Pset_RampCommon": {
        "Reference": "IfcIdentifier", "Status": "ENUM", "RequiredHeadroom": "IfcPositiveLengthMeasure",
        "RequiredSlope": "IfcPlaneAngleMeasure", "HandicapAccessible": "IfcBoolean",
        "HasNonSkidSurface": "IfcBoolean", "FireExit": "IfcBoolean", "IsExternal": "IfcBoolean",
        "ThermalTransmittance": "IfcThermalTransmittanceMeasure", "FireRating": "IfcLabel",
    },
    "Pset_RailingCommon": {
        "Reference": "IfcIdentifier", "Status": "ENUM", "Height": "IfcPositiveLengthMeasure",
        "Diameter": "IfcPositiveLengthMeasure", "IsExternal": "IfcBoolean",
    },
    "Pset_CoveringCommon": {
        "Reference": "IfcIdentifier", "Status": "ENUM", "AcousticRating": "IfcLabel",
        "FlammabilityRating": "IfcLabel", "FragilityRating": "IfcLabel", "Combustible": "IfcBoolean",
        "SurfaceSpreadOfFlame": "IfcLabel", "Finish": "IfcText", "IsExternal": "IfcBoolean",
        "ThermalTransmittance": "IfcThermalTransmittanceMeasure", "FireRating": "IfcLabel",
    },
    "Pset_DoorCommon": {
        "Reference": "IfcIdentifier", "Status": "ENUM", "FireRating": "IfcLabel", "AcousticRating": "IfcLabel",
        "SecurityRating": "IfcLabel", "DurabilityRating": "IfcLabel", "HygrothermalRating": "IfcLabel",
        "WaterTightnessRating": "IfcLabel", "MechanicalLoadRating": "IfcLabel", "WindLoadRating": "IfcLabel",
        "Infiltration": "IfcVolumetricFlowRateMeasure", "IsExternal": "IfcBoolean",
        "ThermalTransmittance": "IfcThermalTransmittanceMeasure", "GlazingAreaFraction": "IfcPositiveRatioMeasure",
        "HandicapAccessible": "IfcBoolean", "FireExit": "IfcBoolean", "HasDrive": "IfcBoolean",
        "SelfClosing": "IfcBoolean", "SmokeStop": "IfcBoolean",
    },
    "Pset_WindowCommon": {
        "Reference": "IfcIdentifier", "Status": "ENUM", "AcousticRating": "IfcLabel", "FireRating": "IfcLabel",
        "SecurityRating": "IfcLabel", "IsExternal": "IfcBoolean", "Infiltration": "IfcVolumetricFlowRateMeasure",
        "ThermalTransmittance": "IfcThermalTransmittanceMeasure", "GlazingAreaFraction": "IfcPositiveRatioMeasure",
        "HasSillExternal": "IfcBoolean", "HasSillInternal": "IfcBoolean", "HasDrive": "IfcBoolean",
        "SmokeStop": "IfcBoolean", "FireExit": "IfcBoolean", "WaterTightnessRating": "IfcLabel",
        "MechanicalLoadRating": "IfcLabel", "WindLoadRating": "IfcLabel",
    },
    "Pset_ShadingDeviceCommon": {
        "Reference": "IfcIdentifier", "Status": "ENUM", "MechanicalOperated": "IfcBoolean",
        "SolarTransmittance": "IfcPositiveRatioMeasure", "SolarReflectance": "IfcPositiveRatioMeasure",
        "VisibleLightTransmittance": "IfcPositiveRatioMeasure", "VisibleLightReflectance": "IfcPositiveRatioMeasure",
        "ThermalTransmittance": "IfcThermalTransmittanceMeasure", "IsExternal": "IfcBoolean",
        "Roughness": "IfcLabel", "SurfaceColor": "IfcLabel",
    },
    "Pset_SpaceCommon": {
        "Reference": "IfcIdentifier", "IsExternal": "IfcBoolean", "GrossPlannedArea": "IfcAreaMeasure",
        "NetPlannedArea": "IfcAreaMeasure", "PubliclyAccessible": "IfcBoolean", "HandicapAccessible": "IfcBoolean",
    },
    "Pset_BuildingElementProxyCommon": {
        "Reference": "IfcIdentifier", "Status": "ENUM", "IsExternal": "IfcBoolean",
        "ThermalTransmittance": "IfcThermalTransmittanceMeasure", "LoadBearing": "IfcBoolean",
        "FireRating": "IfcLabel",
    },
    "Pset_TransportElementElevator": {
        "FireFightingLift": "IfcBoolean", "ClearWidth": "IfcPositiveLengthMeasure",
        "ClearDepth": "IfcPositiveLengthMeasure", "ClearHeight": "IfcPositiveLengthMeasure",
    },
    "Pset_BuildingCommon": {
        "Reference": "IfcIdentifier", "BuildingID": "IfcIdentifier", "IsPermanentID": "IfcBoolean",
        "ConstructionMethod": "IfcLabel", "FireProtectionClass": "IfcLabel", "SprinklerProtection": "IfcBoolean",
        "SprinklerProtectionAutomatic": "IfcBoolean", "OccupancyType": "IfcLabel",
        "GrossPlannedArea": "IfcAreaMeasure", "NetPlannedArea": "IfcAreaMeasure", "NumberOfStoreys": "IfcInteger",
        "YearOfConstruction": "IfcLabel", "YearOfLastRefurbishment": "IfcLabel", "IsLandmarked": "IfcLogical",
    },
}
