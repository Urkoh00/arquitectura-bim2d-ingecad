# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: campos, validación y recorrido de una cámara existente sin alterar el modelo físico.
from copy import deepcopy
import math

from .geom.soldadura import TOLERANCIA
from .linea_campos import Campo, ErrorValidacionCampo, numero
from .perspectiva_modelo import PREDETERMINADOS, camara, resolver

COORDENADAS = ('ojo_x', 'ojo_y', 'objetivo_x', 'objetivo_y')
TITULOS = {
    'ojo_x': 'Observador X (m)', 'ojo_y': 'Observador Y (m)',
    'objetivo_x': 'Objetivo X (m)', 'objetivo_y': 'Objetivo Y (m)',
    'altura_ojo': 'Altura del observador sobre la planta (m)',
    'altura_objetivo': 'Altura del objetivo sobre la planta (m)',
    'angulo': 'Campo visual horizontal (°)', 'ancho_marco': 'Ancho del dibujo (m sin escala)',
    'alto_marco': 'Alto del dibujo (m sin escala)', 'cercano': 'Recorte cercano (m)',
    'alcance': 'Alcance de la mirada (m)',
}


def _medida(clave, valor):
    try:
        return numero(valor, unidades=clave != 'angulo', angular=clave == 'angulo')
    except ErrorValidacionCampo as error:
        raise ErrorValidacionCampo(str(error), clave) from error


def valores(datos):
    ajustes = datos['perspectiva']
    return {'nombre': datos['nombre'], 'level_id': ajustes['level_id'],
            'ojo_x': datos['lado'][0], 'ojo_y': datos['lado'][1],
            'objetivo_x': ajustes['objetivo_xy'][0], 'objetivo_y': ajustes['objetivo_xy'][1],
            **{clave: ajustes[clave] for clave in PREDETERMINADOS}}


def campos(dibujo, datos):
    from .levels import load

    editando = lambda respuesta: respuesta.get('accion') == 'editar'
    lista = [Campo('accion', 'Acción', 'opcion',
                   (('Conservar', 'conservar'), ('Actualizar vista', 'actualizar'),
                    ('Editar cámara', 'editar'))),
             Campo('nombre', 'Nombre', cuando=editando),
             Campo('level_id', 'Planta', 'opcion',
                   tuple((n['name'], n['id']) for n in load(dibujo)['levels']), cuando=editando)]
    for clave, titulo in TITULOS.items():
        # Los campos angulares no aceptan unidades de longitud. El editor usa
        # texto para conservar toda la precisión y una única conversión común.
        lista.append(Campo(clave, titulo, cuando=editando, decimales=None))
    return lista, {'accion': 'conservar', **valores(resolver(dibujo, datos))}


def normalizar(ancla, cambios):
    from .vistas_edicion import datos_actuales

    anteriores = datos_actuales(ancla)
    if anteriores['tipo'] != 'perspectiva':
        raise ValueError('La fuente no es una perspectiva')
    admitidos = {'accion', 'nombre', 'level_id', *COORDENADAS, *PREDETERMINADOS}
    if set(cambios) - admitidos:
        raise ValueError('Hay campos de cámara desconocidos')
    nuevos = deepcopy(anteriores)
    ajustes = nuevos['perspectiva']
    if 'nombre' in cambios:
        nombre = str(cambios['nombre']).strip()
        if not nombre:
            raise ErrorValidacionCampo('El nombre de cámara no puede estar vacío', 'nombre')
        nuevos['nombre'] = nombre
    if 'level_id' in cambios:
        ajustes['level_id'] = cambios['level_id']
    for indice, eje in enumerate(('x', 'y')):
        if 'ojo_' + eje in cambios:
            nuevos['lado'][indice] = _medida('ojo_' + eje, cambios['ojo_' + eje])
        if 'objetivo_' + eje in cambios:
            ajustes['objetivo_xy'][indice] = _medida('objetivo_' + eje, cambios['objetivo_' + eje])
    for clave in PREDETERMINADOS:
        if clave in cambios:
            ajustes[clave] = _medida(clave, cambios[clave])
    for clave in ('altura_ojo', 'ancho_marco', 'alto_marco', 'cercano'):
        if ajustes[clave] <= TOLERANCIA:
            raise ErrorValidacionCampo(TITULOS[clave] + ': se requiere una medida positiva', clave)
    if ajustes['altura_objetivo'] < 0:
        raise ErrorValidacionCampo('El objetivo no puede quedar bajo el suelo de la planta', 'altura_objetivo')
    if not 10 <= ajustes['angulo'] <= 120:
        raise ErrorValidacionCampo('El ángulo debe estar entre 10 y 120 grados', 'angulo')
    if ajustes['alcance'] <= ajustes['cercano']:
        raise ErrorValidacionCampo('El alcance debe superar el recorte cercano', 'alcance')
    if math.dist(nuevos['lado'], ajustes['objetivo_xy']) <= TOLERANCIA:
        raise ErrorValidacionCampo('Observador y objetivo necesitan posiciones distintas', 'ojo_x')
    try:
        return resolver(ancla.doc, nuevos)
    except ArithmeticError as error:
        raise ValueError('Las medidas no permiten una proyección finita') from error


def recorrido(datos, accion, paso=.25, grados=5):
    """Devuelve cambios de la cámara; no accede al documento ni escribe XDATA."""
    cam = camara(datos)
    paso = numero(paso)
    grados = numero(grados, unidades=False, angular=True)
    if paso <= 0 or not 0 < grados < 90:
        raise ValueError('El paso debe ser positivo y el giro estar entre 0 y 90 grados')
    ojo = list(datos['lado'])
    objetivo = list(datos['perspectiva']['objetivo_xy'])
    vector = [b - a for a, b in zip(ojo, objetivo)]
    largo = math.hypot(*vector)
    frente = [v / largo for v in vector]
    lateral = cam.derecha[:2]
    if accion in ('avanzar', 'retroceder', 'izquierda', 'derecha'):
        direccion = frente if accion in ('avanzar', 'retroceder') else lateral
        signo = -1 if accion in ('retroceder', 'izquierda') else 1
        for indice in (0, 1):
            ojo[indice] += signo * direccion[indice] * paso
            objetivo[indice] += signo * direccion[indice] * paso
    elif accion in ('girar_izquierda', 'girar_derecha'):
        angulo = math.radians(grados) * (1 if accion == 'girar_izquierda' else -1)
        seno, coseno = math.sin(angulo), math.cos(angulo)
        objetivo = [ojo[0] + vector[0] * coseno - vector[1] * seno,
                    ojo[1] + vector[0] * seno + vector[1] * coseno]
    elif accion in ('mirar_arriba', 'mirar_abajo'):
        signo = 1 if accion == 'mirar_arriba' else -1
        altura_ojo = datos['perspectiva']['altura_ojo']
        desnivel = datos['perspectiva']['altura_objetivo'] - altura_ojo
        inclinacion = math.atan2(desnivel, largo) + signo * math.radians(grados)
        if abs(inclinacion) >= math.pi / 2:
            raise ValueError('La mirada no puede rebasar la vertical; reduzca el giro')
        return {'altura_objetivo': altura_ojo + largo * math.tan(inclinacion)}
    else:
        raise ValueError('Movimiento de cámara desconocido')
    return dict(zip(COORDENADAS, (*ojo, *objetivo)))


def geometria(datos, escala=50):
    """El cono muestra el plano de imagen, sin fingir un límite físico en planta."""
    ojo = tuple(datos['lado'])
    objetivo = tuple(datos['perspectiva']['objetivo_xy'])
    inicial, final = tuple(datos['p']), tuple(datos['q'])
    largo = math.dist(ojo, objetivo)
    direccion = [(b - a) / largo for a, b in zip(ojo, objetivo)]
    normal = [-direccion[1], direccion[0]]
    flecha = min(.0035 * escala, largo / 4)
    segmentos = [(ojo, objetivo), (ojo, inicial), (inicial, final), (final, ojo)]
    for signo in (-1, 1):
        ala = tuple(objetivo[i] - direccion[i] * flecha
                    + normal[i] * flecha * .4 * signo for i in (0, 1))
        segmentos.append((objetivo, ala))
    return segmentos, []


class EscenaPrevia:
    """Aristas físicas compartidas, preparadas una vez para el recorrido.

    Se transforman los vértices una vez por pose. Los seis recortes se calculan
    antes de la división perspectiva; no se crean bordes ficticios de caras
    en el límite del encuadre. Esta copia solo sirve a la previsualización.
    """

    def __init__(self, elementos):
        from .geom.soldadura import Soldador
        from .geom.vistas import CLASES

        soldador = Soldador()
        aristas = set()
        for elemento in elementos:
            if elemento.get('ifc_class') not in CLASES:
                continue
            for cara in elemento.get('faces', []):
                exterior, huecos = ((cara['outer'], cara.get('holes', []))
                                    if isinstance(cara, dict) else cara)
                for anillo in (exterior, *huecos):
                    indices = [soldador.indice(tuple(p)) for p in anillo]
                    for inicial, final in zip(indices, indices[1:] + indices[:1]):
                        if inicial != final:
                            aristas.add((min(inicial, final), max(inicial, final)))
        self.vertices = tuple(soldador.representantes)
        self.aristas = tuple(sorted(aristas))

    def segmentos(self, datos):
        vista = camara(datos)
        locales = [vista.local(p) for p in self.vertices]
        distancias = [tuple(sum(a * b for a, b in zip(p, normal)) - limite
                            for normal, limite in vista.planos) for p in locales]
        proyectados = [vista._imagen(p)[:2] if all(d >= 0 for d in distancias[i]) else None
                       for i, p in enumerate(locales)]
        segmentos = []
        for inicial, final in self.aristas:
            primero, ultimo = 0.0, 1.0
            for da, db in zip(distancias[inicial], distancias[final]):
                if da < 0 and db < 0:
                    break
                if da < 0:
                    primero = max(primero, da / (da - db))
                elif db < 0:
                    ultimo = min(ultimo, da / (da - db))
                if primero >= ultimo:
                    break
            else:
                a, b = locales[inicial], locales[final]
                p = (proyectados[inicial] if primero == 0 else None)
                q = (proyectados[final] if ultimo == 1 else None)
                if p is None:
                    punto = tuple(a[i] + (b[i] - a[i]) * primero for i in range(3))
                    p = vista._imagen(punto)[:2]
                if q is None:
                    punto = tuple(a[i] + (b[i] - a[i]) * ultimo for i in range(3))
                    q = vista._imagen(punto)[:2]
                segmentos.append((p, q))
        return segmentos
