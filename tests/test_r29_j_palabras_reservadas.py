# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las opciones del plugin no ocupan los osnap ni sus prolongaciones inglesas.
import inspect
from pathlib import Path

import pytest

from tests import test_ingecad_integration as anfitrion
from tests.opciones_reservadas_r29 import (
    coincidencias, inventariar, inventario_plugin, reservadas,
)

plugin = anfitrion.plugin
RAIZ = Path(__file__).resolve().parents[1] / 'arquitectura_ingecad'


def test_todas_las_herramientas_y_sus_ayudas_entran_en_el_inventario(plugin):
    archivos = set(RAIZ.glob('*.py'))
    paquete = plugin.tools['MURO'].__module__.rsplit('.', 1)[0]
    for nombre, herramienta in plugin.tools.items():
        assert inspect.isclass(herramienta), nombre
        for clase in herramienta.__mro__:
            modulo = inspect.getmodule(clase)
            if modulo is not None and modulo.__name__.startswith(paquete):
                assert RAIZ / Path(inspect.getfile(clase)).name in archivos, nombre
    opciones = inventario_plugin(RAIZ)
    assert opciones and any(opcion.procedencia == 'handler' for opcion in opciones)
    assert any(opcion.procedencia == 'pregunta' for opcion in opciones)
    assert not coincidencias(opciones), coincidencias(opciones)


def test_las_opciones_generadas_de_las_fichas_tambien_se_revisan(plugin):
    from tests.test_wall_tools import Session
    from tests.opciones_reservadas_r29 import Opcion

    opciones = []
    revisadas = set()
    # Cada ficha se responde en un dibujo nuevo. Las listas calculadas (niveles,
    # materiales y categorías) también deben entrar; no basta con leer literales.
    for nombre in sorted(plugin.tools):
        if not nombre.startswith('-'):
            continue
        herramienta = Session(plugin).tool(nombre)
        estados = set()
        for _ in range(500):
            campos = getattr(herramienta, '_campos_texto', None)
            if campos is None:
                break
            campo = campos[herramienta._indice_texto]
            estado = (herramienta._indice_texto, tuple(c.clave for c in campos),
                      repr(herramienta._valores_texto))
            if estado in estados:
                # Una ruta obligatoria no tiene valor por defecto: ya se ha auditado
                # esta pregunta, sin inventar ni leer un archivo externo para continuar.
                break
            estados.add(estado)
            revisadas.add(nombre)
            if campo.tipo == 'opcion':
                for etiqueta, valor in campo.opciones_de(herramienta._valores_texto):
                    for palabra in (etiqueta, valor):
                        if isinstance(palabra, str):
                            opciones.append(Opcion(nombre, herramienta._indice_texto,
                                                    campo.titulo, palabra))
            herramienta.on_enter()
        else:
            pytest.fail('No termina la ficha ' + nombre)
    assert {'-MURO', '-PILAR', '-CARPINTERIA', '-ARMARIOBIM', '-FORJADO', '-RECINTO',
            '-EJES', '-PARAMETROSARQ', '-MEMORIACARP'} <= revisadas
    assert not coincidencias(opciones), coincidencias(opciones)


@pytest.mark.parametrize('palabra', ['END', 'endp', 'Endpoint', 'MID', 'CEN', 'CENT',
                                   'INT', 'INTER', 'EXT', 'EXTE', 'INS', 'INSE',
                                   'ORI', 'ORIG', 'PAR', 'PARA', 'PER', 'PERP',
                                   'TAN', 'TANG', 'NEA', 'NEAR', 'NOD', 'NODE',
                                   'QUA', 'QUAD', 'APP', 'APPI', 'GCE', 'GCEN',
                                   'NON', 'None'])
def test_una_opcion_reservada_nueva_se_detecta_en_una_pregunta(palabra):
    codigo = f'def preguntar(self):\n    self.prompt("Destino [Mover/{palabra}]:")\n'
    encontradas = coincidencias(inventariar(codigo))
    assert any(opcion.palabra.upper() == palabra.upper() for opcion in encontradas)


@pytest.mark.parametrize('palabra', ['_EXT', 'Ext', 'Int', 'Orig', 'Cent', 'Inse', 'Para'])
def test_un_alias_oculto_tambien_se_detecta(palabra):
    codigo = ('def on_option(self, texto):\n'
              f'    return texto.casefold() in ("opcion", "{palabra}")\n')
    assert any(opcion.palabra == palabra for opcion in coincidencias(inventariar(codigo)))


def test_la_lista_se_obtiene_del_anfitrion_y_admite_sus_prefijos():
    from core import osnap

    palabras = reservadas()
    assert {modo.key for modo in osnap.MODES} <= palabras
    assert 'EXTENSION' in palabras and 'EXTE' in palabras and 'NONE' in palabras
    assert all(osnap.override_from_text(palabra) is not None for palabra in palabras)


def test_las_letras_y_palabras_espanolas_sin_colision_se_conservan():
    codigo = '''
def on_option(self, texto):
    self.prompt("Cara [Interior/Exterior/Centro/Origen]:")
    return texto.casefold() in ("i", "e", "c", "o", "interior", "exterior", "centro", "origen")
'''
    assert not coincidencias(inventariar(codigo))
