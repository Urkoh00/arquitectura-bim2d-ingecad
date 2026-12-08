# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el dato BIM que no cabe en XDATA continúa en el diccionario de extensión de la entidad.
from tests import test_r34_estructura_cad as estructura
from tests.escenarios_r27 import modulo

plugin = estructura.plugin


def test_cubierta_con_barras_se_guarda_relee_y_copia_entera(plugin, tmp_path):
    from core.document import Document

    arquitectura = modulo(plugin, "architectural")
    sesion, techo = estructura.crear_estructura(plugin)
    datos = arquitectura.metadata(techo)
    assert datos["structure"]["identities"]
    assert len(arquitectura.json.dumps(datos, separators=(",", ":"))) > arquitectura.MAX_XDATA
    xdata = sum(len(t.value) for t in techo.get_xdata(arquitectura.APPID) if t.code == 1000)
    assert xdata <= arquitectura.MAX_XDATA and techo.has_extension_dict

    ruta = tmp_path / "cubierta_con_barras.dxf"
    sesion.document.save_as(ruta)
    releida = next(e for e in Document.load(ruta).doc.modelspace()
                   if (arquitectura.metadata(e) or {}).get("kind") == "roof")
    assert arquitectura.metadata(releida) == datos

    copia = techo.copy()
    assert arquitectura.metadata(copia) == datos


def test_al_encoger_se_retira_la_continuacion_y_si_falta_el_dato_es_ilegible(plugin):
    arquitectura = modulo(plugin, "architectural")
    sesion, techo = estructura.crear_estructura(plugin)
    espacio = sesion.document.doc.modelspace()
    datos = arquitectura.metadata(techo)

    techo.get_extension_dict().discard(arquitectura.APPID)
    assert arquitectura.metadata(techo) is None and arquitectura.ilegible(techo)

    arquitectura._xdata(espacio, techo, datos)
    assert arquitectura.metadata(techo) == datos
    pequeno = {clave: valor for clave, valor in datos.items() if clave != "structure"}
    arquitectura._xdata(espacio, techo, pequeno)
    assert arquitectura.metadata(techo) == pequeno
    assert not techo.has_extension_dict
