# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: contrasta ambos escritores con el contrato intacto y una escena IGZ compartida.
import argparse
import hashlib
import json
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ingetrazo", required=True, type=Path)
    parser.add_argument("--extension", required=True, type=Path)
    parser.add_argument("--contrato", required=True, type=Path)
    parser.add_argument("--salida", required=True, type=Path)
    parser.add_argument("--escena", type=Path)
    parser.add_argument("--clases-reales", action="store_true")
    parser.add_argument("--schema", choices=("IFC4", "IFC4X3_ADD2"), default="IFC4")
    args = parser.parse_args()
    sys.path[:0] = [str(args.ingetrazo.resolve()), str(args.extension.resolve())]
    import arquitectura_bim as extension
    import ifcopenshell
    import ifcopenshell.geom
    import ifcopenshell.util.element
    import ifcopenshell.util.shape
    import ifcopenshell.validate
    from core.bim import collect_objects
    from core.ifc_identity import element_guids
    from core.scene import Scene
    from formats.ifc import save_ifc
    from formats.igz import save_scene, load_into

    contrato = extension.read_contract(str(args.contrato))
    huella_contrato = hashlib.sha256(args.contrato.read_bytes()).hexdigest()
    if args.escena:
        scene = Scene()
        load_into(scene, args.escena)
    else:
        scene = extension.build_scene(contrato)
    extension.check_scene(scene, contrato)
    fuente = {elemento["id"]: elemento for elemento in contrato["elements"]}
    tags_antes = json.dumps([g.ifc for g in scene.groups], sort_keys=True)
    objetos = collect_objects(scene)
    guids = element_guids(scene, objetos)
    args.salida.mkdir(parents=True, exist_ok=True)
    save_scene(scene, args.salida / "escena.igz")
    ruta_ifc = args.salida / "modelo.ifc"
    save_ifc(scene, ruta_ifc, schema=args.schema)
    assert json.dumps([g.ifc for g in scene.groups], sort_keys=True) == tags_antes
    assert hashlib.sha256(args.contrato.read_bytes()).hexdigest() == huella_contrato
    logger = ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(str(ruta_ifc), logger, express_rules=True)
    assert not logger.statements, logger.statements
    model = ifcopenshell.open(str(ruta_ifc))
    settings = ifcopenshell.geom.settings()
    settings.set(settings.USE_WORLD_COORDS, True)
    resultados = []
    for obj, guid in zip(objetos, guids):
        grupo = obj["group"]
        identidad = grupo.ext["arquitectura"]["source_id"]
        elemento = fuente[identidad]
        declaracion = elemento["psets"]["ARQ_Mobiliario"]
        clase = declaracion["ClaseIFCDeclarada"]
        admitida = clase in {
            "IfcFurniture",
            "IfcFurnishingElement",
            "IfcSanitaryTerminal",
            "IfcElectricAppliance",
        }
        entidad = model.by_guid(guid)
        assert entidad.is_a() == (
            clase if args.clases_reales and admitida else "IfcBuildingElementProxy"
        )
        forma = ifcopenshell.geom.create_shape(settings, entidad)
        volumen = abs(ifcopenshell.util.shape.get_volume(forma.geometry))
        tolerancia = max(1e-5, extension._float32_volume_tolerance(elemento) * 5)
        assert abs(volumen - elemento["volume"]) <= tolerancia
        contenedor = ifcopenshell.util.element.get_container(entidad)
        assert contenedor.Name == elemento["level"]
        psets = ifcopenshell.util.element.get_psets(entidad)
        if args.clases_reales and admitida:
            assert psets["ARQ_Mobiliario"]["ClaseIFCDeclarada"] == clase
            material = ifcopenshell.util.element.get_material(entidad)
            assert material.Name == elemento["material"]
            for nombre, valor in elemento["quantities"].items():
                assert abs(psets["BaseQuantities"][nombre] - valor) <= 5.1e-7
            if clase == "IfcFurnishingElement":
                assert len(entidad) == 8
            elif declaracion.get("TipoIFCDeclarado"):
                assert entidad.PredefinedType == declaracion["TipoIFCDeclarado"]
            if declaracion.get("TipoPersonalizado"):
                assert entidad.ObjectType == declaracion["TipoPersonalizado"]
        resultados.append(
            {
                "id": identidad,
                "guid": guid,
                "tipo": elemento["type_name"],
                "clase_declarada": clase,
                "clase_ifc": entidad.is_a(),
                "dentro_del_alcance_t15": admitida,
                "volumen_contrato": elemento["volume"],
                "volumen_ifc": volumen,
            }
        )
    informe = {
        "schema": args.schema,
        "objetos": len(resultados),
        "proxy": len(model.by_type("IfcBuildingElementProxy")),
        "errores_express": len(logger.statements),
        "contrato_sin_cambios": True,
        "etiquetas_sin_cambios": True,
        "sha256_contrato": huella_contrato,
        "elementos": resultados,
    }
    (args.salida / "RESULTADO.json").write_text(
        json.dumps(informe, ensure_ascii=False, indent=2) + "\n"
    )
    print(json.dumps({k: v for k, v in informe.items() if k != "elementos"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
