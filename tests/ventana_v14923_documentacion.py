# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorre plantas, interiores y perspectiva hasta PDF, y comprueba la capa auxiliar no imprimible.
import faulthandler
import json
import os
import sys
import time
from itertools import pairwise
from pathlib import Path

faulthandler.dump_traceback_later(240, exit=True)
raiz = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ["INGECAD_SRC"], str(raiz)]
from core.plugins import PluginContext, load_plugin
from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QImage, QPainter
from PySide6.QtPdf import QPdfDocument
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QLineEdit, QPushButton
from views.main_window import MainWindow
from views.print_dialog import PrintDialog

from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

salida = Path(sys.argv[1]).resolve()
salida.mkdir(parents=True, exist_ok=True)
os.environ.setdefault('XDG_CONFIG_HOME', str(salida / 'config'))
os.environ.setdefault('XDG_DATA_HOME', str(salida / 'datos'))
visible = "--sin-mostrar" not in sys.argv
cargado = load_plugin(raiz / "arquitectura_ingecad", bundled=False)
assert cargado.available, cargado.reason


def mod(nombre):
    return modulo(cargado.spec, nombre)


sesion = Session(cargado.spec)
ctx = sesion.tool("MURO").ctx
niveles = mod("levels").load(sesion.document)
baja = niveles["active"]
niveles["levels"].extend(
    [
        {"id": "primera", "name": "Primera", "elevation": 3},
        {"id": "cubierta", "name": "Cubierta", "elevation": 6},
    ]
)
mod("levels").apply(ctx, niveles)


def ejecutar(orden, tipo):
    mod("transactions").apply_architectural_change(ctx, orden, kind=tipo)
    return getattr(orden, "entity", None)


for nivel, nombre, base in [(baja, "Baja", 0), ("primera", "Primera", 3)]:
    niveles["active"] = nivel
    mod("levels").apply(ctx, niveles)
    puntos = [(0, 0), (8, 0), (8, 5), (0, 5), (0, 0)]
    muros = [
        ejecutar(
            mod("architectural_v10").create_wall(
                a, b, 0.3, 3, base=base, level_id=nivel, level=nombre
            ),
            "wall",
        )
        for a, b in pairwise(puntos)
    ]
    ejecutar(
        mod("architectural_v10").create_wall(
            (4, 0), (4, 5), 0.12, 3, base=base, level_id=nivel, level=nombre
        ),
        "wall",
    )
    for muro, desplazamiento, tipo, alto, antepecho in [
        (muros[0], 1, "puerta", 2.1, 0),
        (muros[2], 1, "ventana", 1.2, 1),
    ]:
        ejecutar(
            mod("architectural_v10").create_opening(
                muro,
                desplazamiento,
                width=0.9,
                height=alto,
                sill=antepecho,
                kind=tipo,
                frame_width=0.04,
                leaf_thickness=0.04,
                tapajuntas_ancho=0.07,
                tapajuntas_espesor=0.018,
                handle_height=1.05 if tipo == "puerta" else 1.6,
            ),
            "opening",
        )
    ejecutar(
        mod("slabs").create(
            puntos[:-1],
            top=base,
            thickness=0.2,
            level_id=nivel,
            slab_kind="solera" if base == 0 else "forjado",
        ),
        "slab",
    )
    ejecutar(
        mod("columns").column_command(
            (6.5, 3.5),
            {
                "shape": "rect",
                "width": 0.3,
                "depth": 0.3,
                "height": 3,
                "base": base,
                "level_id": nivel,
                "level": nombre,
            },
        ),
        "column",
    )
    for punto, tipo in [
        ((0.6, 4.4), "cama_individual"),
        ((4.7, 4.4), "cama_individual"),
    ]:
        datos = mod("muebles_catalogo").definicion("cama_doble" if base else tipo)
        datos.update(base=base, level_id=nivel, level=nombre)
        mod("muebles").insertar(ctx, punto, datos)
    muros_leidos, pilares, _, _ = mod("exchange").read_model(sesion.document.doc)
    red = mod("geom.bands").solve_records(muros_leidos, pilares)
    for indice, semilla in enumerate([(2, 2.5), (6, 2.5)]):
        recinto, _ = mod("geom.spaces").space_at(
            mod("geom.spaces").network_at(red, base), semilla
        )
        orden, _ = mod("wall_tools").create_space(
            semilla,
            recinto,
            name=f"Estancia {indice + 1}",
            number=f"{int(base)}{indice + 1}",
            height=3,
            base=base,
            level=nombre,
            level_id=nivel,
            height_mode="auto",
        )
        ejecutar(orden, "space")
    cota = sesion.tool("COTAMUROS")
    cota.on_point((-0.5, -0.8))
    cota.on_point((8.5, -0.8))
    cota.on_enter()

ejecutar(
    mod("slabs").create(puntos[:-1], top=6, thickness=0.2, level_id="cubierta"), "slab"
)
fuente = mod("cubiertas").crear_fuente(
    puntos[:-1], nivel_id="cubierta", pendiente=0.4, vuelo=0.3
)
ejecutar(mod("cubiertas_cad").crear(fuente), "roof")
for tipo, insercion in [("seccion", (12, 0)), ("alzado", (12, 12))]:
    mod("vistas_arq").generar(
        ctx,
        {
            "tipo": tipo,
            "nombre": tipo.capitalize(),
            "p": [0, 2.5],
            "q": [8, 2.5],
            "lado": [4, 4],
            "profundidad": None,
            "insert": list(insercion),
        },
    )
mod("memoria_plano").generar(
    ctx, mod("memoria_plano").configuracion_inicial(sesion.document), (24, 0)
)
niveles["active"] = baja
mod("levels").apply(ctx, niveles)
recinto_interior = next(e for e in sesion.document.doc.modelspace()
                       if (m := mod('architectural').metadata(e) or {}).get('kind') == 'space'
                       and m['base'] == 0)
mod('vistas_recinto').generar(ctx, recinto_interior, (50, 0), distancia=1.5)
camara = sesion.tool('PERSPECTIVAARQ')
for punto in ((-6, -6), (4, 2), (50, 12)):
    camara.on_point(punto)
# Controles geométricos fuera del edificio: uno no imprimible y otro ordinario.
for x, capa in [(100, 'ARQ-VISTA-GUIAS'), (112, 'ARQ-VISTA-VISTO')]:
    sesion.document.doc.modelspace().add_lwpolyline(
        [(x, 0), (x + 4, 0), (x + 4, 4), (x, 4)], close=True,
        dxfattribs={'layer': capa, 'lineweight': 50})
sesion.document.doc.saveas(salida / "modelo_dos_plantas.dxf")
assert len(list(sesion.document.doc.modelspace().query("DIMENSION"))) > 0

# Se usa el selector real de Qt, también en CI; no se sustituye la función de guardado.
QApplication.setAttribute(Qt.AA_DontUseNativeDialogs, True)
app = QApplication([])
ventana = MainWindow()
ventana.plugins.loaded[cargado.spec.id] = cargado
assert ventana.plugins.activate(cargado.spec.id)
ventana.new_document()
ventana.resize(1800, 1150)
ventana.show()
if visible:
    assert QTest.qWaitForWindowExposed(ventana, 10000)
    assert ventana.viewport.isValid()
ventana.open_path(salida / "modelo_dos_plantas.dxf")


def esperar():
    limite = time.monotonic() + 40
    while time.monotonic() < limite:
        app.processEvents()
        pendiente = getattr(ventana.tools, "_regen_timer", None)
        if (
            ventana.document is not None
            and ventana.document.path == salida / "modelo_dos_plantas.dxf"
            and getattr(ventana, "_regen_worker", None) is None
            and not (pendiente is not None and pendiente.isActive())
        ):
            QTest.qWait(50)
            if not ventana.tools.caches_warming():
                return
        QTest.qWait(20)
    raise AssertionError("La ventana no terminó de abrir o regenerar")


esperar()
ctx = PluginContext(host=ventana, echo=ventana.command_line.echo)
meta = mod("architectural").metadata
muro = next(
    e
    for e in ventana.document.doc.modelspace()
    if (meta(e) or {}).get("kind") == "wall"
)
identidad = meta(muro)["id"]
altura = meta(muro)["height"]
ctx.execute(
    mod("architectural_v10").EditArchitecturalCommand(
        muro, {**meta(muro), "height": 2.9}
    )
)
esperar()
assert meta(muro)["height"] == 2.9
ventana.history.undo()
assert meta(muro)["height"] == altura
ventana.history.redo()
assert meta(muro)["height"] == 2.9 and meta(muro)["id"] == identidad
ventana.history.undo()
esperar()
mod('vistas_arq').actualizar(ctx, solo_obsoletas=True)
assert all(mod('vistas_estado').estado(ventana.document.doc, datos)['estado'] == 'al día'
           for _ancla, datos in mod('vistas_arq').vistas(ventana.document.doc))
resultados = []


def imprimir(nombre, area, escala, espera_vacio=False):
    ruta = salida / f"{nombre}.pdf"
    # El recorrido solo sustituye sus propias salidas sintéticas. Evita que una
    # repetición abra otra confirmación encima del selector que se está probando.
    if ruta.exists():
        ruta.unlink()
    # La ventana de impresión acepta públicamente el estado de selección del área.
    dialogo = PrintDialog(ventana, state={"area": "window", "window": area})
    dialogo.paper.setCurrentText("A3")
    dialogo.orientation.setCurrentIndex(dialogo.orientation.findData(True))
    dialogo.units.setCurrentIndex(dialogo.units.findData(1000.0))
    indice = next(
        i
        for i in range(dialogo.scale.count())
        if (
            tuple(dialogo.scale.itemData(i))
            if isinstance(dialogo.scale.itemData(i), (tuple, list))
            else dialogo.scale.itemData(i)
        )
        == escala
    )
    dialogo.scale.setCurrentIndex(indice)
    dialogo.style.setCurrentIndex(dialogo.style.findData("monochrome.ctb"))
    assert dialogo.scale.currentIndex() == indice
    selectores = []

    def guardar():
        activo = QApplication.activeModalWidget()
        if isinstance(activo, QFileDialog) and not activo.property("cierre_preparado"):
            activo.setProperty("cierre_preparado", True)
            selectores.append(type(activo).__name__)

            def escribir():
                # Esperar al modelo de archivos evita que su carga borre el nombre escrito.
                campo = activo.findChild(QLineEdit, "fileNameEdit")
                assert campo is not None
                campo.setText(str(ruta))
                QTimer.singleShot(100, activo.accept)

            QTimer.singleShot(300, escribir)

    temporizador = QTimer()
    temporizador.timeout.connect(guardar)
    temporizador.start(100)
    dialogo.show()
    QTest.qWait(100)
    if visible:
        assert dialogo.grab().save(str(salida / f"{nombre}_impresion.png"))
    boton = next(b for b in dialogo.findChildren(QPushButton) if "PDF" in b.text())
    QTimer.singleShot(100, boton.click)
    assert dialogo.exec() == PrintDialog.Accepted
    temporizador.stop()
    assert selectores and ruta.read_bytes().startswith(b"%PDF")
    documento = QPdfDocument(app)
    assert documento.load(str(ruta)) == QPdfDocument.Error.None_
    assert documento.pageCount() == 1
    hoja = documento.pagePointSize(0)
    assert abs(hoja.width() - 1191) < 2 and abs(hoja.height() - 842) < 2
    imagen = documento.render(0, QSize(1684, 1190))
    assert not imagen.isNull()
    # QtPdf deja transparentes los márgenes; el visor de papel los muestra blancos.
    papel = QImage(imagen.size(), QImage.Format_RGB32)
    papel.fill(Qt.white)
    pintor = QPainter(papel)
    pintor.drawImage(0, 0, imagen)
    pintor.end()
    tinta = sum(
        papel.pixelColor(x, y).lightness() < 200
        for x in range(0, papel.width(), 4)
        for y in range(0, papel.height(), 4)
    )
    if espera_vacio:
        assert tinta == 0, 'Se ha impreso la guía auxiliar no imprimible'
    else:
        assert tinta > 100, "La hoja PDF no contiene un dibujo visible"
    assert papel.save(str(salida / f"{nombre}.png"))
    resultados.append(
        {
            "pdf": ruta.name,
            "bytes": ruta.stat().st_size,
            "paginas": 1,
            "papel": "A3 horizontal",
            "escala": escala or "ajustar",
            "selector_real": True,
            "muestras_con_tinta": tinta,
            "control_no_imprimible": espera_vacio,
        }
    )
    documento.close()


for nivel, nombre in [(baja, "01_planta_baja"), ("primera", "02_planta_primera")]:
    catalogo = mod("levels").load(ventana.document)
    catalogo["active"] = nivel
    mod("levels").apply(ctx, catalogo)
    for planta in catalogo["levels"]:
        mod("level_layers").set_state(ctx, planta["id"], "on", planta["id"] == nivel)
    esperar()
    ventana.tools.cancel()
    ventana.viewport.view.zoom_extents(-1, -1.5, 9, 6)
    ventana.regen_in_memory()
    esperar()
    QTest.qWait(100)
    if visible:
        assert ventana.grab().save(str(salida / f"{nombre}_ventana.png"))
    imprimir(nombre, (-2, -2.5, 10, 6.5), (1, 50))
for planta in catalogo["levels"]:
    mod("level_layers").set_state(ctx, planta["id"], "on", True)
esperar()
imprimir("03_vistas", (10, -2, 23, 23), (1, 100))
imprimir("04_memoria", (23, -18, 45, 2), None)
imprimir('05_interiores', (48, -2, 82, 6), (1, 100))
imprimir('06_perspectiva', (48, 10, 70, 27), None)
imprimir('07_control_guia_no_imprimible', (98, -2, 106, 6), (1, 50), espera_vacio=True)
imprimir('08_control_trazo_imprimible', (110, -2, 118, 6), (1, 50))
assert all(mod('vistas_estado').estado(ventana.document.doc, datos)['estado'] == 'al día'
           for _ancla, datos in mod('vistas_arq').vistas(ventana.document.doc))
ventana.document.save_as(salida / "modelo_dos_plantas_final.dxf")
informe = mod("diagnostico").elementos(ventana.document.doc)
if visible:
    diagnostico = mod("diagnostico")
    cuadro = diagnostico.dialogo(
        ctx,
        diagnostico.texto(diagnostico.recoger(ventana.document, cargado.spec.version)),
    )
    cuadro.show()
    assert QTest.qWaitForWindowExposed(cuadro, 5000)
    assert cuadro.grab().save(str(salida / "05_arqdiag.png"))
    cuadro.hide()
(salida / "RESULTADO_PDF.json").write_text(
    json.dumps(
        {
            "correcto": True,
            "perfil": os.environ.get("ARQ_PERFIL"),
            "version": cargado.spec.version,
            "ventana_visible": visible,
            "edicion_deshacer_rehacer": True,
            "identidad_conservada": True,
            "pdf": resultados,
            "contador": informe,
        },
        ensure_ascii=False,
        indent=2,
        default=str,
    )
    + "\n"
)
ventana.hide()
app.processEvents()
faulthandler.cancel_dump_traceback_later()
