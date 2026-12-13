# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: prueba la comparación y sus identidades dentro de IngeTrazo real, aislado del core de IngeCAD.
import copy
import json
import os
from pathlib import Path
import sys


def ejecutar(ruta, modo):
    raiz = Path(__file__).resolve().parents[1]
    sys.path[:0] = [os.environ["INGETRAZO_SRC"], str(raiz / "arquitectura_ingetrazo")]
    import arquitectura_bim as extension
    import _arq_metrado as revision
    from core.group import Group, copy_group
    from core.history import (
        History,
        InsertGroupCommand,
        DeleteGroupCommand,
        ScaleGroupCommand,
    )
    from PySide6.QtGui import QVector3D
    from core.scene import Scene
    from formats.igz import load_into, save_scene

    contrato = extension.read_contract(ruta)
    escena = extension.build_scene(contrato)
    save_scene(escena, ruta.with_suffix(".igz"))
    escena = Scene()
    load_into(escena, ruta.with_suffix(".igz"))
    extension.check_scene(escena, contrato)
    original = json.dumps(escena.plugin_data, sort_keys=True)
    etiquetas = [copy.deepcopy(g.ifc) for g in escena.groups]
    historial = History(escena)
    version = escena.version
    informe = revision.revisar(escena)
    assert json.dumps(escena.plugin_data, sort_keys=True) == original
    assert [g.ifc for g in escena.groups] == etiquetas and escena.version == version
    # La comparación se ensaya con la publicación actual, sin desactivar sus invariantes.
    assert informe["version_ingetrazo"] == "0.6.5.1"
    muro = next(g for g in escena.groups if g.ifc["class"] == "IfcWall")
    identidad = muro.ext["arquitectura"]["source_id"]
    if modo == "cantidades":
        import ifcopenshell
        import ifcopenshell.util.element
        import ifcopenshell.validate
        from formats.ifc import save_ifc

        save_ifc(escena, str(ruta.with_suffix(".ifc")))
        modelo = ifcopenshell.open(str(ruta.with_suffix(".ifc")))
        registro = ifcopenshell.validate.json_logger()
        ifcopenshell.validate.validate(modelo, registro, express_rules=True)
        assert not registro.statements, registro.statements
        for fila in informe["filas"]:
            if fila["nativo"] is None:
                continue
            entidad = modelo.by_guid(fila["global_id"])
            juegos = ifcopenshell.util.element.get_psets(entidad, qtos_only=True)
            valores = {k: v for juego in juegos.values() for k, v in juego.items()}
            assert valores[fila["cantidad"]] == fila["nativo"]
        areas = [
            f
            for f in informe["filas"]
            if f["clase"] == "IfcCovering" and f["cantidad"] == "NetArea"
        ]
        assert len(areas) == 2 and all(f["estado"] == "diferente" for f in areas)
        assert any(i["estado"] == "capas_pendientes" for i in informe["incidencias"])
        revision.guardar_csv(informe, ruta.with_suffix(".csv"))
        print(json.dumps(informe, ensure_ascii=False))
    elif modo == "copias":
        copia = copy_group(muro)
        copia.name = "Copia del muro"
        assert historial.execute(InsertGroupCommand(copia))
        nuevo = revision.revisar(escena)
        filas = [f for f in nuevo["filas"] if f["source_id"] == identidad]
        guids = {f["global_id"] for f in filas}
        assert len(guids) == 2
        assert any(i["estado"] == "varias_instancias" for i in nuevo["incidencias"])
        for guid in guids:
            assert not revision.seleccionar(escena, [guid])
            assert len(escena.selection) == 1 and escena.selection <= {muro, copia}
        assert revision.seleccionar(escena, ["GlobalId inexistente"])
        print(
            json.dumps(
                {"copias": 2, "identidades_ifc": len(guids), "seleccion_exacta": True}
            )
        )
    elif modo == "ausente":
        assert historial.execute(DeleteGroupCommand(muro))
        nuevo = revision.revisar(escena)
        ausentes = [f for f in nuevo["filas"] if f["estado"] == "objeto_ausente"]
        assert len(ausentes) == 1 and ausentes[0]["source_id"] == identidad
        assert ausentes[0]["nativo"] is None
        print(json.dumps({"objeto_ausente": identidad}))
    elif modo == "pendiente":
        muro.ext["arquitectura_pending"] = True
        nuevo = revision.revisar(escena)
        assert any(
            i["estado"] == "sincronizacion_pendiente" for i in nuevo["incidencias"]
        )
        print(json.dumps({"pendiente_identificado": True}))
    elif modo == "escala":
        assert historial.execute(ScaleGroupCommand(muro, QVector3D(0, 0, 0), 2))
        nuevo = revision.revisar(escena)
        volumen = next(
            f
            for f in nuevo["filas"]
            if f["source_id"] == identidad and f["cantidad"] == "GrossVolume"
        )
        assert volumen["estado"] == "diferente", volumen
        assert abs(volumen["nativo"] - volumen["referencia"] * 8) < 1e-5
        assert historial.undo()
        restaurado = revision.revisar(escena)
        assert restaurado["filas"] == informe["filas"]
        assert historial.redo()
        assert revision.revisar(escena)["filas"] == nuevo["filas"]
        print(json.dumps({"escala_detectada": True, "deshacer_rehacer": True}))
    elif modo == "ajeno":
        ajeno = copy_group(muro)
        ajeno.name = "Otro modelo"
        ajeno.ifc["name"] = "Otro modelo"
        ajeno.ext = {}
        assert historial.execute(InsertGroupCommand(ajeno))
        nuevo = revision.revisar(escena)
        assert nuevo["objetos_arquitectura"] == informe["objetos_arquitectura"]
        assert nuevo["objetos_nativos"] == informe["objetos_nativos"] + 1
        assert not any(f["nombre"] == "Otro modelo" for f in nuevo["filas"])
        print(json.dumps({"modelo_ajeno_excluido": True}))
    elif modo.startswith("usd"):
        import zipfile
        import _arq_presentacion as salida
        from formats import usd
        from core.mesh import Mesh

        destino = ruta.with_suffix(".usdz")
        if modo == "usd":
            capa, _imagenes = usd.build_layer(escena, "textures")
            salida.exportar_usdz(escena, destino)
            with zipfile.ZipFile(destino) as archivo:
                assert archivo.testzip() is None
                assert archivo.read(archivo.namelist()[0]).decode() == capa
            assert "metersPerUnit = 1" in capa and 'upAxis = "Z"' in capa
            assert json.dumps(escena.plugin_data, sort_keys=True) == original
            assert [g.ifc for g in escena.groups] == etiquetas
            print(
                json.dumps(
                    {
                        "usd_nativo": True,
                        "geometria_identica": True,
                        "modelo_intacto": True,
                    }
                )
            )
        elif modo == "usd_fallo":
            destino.write_bytes(b"Archivo anterior")
            escribir = usd.save_usdz

            def fallar(_escena, temporal):
                Path(temporal).write_bytes(b"Archivo incompleto")
                raise OSError("Fallo de escritura simulado")

            usd.save_usdz = fallar
            try:
                salida.exportar_usdz(escena, destino)
            except OSError:
                pass
            else:
                raise AssertionError("Debía detectar el fallo de escritura")
            finally:
                usd.save_usdz = escribir
            assert destino.read_bytes() == b"Archivo anterior"
            print(json.dumps({"archivo_anterior_conservado": True}))
        else:
            escena.groups.remove(muro)
            raiz = Group(Mesh(), name="Contenedor de ensayo")
            raiz.children = [muro]
            muro.name = "Oculto_para_ensayo"
            muro.hidden = True
            escena.groups.append(raiz)
            nativo = ruta.with_name("escritor_nativo.usdz")
            usd.save_usdz(escena, nativo)
            with zipfile.ZipFile(nativo) as archivo:
                texto = archivo.read(archivo.namelist()[0]).decode()
                # El escritor actual ya omite los hijos ocultos del contenedor.
                assert "Oculto_para_ensayo" not in texto
            try:
                salida.exportar_usdz(escena, destino)
            except ValueError as error:
                assert "ocultos" in str(error)
            else:
                raise AssertionError(
                    "La extensión no debe exportar los elementos ocultos inadvertidamente"
                )
            assert not destino.exists()
            print(
                json.dumps(
                    {
                        "nativo_omite_ocultos": True,
                        "exportacion_ambigua_impedida": True,
                    }
                )
            )
    elif modo == "ficha":
        from types import SimpleNamespace
        from PySide6.QtWidgets import QApplication
        import _arq_revision as interfaz
        import _arq_presentacion as presentacion

        app_qt = QApplication.instance() or QApplication([])

        class Vista:
            def notify_scene_changed(self):
                pass

            def update(self):
                pass

        app = SimpleNamespace(window=None, scene=escena, viewport=Vista())
        dialogo = interfaz.formulario(app, revision, presentacion)
        controles = dialogo._arq
        assert controles["tabla"].rowCount() > 0
        filas_diferentes = controles["tabla"].rowCount()
        controles["filtro"].setChecked(False)
        assert controles["tabla"].rowCount() >= filas_diferentes
        controles["tabla"].setCurrentCell(0, 0)
        controles["seleccionar"].click()
        assert len(escena.selection) == 1
        dialogo.reject()
        dialogo.deleteLater()
        from PySide6.QtCore import QCoreApplication, QEvent

        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        app_qt.processEvents()
        assert json.dumps(escena.plugin_data, sort_keys=True) == original
        print(
            json.dumps(
                {"ficha": True, "seleccion_por_guid": True, "documento_intacto": True}
            )
        )
    else:
        raise ValueError("Escenario desconocido: " + modo)


if __name__ == "__main__":
    ejecutar(Path(sys.argv[1]), sys.argv[2])
