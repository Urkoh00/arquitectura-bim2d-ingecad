# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: prueba la biblioteca física completa en DXF, contrato, IngeTrazo, IGZ e IFC experimental.
import json
import os
from pathlib import Path
import subprocess
import sys

RAIZ = Path(__file__).resolve().parents[1]


def anfitrion(ruta):
    sys.path[:0] = [os.environ["INGETRAZO_SRC"], str(RAIZ / "arquitectura_ingetrazo")]
    import arquitectura_bim as extension
    import ifcopenshell
    import ifcopenshell.geom
    import ifcopenshell.util.shape
    import ifcopenshell.validate
    from core.scene import Scene
    from core.ifc_identity import stable_guid
    from formats.igz import save_scene, load_into
    from formats.ifc import save_ifc

    contrato = extension.read_contract(str(ruta))
    escena = extension.build_scene(contrato)
    extension.check_scene(escena, contrato)
    assert all(g.layer == "ARQ-MOBILIARIO" for g in escena.groups)
    save_scene(escena, ruta.with_suffix(".igz"))
    releida = Scene()
    load_into(releida, ruta.with_suffix(".igz"))
    extension.check_scene(releida, contrato)
    save_ifc(releida, str(ruta.with_suffix(".ifc")))
    modelo = ifcopenshell.open(str(ruta.with_suffix(".ifc")))
    registro = ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(modelo, registro, express_rules=True)
    assert not registro.statements, registro.statements
    fuentes = {e["id"]: e for e in contrato["elements"]}
    errores = []
    for grupo in releida.groups:
        identidad = grupo.ext["arquitectura_ingecad"]["source_id"]
        fuente = fuentes[identidad]
        guid = stable_guid(releida.ifc_namespace, "element", "group", grupo.uid)
        cuerpo = ifcopenshell.geom.create_shape(
            ifcopenshell.geom.settings(), modelo.by_guid(guid)
        )
        volumen = abs(ifcopenshell.util.shape.get_volume(cuerpo.geometry))
        error = abs(volumen - fuente["volume"])
        assert error <= max(1e-5, extension._float32_volume_tolerance(fuente) * 5), (
            identidad,
            error,
        )
        errores.append(error)
    return {
        "objetos": len(fuentes),
        "proxy_ifc": len(modelo.by_type("IfcBuildingElementProxy")),
        "errores_express": len(registro.statements),
        "error_maximo_volumen_m3": max(errores),
        "igz_releido": True,
        "clases_especificas": "Intención preservada; exportación mediante proxy explícito",
    }


def preparar(salida):
    sys.path[:0] = [str(RAIZ), os.environ["INGECAD_SRC"]]
    from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo

    sesion = Sesion(cargar_perfil())
    catalogo = modulo("muebles_catalogo")
    salida.mkdir(parents=True, exist_ok=True)
    for indice, tipo in enumerate(catalogo.tipos()):
        datos = catalogo.definicion(tipo)
        modulo("muebles").insertar(
            sesion.ctx, ((indice % 10) * 8, (indice // 10) * 8), datos
        )
    ruta = salida / "biblioteca_r49.arqbim"
    modulo("exchange").write(sesion.document.doc, ruta)
    sesion.document.doc.saveas(salida / "biblioteca_r49.dxf")
    proceso = subprocess.run(
        [sys.executable, "-X", "utf8", "-I", str(Path(__file__).resolve()), "--ingetrazo", str(ruta)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=240,
        check=False,
    )
    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
    resultado = json.loads(proceso.stdout.strip().splitlines()[-1])
    fisicos = sum(not catalogo.definicion(tipo)["solo_2d"] for tipo in catalogo.tipos())
    assert resultado["objetos"] == fisicos and resultado["proxy_ifc"] == fisicos
    resultado["dibujados_2d"] = len(catalogo.tipos())
    resultado["ayudas_excluidas_3d"] = len(catalogo.tipos()) - fisicos
    (salida / "RESULTADO.json").write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2)
    )
    return resultado


if __name__ == "__main__":
    resultado = (
        anfitrion(Path(sys.argv[2]))
        if sys.argv[1] == "--ingetrazo"
        else preparar(Path(sys.argv[1]))
    )
    print(json.dumps(resultado, ensure_ascii=False))
