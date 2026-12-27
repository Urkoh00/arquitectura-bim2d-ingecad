# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: salidas públicas de las cinco funciones que se van a dividir, sin redondear magnitudes.
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch

import ezdxf

from scripts.medir_rendimiento import huella
from tests.escenario_grande import _Identidades, NAMESPACE


def fichas():
    from PySide6.QtWidgets import QApplication, QAbstractButton, QComboBox, QDoubleSpinBox
    from PySide6.QtWidgets import QLabel, QLineEdit, QSpinBox, QWidget, QGroupBox, QTabBar
    from core.document import Document
    from arquitectura_ingecad import bim_dialogs
    from arquitectura_ingecad.geom.junctions import Wall

    aplicacion = QApplication.instance() or QApplication([])
    casos = []
    configuraciones = [
        ({'type': 'door', 'width': 0.885, 'height': 2.1, 'sill': 0.0}, False),
        ({'type': 'door', 'width': 1.7, 'height': 2.1, 'sill': 0.0,
          'leaves': 2, 'leaf': 0.8, 'leaf2': 0.8, 'main_leaf': 'right', 'handles_mode': 'ambas'}, True),
        ({'type': 'window', 'width': 1.2, 'height': 1.2, 'sill': 0.9}, False),
        ({'type': 'window', 'width': 1.4, 'height': 1.4, 'sill': 0.8,
          'operation': 'FIXED', 'curve_mode': 'curva'}, True),
        ({'type': 'gap', 'width': 1.2, 'height': 2.2, 'sill': 0.0}, True),
    ]
    for perfil in ('planos', 'bim', 'termico'):
        for indice, (registro, editar) in enumerate(configuraciones):
            with patch.dict('os.environ', {'ARQ_PERFIL': perfil}), patch('uuid.uuid4', _Identidades()):
                documento = Document.new()
                documento.doc.header['$FINGERPRINTGUID'] = '{' + str(NAMESPACE).upper() + '}'
                datos = dict(registro, _wall_spec=Wall('muro', (0, 0), (6, 0), 0.3, bulge=0.1))
                contexto = SimpleNamespace(document=documento, services=None)
                dialogo, leer = bim_dialogs.carpentry_form(contexto, datos, editing=editar)
                estados = []

                def capturar():
                    controles = []
                    for widget in dialogo.findChildren(QWidget):
                        if not isinstance(widget, (QComboBox, QLineEdit, QSpinBox,
                                                   QDoubleSpinBox, QLabel, QAbstractButton, QGroupBox)):
                            continue
                        fila = {'clase': type(widget).__name__, 'nombre': widget.objectName(),
                                'oculto': widget.isHidden(), 'habilitado': widget.isEnabled()}
                        if isinstance(widget, QComboBox):
                            fila.update(indice=widget.currentIndex(), opciones=[
                                (widget.itemText(k), widget.itemData(k)) for k in range(widget.count())])
                        elif isinstance(widget, (QSpinBox, QDoubleSpinBox)):
                            fila.update(valor=widget.value(), minimo=widget.minimum(),
                                        maximo=widget.maximum(), sufijo=widget.suffix())
                        elif isinstance(widget, (QLineEdit, QLabel, QAbstractButton)):
                            fila['texto'] = widget.text()
                        if isinstance(widget, QAbstractButton):
                            fila['marcado'] = widget.isChecked()
                        if isinstance(widget, QGroupBox):
                            fila['titulo'] = widget.title()
                        if (isinstance(widget.parent(), QTabBar)
                                and widget.objectName() in ('ScrollLeftButton', 'ScrollRightButton')):
                            # Flechas propias de Qt: aparecen si las pestañas no caben con la letra
                            # del sistema (en Windows, sí). Se anotan como en la referencia.
                            fila.update(oculto=True, habilitado=True)
                        controles.append(fila)
                    return {'titulo': dialogo.windowTitle(), 'valores': leer(), 'controles': controles}

                estados.append(capturar())
                campos = dialogo._arq
                if registro['type'] == 'door':
                    campos['leaf'].setValue(0.725)
                    campos['handles_mode'].setCurrentIndex(1)
                elif registro['type'] == 'window':
                    campos['curve_mode'].setCurrentIndex(1 - campos['curve_mode'].currentIndex())
                    campos['proteccion'].setCurrentIndex(1)
                    campos['proteccion_bajada'].setValue(50)
                else:
                    campos['width'].setValue(1.7)
                aplicacion.processEvents()
                estados.append(capturar())
                casos.append({'caso': f'{perfil}-{indice}', 'estados': estados})
                dialogo.close()
                dialogo.deleteLater()
                aplicacion.processEvents()
    return casos


def esqueletos():
    from arquitectura_ingecad.geom.esqueleto_cubierta import esqueleto, panos_de_segmentos
    exteriores = [
        [(0, 0), (6, 0), (6, 4), (0, 4)],
        [(0, 0), (6, 0), (6, 2), (2, 2), (2, 6), (0, 6)],
        [(0, 0), (8, 0), (8, 8), (6, 8), (6, 2), (2, 2), (2, 8), (0, 8)],
        [(0, 4), (3, 4), (3, 0), (5, 0), (5, 4), (8, 4), (8, 6), (0, 6)],
        [(0, 0), (10, 0), (10, 8), (0, 8)],
        [(0, 0), (3, -1e-6), (6, 0), (6, 4), (0, 4)],
    ]
    salida = []
    for indice, exterior in enumerate(exteriores):
        anillos = [exterior]
        if indice == 4:
            anillos.append([(3, 2), (3, 6), (7, 6), (7, 2)])
        poligonos = []
        inicio = 0
        for anillo in anillos:
            poligonos.append((anillo, list(range(inicio, inicio + len(anillo)))))
            inicio += len(anillo)
        velocidades = {i: 1.0 for i in range(inicio)}
        for ponderado in (False, True):
            if ponderado:
                velocidades[0] = 0.5
            trazas, _frentes = esqueleto(poligonos, velocidades)
            trazas = sorted((list(a), list(b), sorted(etiquetas)) for a, b, etiquetas in trazas)
            panos = panos_de_segmentos([(a, b, set(e)) for a, b, e in trazas], range(inicio))
            salida.append({'caso': [indice, ponderado], 'trazas': trazas, 'panos': panos})
    return salida


def conversiones():
    from arquitectura_ingecad.conversion_plan import analyse, Classification
    salida = []
    for caso in range(5):
        dibujo = ezdxf.new()
        for capa in ('Muros', 'Puertas', 'Ventanas', 'Armarios'):
            dibujo.layers.new(capa)
        espacio = dibujo.modelspace()
        if caso in (0, 1, 2):
            for y in (0, 0.3):
                espacio.add_line((0, y), (8, y), dxfattribs={'layer': 'Muros'})
            if caso == 1:
                espacio.add_lwpolyline([(2, 0), (3, 0), (3, 0.3), (2, 0.3)],
                                      close=True, dxfattribs={'layer': 'Ventanas'})
            if caso == 2:
                espacio.add_arc((4, 0), 0.8, 0, 90, dxfattribs={'layer': 'Puertas'})
        if caso == 3:
            for radio in (2, 2.3):
                espacio.add_arc((4, 4), radio, 0, 120, dxfattribs={'layer': 'Muros'})
        if caso == 4:
            bloque = dibujo.blocks.new('Bloque sintético')
            for y in (0, 0.2):
                bloque.add_line((0, y), (5, y))
            espacio.add_blockref(bloque.name, (2, 2), dxfattribs={'layer': 'Muros'})
            espacio.add_lwpolyline([(7, 2), (9, 2), (9, 3), (7, 3)],
                                  close=True, dxfattribs={'layer': 'Armarios'})
        clasificacion = Classification({'Muros': 'muros', 'Puertas': 'puertas',
                                        'Ventanas': 'ventanas', 'Armarios': 'armarios'})
        plan = analyse(dibujo, (-5, -5), (15, 15), clasificacion)
        salida.append({'caso': caso, 'resultado': plan.result, 'avisos': plan.warnings,
                        'huella': plan.fingerprint, 'papeles': plan.wall_roles,
                        'huecos_curvos': plan.curved_openings, 'detalles': plan.opening_details,
                        'revisar': plan.review_segments})
    return salida


def contratos():
    from core.commands import History
    from core.document import Document
    from arquitectura_ingecad import architectural_v10 as A, exchange, levels
    from arquitectura_ingetrazo.arquitectura_bim import validate_contract
    with patch('uuid.uuid4', _Identidades()):
        documento = Document.new()
        documento.doc.header['$FINGERPRINTGUID'] = '{' + str(NAMESPACE).upper() + '}'
        levels.StoreCatalog(levels.default_catalog(documento.doc)).do(documento)
        historial = History(documento)
        historial.execute(A.create_wall((0, 0), (5, 0), 0.2, 3))
        historial.execute(A.create_wall((5, 0), (5, 4), 0.2, 3))
        contrato = exchange.build(documento.doc)
    salida = []
    for caso in range(11):
        datos = deepcopy(contrato)
        if caso == 1:
            datos['units'] = 'mm'
        elif caso == 2:
            datos['elements'][1]['guid'] = datos['elements'][0]['guid']
        elif caso == 3:
            datos['elements'][1]['id'] = datos['elements'][0]['id']
        elif caso == 4:
            datos['elements'][0]['volume'] = -1
        elif caso == 5:
            datos['elements'][0]['faces'].pop()
        elif caso == 6:
            datos['elements'][0]['ifc_class'] = 'IfcNoAdmitido'
        elif caso == 7:
            datos['elements'][0]['host'] = 'inexistente'
        elif caso == 8:
            datos['active_level_id'] = 'inexistente'
        elif caso == 9:
            datos['elements'][0]['parts'] = [{'name': 'Pieza incorrecta'}]
        elif caso == 10:
            datos['elements'][0]['volume'] = float('nan')
        try:
            resultado = validate_contract(datos)
        except ValueError as error:
            salida.append({'caso': caso, 'error': str(error)})
        else:
            salida.append({'caso': caso, 'aceptado': resultado is datos, 'huella': huella(resultado)})
    return salida


def herramientas():
    from tools.base import Tool
    from arquitectura_ingecad.vistas_arq import crear_herramientas
    resultado = crear_herramientas(Tool)
    # Solo los métodos que define o sustituye el plugin: los heredados sin cambios
    # dependen de la versión de IngeCAD (la 0.8.1 añade ``on_tab`` a ``Tool``).
    return {clase.name: {'clase': clase.__name__, 'nombre': clase.name,
                         'metodos': sorted(k for k in dir(clase)
                                           if not k.startswith('_') and callable(getattr(clase, k))
                                           and getattr(clase, k) is not getattr(Tool, k, None)),
                         'tipo': getattr(clase, 'tipo', None)} for clase in resultado}


CARACTERIZADORES = {'fichas': fichas, 'esqueletos': esqueletos, 'conversiones': conversiones,
                    'contratos': contratos, 'herramientas': herramientas}
