# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: respuestas sintéticas de aceptación para las órdenes adicionales y sus variantes.
from types import SimpleNamespace

from tests.aceptacion_planos2d import (
    modulo,
    preparar_casa,
    puntos,
    responder,
)
from tests.escenarios_r27 import RESPUESTAS

# Esto describe recorridos, no decide qué órdenes publica el perfil. El inventario
# de aceptación contrasta cada herramienta publicada con estos casos y falla si
# se añade una herramienta sin declarar cómo se ensaya.
CONSULTAS = {"AYUDAARQ", "CUBCSV"}
CONFIGURACION = {"NIVELES", "PARAMETROSARQ", "TIPOSMURO", "NIVELASIGNAR", "TIPOLOGIAS"}
ESPECIALES = {
    "CUBIERTAARQ", "CUBEDIT", "PLUVIALCUBIERTA", "CURVAMURO", "MOVERCARP", "MEMORIACARP", "UNIRMURO",
    "EDITARARQ", "PROPIEDADESARQ", "EDITAREJE", "EDITARCOTA", "BORRARREJILLA",
    "BORRATRAMO", "ESTIRAMURO",
    "PIVOTAMURO", "SUPERFICIES", "LEYENDAARQ",
    "SECCIONARQ", "ALZADOARQ", "PERSPECTIVAARQ", "CREARSIMILARARQ",
    "ALZADOSRECINTO", "VISTASARQ",
    "FASEARQ", "VISTAFASESARQ", "VERTPOLY", "VERTICES", "CURVAS3D", "FORMATO", "SOLAR",
    "UNIDADUSO", "VENTILACIONARQ", "ASCENSORARQ", "BAJANTEARQ", "FUEGOARQ", "CLASESSUA",
    "ILUMINACIONARQ",
    "COPIARPLANTA", "COTAEXTERIOR", "ETIQUETAARQ", "VENTANATEJADO", "BUHARDILLA", "COTASVISTA", "BALCON", "OBSTACULOARQ",
    "COTAVECINO", "FICHAARQ", "PUNTOESCALERA", "GUIA", "GUIAS", "RAMPAARQ", "ESQUINAMURO",
    "ISOMETRIAARQ", "BORDEFORJADO", "CAZOLETA", "COTACADENA", "COTAPENDIENTE",
}
RECORRIDOS = (set(RESPUESTAS) | ESPECIALES) - CONSULTAS


def entregar(herramienta, respuestas):
    for respuesta in respuestas:
        if respuesta == "":
            herramienta.on_enter()
            continue
        if herramienta.on_option(respuesta):
            continue
        componentes = respuesta.split(",")
        assert len(componentes) == 2, (herramienta.name, respuesta)
        herramienta.on_point(tuple(float(valor) for valor in componentes))


def preparar(spec, nombre):
    sesion = preparar_casa(spec)
    base = nombre.lstrip("-")
    if base == "COTACADENA":
        cotas = modulo("cotas")
        sesion.ctx.execute(cotas._StyleCommand(0.2))
        tramo = [((30, 0), (32, 0), (30, 1))]
        sesion.ctx.execute(cotas.dimension_commands(tramo, sesion.document)[0])
        sesion.cota = list(sesion.document.doc.modelspace().query("DIMENSION"))[-1]
    if base in {"EJES", "REJILLA", "PILARESENEJES", "EDITAREJE", "EDITARCOTA", "BORRARREJILLA"}:
        rejilla = sesion.herramienta("EJES")
        rejilla.on_option("x 1x3")
        rejilla.on_option("y 1x4")
        rejilla.on_point((50, 0))
    if base == "COPIARPLANTA":
        niveles = modulo("levels")
        catalogo = niveles.load(sesion.document)
        catalogo["levels"].append({"id": "n1", "name": "Planta primera", "elevation": 3.0})
        niveles.apply(sesion.ctx, catalogo)
    if base in ("HUECOFORJADO", "BORDEFORJADO"):
        forjado = sesion.herramienta("FORJADO")
        puntos(forjado, (30, 0), (36, 0), (36, 5), (30, 5))
        forjado.on_enter()
    if base in {"LINEASAMURO", "CAPASAUTO"}:
        dibujo = sesion.document.doc
        dibujo.layers.new("Muros origen")
        for y in (0.0, 0.2):
            dibujo.modelspace().add_line((100, y), (105, y), dxfattribs={"layer": "Muros origen"})
    if base in {"SUPERFICIES", "UNIDADUSO", "VENTILACIONARQ", "CLASESSUA", "ILUMINACIONARQ"}:
        puntos(sesion.herramienta("RECINTO"), (5, 4))
    if base == 'ALZADOSRECINTO':
        puntos(sesion.herramienta('RECINTO'), (5, 4))
    if base == 'VISTASARQ':
        modulo('vistas_arq').generar(sesion.ctx, {
            'tipo': 'alzado', 'nombre': 'Gestor', 'p': [-1, -2], 'q': [11, -2],
            'lado': [5, 4], 'profundidad': None, 'insert': [20, 0]})
    if base == "UNIRMURO":
        sesion.muro((20, 0), (24, 0))
        sesion.muro((26, 0), (30, 0))
    if base == "ARMARIOBIM":
        sesion.muro((20, 0), (24, 0))
    if base == "ESQUINAMURO":
        sesion.muro((20, 0), (24, 0))
        sesion.muro((25, 1), (25, 5))
    if base == "VISTAFASESARQ":
        fase = sesion.herramienta("FASEARQ")
        fase.on_selection(sesion.entidades("wall")[:1])
        fase.on_option("Demoler")
    if nombre in {"VERTPOLY", "VERTICES"}:
        sesion.parcela = sesion.document.doc.modelspace().add_lwpolyline(
            [(70, 20), (75, 20), (75, 24), (70, 24)], close=True)
    if nombre == "CURVAS3D":
        espacio = sesion.document.doc.modelspace()
        sesion.curvas = [espacio.add_lwpolyline([(70, 20 + k), (74, 21 + k), (78, 20 + k)])
                         for k in range(3)]
    if base == "OBSTACULOARQ":
        sesion.vecino = sesion.document.doc.modelspace().add_lwpolyline(
            [(60, 60), (68, 60), (68, 64), (60, 64)], close=True)
    if base == "CAZOLETA":
        cubiertas = modulo("cubiertas")
        fuente = cubiertas.crear_fuente([(40, 0), (52, 0), (52, 8), (40, 8)], modo="flat", pendiente=0,
                                        nivel_id=modulo("levels").load(sesion.document.doc)["active"])
        sesion.ctx.execute(modulo("cubiertas_cad").crear(cubiertas.resolver(fuente)))
    if base == "GUIAS":
        guias = modulo("guias")
        sesion.ctx.execute(guias.crear(sesion.document, [((50.0, 50.0), 0.0)], "General"))
    if base == "PUNTOESCALERA":
        local = modulo("escalera_tools").en_local([(40.0, 40.0), (43.0, 40.0), (43.0, 42.0)])
        modulo("escalera_tools").insertar(sesion.ctx, local[0], local[1], {
            "stair_type": "trazado", "corner": "compensada", "path": local[2], "risers": 16, "rise": 2.8})
    if base == "CUBIERTAARQ":
        sesion.contorno = sesion.document.doc.modelspace().add_lwpolyline(
            [(20, 20), (26, 20), (26, 26), (20, 26)], close=True
        )
    if base == 'COTASVISTA':
        modulo('vistas_arq').generar(sesion.ctx, {
            'tipo': 'alzado', 'nombre': 'Cotas', 'p': [-1, -2], 'q': [11, -2],
            'lado': [5, 4], 'profundidad': None, 'insert': [20, 0]})
    if base in {"CUBEDIT", "PLUVIALCUBIERTA", "VENTANATEJADO", "BUHARDILLA", "COTAPENDIENTE"}:
        niveles = modulo("levels").load(sesion.document)
        modelo = modulo("cubiertas").crear_fuente(
            [(20, 20), (26, 20), (26, 26), (20, 26)],
            nivel_id=niveles["active"], desfase=3,
        )
        cambio = modulo("cubiertas_cad").crear(modelo)
        modulo("transactions").apply_architectural_change(sesion.ctx, cambio, kind="roof")
        sesion.cubierta = cambio.entity
    return sesion


def ejecutar(sesion, nombre, monkeypatch):
    base = nombre.lstrip("-")
    if base == "COTACADENA":
        herramienta = sesion.herramienta(nombre)
        sesion.servicios.designada = sesion.cota
        herramienta.on_point((31, 1))
        sesion.servicios.designada = None
        puntos(herramienta, (35, 0), (38, 0))
        cotas = list(sesion.document.doc.modelspace().query("DIMENSION"))
        assert len(cotas) == 3
        assert sesion.cota in cotas
        return
    if base == "COTAPENDIENTE":
        herramienta = sesion.herramienta(nombre)
        sesion.servicios.designada = sesion.cubierta
        herramienta.on_point((23, 20))
        sesion.servicios.designada = None
        puntos(herramienta, (23, 20.5), (30, 20))
        cotas = sesion.entidades("arq_slope_dimension")
        assert len(cotas) == 1
        assert "%" in cotas[0].dxf.text
        return
    if base == 'VISTASARQ':
        herramienta = sesion.herramienta(nombre)
        herramienta.on_option('1')
        herramienta.on_option('Actualizar')
        assert sesion.entidades('arq_view')
        return
    if base == 'ALZADOSRECINTO':
        if not nombre.startswith('-'):
            monkeypatch.setattr(modulo('vistas_recinto_ficha'), 'formulario',
                                lambda ctx, entidad: (SimpleNamespace(exec=lambda: 1),
                                    lambda: {'indices': [0, 2], 'distancia': 1.5, 'separacion': 2}))
        sesion.servicios.designada = sesion.entidades('space')[0]
        herramienta = sesion.herramienta(nombre)
        herramienta.on_point((5, 4))
        sesion.servicios.designada = None
        if nombre.startswith('-'):
            responder(herramienta, {'tramos': '1;3'})
        herramienta.on_point((30, 30))
        assert len(sesion.entidades('arq_view')) == 2
        return
    if base == "CREARSIMILARARQ":
        fuente = sesion.entidades("wall")[0]
        original = sesion.datos(fuente)
        cantidad = len(sesion.entidades("wall"))
        profundidad = sesion.history.depth
        creadas = []

        def activar(nombre_herramienta):
            assert nombre_herramienta == "MURO"
            creadas.append(sesion.herramienta(nombre_herramienta))

        monkeypatch.setattr(sesion.servicios.window, "tools",
                            SimpleNamespace(start_tool=activar), raising=False)
        herramienta = sesion.herramienta(nombre)
        herramienta.on_selection([fuente])
        assert len(creadas) == 1 and sesion.history.depth == profundidad
        assert sesion.datos(fuente) == original
        puntos(creadas[0], (30, 30), (34, 30))
        assert len(sesion.entidades("wall")) == cantidad + 1
        nueva = sesion.datos(sesion.entidades("wall")[-1])
        assert nueva["id"] != original["id"]
        for clave in ("thickness", "height", "reference"):
            assert nueva[clave] == original[clave]
        return
    if base == "FASEARQ":
        herramienta = sesion.herramienta(nombre)
        herramienta.on_selection(sesion.entidades("wall")[:1])
        assert herramienta.on_option("Demoler")
        assert sesion.datos(sesion.entidades("wall")[0])["fase"] == "demoler"
        return
    if base == "RAMPAARQ":
        puntos(sesion.herramienta(nombre), (40, 40), (45, 40))
        assert len(sesion.entidades("ramp")) == 1
        return
    if base == "ASCENSORARQ":
        puntos(sesion.herramienta(nombre), (30, 30), (32, 30))
        assert len(sesion.entidades("elevator")) == 1
        return
    if base == "COTASVISTA":
        herramienta = sesion.herramienta(nombre)
        assert herramienta.on_option("Huecos") and herramienta.on_option("toDas")
        assert sesion.datos(sesion.entidades("arq_view")[0])["cotas_alturas"] == ["niveles", "total"]
        return
    if base in {"VENTANATEJADO", "BUHARDILLA"}:
        herramienta = sesion.herramienta(nombre)
        valores = {} if base == "VENTANATEJADO" else {"width": "1,20", "front_height": "0,70", "win_width": "0,60",
                                                      "win_height": "0,40", "win_sill": "0,15"}
        responder(herramienta, valores) if nombre.startswith("-") else herramienta.valores.update(
            {k: float(v.replace(",", ".")) for k, v in valores.items()})
        herramienta.on_point((23.0, 21.0 if base == "VENTANATEJADO" else 20.4))
        assert len(sesion.entidades("roof_opening")) == 1, sesion.salida[-2:]
        return
    if base == "BALCON":
        herramienta = sesion.herramienta(nombre)
        responder(herramienta, {"vuelo": "0,90"}) if nombre.startswith("-") else herramienta.valores.update(vuelo=0.9)
        for punto in ((40.0, 40.0), (42.5, 40.0), (41.0, 38.0)):
            herramienta.on_point(punto)
        assert [sesion.datos(e)["slab_kind"] for e in sesion.entidades("slab")].count("balcon") == 1, sesion.salida[-2:]
        return
    if base == "OBSTACULOARQ":
        herramienta = sesion.herramienta(nombre)
        responder(herramienta, {"height": "9"}) if nombre.startswith("-") else herramienta.valores.update(height=9.0)
        herramienta.on_selection([sesion.vecino])
        assert len(sesion.entidades("shade_obstacle")) == 1, sesion.salida[-2:]
        return
    if base == "COTAVECINO":
        herramienta = sesion.herramienta(nombre)
        herramienta.on_selection(sesion.entidades("wall")[:1])        # el muro sur: su vecino es el norte
        assert herramienta.on_option("C")
        assert sesion.datos(sesion.entidades("wall")[0])["candados"], sesion.salida[-2:]
        return
    if base == "FICHAARQ":
        if nombre == base:
            fichas = modulo("bim_dialogs")
            monkeypatch.setattr(fichas, "available", lambda ctx: True)
            monkeypatch.setattr(fichas, "wall_properties", lambda ctx, datos: (
                modulo("linea_fichas").normalizar_muro(ctx, dict(datos, height=3.5))))
        herramienta = sesion.herramienta(nombre)
        herramienta.on_selection(sesion.entidades("wall"))
        if nombre.startswith("-"):
            responder(herramienta, {"height": "3,5"})
        assert {sesion.datos(e)["height"] for e in sesion.entidades("wall")} == {3.5}, sesion.salida[-2:]
        return
    if base == "GUIA":
        herramienta = sesion.herramienta(nombre)
        herramienta.on_point((50.0, 50.0))
        herramienta.on_point((53.0, 54.0))
        herramienta.on_enter()
        assert sum(e.dxftype() == "XLINE" for e in sesion.document.doc.modelspace()) == 1, sesion.salida[-2:]
        return
    if base == "GUIAS":
        herramienta = sesion.herramienta(nombre)
        herramienta.on_option("Ocultar")
        herramienta.on_option("Todas")
        return
    if base == "PUNTOESCALERA":
        herramienta = sesion.herramienta(nombre)
        herramienta.on_selection(sesion.entidades("stair"))
        herramienta.on_point((44.5, 43.5))
        herramienta.on_enter()
        assert len(sesion.datos(sesion.entidades("stair")[0])["path"]) == 4, sesion.salida[-2:]
        return
    if base == "BAJANTEARQ":
        puntos(sesion.herramienta(nombre), (30, 30))
        assert [sesion.datos(e)["name"] for e in sesion.entidades("drain")] == ["B1"]
        return
    if base == "FUEGOARQ":
        herramienta = sesion.herramienta(nombre)
        herramienta.on_selection(sesion.entidades("wall")[:1])
        assert herramienta.on_option("EI 60")
        assert sesion.datos(sesion.entidades("wall")[0])["resistencia_fuego"] == "EI 60"
        return
    if base == "CLASESSUA":
        herramienta = sesion.herramienta(nombre)
        herramienta.on_selection(sesion.entidades("space"))
        assert herramienta.on_option("2")
        assert sesion.datos(sesion.entidades("space")[0])["clase_suelo"] == 2
        return
    if base == "ILUMINACIONARQ":
        herramienta = sesion.herramienta(nombre)
        herramienta.on_selection(sesion.entidades("space"))
        entregar(herramienta, ("Administrativo en general", "300", "500", "Manual y horario centralizado", "Comprobado: no se exige"))
        assert sesion.datos(sesion.entidades("space")[0])["iluminacion"] == {
            "potencia": 300.0, "lux": 500.0, "control": "horario", "natural": "exento"}
        return
    if base == "UNIDADUSO":
        herramienta = sesion.herramienta(nombre)
        herramienta.on_selection(sesion.entidades("space"))
        entregar(herramienta, ("Vivienda", "", "No"))
        assert sesion.datos(sesion.entidades("space")[0])["unidad_uso"] == "Vivienda 1"
        return
    if base == "VENTILACIONARQ":
        # un solo recinto no tiene local seco y húmedo: lo dice y acaba sin tocar nada
        antes = sesion.history.depth
        sesion.herramienta(nombre)
        assert sesion.history.depth == antes
        return
    if base == "VISTAFASESARQ":
        assert sesion.herramienta(nombre).on_option("Reformado")
        assert sesion.document.doc.layers.get("ARQ-FASE-DEMOLER").is_off()
        return
    if nombre in {"VERTPOLY", "VERTICES"}:
        monkeypatch.setattr(modulo("bim_dialogs"), "available", lambda ctx: True)
        monkeypatch.setattr(modulo("parcelario_ficha"), "ficha", lambda ctx, cerradas: {
            "entidad": cerradas[0][0], "anillo": [(70, 20), (76, 20), (75, 24), (70, 24)],
            "referencia": "9872023VH5797S", "epsg": 25830, "superficie_catastral": 20.0,
            "cuadro": True, "dibujar_catastrales": []})
        sesion.herramienta(nombre).on_selection([sesion.parcela])
        return
    if nombre == "FORMATO":
        herramienta = sesion.herramienta(nombre)
        herramienta.on_point((80.0, 0.0))
        herramienta.on_enter()
        return
    if nombre == "SOLAR":
        entregar(sesion.herramienta(nombre), ["N", "80,0", "4", "", "5", "3", "80,1"])
        return
    if nombre == "CURVAS3D":
        herramientas = modulo("curvas_tools")
        monkeypatch.setattr(modulo("bim_dialogs"), "available", lambda ctx: True)
        monkeypatch.setattr(herramientas, "formulario", lambda ctx, pares: (
            SimpleNamespace(exec=lambda: 1),
            lambda: {"elevar": True, "rotular": True, "perspectiva": True,
                     "vista": {"tipo": "axonometrica", "azimut": 225, "inclinacion": 30,
                               "exageracion": 2.0, "zocalo": True}}))
        sesion.herramienta(nombre).on_selection(sesion.curvas)
        return
    if base in {"CUBEDIT", "PLUVIALCUBIERTA"}:
        herramienta = sesion.herramienta(nombre)
        if nombre == base:
            ficha = modulo("cubiertas_ficha" if base == "CUBEDIT" else "cubiertas_pluviales_tools")

            def formulario(ctx, datos):
                if base == "CUBEDIT":
                    nuevo = dict(datos, base_offset=4)
                    resultado = modulo("cubiertas").resolver(nuevo)
                else:
                    _lista, resultado = ficha.campos(datos)
                return SimpleNamespace(exec=lambda: 1), lambda: resultado

            monkeypatch.setattr(ficha, "formulario", formulario)
        herramienta.on_selection([sesion.cubierta])
        responder(herramienta, {"pendiente_unica": "32"})
        return
    if base == "CUBIERTAARQ":
        herramienta = sesion.herramienta(nombre)
        if nombre == base:
            ficha = modulo("cubiertas_ficha")
            monkeypatch.setattr(ficha, "formulario", lambda ctx, datos: (
                SimpleNamespace(exec=lambda: 1), lambda: modulo("cubiertas").resolver(datos)
            ))
        herramienta.on_selection([sesion.contorno])
        responder(herramienta)
        return
    if base == "PROPIEDADESARQ" and nombre == base:
        fichas = modulo("bim_dialogs")
        monkeypatch.setattr(fichas, "available", lambda ctx: True)
        monkeypatch.setattr(fichas, "wall_properties", lambda ctx, datos: (
            modulo("linea_fichas").normalizar_muro(ctx, dict(datos, height=3.5))
        ))
    if nombre == "COPIARPLANTA":
        ficha = modulo("copia_plantas_tools")
        monkeypatch.setattr(modulo("bim_dialogs"), "available", lambda ctx: True)
        monkeypatch.setattr(ficha, "formulario", lambda ctx, opciones: (
            SimpleNamespace(exec=lambda: 1),
            lambda: {"origen": opciones.inicial, "clases": ["wall", "opening"], "destinos": ["n1"], "ajustar": True}))
    herramienta = sesion.herramienta(nombre)
    responder(herramienta)
    if base == "COPIARPLANTA":
        return
    if base == "COTAEXTERIOR":
        herramienta.on_enter()
        return
    if base == "ETIQUETAARQ":
        herramienta.on_option("Todas")
        herramienta.on_enter()
        return
    if base == 'PERSPECTIVAARQ':
        puntos(herramienta, (-8, -8), (3, 2), (20, 0))
        return
    if base in {"SECCIONARQ", "ALZADOARQ"}:
        puntos(herramienta, (-1, -2), (11, -2), (5, 4), (20, -10))
        return
    if base == "CAZOLETA":
        puntos(herramienta, (43, 4))
        herramienta.on_enter()
        return
    if base == "BORDEFORJADO":
        sesion.servicios.designada = sesion.entidades("slab")[0]
        herramienta.on_option("T")
        herramienta.on_option("E")
        herramienta.on_point((33, 0))
        sesion.servicios.designada = None
        herramienta.on_enter()
        return
    if base == "HUECOFORJADO":
        sesion.servicios.designada = sesion.entidades("slab")[0]
        herramienta.on_point((33, 2))
        sesion.servicios.designada = None
        puntos(herramienta, (31, 1), (32, 1), (32, 2), (31, 2))
        return
    if base == "LINEASAMURO":
        herramienta.classification = modulo("conversion_plan").Classification({"Muros origen": "muros"})
        puntos(herramienta, (99, -1), (106, 1), terminar=False)
        herramienta.on_option("confirmar")
        herramienta.on_enter()
        return
    if base == "MUROPARALELO":
        herramienta.on_option("2")
        puntos(herramienta, (5, 0.15), (5, 3), (5, 4))
        return
    if base == "BORRATRAMO":
        puntos(herramienta, (10.15, 4))
        return
    if base in {"EDITARARQ", "PROPIEDADESARQ"}:
        sesion.servicios.designada = sesion.entidades("wall")[0]
        herramienta.on_point((8, 0.15))
        sesion.servicios.designada = None
        if nombre.startswith("-"):
            responder(herramienta, {"height": "3.5"})
        elif base == "EDITARARQ":
            herramienta.on_option("altura")
            herramienta.on_option("3.5")
        return
    if base == "EDITAREJE":
        eje = sesion.entidades("grid_axis")[0]
        sesion.servicios.designada = eje
        herramienta.on_point(tuple(eje.get_points("xy")[0]))
        sesion.servicios.designada = None
        herramienta.on_point((52, 3))
        return
    if base == "EDITARCOTA":
        grids = modulo("grids")
        familia = sorted(
            ((e, grids.metadata(e)) for e in sesion.entidades("grid_axis")
             if grids.metadata(e)["family"] == "U"),
            key=lambda z: z[1]["index"],
        )
        sesion.servicios.designada = familia[0][0]
        herramienta.on_point((0, 0))
        sesion.servicios.designada = familia[1][0]
        herramienta.on_point((0, 0))
        sesion.servicios.designada = None
        herramienta.on_option("4")
        return
    if base == "BORRARREJILLA":
        # La herramienta, con una sola rejilla, la borra al iniciarse.
        return
    if base == "MEMORIACARP":
        if not nombre.startswith("-"):
            herramienta.on_option("todo")
            responder(herramienta)
        herramienta.on_point((30, 30))
        return
    if base == "MOVERCARP":
        sesion.servicios.designada = sesion.entidades("opening")[0]
        herramienta.on_point((2.4, 0))
        sesion.servicios.designada = None
        puntos(herramienta, (4, 0.15))
        return
    if base == 'ARMARIOBIM':
        puntos(herramienta, (22, 0.15))
        return
    respuestas = {
        "UNIRMURO": ["22,0.15", "28,0.15", ""],
        "ESQUINAMURO": ["22,0.15", "25.15,3", ""],
        "ISOMETRIAARQ": ["E", "NE", "40,0"],
        "ESTIRAMURO": ["9.5,0.15", "12,0", ""],
        "PIVOTAMURO": ["9.5,0.15", "12,1", ""],
        "SUPERFICIES": ["20,20"],
        "MEMORIACARP": ["30,30"],
        "LEYENDAARQ": ["30,30"],
    }.get(base, RESPUESTAS.get(base))
    assert respuestas is not None, nombre
    entregar(herramienta, respuestas)
    if hasattr(herramienta, "_arq_mode"):
        # Son órdenes continuas; Esc termina y agrupa lo ya dibujado, igual
        # que en la ventana. Intro solo empieza otro objeto en algunas de ellas.
        herramienta.on_cancel()
