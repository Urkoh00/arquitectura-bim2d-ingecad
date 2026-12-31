# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la geometría depende solo de sus primitivas y el dominio no carga los anfitriones.
import ast

from tests import guardas_arquitectura as G


def test_la_geometria_ya_no_importa_servicios_superiores():
    actual = G.inventario()
    assert actual['capas'] == set()


def test_el_dominio_no_importa_la_geometria_ni_la_aplicacion():
    arbol = ast.parse('from ..geom import polygon\nfrom .. import servicio')
    actual = G.dependencias_superiores(arbol, 'arquitectura_ingecad/dominio/prueba.py',
        {'arquitectura_ingecad.geom', 'arquitectura_ingecad.geom.polygon',
         'arquitectura_ingecad.servicio'})
    assert actual == {
        ('arquitectura_ingecad/dominio/prueba.py', 'arquitectura_ingecad.geom.polygon'),
        ('arquitectura_ingecad/dominio/prueba.py', 'arquitectura_ingecad.servicio')}


def test_geom_puede_usar_el_dominio_puro():
    arbol = ast.parse('from ..dominio.clases_elementos import CLASES_MOBILIARIO')
    assert not G.dependencias_superiores(arbol, 'arquitectura_ingecad/geom/prueba.py',
        {'arquitectura_ingecad.dominio.clases_elementos'})


def test_el_dominio_no_carga_ventanas_ni_documentos():
    prohibidos = ('core', 'tools', 'views', 'PySide6', 'ezdxf', 'arquitectura_ingetrazo')
    for ruta, arbol in G.fuentes().items():
        if '/dominio/' not in ruta:
            continue
        for nodo in ast.walk(arbol):
            nombres = []
            if isinstance(nodo, ast.Import):
                nombres = [entrada.name for entrada in nodo.names]
            elif isinstance(nodo, ast.ImportFrom) and not nodo.level:
                nombres = [nodo.module or '']
            assert not any(nombre.split('.')[0] in prohibidos for nombre in nombres), ruta
