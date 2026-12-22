# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: figura acotada de plantas y forjados reales, con vista previa sin mutar el dibujo.
from .altura_ficha import forjados_disponibles
from .wall_constraints import forjado_superior


def _forjado(dibujo, catalogo, nivel_id, elegido=None):
    opciones = forjados_disponibles(dibujo, nivel_id)
    identificadores = [ident for _titulo, ident in opciones]
    if elegido is None:
        if len(identificadores) != 1:
            return None
        elegido = identificadores[0]
    if elegido not in identificadores:
        raise ValueError('El forjado de la figura no pertenece a la planta seleccionada')
    registro = forjado_superior({'top_slab_id': elegido, 'top_level_id': nivel_id},
                               catalogo, dibujo)
    superior = registro['base'] + registro['thickness']
    espesor = catalogo.get('_forjados_espesores', {}).get(elegido, registro['thickness'])
    if espesor <= 0:
        raise ValueError('El espesor del forjado debe ser positivo')
    return {**registro, 'thickness': espesor, 'base': superior - espesor}


def _generico(nivel):
    """Forjado nominal de una planta sin forjado real: su cara superior es la
    cota de la planta y su espesor, el genérico guardado en NIVELES."""
    espesor = nivel.get('slab_thickness')
    if espesor is None:
        return None
    return {'id': None, 'base': nivel['elevation'] - espesor, 'thickness': espesor}


def datos_esquema(dibujo, catalogo, nivel_id, forjado_id=None):
    """La altura libre se mide entre forjados reales; a falta de ellos, con el
    espesor genérico de cada planta, y la figura lo dice («genérico»)."""
    nivel = next((n for n in catalogo['levels'] if n['id'] == nivel_id), None)
    if nivel is None:
        raise ValueError('Seleccione una planta de la tabla')
    forjado = _forjado(dibujo, catalogo, nivel_id, forjado_id)
    generico = forjado is None
    if generico:
        forjado = _generico(nivel)
    inferiores = sorted((n for n in catalogo['levels'] if n['elevation'] < nivel['elevation']),
                        key=lambda n: n['elevation'])
    suelo = None
    if inferiores:
        cota = inferiores[-1]['elevation']
        cercanos = [n for n in inferiores if n['elevation'] == cota]
        if len(cercanos) == 1:
            suelo = _forjado(dibujo, catalogo, cercanos[0]['id'])
            if suelo is None:
                suelo = _generico(cercanos[0])
                generico = generico or suelo is not None
    datos = {'nombre': nivel['name'], 'cota_planta': nivel['elevation'],
             'forjado_id': None, 'cara_superior': None, 'cara_inferior': None,
             'espesor': None, 'altura_libre': None, 'suelo_superior': None,
             'suelo_inferior': None, 'generico': False}
    if forjado is not None:
        datos.update(forjado_id=forjado['id'], cara_inferior=forjado['base'],
                     cara_superior=forjado['base'] + forjado['thickness'],
                     espesor=forjado['thickness'], generico=generico)
        if suelo is not None:
            superior_suelo = suelo['base'] + suelo['thickness']
            datos.update(suelo_superior=superior_suelo, suelo_inferior=suelo['base'],
                         altura_libre=forjado['base'] - superior_suelo)
    return datos


def crear_widget(parent=None):
    """La figura pertenece al diálogo; no genera un forjado ni otro modelo geométrico."""
    from PySide6.QtCore import QPointF, QRectF, Qt
    from PySide6.QtGui import QColor, QPainter, QPen
    from PySide6.QtWidgets import QWidget

    class EsquemaNiveles(QWidget):
        def __init__(self):
            super().__init__(parent)
            self.setMinimumSize(360, 440)
            self.datos = None
            self.error = 'Seleccione una planta y un forjado real.'

        def actualizar(self, datos=None, error=''):
            self.datos = datos
            self.error = error
            self.update()

        def paintEvent(self, evento):
            pintor = QPainter(self)
            pintor.setRenderHint(QPainter.Antialiasing)
            pintor.fillRect(self.rect(), QColor('#fafbfc'))
            pintor.setPen(QColor('#243746'))
            if self.datos is None:
                pintor.drawText(self.rect().adjusted(20, 20, -20, -20), Qt.TextWordWrap,
                                self.error)
                return
            datos = self.datos
            filas = [('Planta', datos['nombre']),
                     ('Cota nominal', f"{datos['cota_planta']:+.3f} m")]
            for clave, etiqueta in (('cara_superior', 'Cara superior'),
                                    ('cara_inferior', 'Cara inferior'),
                                    ('espesor', 'Espesor'), ('altura_libre', 'Altura libre')):
                valor = datos[clave]
                filas.append((etiqueta, 'Sin definir' if valor is None else f'{valor:.3f} m'))
            if datos['generico']:
                filas.append(('Origen', 'espesor genérico de NIVELES (sin forjado real)'))
            for indice, (etiqueta, valor) in enumerate(filas):
                pintor.drawText(16, 28 + 23 * indice, f'{etiqueta}: {valor}')
            if datos['espesor'] is None:
                pintor.drawText(QRectF(16, 190, self.width() - 32, 130), Qt.TextWordWrap,
                                'Sin un único forjado real seleccionado ni espesor genérico '
                                'de la planta. No se supone un espesor.')
                return
            cotas = [datos['cota_planta'], datos['cara_superior'], datos['cara_inferior']]
            if datos['suelo_inferior'] is not None:
                cotas.extend([datos['suelo_inferior'], datos['suelo_superior']])
            if self.height() - 230 <= 1 or self.width() - 230 <= 1:
                return
            margen = max(.3, max(cotas) - min(cotas)) * .15
            minimo, maximo = min(cotas) - margen, max(cotas) + margen
            y = lambda cota: 200 + (maximo - cota) / (maximo - minimo) * (self.height() - 230)
            izquierda, derecha = 125, self.width() - 105

            def losa(superior, inferior, color):
                pintor.setPen(QPen(QColor('#176e87'), 1.5))
                pintor.setBrush(QColor(color))
                pintor.drawRect(QRectF(izquierda, y(superior), derecha - izquierda,
                                      y(inferior) - y(superior)))

            def dimension(x, inicio, final, texto):
                pintor.setPen(QPen(QColor('#243746'), 1))
                a, b = y(inicio), y(final)
                pintor.drawLine(QPointF(x, a), QPointF(x, b))
                for extremo in (a, b):
                    pintor.drawLine(QPointF(x - 5, extremo), QPointF(x + 5, extremo))
                pintor.drawText(QPointF(x + 8, (a + b) / 2), texto)

            losa(datos['cara_superior'], datos['cara_inferior'], '#b5e7f2')
            if datos['suelo_inferior'] is not None:
                losa(datos['suelo_superior'], datos['suelo_inferior'], '#dce4e8')
                dimension(35, datos['cara_inferior'], datos['suelo_superior'],
                          f"{datos['altura_libre']:.3f} m")
            dimension(derecha + 15, datos['cara_superior'], datos['cara_inferior'],
                      f"{datos['espesor']:.3f} m")
            pintor.setPen(QPen(QColor('#687c89'), 1, Qt.DashLine))
            nominal = y(datos['cota_planta'])
            pintor.drawLine(QPointF(110, nominal), QPointF(self.width() - 20, nominal))

    return EsquemaNiveles()
