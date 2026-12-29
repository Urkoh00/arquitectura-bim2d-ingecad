# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: congela las órdenes y comprueba fuentes reales, unidades y ciclos de edición.
import ast
import json
from copy import deepcopy
from pathlib import Path

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_auditoria3_p3_modelo_completo import modelo_completo
from tests.test_wall_tools import Session

plugin = integracion.plugin
BASE = json.loads(
    (Path(__file__).parent / "datos/auditoria3_v70_inventario.json").read_text()
)


def test_ordenes_ayuda_y_perfiles_conservan_el_inventario(plugin):
    ordenes = set(plugin.tools) | set(plugin.commands)
    # Las órdenes autorizadas se añaden sin perder las de la auditoría histórica.
    nuevas = {"CREARSIMILARARQ", "PERSPECTIVAARQ", "-PERSPECTIVAARQ", "TIPOLOGIAS", "-TIPOLOGIAS"}
    # v1.49.02-v1.49.05: datos de partida, cara exterior, HE global y cumplimiento CTE. Son del
    # perfil térmico, pero filtrar_ordenes conserva su nombre en los demás (explica por qué no corren).
    nuevas_todas = nuevas | {"PROYECTOARQ", "-PROYECTOARQ", "CARAEXTERIOR", "HEGLOBAL", "-HEGLOBAL",
                             "CUMPLIMIENTOCTE", "-CUMPLIMIENTOCTE", "ESCALERAARQ", "-ESCALERAARQ",
                             "FASEARQ", "VISTAFASESARQ",
                             # v1.49.13: VERTPOLY y CURVAS3D tienen ficha; el trazado
                             # punto a punto pasa a sus variantes con guion.
                             "-VERTPOLY", "-VERTICES", "-CURVAS3D",
                             # v1.49.14: utilidades traducidas de las rutinas LISP del usuario.
                             "FORMATO", "SOLAR",
                             # v1.49.22: series interiores y gestor, con variantes sin ventanas.
                             "ALZADOSRECINTO", "-ALZADOSRECINTO", "VISTASARQ", "-VISTASARQ",
                             # v1.49.27: unidad de uso de los recintos y caudales del DB-HS 3.
                             "UNIDADUSO", "VENTILACIONARQ",
                             # v1.49.28: ascensor BIM y resistencia al fuego.
                             "ASCENSORARQ", "-ASCENSORARQ", "BAJANTEARQ", "-BAJANTEARQ", "FUEGOARQ",
                             # v1.49.29: datos declarados de radón, fachadas, instalaciones y bomberos.
                             "DATOSCTE", "-DATOSCTE",
                             # v1.49.30: clases de vidrios y suelos.
                             "CLASESSUA",
                             # v1.49.32: iluminación de los recintos.
                             "ILUMINACIONARQ", "-ILUMINACIONARQ",
                             # v1.49.33: mediciones en BC3.
                             "MEDICIONESARQ", "-MEDICIONESARQ",
                             # v1.49.35: hacer de una vez lo que se hacía pieza a pieza.
                             "COPIARPLANTA", "-COPIARPLANTA", "COTAEXTERIOR", "ETIQUETAARQ",
                             # v1.49.38: piezas de la cubierta y cotas de las vistas.
                             "VENTANATEJADO", "-VENTANATEJADO", "BUHARDILLA", "-BUHARDILLA", "COTASVISTA",
                             # v1.49.40: balcones que sombrean los huecos.
                             "BALCON", "-BALCON",
                             # v1.49.41: obstáculos remotos de sombra.
                             "OBSTACULOARQ", "-OBSTACULOARQ",
                             # v1.49.43: cota de un muro a su vecino, con candado.
                             "COTAVECINO", "FICHAARQ", "-FICHAARQ", "PUNTOESCALERA",
                             # v1.49.45: guías de construcción por grupos.
                             "GUIA", "GUIAS",
                             # v1.49.46: rampas BIM.
                             "RAMPAARQ", "-RAMPAARQ",
                             # v1.49.49: dos muros en esquina de una vez.
                             "ESQUINAMURO",
                             # v1.49.50: isometrías del edificio, sin cuadros.
                             "ISOMETRIAARQ",
                             # v1.49.51: borde de un lado del forjado, sin cuadros.
                             "BORDEFORJADO", "CAZOLETA",
                             # v1.49.56: preselección de soluciones por clima, con su variante.
                             "PRESELECCIONHE", "-PRESELECCIONHE",
                             # v1.49.58: expediente para la memoria, sin cuadros.
                             "EXPEDIENTEARQ", "-EXPEDIENTEARQ",
                             "PROYECCIONESARQ", "-PROYECCIONESARQ", "-AYUDAARQ",
                             "SELECCIONARQ", "-SELECCIONARQ", "COTACADENA", "-COTACADENA",
                                 "COTAPENDIENTE", "-COTAPENDIENTE",
                                 # v1.49.74: ficha trazable del dueño HE, con ruta escrita.
                                 "FICHAENERGIA", "-FICHAENERGIA"}
    # v1.49.07: se retiran ARQMIGRAR y las heredadas sin datos BIM PUERTA, VENTANA, ESCALERA y TRAMA;
    # v1.49.09: también CAMARA y SUPERFICIE (la superficie útil la da SUPERFICIES).
    retiradas = {"ARQMIGRAR", "PUERTA", "VENTANA", "ESCALERA", "TRAMA", "CAMARA", "SUPERFICIE",
                 # v1.49.27: las últimas órdenes heredadas sin terminar.
                 "ARMARIO", "ELEMENTOS", "HIPERVINCULO", "URL", "LISTATEXTOS", "SELATRIB"}
    assert ordenes == (set(BASE["ordenes"]) - retiradas) | nuevas_todas
    assert modulo(plugin, "ayuda").ordenes() == (set(BASE["ayuda"]) - retiradas) | nuevas_todas
    assert modulo(plugin, "ayuda").ordenes() == ordenes
    perfiles = modulo(plugin, "perfiles")
    for perfil in perfiles.ORDEN:
        herramientas, comandos = perfiles.filtrar_ordenes(
            plugin.tools, plugin.commands, perfil
        )
        esperadas = (set(BASE["perfiles"][perfil]) - retiradas) | nuevas_todas
        assert set(herramientas) | set(comandos) == esperadas
    edicion = modulo(plugin, "linea_edicion")
    assert set(edicion.TIPOS_EDITABLES) == set(BASE["tipos_edicion"])
    arbol = ast.parse(Path(edicion.__file__).read_text(encoding="utf-8"))
    comparados = {
        n.value
        for n in ast.walk(arbol)
        if isinstance(n, ast.Constant) and isinstance(n.value, str)
    }
    assert set(edicion.TIPOS_EDITABLES) <= comparados


def test_campos_obligatorios_cubren_fuentes_reales_y_roundtrip(plugin):
    sesion = modelo_completo(plugin)
    esquemas = modulo(plugin, "esquemas_modelo")
    unidades = modulo(plugin, "unidades_exportacion")
    vistos = set()
    for entidad in sesion.document.doc.modelspace():
        datos = sesion.meta(entidad)
        if not datos or datos.get("kind") not in esquemas.ESQUEMAS:
            continue
        assert not esquemas.faltantes(datos), (datos["kind"], esquemas.faltantes(datos))
        vistos.add(datos["kind"])
        original = deepcopy(datos)
        recuperado = unidades.escalar_datos(unidades.escalar_datos(datos, 0.001), 1000)
        assert datos == original
        assert recuperado["id"] == datos["id"]
        for clave in ("width", "height", "thickness", "base"):
            if clave in datos:
                assert recuperado[clave] == pytest.approx(datos[clave])
    assert {
        "wall",
        "column",
        "opening",
        "space",
        "slab",
        "roof",
        "arq_view",
        "furniture",
    } <= vistos


def test_todos_los_derivados_de_cubierta_resuelven_su_fuente(plugin):
    sesion = modelo_completo(plugin)
    cad = modulo(plugin, "cubiertas_cad")
    resolver = modulo(plugin, "arq_properties").resolve_arch_entity
    entidad = next(
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") == "roof"
    )
    for tipo in cad.DERIVADOS:
        derivada = sesion.document.doc.modelspace().add_point((0, 0))
        modulo(plugin, "architectural")._xdata(
            sesion.document.doc.modelspace(),
            derivada,
            {"kind": tipo, "roof_id": sesion.meta(entidad)["id"]},
        )
        assert resolver(sesion.document, derivada) == (entidad, "")


@pytest.mark.parametrize("tipo", ("wall", "column"))
def test_tres_ciclos_de_edicion_conservan_identidad_y_xdata(plugin, tipo):
    sesion = Session(plugin)
    arq = modulo(plugin, "architectural_v10")
    if tipo == "wall":
        orden = arq.create_wall((0, 0), (4, 0), 0.2, 3)
    else:
        orden = modulo(plugin, "columns").column_command(
            (6, 0),
            {"shape": "rect", "width": 0.3, "depth": 0.4, "height": 3, "base": 0},
        )
    sesion.history.execute(orden)
    entidad = orden.entity
    antes = deepcopy(sesion.meta(entidad))
    if tipo == "wall":
        cambio = arq.edit_wall(entidad, height=3.5)
    else:
        cambio = modulo(plugin, "columns").EditColumnCommand(entidad, {"height": 3.5})
    sesion.history.execute(cambio)
    despues = deepcopy(sesion.meta(entidad))
    assert despues["id"] == antes["id"] and despues["height"] == 3.5
    for _ in range(3):
        sesion.history.undo()
        assert sesion.meta(entidad) == antes
        sesion.history.redo()
        assert sesion.meta(entidad) == despues
