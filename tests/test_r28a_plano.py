# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: verifica el plano real, sus marcas, rótulos, actualización y transacción completa.
from copy import deepcopy
import importlib

import pytest
from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_fichas_tipos_usos import qapp  # noqa: F401
from tests.test_r27_creacion_texto import responder
from tests.test_r28_marcas_dibujo import modelo, registros
from tests.escenario_r28 import modelo_carpinterias
from tests.escenarios_r27 import modulo
from tests.verificacion_r27 import estado


def generar(sesion, plugin, valores=None):
    herramienta = sesion.tool("-MEMORIACARP")
    responder(herramienta, valores)
    herramienta.on_point((30.0, 30.0))
    return modulo(plugin, "memoria_plano")


def test_plano_real_crea_fichas_cotas_tabla_rotulos_y_un_solo_deshacer(plugin):
    sesion, _, _ = modelo(plugin)
    antes = estado(plugin, sesion.document)
    profundidad = sesion.history.depth
    plano = generar(sesion, plugin)
    assert sesion.history.depth == profundidad + 1, sesion.out
    existentes = plano.planos(sesion.document.doc)
    assert len(existentes) == 1, sesion.out
    _, datos = existentes[0]
    assert datos["rows"][0]["marca"] == "P1" and datos["rows"][0]["unidades"] == 2
    derivados = [
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("schedule_id") == datos["id"]
    ]
    assert len(derivados) == datos["detail_count"]
    assert any(e.dxftype() == "DIMENSION" for e in derivados)
    assert any(sesion.meta(e)["role"] == "table" for e in derivados)
    assert any(e.dxftype() == "TEXT" and e.dxf.text.startswith("1 · ") for e in derivados)
    assert len([r for r in registros(sesion) if r["kind"] == "opening_mark"]) == 2
    assert all(sesion.document.doc.layers.get(e.dxf.layer).is_locked() for e in derivados)
    assert not plano.avisos(sesion.document.doc)
    despues = estado(plugin, sesion.document)
    sesion.history.undo()
    assert estado(plugin, sesion.document) == antes
    sesion.history.redo()
    assert estado(plugin, sesion.document) == despues


def test_actualizar_conserva_posicion_id_y_reemplaza_sin_duplicados(plugin):
    sesion, _, arquitectura = modelo(plugin)
    plano = generar(sesion, plugin)
    entidad, datos = plano.planos(sesion.document.doc)[0]
    identidad = datos["id"]
    puerta = next(
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") == "opening"
    )
    cambio = arquitectura.edit_opening(puerta, width=1.085)
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cambio, kind="opening"
    )
    assert plano.avisos(sesion.document.doc)
    assert sesion.meta(puerta)["mark"] == "P2"
    antes = estado(plugin, sesion.document)
    profundidad = sesion.history.depth
    herramienta = sesion.tool("-MEMORIACARP")
    herramienta.on_option("Actualizar")
    assert herramienta._campos_texto is None
    assert sesion.history.depth == profundidad + 1
    _, nuevos = plano.planos(sesion.document.doc)[0]
    assert nuevos["id"] == identidad and nuevos["insert"] == datos["insert"]
    assert len(nuevos["rows"]) == 2
    assert not plano.avisos(sesion.document.doc)
    assert (
        len(
            [
                e
                for e in sesion.document.doc.modelspace()
                if (sesion.meta(e) or {}).get("schedule_id") == identidad
            ]
        )
        == nuevos["detail_count"]
    )
    despues = estado(plugin, sesion.document)
    sesion.history.undo()
    assert estado(plugin, sesion.document) == antes
    sesion.history.redo()
    assert estado(plugin, sesion.document) == despues


@pytest.mark.parametrize("modo", ["tabla", "fichas", "todo"])
def test_contenido_y_guardado_dxf_desde_el_modelo_de_dos_plantas(plugin, tmp_path, modo):
    from core.document import Document
    from arquitectura_ingetrazo.arquitectura_bim import validate_contract

    sesion = modelo_carpinterias(plugin)
    plano = generar(sesion, plugin, {"modo": modo, "huecos": "No", "agrupar": "Planta"})
    _, datos = plano.planos(sesion.document.doc)[0]
    assert len({planta for fila in datos["rows"] for planta in fila["plantas"]}) == 2
    assert not any(fila["marca"].startswith("H") for fila in datos["rows"])
    papeles = {r.get("role") for r in registros(sesion) if r["kind"] == "carpentry_schedule_detail"}
    assert ("table" in papeles) == (modo != "fichas")
    assert ("dimension" in papeles) == (modo != "tabla")
    ruta = tmp_path / "memoria.dxf"
    sesion.document.save_as(ruta)
    recuperado = Document.load(ruta)
    assert plano.planos(recuperado.doc)[0][1] == datos
    assert not plano.avisos(recuperado.doc)
    validate_contract(modulo(plugin, "exchange").build(recuperado.doc))


def test_paridad_ficha_y_texto_incluye_todas_las_opciones(plugin, qapp):
    sesion, _, _ = modelo(plugin)
    herramienta = sesion.tool("-MEMORIACARP")
    inicial = deepcopy(herramienta.configuracion)
    ficha, leer = modulo(plugin, "memoria_tools").formulario(herramienta.ctx, inicial)
    ficha._arq["modo"].setCurrentIndex(ficha._arq["modo"].findData("fichas"))
    ficha._arq["agrupar"].setCurrentIndex(ficha._arq["agrupar"].findData("planta"))
    ficha._arq["escala"].setCurrentIndex(ficha._arq["escala"].findData(25))
    ficha._arq["huecos"].setChecked(False)
    ficha._arq["rotulos"].setChecked(False)
    ficha._arq["seccion"].setChecked(False)
    responder(
        herramienta,
        {
            "modo": "Fichas",
            "agrupar": "Planta",
            "escala": "1:25",
            "huecos": "No",
            "rotulos": "No",
            "seccion": "No",
        },
    )
    assert herramienta.configuracion == leer()
    ficha.close()


def test_filtrar_la_planta_baja_sin_abrir_niveles_incluye_sus_piezas(plugin):
    sesion, _, _ = modelo(plugin)
    nivel = modulo(plugin, "levels").load(sesion.document)["levels"][0]
    plano = generar(sesion, plugin, {"planta": nivel["name"]})
    assert plano.planos(sesion.document.doc)[0][1]["rows"][0]["unidades"] == 2


def test_actualizar_despues_de_borrar_todas_las_carpinterias_retira_marcas_y_vacia_plano(plugin):
    from core.actions import EraseCommand

    sesion, memoria, _ = modelo(plugin)
    plano = generar(sesion, plugin)
    originales = plano.planos(sesion.document.doc)[0][1]
    puertas = [
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") == "opening"
    ]
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, EraseCommand(puertas), kind="opening"
    )
    antes = estado(plugin, sesion.document)
    plano.actualizar(sesion.tool("MURO").ctx)
    datos = plano.planos(sesion.document.doc)[0][1]
    assert datos["id"] == originales["id"] and datos["rows"] == []
    assert memoria.catalogo(sesion.document.doc)[1]["tipos"] == []
    assert not plano.avisos(sesion.document.doc)
    sesion.history.undo()
    assert estado(plugin, sesion.document) == antes


def test_biblioteca_ilegible_no_impide_el_plano_ni_inventa_u(plugin, monkeypatch):
    sesion, _, _ = modelo(plugin)

    def ilegible():
        raise ValueError("Biblioteca no válida")

    monkeypatch.setattr(modulo(plugin, "biblioteca_termica"), "cargar", ilegible)
    plano = generar(sesion, plugin)
    assert all(fila["u"] is None for fila in plano.planos(sesion.document.doc)[0][1]["rows"])
    assert not plano.avisos(sesion.document.doc)


def test_localizacion_manos_y_recintos_salen_de_las_fuentes_y_no_del_ejemplo(plugin):
    sesion = modelo_carpinterias(plugin)
    plano = generar(sesion, plugin)
    filas = plano.planos(sesion.document.doc)[0][1]["rows"]
    assert any("Salón" in nombre for fila in filas for nombre in fila["recintos"])
    assert any("Dormitorio" in nombre for fila in filas for nombre in fila["recintos"])
    dobles = [fila for fila in filas if fila["apertura"] == "TILTANDTURN"]
    assert len(dobles) == 1 and dobles[0]["manos"] == {"izquierda": 1, "derecha": 1}
    assert len(dobles[0]["plantas"]) == 2


def test_cotas_usan_estilo_activo_y_midien_la_misma_pieza(plugin):
    sesion, _, _ = modelo(plugin)
    sesion.document.doc.dimstyles.new(
        "Ensayo", dxfattribs={"dimtxt": 2.0, "dimdec": 3, "dimlfac": 1000.0}
    )
    sesion.document.doc.header["$DIMSTYLE"] = "Ensayo"
    plano = generar(sesion, plugin, {"escala": "1:25"})
    fila = plano.planos(sesion.document.doc)[0][1]["rows"][0]
    cotas = [e for e in sesion.document.doc.modelspace() if e.dxftype() == "DIMENSION"]
    assert cotas and all(e.dxf.dimstyle == "Ensayo" for e in cotas)
    ancho = next(e for e in cotas if sesion.meta(e)["dimension_kind"] == "ancho")
    assert ancho.get_measurement() == pytest.approx(fila["ancho"])
    assert sesion.document.doc.dimstyles.get("Ensayo").dxf.dimtxt == 2.0


def test_rotulos_siguen_la_carpinteria_y_estan_en_su_grupo(plugin):
    sesion, _, arquitectura = modelo(plugin)
    generar(sesion, plugin)
    fuente = next(
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") == "opening"
    )
    identificador = sesion.meta(fuente)["id"]
    contexto = sesion.tool("MURO").ctx
    modulo(plugin, "transactions").apply_architectural_change(
        contexto, arquitectura.edit_opening(fuente, offset=2.0), kind="opening"
    )
    rotulo = next(
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") == "opening_mark"
        and sesion.meta(e)["opening_id"] == identificador
    )
    assert rotulo.dxf.insert.x == pytest.approx(2.0 + sesion.meta(fuente)["width"] / 2)
    assert any(
        fuente in list(grupo) and rotulo in list(grupo) for _, grupo in sesion.document.doc.groups
    )


def test_transmitancia_necesita_ambos_materiales_reales(plugin):
    memoria = modulo(plugin, "memoria_modelo")
    sesion = modelo_carpinterias(plugin)
    pieza = next(p for p in memoria.leer(sesion.document.doc) if p["registro"]["type"] == "window")
    assert memoria.transmitancia(pieza, {"vidrios": {"Vidrio": {"u": 1.0}}, "marcos": {}}) is None
    resultado = memoria.transmitancia(
        pieza, {"vidrios": {"Vidrio": {"u": 1.0}}, "marcos": {"Aluminio": {"u": 2.0}}}
    )
    assert 1.0 < resultado < 2.0
    assert (
        memoria.transmitancia(
            pieza, {"vidrios": {"Otro vidrio": {"u": 1.0}}, "marcos": {"Aluminio": {"u": 2.0}}}
        )
        is None
    )


def test_un_fallo_al_redibujar_recupera_plano_marcas_grupos_y_capas(plugin, monkeypatch):
    sesion, _, _ = modelo(plugin)
    plano = generar(sesion, plugin)
    antes = estado(plugin, sesion.document)
    capas = {capa.dxf.name for capa in sesion.document.doc.layers}
    bloques = set(sesion.document.doc.blocks.block_names())
    profundidad = sesion.history.depth

    def fallar(documento, *args):
        documento.doc.modelspace().add_line((30, 30), (31, 31))
        raise ValueError("Fallo de prueba durante el dibujo")

    monkeypatch.setattr(modulo(plugin, "memoria_dibujo"), "dibujar", fallar)
    with pytest.raises(ValueError, match="Fallo de prueba"):
        plano.actualizar(sesion.tool("MURO").ctx)
    assert estado(plugin, sesion.document) == antes
    assert sesion.history.depth == profundidad
    assert {capa.dxf.name for capa in sesion.document.doc.layers} == capas
    assert set(sesion.document.doc.blocks.block_names()) == bloques


def test_los_textos_de_la_seccion_y_de_la_ficha_no_se_superponen(plugin):
    from ezdxf import bbox

    sesion, _, _ = modelo(plugin)
    generar(sesion, plugin)
    textos = [e for e in sesion.document.doc.modelspace() if e.dxftype() == "MTEXT"]
    seccion = next(e for e in textos if (sesion.meta(e) or {}).get("role") == "section_caption")
    cuerpos = [e for e in textos if (sesion.meta(e) or {}).get("role") == "caption"]
    cuerpo = min(cuerpos, key=lambda entidad: entidad.dxf.insert.y)
    assert bbox.extents([cuerpo]).extmax.y < bbox.extents([seccion]).extmin.y


def test_un_material_largo_no_sale_fuera_del_marco_de_su_ficha(plugin):
    from ezdxf import bbox

    sesion, _, arquitectura = modelo(plugin)
    muro = next(iter(sesion.walls().values()))
    for indice, distancia in enumerate((6.0, 8.0, 10.0)):
        sesion.history.execute(
            arquitectura.create_opening(
                muro, distancia, 0.885, 0.0, 2.1, kind="door", type_name="Ensayo " + str(indice)
            )
        )
    puerta = next(
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") == "opening"
    )
    sesion.history.execute(
        arquitectura.edit_opening(puerta, frame_material="Material sintético muy descriptivo " * 35)
    )
    generar(sesion, plugin, {"modo": "Fichas"})
    entidades = list(sesion.document.doc.modelspace())
    marcos = {
        sesion.meta(e)["mark"]: e
        for e in entidades
        if (sesion.meta(e) or {}).get("role") == "frame_card"
    }
    for entidad in entidades:
        datos = sesion.meta(entidad) or {}
        if datos.get("role") == "caption":
            assert (
                bbox.extents([entidad]).extmin.y >= bbox.extents([marcos[datos["mark"]]]).extmin.y
            )


def test_un_fallo_al_preparar_las_capas_no_deja_recursos_huerfanos(plugin, monkeypatch):
    sesion, _, _ = modelo(plugin)
    plano = modulo(plugin, "memoria_plano")
    antes = estado(plugin, sesion.document)
    capas = {capa.dxf.name for capa in sesion.document.doc.layers}
    tipos = {tipo.dxf.name for tipo in sesion.document.doc.linetypes}
    preparar = plano.PlanoMemoria._capas

    def fallar(self, dibujo):
        preparar(self, dibujo)
        raise ValueError("Fallo de prueba en recursos")

    monkeypatch.setattr(plano.PlanoMemoria, "_capas", fallar)
    with pytest.raises(ValueError, match="recursos"):
        plano.generar(
            sesion.tool("MURO").ctx, plano.configuracion_inicial(sesion.document), (30, 30)
        )
    assert estado(plugin, sesion.document) == antes
    assert {capa.dxf.name for capa in sesion.document.doc.layers} == capas
    assert {tipo.dxf.name for tipo in sesion.document.doc.linetypes} == tipos


def test_actualizar_respeta_el_plano_desplazado_por_el_usuario(plugin):
    """El propietario desbloquea las capas y mueve el plano; Actualizar no debe
    devolverlo a su posición original (caso de la prueba 1 con la v1.47)."""
    sesion, _, arquitectura = modelo(plugin)
    plano = generar(sesion, plugin)
    dibujo = sesion.document.doc
    entidad, datos = plano.planos(dibujo)[0]

    def derivados():
        return [
            e
            for e in dibujo.modelspace()
            if (sesion.meta(e) or {}).get("schedule_id") == datos["id"]
        ]

    def esquina():
        textos = [e for e in derivados() if e.dxftype() in ("TEXT", "MTEXT")]
        return min(e.dxf.insert.x for e in textos), max(e.dxf.insert.y for e in textos)

    x0, y0 = esquina()
    for nombre in (plano.CAPA_PLANO, plano.CAPA_COTAS):
        dibujo.layers.get(nombre).unlock()
    for e in [*derivados(), entidad]:
        e.translate(-25.0, 14.0, 0.0)
    puerta = next(e for e in dibujo.modelspace() if (sesion.meta(e) or {}).get("kind") == "opening")
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, arquitectura.edit_opening(puerta, width=1.085), kind="opening"
    )
    sesion.tool("-MEMORIACARP").on_option("Actualizar")
    x1, y1 = esquina()
    assert abs(x1 - (x0 - 25.0)) < 1e-6 and abs(y1 - (y0 + 14.0)) < 1e-6
    _, nuevos = plano.planos(dibujo)[0]
    assert nuevos["insert"] == [datos["insert"][0] - 25.0, datos["insert"][1] + 14.0]


def test_un_fallo_antes_de_retirar_el_plano_anterior_no_lo_duplica(plugin, monkeypatch):
    """Revisión del 24-11: si Actualizar falla antes de retirar el plano
    anterior (al preparar las capas), el Deshacer interno volvía a añadir esas
    entidades, que seguían en el dibujo, y quedaban duplicadas."""
    sesion, _, _ = modelo(plugin)
    plano = generar(sesion, plugin)
    espacio = sesion.document.doc.modelspace()
    antes = sorted(e.dxf.handle for e in espacio)
    preparar = plano.PlanoMemoria._capas

    def fallar(self, dibujo):
        preparar(self, dibujo)
        raise ValueError("Fallo de prueba en recursos")

    monkeypatch.setattr(plano.PlanoMemoria, "_capas", fallar)
    with pytest.raises(ValueError, match="recursos"):
        plano.actualizar(sesion.tool("MURO").ctx)
    despues = [e.dxf.handle for e in espacio]
    assert len(despues) == len(set(despues)), "entidades duplicadas en el espacio"
    assert sorted(despues) == antes
