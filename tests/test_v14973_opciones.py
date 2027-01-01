# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: todos los botones de opciones deben producir el mismo efecto que su respuesta escrita.
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from core.i18n.keywords import shown_options
from tools.base import Tool, ToolContext

from tests import test_ingecad_integration

plugin = test_ingecad_integration.plugin

from arquitectura_ingecad import anfitrion


@pytest.mark.parametrize('aviso, respuestas', [
    ('Vista [cOtas=No/Obsoletas=Sí/Actualizar/Alcance]:',
     ('cOtas', 'Obsoletas', 'Actualizar', 'Alcance')),
    ('Datos [Radón/Rayo/Ruido/Agua caliente/Aparcamiento/Fotovoltaica/Fachadas]:',
     ('Radón', 'Rayo', 'Ruido', 'Agua', 'Aparcamiento', 'Fotovoltaica', 'Fachadas')),
    ('Tipo [#1 PYL 78/48/#2 Alicante/Alacant/#3 Sí]:', ('#1', '#2', '#3')),
    ('Muro [F5/Espesor/Altura]:', ('F5', 'Espesor', 'Altura')),
])
def test_opciones_unicas_sin_partir_etiquetas(aviso, respuestas):
    mostrado, equivalencias = anfitrion.preparar_opciones(aviso)
    botones = shown_options(mostrado)[1]
    claves = [clave for _etiqueta, clave in botones]
    assert len(claves) == len(set(claves)) == len(respuestas)
    assert tuple(equivalencias[clave] for clave in claves) == respuestas
    if 'PYL' in aviso:
        assert '78∕48' in botones[0][0]
        assert 'Alicante∕Alacant' in botones[1][0]


def test_conserva_las_abreviaturas_univocas_de_toda_la_etiqueta():
    original = 'Opciones [punto de Inserción/ajuste Cerco/cErco]:'
    preparado, _equivalencias = anfitrion.preparar_opciones(original)
    assert [c for _e, c in shown_options(preparado)[1]] == ['I', 'C', 'E']


def test_no_descarta_argumentos_numericos_de_una_opcion():
    preparado, equivalencias = anfitrion.preparar_opciones('Girar [Giro 90/Giro 180]:')
    assert [equivalencias[c] for _e, c in shown_options(preparado)[1]] == ['Giro 90', 'Giro 180']


def test_etiqueta_descriptiva_conserva_la_clave_que_declara_el_handler():
    aviso = 'Datos [punto de Inserción/altura de Texto/capas de muro K/capas de piLar]:'
    preparado, equivalencias = anfitrion.preparar_opciones(aviso)
    assert [equivalencias[c] for _e, c in shown_options(preparado)[1]] == ['I', 'T', 'K', 'L']


def test_abreviatura_ambigua_no_ejecuta_la_primera_opcion():
    recibidos = []
    mensajes = []

    class Selector(Tool):
        def on_option(self, texto):
            recibidos.append(texto)
            return True

    anfitrion.adaptar_prompt(Selector, str)
    contexto = ToolContext(execute=lambda _c: None, prompt=lambda _t: None,
                          echo=mensajes.append, finish=lambda: None)
    selector = Selector(contexto)
    selector.prompt('Datos [Radón/Rayo/Ruido]:')
    assert selector.on_option('R')
    assert recibidos == []
    assert mensajes and 'ambigua' in mensajes[-1]
    assert selector.on_option('Rayo')
    assert recibidos == ['Rayo']


@pytest.mark.parametrize('modo', ['', '--designar', '--guiados'])
def test_botones_y_palabras_en_ventana_real(tmp_path, plugin, modo):
    destino = Path(os.environ.get('ARQ_RESULTADOS_V14973', tmp_path))
    destino = destino / (modo.lstrip('-') or 'completo')
    destino.mkdir(parents=True, exist_ok=True)

    def recorrer(grupo):
        salida = destino / f'opciones_{grupo}.json'
        entorno = dict(os.environ, QT_QPA_PLATFORM=os.environ.get('ARQ_QPA_VENTANA') or 'offscreen')
        if os.environ.get('ARQ_QPA_VENTANA'):
            entorno['QT_DEBUG_PLUGINS'] = '1'
        if pantalla := os.environ.get('ARQ_DISPLAY_VENTANA'):
            entorno['DISPLAY'] = pantalla
        # Cada proceso tiene su QApplication, dibujo y directorios de usuario propios.
        with (destino/f'opciones_{grupo}.log').open('w', encoding='utf-8') as registro:
            proceso = subprocess.run(
                [sys.executable, '-X', 'utf8', '-X', 'faulthandler', '-I',
                 str(Path(__file__).with_name('ventana_opciones_v14973.py')),
                 '--salida', str(salida), '--grupo', str(grupo), '--grupos', '4',
                     *(['--exigir-opengl'] if os.environ.get('ARQ_QPA_VENTANA') else []),
                 *([modo] if modo else [])],
                env=entorno, stdout=registro, stderr=registro,
                text=True, encoding='utf-8', timeout=3600, check=False,
            )
        assert salida.is_file(), (proceso.returncode,
                                  (destino/f'opciones_{grupo}.log').read_text(encoding='utf-8')[-6000:])
        informe = json.loads(salida.read_text(encoding='utf-8'))
        assert not informe['fallos'], informe['fallos'][:20]
        assert proceso.returncode == 0
        return informe

    with ThreadPoolExecutor(max_workers=4) as ejecutor:
        informes = list(ejecutor.map(recorrer, range(4)))
    casos = [c for informe in informes for c in informe['casos']]
    assert casos
    assert any(c['ruta'] for c in casos), 'Falta recorrer los avisos siguientes al inicial'
    ordenes = [n for informe in informes for n in informe['ordenes']]
    assert len(ordenes) == len(set(ordenes))
    if not modo:
        assert len(casos) > 271
        assert set(ordenes) == set(plugin.tools) | set(plugin.commands)
        con_ficha_inicial = {'MURO', 'PILAR', 'RECINTO', 'ESCALERAARQ',
                            'CARPINTERIA', 'PUERTAARQ', 'VENTANAARQ', 'SUPERFICIES'}
        assert con_ficha_inicial <= {c['orden'] for c in casos}, 'Falta aceptar una ficha inicial válida'


def test_exigir_opengl_rechaza_offscreen_antes_de_abrir_la_ventana(tmp_path):
    entorno = dict(os.environ, QT_QPA_PLATFORM='offscreen')
    entorno.pop('DISPLAY', None)
    salida = tmp_path / 'pantalla_no_admitida.json'
    proceso = subprocess.run(
        [sys.executable, '-X', 'utf8', '-I',
         str(Path(__file__).with_name('ventana_opciones_v14973.py')),
         '--salida', str(salida), '--exigir-opengl', '--orden=CUBEDIT'],
        env=entorno, capture_output=True, text=True, encoding='utf-8', timeout=90, check=False,
    )
    assert proceso.returncode == 1, proceso.stdout + proceso.stderr
    assert 'La plataforma del recorrido no admite QOpenGLWidget' in proceso.stderr
    assert not salida.exists()


def test_catalogo_conserva_los_codigos_entre_parentesis_y_su_valor():
    nombre = 'Perfil rectangular (RHS)'
    preparado, equivalencias = anfitrion.preparar_opciones(
        f'Tipo [#1 {nombre}/#2 Material (EPS)]:')
    botones = shown_options(preparado)[1]
    visibles = [re.sub(r'\(\s+([A-Za-z]{1,3})\s+\)', r'(\1)', etiqueta)
                for etiqueta, _clave in botones]
    assert f'#1 {nombre}' in visibles[0]
    assert '#2 Material (EPS)' in visibles[1]
    assert [equivalencias[clave] for _etiqueta, clave in botones] == ['#1', '#2']


def test_repetir_un_aviso_preparado_no_altera_el_nombre_del_catalogo():
    avisos = []

    class Selector(Tool):
        def on_option(self, _texto):
            return True

    anfitrion.adaptar_prompt(Selector, str)
    contexto = ToolContext(execute=lambda _c: None, prompt=avisos.append,
                          echo=lambda _m: None, finish=lambda: None)
    selector = Selector(contexto)
    selector.prompt('Tipo [#1 Perfil (RHS)/#2 Material (EPS)]:')
    selector.prompt(avisos[-1])
    assert avisos[0] == avisos[1]
    assert 'RHS' in avisos[1] and 'EPS' in avisos[1]


@pytest.mark.parametrize('orden', ['BLOQUE', '-BLOQUE'])
def test_medidas_del_mueble_no_ocultan_las_opciones_reales(plugin, orden):
    from tests.test_wall_tools import Session

    sesion = Session(plugin)
    herramienta = sesion.tool(orden)
    assert herramienta.on_option('1')
    aviso = herramienta._arq_aviso_preparado
    anterior, botones, _posterior = shown_options(aviso)
    assert '1.7 × 0.85 m' in anterior
    equivalencias = herramienta._arq_opciones
    assert [equivalencias[clave] for _etiqueta, clave in botones] == [
        'Tipo', 'Ancho', 'Fondo', 'Alto', 'Giro', 'Cota', 'Punto', 'Sillas',
        'Modulos', 'Planta', 'Montaje', 'Longitud', 'Lado', 'Diametro',
        'Asiento', 'Borde', 'Inclinacion', 'Cara', 'Libre', 'Separacion',
        'Recinto', 'Ficha', 'Repetir', 'Ultimo', 'Fin',
    ]
    assert not list(sesion.document.doc.modelspace())
    assert sesion.history.depth == 0


@pytest.mark.parametrize('orden', ['FORJADO', '-FORJADO'])
def test_forjado_no_ofrece_cambiar_clase_despues_del_primer_punto(plugin, orden):
    from tests.test_wall_tools import Session

    sesion = Session(plugin)
    herramienta = sesion.tool(orden)
    if hasattr(herramienta, '_campos_texto'):
        for _campo in tuple(herramienta._campos_texto):
            herramienta.on_enter()
    assert shown_options(herramienta._arq_aviso_preparado)[1]
    herramienta.on_point((70.0, 20.0))
    assert not shown_options(herramienta._arq_aviso_preparado)[1]
    assert herramienta.on_option('retroceder')
    assert shown_options(herramienta._arq_aviso_preparado)[1]


def test_curvas_de_nivel_no_presentan_el_valor_predeterminado_como_boton(plugin):
    from tests.test_wall_tools import Session

    sesion = Session(plugin)
    herramienta = sesion.tool('-CURVAS3D')
    avisos = [t for t in sesion.out if 'Indicar altura base' in t]
    assert avisos and not shown_options(avisos[-1])[1]
    herramienta.on_enter()
    avisos = [t for t in sesion.out if 'Indicar incremento' in t]
    assert avisos and not shown_options(avisos[-1])[1]
    herramienta.on_enter()
    assert herramienta.base == 0.0
    assert herramienta.step == 1.0
    assert herramienta._phase == 'curvas'
