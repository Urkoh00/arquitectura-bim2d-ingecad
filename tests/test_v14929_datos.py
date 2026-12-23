# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: DATOSCTE en ficha y por texto, panel, informe y registro de fuentes (v1.49.29).
import pytest

from arquitectura_ingecad import cumplimiento as C
from arquitectura_ingecad import datos_cte as D
from arquitectura_ingecad import datos_cte_tools as DT
from arquitectura_ingecad import datos_partida as DP
from arquitectura_ingecad import informe_cte
from arquitectura_ingecad import normativa_fuentes as NF
from arquitectura_ingecad import parameters_arq as PA
from arquitectura_ingecad import radon_hs6 as R
from tests.escenario_auditoria4 import Sesion
from tests.escenario_v14928 import edificio


@pytest.fixture(scope="module")
def qapp():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def _sitio(s, provincia="Badajoz", municipio="Mérida"):
    PA.guardar_parametros(s.ctx, DP.aplicar(PA.load_defaults(s.d), provincia=provincia, municipio=municipio, altitud=217))


def _texto(s, respuestas):
    """Ejecuta -DATOSCTE con esas respuestas; None es Intro."""
    s.ctx.prompt = s.avisos.append
    s.ctx.finish = lambda: s.avisos.append("FIN")
    orden = DT.DatosCteTexto(s.ctx)
    orden.start()
    for respuesta in respuestas:
        orden.on_enter() if respuesta is None else orden.on_option(respuesta)
    while s.avisos[-1] != "FIN":
        orden.on_enter()
    return orden


def test_por_texto_con_un_solo_deshacer():
    with Sesion() as s:
        _sitio(s)
        antes = PA.load_defaults(s.d)
        _texto(s, ["Radón", "No", "No", "Lámina con ensayo de difusión al radón", "8,5", "2", "Despresurización del terreno"])
        datos = D.config(PA.load_defaults(s.d)["general"])["radon"]
        assert (datos["barrera"], datos["sistema"]) == ("lamina", "despresurizacion")
        assert datos["difusion"] == pytest.approx(8.5e-12) and datos["espesor"] == 2.0
        assert any(a.startswith("[CUMPLE] HS 6") for a in s.avisos)
        s.h.undo()
        assert PA.load_defaults(s.d) == antes


def test_por_texto_se_elige_el_apartado_sin_tildes_y_se_rechaza_otro():
    with Sesion() as s:
        s.ctx.prompt, s.ctx.finish = s.avisos.append, lambda: s.avisos.append("FIN")
        orden = DT.DatosCteTexto(s.ctx)
        orden.start()
        assert orden.on_option("xyz") is False and orden.on_option("bomb") is True


def test_la_ficha_guarda_lo_mismo_que_el_texto(qapp):
    with Sesion() as s:
        _sitio(s)
        valores = PA.load_defaults(s.d)
        cuadro, leer = DT.formulario(s.ctx, valores)
        assert leer() == {**valores, "general": {**valores["general"], "datos_cte": D.defectos()}}
        radon, fachadas = cuadro._arq["radon"], cuadro._arq["fachadas"]
        assert not radon["espesor"].isVisibleTo(cuadro)
        radon["barrera"].setCurrentIndex(radon["barrera"].findData("lamina"))
        radon["difusion"].setText("8,5")
        radon["espesor"].setText("2")
        radon["sistema"].setCurrentIndex(radon["sistema"].findData("local"))
        fachadas["reaccion"].setText("b-s1,d0")
        cuadro._arq["bomberos"]["vial_ancho"].setText("4")
        datos = D.config(leer()["general"])
        assert datos["radon"]["difusion"] == pytest.approx(8.5e-12) and datos["fachadas"]["reaccion"] == "B-s1,d0"
        assert datos["bomberos"]["vial_ancho"] == 4.0
        # Reabrir y aceptar no cambia nada.
        guardado = leer()
        otro, leer_otro = DT.formulario(s.ctx, guardado)
        assert otro is not None and leer_otro() == guardado
        fachadas["reaccion"].setText("ignífuga")
        with pytest.raises(ValueError, match="Reacción al fuego"):
            leer()


def test_proyectoarq_ofrece_los_municipios_de_la_provincia(qapp):
    from arquitectura_ingecad.bim_dialogs import proyecto_form
    with Sesion() as s:
        _sitio(s)
        cuadro, leer = proyecto_form(s.ctx, PA.load_defaults(s.d))
        municipio, provincia = cuadro._arq["municipio"], cuadro._arq["provincia"]
        # Badajoz tiene documento reconocido de zonas (v1.49.43): la ficha ofrece todos sus municipios.
        from arquitectura_ingecad import zonas_climaticas as Z
        assert municipio.currentText() == "Mérida" and municipio.count() == len(Z.municipios("Badajoz")) == 165
        assert "zona II" in cuadro._arq["radon"].text()
        assert leer()["general"]["emplazamiento"]["municipio"] == "Mérida"
        provincia.setCurrentIndex(provincia.findData("Cádiz"))
        assert municipio.count() == 0 and municipio.currentText() == "Mérida"      # no se borra lo escrito
        assert "no está en la lista de Cádiz" in cuadro._arq["radon"].text()


def test_panel_e_informe():
    with Sesion() as s:
        edificio(s, 2)
        _sitio(s)
        PA.guardar_parametros(s.ctx, D.aplicar(PA.load_defaults(s.d), "radon", {"separado": True, "referencia": "Plano A-12"}))
        filas = {f["clave"]: f for f in C.evaluar(s.d)}
        assert {"hs6_radon", "si2_huecos", "si2_reaccion", "si4_extintores", "si5_entorno", "si5_huecos"} <= set(filas)
        assert filas["hs6_radon"]["estado"] == "NO APLICA" and "Plano A-12" in filas["hs6_radon"]["alcance"]
        assert filas["si_resto"]["exigencia"] == "SI 2 · Propagación por las cubiertas"
        assert "radón" not in filas["hs_resto"]["exigencia"]
        html = informe_cte.texto_html(list(filas.values()), [])
        assert "articulado de 04-03-2025" in html and "Ediciones del CTE utilizadas" in html
        assert "articulado de 20-12-2019" in html                        # el DB-HR se comprueba desde la 1.49.65
        assert any("DB-SI (Seguridad en caso de incendio)" in linea for linea in C.lineas_texto(list(filas.values())))


def test_un_modelo_vacio_no_cumple_nada_de_lo_nuevo():
    with Sesion() as s:
        filas = {f["clave"]: f for f in C.evaluar(s.d)}
        assert filas["hs6_radon"]["estado"] == "PENDIENTE" and filas["si"]["estado"] == "NO APLICA"
        assert not any(c.startswith(("si2_", "si4", "si5")) for c in filas)


def test_registro_de_fuentes():
    from arquitectura_ingecad import radon_municipios
    for tabla in NF.TABLAS:
        assert tabla.documento in NF.DOCUMENTOS and NF.valor(tabla) is not None
        assert 1 <= min(tabla.paginas) <= max(tabla.paginas) <= NF.DOCUMENTOS[tabla.documento].paginas
    assert len({d.sha256 for d in NF.DOCUMENTOS.values()}) == 5 and all(len(d.sha256) == 64 for d in NF.DOCUMENTOS.values())
    assert radon_municipios.PDF_SHA256 == NF.DOCUMENTOS["DB-HS"].sha256
    assert NF.numeros({"a": (1, None, "x", (2.5, True, float("inf")))}) == {1, 2.5}


def test_tiposmuro_por_texto_conserva_las_clases_de_fuego():
    with Sesion() as s:
        valores = PA.load_defaults(s.d)
        tipo = next(t for t in valores["wall_types"] if t["name"] == "Termoarcilla 29")
        tipo.update(resistencia_fuego="REI 120", reaccion_fuego="A1", descripcion="Muro exterior")
        PA.guardar_parametros(s.ctx, valores)
        PA.tipos_muro(s.ctx, "Termoarcilla 29 = 0,29 Bloque Termoarcilla + 0,02 Mortero")
        nuevo = next(t for t in PA.load_defaults(s.d)["wall_types"] if t["name"] == "Termoarcilla 29")
        assert len(nuevo["layers"]) == 2 and nuevo["thickness"] == 0.31
        assert (nuevo["resistencia_fuego"], nuevo["reaccion_fuego"], nuevo["descripcion"], nuevo["id"]) == (
            "REI 120", "A1", "Muro exterior", tipo["id"])
